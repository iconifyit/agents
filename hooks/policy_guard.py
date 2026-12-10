#!/usr/bin/env python3
"""PreToolUse policy guard for agentflow.

Blocks PR merges by default. Allows them only for `aegis`, and only in a
repository whose root `.agentflow.yml` sets `allow_aegis_merge: true`.

Exit 0 allows the tool call. Exit 2 blocks it and returns stderr to Claude.
Every failure path exits 2: a guard that cannot evaluate does not pass.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

CONFIG_NAME = ".agentflow.yml"

# The prefix group requires the command to appear in a shell command position:
# start of input, after a separator, after `-c "` or `-c '`, or after whitespace.
# The `-c` alternative is what catches `bash -c "gh pr merge 1"`. A bare quote is
# deliberately not a command position, so prose that merely mentions a merge
# command — `echo "gh pr merge 1"` — is not blocked.
MERGE_CMD_RE = re.compile(
    r"(?:^|[;&|]\s*|-c\s+[\"']?|\s)"
    r"(?:gh\s+pr\s+merge\b"
    r"|gh\s+api\b[^\n]*?/pulls/[^\s/]+/merge\b"
    r"|git\s+push\b[^\n]*?\bHEAD:(?:develop|main|master)\b)"
)
CROSS_REPO_RE = re.compile(r"(?:^|\s)(?:-R|--repo|-C)(?:=|\s|$)")
CONFIG_SHELL_WRITE_RE = re.compile(
    r"\.agentflow\.yml\b[^\n]*(?:>|>>|\btee\b|\brm\b|\bmv\b|\bcp\b|\bsed\b\s+-i)"
    r"|(?:>|>>|\btee\b|\brm\b|\bmv\b|\bcp\b|\bsed\b\s+-i)[^\n]*\.agentflow\.yml\b"
)


def deny(reason):
    print("[agentflow-policy] BLOCKED: " + reason, file=sys.stderr)
    sys.exit(2)


def find_repo_root(start_dir):
    """Resolve the repository root from Git metadata only.

    The config filename is deliberately not a root marker. If it were, a config
    placed in a subdirectory would define its own root and grant itself merge
    rights.
    """
    cur = Path(start_dir).resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / ".git").exists():
            return candidate
    return cur


def is_aegis_merge_enabled(repo_root):
    import yaml

    cfg_path = repo_root / CONFIG_NAME
    if not cfg_path.is_file():
        return False
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    if data is None:
        return False
    if not isinstance(data, dict):
        raise ValueError(CONFIG_NAME + " must be a YAML mapping")
    return data.get("allow_aegis_merge") is True


def resolve_agent(payload):
    # Subagents receive `agent_type`; standalone `claude -p` runs set AGENTFLOW_AGENT.
    agent = payload.get("agent_type") or os.environ.get("AGENTFLOW_AGENT") or "default"
    return str(agent).strip()


def main():
    payload = json.loads(sys.stdin.read())
    tool_name = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") or {}
    cwd = Path(payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    repo_root = find_repo_root(cwd)

    if tool_name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        target = tool_input.get("file_path") or tool_input.get("path") or ""
        if target and Path(target).expanduser().name == CONFIG_NAME:
            deny("Agents cannot modify " + CONFIG_NAME + ".")

    if tool_name == "Bash":
        cmd = tool_input.get("command", "")
        if CONFIG_SHELL_WRITE_RE.search(cmd):
            deny("Agents cannot modify " + CONFIG_NAME + " via shell commands.")

        if MERGE_CMD_RE.search(cmd):
            if CROSS_REPO_RE.search(cmd):
                deny("Cross-repo flags (-R/--repo/-C) are disallowed on PR merge commands.")

            agent = resolve_agent(payload)
            if agent != "aegis":
                deny(
                    "Agent '" + agent + "' cannot merge PRs; only the human owner "
                    "or 'aegis' (where opted in) may merge."
                )

            if not is_aegis_merge_enabled(repo_root):
                deny(
                    "PR merge is not enabled for this repository "
                    "(allow_aegis_merge is not true in " + CONFIG_NAME + ")."
                )

    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        deny("Hook failure (failing closed): " + str(exc))
