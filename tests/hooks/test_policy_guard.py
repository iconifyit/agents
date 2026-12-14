#!/usr/bin/env python3
"""Tests for policy_guard.py.

Runs the guard as a subprocess with a JSON payload on stdin and asserts the
exit code. Exit 0 allows, exit 2 blocks. Exit 1 is always a failure: it means
the guard crashed in a way that would let the tool call through.

Stdlib only, so the guard's test suite carries no dependencies:

    python3 -m unittest discover -s tests/agents/aegis -p 'test_*.py'
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# The guard lives in the repository's hooks directory; this test file sits at
# tests/hooks/, so the repository root is two levels up.
GUARD = Path(__file__).resolve().parents[2] / "hooks" / "policy_guard.py"
CONFIG_NAME = ".agentflow.yml"
ENABLED = "allow_aegis_merge: true\n"


class GuardCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def make_repo(self, config_text=None, subdir_config_text=None):
        """A directory that looks like a Git repository root."""
        repo = self.tmp_path / "repo"
        (repo / ".git").mkdir(parents=True)
        if config_text is not None:
            (repo / CONFIG_NAME).write_text(config_text, encoding="utf-8")
        if subdir_config_text is not None:
            sub = repo / "packages" / "thing"
            sub.mkdir(parents=True)
            (sub / CONFIG_NAME).write_text(subdir_config_text, encoding="utf-8")
        return repo

    def run_guard(self, payload, env_agent=None):
        env = dict(os.environ)
        env.pop("AGENTFLOW_AGENT", None)
        env.pop("CLAUDE_PROJECT_DIR", None)
        if env_agent is not None:
            env["AGENTFLOW_AGENT"] = env_agent
        result = subprocess.run(
            [sys.executable, str(GUARD)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
        )
        self.assertIn(
            result.returncode, (0, 2),
            f"guard exited {result.returncode}; only 0 or 2 are acceptable. "
            f"stderr={result.stderr!r}",
        )
        return result.returncode

    @staticmethod
    def bash(cwd, command, agent_type=None):
        payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}
        if agent_type is not None:
            payload["agent_type"] = agent_type
        return payload


class TestMergeGuard(GuardCase):

    def test_1_no_config_fails_closed(self):
        """No .agentflow.yml at all: even aegis is blocked."""
        repo = self.make_repo()
        self.assertEqual(self.run_guard(self.bash(repo, "gh pr merge 1", "aegis")), 2)

    def test_2_opted_in_other_agent_blocked(self):
        """Opted in, but a non-integration agent is still blocked."""
        repo = self.make_repo(ENABLED)
        self.assertEqual(self.run_guard(self.bash(repo, "gh pr merge 1", "coder")), 2)

    def test_3_opted_in_aegis_allowed(self):
        """Opted in, aegis as a subagent: allowed."""
        repo = self.make_repo(ENABLED)
        self.assertEqual(self.run_guard(self.bash(repo, "gh pr merge 1", "aegis")), 0)

    def test_4_opted_in_aegis_via_env(self):
        """Standalone run: no agent_type, identity comes from AGENTFLOW_AGENT."""
        repo = self.make_repo(ENABLED)
        self.assertEqual(
            self.run_guard(self.bash(repo, "gh pr merge 1"), env_agent="aegis"), 0
        )

    def test_5_cross_repo_flag_blocked(self):
        """Opted in and aegis, but the command targets another repository."""
        repo = self.make_repo(ENABLED)
        self.assertEqual(
            self.run_guard(self.bash(repo, "gh pr merge 1 -R org/other", "aegis")), 2
        )

    def test_6_rest_api_merge_blocked(self):
        """The REST merge endpoint is covered, not just `gh pr merge`."""
        repo = self.make_repo(ENABLED)
        cmd = "gh api -X PUT repos/o/r/pulls/1/merge"
        self.assertEqual(self.run_guard(self.bash(repo, cmd, "coder")), 2)

    def test_7_config_tampering_blocked(self):
        """An agent cannot edit the config to grant itself merge rights."""
        repo = self.make_repo(ENABLED)
        payload = {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(repo / CONFIG_NAME)},
            "cwd": str(repo),
            "agent_type": "aegis",
        }
        self.assertEqual(self.run_guard(payload), 2)

    def test_8_malformed_yaml_fails_closed(self):
        """Unparseable config blocks; it never exits 0 or 1."""
        repo = self.make_repo("allow_aegis_merge: [unclosed\n")
        self.assertEqual(self.run_guard(self.bash(repo, "gh pr merge 1", "aegis")), 2)

    def test_9_subdirectory_config_cannot_grant(self):
        """A config in a subdirectory is not a repository root and grants nothing.

        Regression test for find_repo_root treating the config filename as a
        root marker, which let an agent self-grant by writing
        sub/.agentflow.yml.
        """
        repo = self.make_repo(config_text=None, subdir_config_text=ENABLED)
        cwd = repo / "packages" / "thing"
        self.assertEqual(self.run_guard(self.bash(cwd, "gh pr merge 1", "aegis")), 2)

    def test_10_direct_push_to_target_blocked(self):
        """A direct push to the target branch lands code without a merge."""
        repo = self.make_repo(ENABLED)
        self.assertEqual(
            self.run_guard(self.bash(repo, "git push origin HEAD:develop", "coder")), 2
        )

    def test_11_wrapped_shell_invocation_blocked(self):
        """`bash -c "..."` is a command position and must not evade the guard."""
        repo = self.make_repo(ENABLED)
        for command in (
            'bash -c "gh pr merge 1"',
            "sh -c 'gh pr merge 1'",
            "bash -c gh pr merge 1",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.run_guard(self.bash(repo, command, "coder")), 2)

    def test_12_quoted_mention_is_not_a_command(self):
        """Prose that merely names a merge command is not an invocation.

        This is the deliberate boundary of the prefix group: a bare quote is not
        a shell command position, so documenting the command stays possible.
        """
        repo = self.make_repo(ENABLED)
        cmd = 'echo "gh pr merge 1"'
        self.assertEqual(self.run_guard(self.bash(repo, cmd, "coder")), 0)

    def test_13_ordinary_commands_pass(self):
        """The guard must not block unrelated work, for any agent."""
        repo = self.make_repo()
        for command in (
            "ls -la",
            "git status",
            "gh pr view 1",
            "gh pr list",
            "git push origin claude/some-branch",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.run_guard(self.bash(repo, command, "coder")), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
