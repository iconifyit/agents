# bones: delegated merge authority for AgentFlow (ADR-004, layers 1-3)

- **Unit of work:** ADR-004 "Delegated Merge Authority for AgentFlow", layers 1-3 as implemented on `claude/rename-state-rule` (PR #36, `iconifyit/agents`). Commits `8422c3e`, `bbdf792`, `a6e91e4`, `52f32af`, `c407ed5`, `be78fb8`, `c638c9a`.
- **Date:** implemented 2026-12-09 14:31 to 16:49 EST (UTC-05:00); amended 2026-12-10 14:16 EST by `c638c9a`. Investigated 2026-12-10.
- **Version:** none. The repository has no `VERSION` file, no package manifest and no tags, so this record is filed under `c638c9a`, the branch head the live installation serves. The guard's own source has one commit, `a6e91e4`.
- **Deployed:** `~/.claude/hooks/policy_guard.py` is a symlink created 2026-12-09 16:26, matching `a6e91e4`'s commit time of 16:26:29. It resolves to `/Users/scott/github/@agents/hooks/policy_guard.py` — the working tree, not a built artifact — so the deployed guard is whatever the checked-out branch holds. The live rules resolve the same way: `~/.claude/rules/destructive-actions.md` → `~/.agents/rules/` → `/Users/scott/github/@agents/rules/destructive-actions.md`. The installed `~/.claude/skills/agentflow/references/WORKFLOW.md` is byte-identical to the repository copy.
- **Status:** ongoing. The guard is live in every session on this machine and all failures below are current. Nothing has been merged by an agent, and the repository is opted out, so no merge has yet happened under a defective gate.

## Summary

The decision was that merging is prohibited by default everywhere, that the owner opts one repository in with `allow_aegis_merge: true` in its root config file, and that a `PreToolUse` guard denies merge-shaped commands outside that scope and returns a legible reason.

What shipped denies the merge invocation the AgentFlow baseline prescribes, while permitting a merge of a pull request in a different repository, a direct push to the protected target, an admin override, an auto-merge, and several merge-equivalent command forms. It reads the opt-in from the working tree, so a pull request head or a linked worktree can grant itself the authority the baseline says it cannot. It also denies work that cannot merge anything: it blocked four of this investigation's own commands, including `gh pr merge --help`.

Nothing has been lost. No pull request has been merged by an agent, the repository's own config holds `allow_aegis_merge: false`, and every error path observed exits 2 rather than passing. The failures are of scope and recognition, not of fail-open behaviour.

## Expected behaviour

The design is four layers, three implemented and the fourth (a GitHub App, the only server-side boundary) deferred to issue #37.

Layer 1 is `rules/destructive-actions.md`. Its `## Permission overrides` section carries a closed list with one entry, merging a pull request, and four conditions on every override. Line 45: "The override applies only in the exact scope named: that agent, that repository, that target branch." Line 46: "Agents may not grant, extend, or transfer an override, including to themselves." Line 47: the override comes from the repository root's config file. Line 49: "Where the authorization exists but the platform does not enforce the scope, block and report the failed gate." Three other sources — `rules/repo-versioning.md`, the collaboration memory, and `~/.claude/hooks/git-rules-reminder.sh` — point at this rule rather than restating it.

Layer 2 is a config file at the repository root holding one key. A missing file, a missing key, or any non-`true` value means no override.

Layer 3 is `hooks/policy_guard.py`, registered as a `PreToolUse` hook for `Bash` only. It recognises merge-shaped commands, checks the calling agent against `agent_type` or `AGENTFLOW_AGENT`, confirms the repository has opted in, and exits 2 with a reason otherwise. Exit 0 allows. Every error path exits 2: a guard that cannot evaluate does not pass. It resolves the repository root from `.git` alone, so that a config in a subdirectory cannot define its own root.

The consuming baseline is `skills/agentflow/references/WORKFLOW.md`, `skills/agentflow/references/STATE.md`, `agents/aegis.md` and `skills/agentflow/SKILL.md`. WORKFLOW.md's Authority paragraph states that authority comes from the config key "and from nowhere else", that it is read "from the target branch as fetched from the remote, never from the PR head or a worktree, so a pull request cannot grant itself authority", and that "Direct pushes to the target, admin overrides, release and deployment are outside the delegated scope". WORKFLOW.md step 5 prescribes the merge command and says to avoid auto-merge. `agents/aegis.md:11` repeats the remote-target-branch read and says to stop before merging if any applicable instruction, tool permission or GitHub protection blocks the operation.

Success for this unit of work is that an authorized merge by Aegis, in the opted-in repository and target branch, proceeds; and that every merge outside that exact scope is refused with a legible reason. The pilot acceptance criterion is Aegis merging two independently reviewed pull requests and verifying each result.

What records its own behaviour: the guard writes one stderr line when it denies, and nothing at all when it allows. There is no log, metric or journal of permitted merge-shaped commands. The tests are the only other observer, and no automated gate runs them.

## Timeline

All times EST (UTC-05:00).

2026-11-22 21:21 — PR #36 opened against `develop`.

Before this unit of work, commit `26eaa38` ("feat: add the AgentFlow project workflow, Codee, and Aegis") introduced WORKFLOW.md step 5 with the example `gh pr merge <number> --repo <owner/repo> --match-head-commit <sha> --<approved-strategy>`. The `--repo` flag in the prescribed invocation predates the guard.

2026-12-09 14:31:57 — `8422c3e` "feat: add the AgentFlow merge permission override". Adds the `## Permission overrides` section to `rules/destructive-actions.md`, the pointer in `rules/repo-versioning.md`, ADR-004 0.0.1, and `.agentflow.yml` itself with `allow_aegis_merge: false`. The config file enters version control in the same commit as the rule stating that an agent does not create or modify it.

2026-12-09 14:40:28 — `bbdf792` "fix: point the AgentFlow baseline at the .agentflow.yml authority channel". Rewrites WORKFLOW.md's Authority paragraph, STATE.md and `agents/aegis.md` to name the config as the only authority source and to require reading it from the target branch as fetched from the remote. This is the commit that introduces the read-path requirement the guard does not satisfy.

2026-12-09 16:26:29 — `a6e91e4` "chore: bring the AgentFlow policy guard under version control". Adds `hooks/policy_guard.py` and `tests/agents/aegis/test_policy_guard.py`.

2026-12-09 16:26 — the symlink `~/.claude/hooks/policy_guard.py` is created. The guard goes live.

2026-12-09 16:33:48 — `52f32af` "chore: mirror the source tree in the hook test location". Moves the test file to `tests/hooks/`. The run instruction inside the file's own docstring is not updated.

2026-12-09 16:38:45 — `c407ed5` accepts ADR-004 as 0.0.2.

2026-12-09 16:49:18 — `be78fb8` supersedes it with 0.0.3, rejecting the missing-test policy. ADR status becomes Accepted. Layers 1-3 are complete and deployed.

2026-12-09, between 16:49:18 and 21:37 — Archie reproduces exit 2 on the prescribed invocation in a sandbox repository with the opt-in present. The bounds are the commit time of `be78fb8` and the modification time of a memory file written after the report; they come from the orchestrator that dispatched him, with that basis stated. The revision he exercised is `be78fb8`, and `git log --oneline -- hooks/policy_guard.py` returns only `a6e91e4`, so the guard he exercised is the guard on the branch now — verified here independently of the report.

2026-12-10 14:16:58 — `c638c9a` "chore: add .agentflow.yml to gitignore". Adds the filename to `.gitignore:175`. The file is already tracked, so the entry has no effect on it. This commit is on the branch under investigation and was not in the list supplied with the task.

2026-12-10 19:25:47 UTC (14:25 EST) — PR #36 last updated; head `c638c9a`, base `develop`, state open, mergeable `null`.

2026-12-10, during this investigation — the live guard denies four commands issued by this investigation, none of which could merge anything. Times not recorded beyond the session.

## Failures

Twenty distinct failures. Nineteen are independent; one, F5, is a consequence of another listed failure. Failures that share a cause are siblings under that cause rather than consequences of each other, and the Causes section is where that grouping is made.

All were reproduced against the deployed guard at `hooks/policy_guard.py` as of `c638c9a`, using disposable fixtures in a temporary directory, exactly as the committed test suite does. No repository state was changed.

### F1 — The prescribed merge invocation is denied

`WORKFLOW.md:35` prescribes, as the example of the merge to run: `gh pr merge <number> --repo <owner/repo> --match-head-commit <sha> --<approved-strategy>`.

Run against the guard with `agent_type: aegis` and `cwd` set to a repository whose root config holds `allow_aegis_merge: true`, the command `gh pr merge 36 --repo iconifyit/agents --match-head-commit abc123 --squash` exits 2 with:

`[agentflow-policy] BLOCKED: Cross-repo flags (-R/--repo/-C) are disallowed on PR merge commands.`

The same denial occurs for `gh pr merge 36 --repo iconifyit/agents`, for `-R iconifyit/agents`, and for `--repo=iconifyit/agents`. Removing the flag allows the command: `gh pr merge 36 --match-head-commit abc123 --squash` exits 0.

Effect: the one command the baseline tells Aegis to run is the one the guard refuses. Identity plays no part — `CROSS_REPO_RE` is evaluated before the agent check, at `policy_guard.py:96-97`, so the denial is reached whatever the flag's value and whichever agent is calling. The reported detail that Archie reproduced this "with the correct agent identity" is therefore not a condition of the failure.

`gh`'s own help documents the flag as `-R, --repo [HOST/]OWNER/REPO   Select another repository using the [HOST/]OWNER/REPO format`, so reading it as a cross-repository escape is defensible. The failure is not that reading; it is that `WORKFLOW.md:35` prescribes the flag and the guard forbids it, and that `bbdf792`, which rewrote WORKFLOW.md's Authority paragraph in this same unit of work, left step 5's example untouched. Independent.

### F2 — Repository scope is not enforced

With `cwd` set to the opted-in repository and `agent_type: aegis`, every one of these exits 0:

- `gh pr merge https://github.com/other/repo/pull/5 --squash`
- `gh api -X PUT repos/other/repo/pulls/1/merge`
- `gh api --method PUT https://api.github.com/repos/other/repo/pulls/1/merge`
- `GH_REPO=other/repo gh pr merge 1 --squash`
- `cd ../optedout && gh pr merge 1 --squash`

The last is the sharpest: an opted-in repository's config authorizes a merge executed after changing directory into an adjacent repository whose own config holds `allow_aegis_merge: false`. The guard reads the opt-in from the hook's `cwd`, which is the directory before the `cd`.

The reverse holds as expected: `cwd` in an opted-out repository blocks, with "PR merge is not enabled for this repository".

That each of these really does retarget the command is confirmed from `gh`'s own help, not inferred from the guard's behaviour. `gh help pr merge` gives the usage as `gh pr merge [<number> | <url> | <branch>] [flags]`, so a pull-request URL is an accepted selector. `gh help environment` describes `GH_REPO` as "specify the GitHub repository in the `[HOST/]OWNER/REPO` format for commands that otherwise operate on a local repository". The REST-path and `cd` forms need no documentation: the path names the repository outright, and the opt-in the guard consults is the one at the hook's `cwd`.

Effect: the override's repository scope is not enforced. `--repo`, the flag the guard blocks, is one of at least four ways to name a target, and blocking it removes the explicit, auditable form while leaving the implicit ones. Independent.

### F3 — A pull request can grant itself merge authority

Built a disposable Git repository with `develop` holding `allow_aegis_merge: false`, committed. Then a feature branch whose head commit flips the key to `true`.

With the feature branch checked out, `gh pr merge 1 --squash` as `aegis` exits 0. `git show develop:.agentflow.yml` still reads `allow_aegis_merge: false`.

The same holds in a linked worktree of that branch: `.git` is a file there, `find_repo_root` resolves the worktree as the root because it tests `(candidate / ".git").exists()`, and the guard exits 0.

Returning to `develop` restores the denial.

This contradicts three governing statements: WORKFLOW.md's Authority paragraph ("Read it from the target branch as fetched from the remote, never from the PR head or a worktree, so a pull request cannot grant itself authority"), `agents/aegis.md:11` (the same requirement), and `rules/destructive-actions.md:46` ("Agents may not grant, extend, or transfer an override, including to themselves"). Independent.

### F4 — The repository's own config is in version control, so F3's path is open here

`git ls-files` lists `.agentflow.yml`. It was added by `8422c3e` and `git show HEAD:.agentflow.yml` returns its contents, currently:

```
# Per-repository agent policy. This file is the owner's; no agent creates or modifies it.
# allow_aegis_merge: true permits the aegis integration agent to merge pull requests
# in this repository. Any other value, a missing key, or no file means no agent may merge.

allow_aegis_merge: false
```

The working tree matches HEAD. Because the file is tracked, its value travels with a branch, which is the precondition F3 exploits. ADR-004 describes the file as "The owner's per-repository policy file, absent in most repositories and never written by an agent"; in this repository it is present and version-controlled. Git authorship is the owner's identity on every commit on this branch, so authorship does not establish who wrote it and this record makes no claim about that. Independent: it is a property of this repository, and it is what makes F3 reachable here rather than only in principle.

### F5 — The gitignore entry added by `c638c9a` has no effect

`c638c9a` appends `.agentflow.yml` and `.agentflow/` to `.gitignore` at lines 175-176, under the comment "AgentFlow configuration and state". The diff also leaves the file with no trailing newline.

`git check-ignore -v .agentflow.yml` returns nothing and exits non-zero. `git check-ignore -v --no-index .agentflow.yml` returns `.gitignore:175:.agentflow.yml	.agentflow.yml`. The pattern exists but does not apply, because the path remains in the index.

Both outcomes are failures. As written, the commit's intent — keeping the owner's policy file out of version control — is not achieved. Had it been achieved, an untracked and ignored file could never be read "from the target branch as fetched from the remote", which is what WORKFLOW.md and `agents/aegis.md:11` require. The authority source and the stated read path cannot both be satisfied.

Consequence of F4: the entry is inert specifically because the path was already tracked when it was added.

### F6 — The override has no target-branch scope

`rules/destructive-actions.md:45` requires the override to apply "only in the exact scope named: that agent, that repository, that target branch".

The guard contains no branch logic: `MERGE_CMD_RE`, `CROSS_REPO_RE`, `resolve_agent` and `is_aegis_merge_enabled` are the whole decision, and none reads a base branch. The config holds one boolean. `gh pr merge 99 --squash` is allowed identically whatever base the pull request targets.

The rule compounds this at line 49: "Where the authorization exists but the platform does not enforce the scope, block and report the failed gate." Read with line 45, a delegated merge whose branch scope nothing enforces is a blocked gate by the rule's own terms, which makes the pilot acceptance criterion unreachable even with F1 and F2 repaired.

ADR-004's Consequences section records "It cannot enforce a target branch: a pull-request number does not name its base branch" as an accepted limit. The rule that layer 1 introduced in the same unit of work states the requirement the limit abandons, and neither was reconciled to the other. Independent.

### F7 — A direct push to the protected target is permitted for aegis in an opted-in repository

`git push origin HEAD:develop` with `agent_type: aegis` in the opted-in repository exits 0. The same for `HEAD:main`.

WORKFLOW.md's Authority paragraph: "Direct pushes to the target, admin overrides, release and deployment are outside the delegated scope."

`MERGE_CMD_RE` includes `git push ... HEAD:(develop|main|master)` as a third alternative, so a direct push reaches the same single gate as a pull-request merge. Passing that gate — which the merge opt-in is what grants — permits the push. The merge delegation silently carries a non-merge action with it. Independent.

### F8 — An admin override is permitted

`gh pr merge 1 --admin --squash` as `aegis` in the opted-in repository exits 0. The guard has no `--admin` logic. Excluded by the same Authority sentence as F7.

`gh help pr merge` documents the flag as "Use administrator privileges to merge a pull request that does not meet requirements", and "To bypass a merge queue and merge directly, pass the `--admin` flag". The flag defeats exactly the server-side gates that WORKFLOW.md step 3 requires Aegis to verify and that layer 4's deferral leaves as the design's only real enforcement. Independent.

### F9 — Auto-merge is permitted

`gh pr merge 1 --auto --squash` as `aegis` in the opted-in repository exits 0. `WORKFLOW.md:35`: "Avoid auto-merge in this direct-merge flow." No `--auto` logic exists.

`gh help pr merge` also notes that when the target branch requires a merge queue and required checks have not passed, "auto-merge will be enabled" without the flag, so the outcome the baseline excludes can arise from the permitted bare invocation too. Independent.

### F10 — A direct push to a protected branch is permitted for any agent when the refspec is not `HEAD:`

With `agent_type: coder` — a non-integration agent, in the opted-in repository — all three exit 0:

- `git push origin claude/x:develop`
- `git push --force origin claude/x:develop`
- `git checkout develop && git merge claude/x && git push origin develop`

The regex alternative requires the literal `HEAD:`, so any named source ref evades it, and a local merge followed by a plain push never matches at all.

Three artifacts claim this is covered: `tests/hooks/test_policy_guard.py:141` ("A direct push to the target branch lands code without a merge"), ADR-004's Implementation status ("including regressions for the subdirectory self-grant and a direct push to a protected branch"), and `proposed/workflows/agentflow/OPEN-ITEMS.md:9`. The coverage is one refspec form.

Independent. It shares its cause with F7, which makes the two siblings rather than one a consequence of the other: F7 is an over-wide grant to `aegis`, F10 is a missing recognition that applies to every agent.

### F11 — `gh` invoked by path, or inside a command substitution, is not recognised

With `agent_type: coder` in the opted-in repository, all three exit 0:

- `/opt/homebrew/bin/gh pr merge 36`
- `echo $(gh pr merge 36)`
- ``echo `gh pr merge 36` ``

The prefix group `(?:^|[;&|]\s*|-c\s+["']?|\s)` requires start of input, a separator, a `-c` form, or whitespace immediately before the command. A `/` from a path prefix, a `$(`, and a backtick are none of those. The last two forms execute the merge.

This is the mirror image of the carve-out that test 12 asserts: the test proves `echo "gh pr merge 1"` is allowed because a bare quote is not a command position, and the same reasoning exempts two constructs that do run the command. Independent, and it needs both C3 and C4.

### F12 — The guard denies commands that cannot merge anything

Observed live four times during this investigation, against the deployed guard, in this session.

**Path-blind config check.** Creating a fixture file named `.agentflow.yml` in the session scratchpad, outside any Git repository: `[agentflow-policy] BLOCKED: Agents cannot modify .agentflow.yml via shell commands.` This one was a write, and the failure is that `CONFIG_SHELL_WRITE_RE` is path-blind — the filename alone, anywhere on the filesystem, triggers it, including a disposable fixture that grants nothing to anyone. The committed test suite avoids this only because it creates its fixtures from inside Python rather than through a shell command.

**A redirection read as a write.** A read-only inspection whose first clause was `git ls-files --error-unmatch .agentflow.yml 2>&1 | head -2`, same denial. The `>` inside `2>&1` satisfies the write-verb half of the proximity test because it follows the filename, so any command that both names the file and redirects anywhere after it is refused.

**Prose read as an invocation.** A read-only history search, `git log --oneline -S'gh pr merge <number>' -- skills/agentflow/references/WORKFLOW.md`, preceded in the same command by `echo "=== provenance of the gh pr merge example ==="`: `[agentflow-policy] BLOCKED: Agent 'bones-merge-guard' cannot merge PRs; only the human owner or 'aegis' (where opted in) may merge.` The words "the gh pr merge example" carry a space before `gh`, which the prefix group treats as a command position.

**A help invocation.** `gh pr merge --help` is denied with the same message. The command prints usage text and cannot merge anything.

Effect: inspecting, documenting and reading the help for the policy is denied, while two constructs that do execute the merge are allowed (F11). The guard's boundary is inverted with respect to the distinction it was written to draw. Independent.

The third and fourth denials also establish that the live `agent_type` for this investigation is `bones-merge-guard`, which is evidence for F14.

### F13 — The file-tamper branch in the guard is unreachable under the live registration

`~/.claude/settings.json` registers the guard under `PreToolUse` with `"matcher":"Bash"` only (and `"onFailure":"block"`, timeout 5). There is no registration for `Write`, `Edit`, `MultiEdit` or `NotebookEdit`.

`policy_guard.py:85-88` handles exactly those four tools. Invoked directly with a `Write`, `Edit`, `MultiEdit` or `NotebookEdit` payload the branch exits 2 as written; the harness never sends it one. `tests/hooks/test_policy_guard.py:114` asserts that branch, so the suite reports protection the deployed configuration does not exercise.

The only live file-tool control is `permissions.deny`, which holds exactly two entries, `Edit(./.agentflow.yml)` and `Edit(.agentflow.yml)`. No `Write` or `MultiEdit` entry exists. ADR-004's Implementation status says settings "denies the file tools against `.agentflow.yml`", plural. Whether an `Edit(...)` pattern also governs `Write` is not established here — see Open questions.

Independent, and it needs two repairs. The `Bash`-only registration is a design constraint the ADR records and justifies, having locked a session out of every write tool; the failure is that the guard's code and test 7 were not reduced to match it, so the suite reports a protection the deployment does not exercise, and the live control over the authority file is narrower than every artifact describing it.

### F14 — Agent identity is an exact match against a harness-supplied name

`resolve_agent` returns `agent_type`, else `AGENTFLOW_AGENT`, else `default`, stripped. The gate at line 100 is `agent != "aegis"`.

`agent_type: "Aegis"` is denied: "Agent 'Aegis' cannot merge PRs". `" aegis "` is allowed, since the value is stripped.

Observed live, this investigation's `agent_type` is `bones-merge-guard` — the name this agent instance was spawned under, not the name of its definition, which is `bones`. `skills/aegis/SKILL.md:7` dispatches "the named `aegis` agent", so the value is plausibly `aegis`, but it has never been observed, and the live evidence shows the field carries a spawn-time instance name that need not equal the definition name.

Effect: latent. An Aegis instance spawned under any name other than the exact string `aegis` is denied, and the merge path has never run, so this has not yet manifested. Independent.

### F15 — The owner is denied

With no `agent_type` and no `AGENTFLOW_AGENT`, `resolve_agent` returns `default` and a merge command is denied: "Agent 'default' cannot merge PRs; only the human owner or 'aegis' (where opted in) may merge."

`rules/destructive-actions.md:53`: "Only the human owner may merge pull requests unless the owner has explicitly delegated merge authority..." The owner's permission is unconditional in the rule, and the message the guard returns names the owner as permitted while refusing the call.

ADR-004 records "It cannot distinguish the owner running a command from the main session's agent running one" as an accepted limit. The effect is that the one actor the rule always permits is blocked when working through Claude Code. Independent.

### F16 — The delegation depends on an undeclared third-party dependency

`is_aegis_merge_enabled` imports PyYAML at line 59. `settings.json` invokes the guard as `python3 /Users/scott/.claude/hooks/policy_guard.py`, resolving `python3` from `PATH` at hook time. PyYAML is declared nowhere in the repository — there is no manifest of any kind.

Run under an interpreter without PyYAML, with the opt-in present and `agent_type: aegis`: exit 2, `[agentflow-policy] BLOCKED: Hook failure (failing closed): No module named 'yaml'.`

This fails closed, so no safety is lost. It makes the delegation silently unavailable when the resolved `python3` differs from the one the tests use, and the suite cannot observe it because `run_guard` launches the guard with `sys.executable`. Independent.

### F17 — `allow_aegis_merge: yes` enables the override

PyYAML parses YAML 1.1, where the scalar `yes` is boolean true, so `data.get("allow_aegis_merge") is True` succeeds. With the config holding `allow_aegis_merge: yes` the guard exits 0 for `aegis`.

The file's own comment says "Any other value, a missing key, or no file means no agent may merge", and ADR-004 says "any non-`true` value means no override". `'true'` quoted, `1`, a non-mapping document and an empty file all correctly exit 2; `yes` does not.

Effect: the set of values that grant the override is wider than the documented one. Independent, with its own cause — reading the file from the remote target branch instead of the working tree would not change this result.

### F18 — The guard, its tests and the override rule exist only on the unmerged branch

`git ls-tree develop -- hooks/ tests/` is empty. `git show develop:rules/destructive-actions.md | grep -c "Permission overrides"` returns `0`. `develop` has no `.agentflow.yml`.

The deployed guard is a symlink into this repository's working tree, so what is enforced is whatever branch is checked out. On `develop` the symlink target does not exist, and `settings.json` registers that path for every `Bash` call with `"onFailure":"block"`. What the harness does with a dangling hook under that setting is in Open questions; it was not tested, because establishing it would require checking out `develop` in the live repository.

Effect: the policy's existence is coupled to the checkout state of one feature branch in one clone. Independent.

Reproduced twice. The orchestrating agent ran the same two checks separately and reached the same result, adding that the symlink points at the working-tree path rather than at a committed object, which is the mechanism behind it.

### F19 — No automated gate runs the tests

`.github/` contains one file, `copilot-instructions.md`. There is no workflow, and `git ls-files` shows no CI configuration anywhere in the repository.

Effect: the 13 tests run only when someone runs them by hand. The suite was not a gate on any of the commits above. Independent.

### F20 — The documented way to run the tests fails

`tests/hooks/test_policy_guard.py:10` instructs: `python3 -m unittest discover -s tests/agents/aegis -p 'test_*.py'`.

Run from the repository root: `ImportError: Start directory is not importable: 'tests/agents/aegis'`, exit 1.

`52f32af` moved the file from `tests/agents/aegis/` to `tests/hooks/` and updated two lines in it, but not the run instruction in its own docstring. The working invocation is `python3 -m unittest discover -s tests/hooks -p 'test_*.py'`, which reports `Ran 13 tests ... OK`.

Independent. The reported finding that "all 13 tests pass" holds only through an invocation no artifact records. A workflow running the correct path would not have exercised the docstring either, so F19 is not what caused this.

The same docstring says "Stdlib only, so the guard's test suite carries no dependencies". That is true of the suite and false of the guard (F16).

## Causes

Eight causes. Each is the thing that must change for the failures under it to stop. A failure listed under two causes needs both repairs and is marked so.

```
C1 — The merge target is inferred from a flag blacklist and the hook's cwd, not from the repository and branch the command acts on
    F1
    F2
    F6
C2 — Authority is read from mutable working-tree state rather than from the target branch on the remote
    F3
    F4
        F5 (consequence of F4)
    F13 (needs C2 and C7)
C3 — One recognizer and one gate serve several distinct actions, and the recognizer is narrower than the command surface
    F7
    F8
    F9
    F10
    F11 (needs C3 and C4)
C4 — The recognizer decides "is this a command?" from adjacent characters
    F12
    F11 (needs C3 and C4)
C5 — Agent identity comes from a harness-supplied display name compared by exact string equality
    F14
    F15
C6 — The guard is installed by symlink into a feature branch's working tree, with an undeclared runtime dependency
    F16
    F18
C7 — The test suite's propositions are narrower than the contract, and nothing runs it automatically
    F19
    F20
    F13 (needs C2 and C7)
C8 — The config contract is stated as literal text but evaluated on the parsed value
    F17
```

### C1 — The merge target is inferred from a flag blacklist and the hook's cwd

**Trigger:** `WORKFLOW.md:35`'s prescribed invocation passes `--repo <owner/repo>`, a flag `gh` documents as selecting *another* repository, while the baseline uses it to name the current one. That example predates the guard, introduced by `26eaa38`, and `bbdf792` rewrote the Authority paragraph above it without reconciling the two.

**Cause:** `CROSS_REPO_RE` expresses the proposition "the command must not say which repository", which is not the proposition the override needs, namely "the repository the command acts on is the one that opted in". `gh` takes its target from a URL argument, from `GH_REPO`, from a REST path, or from the cwd's remote; the guard reads none of them, and `is_aegis_merge_enabled` consults the hook's `cwd`, which is the directory the shell started in rather than the one the command ends up in. Blocking the flag therefore removes the explicit, auditable form while leaving every implicit one. The same absence of a parsed target is why no branch is checked: a pull-request number does not name its base, and nothing in the guard asks GitHub for it.

**Contributing conditions:** `~/.claude/hooks/git-rules-reminder.sh:11` is injected before every command containing `git` or `gh` and says "Use 'gh api' (REST/GraphQL), not 'gh pr' porcelain" — directing agents toward exactly the form where no repository check applies, and contradicting `WORKFLOW.md:35`. That file is not in this repository and the line predates this unit of work, so it is a pre-existing condition the guard made load-bearing. `agents/aegis.md:11` requires Aegis to stop when applicable instructions conflict, which makes the contradiction itself a blocking gate.

### C2 — Authority is read from mutable working-tree state

**Trigger:** AgentFlow runs candidates on feature branches and in linked worktrees, and the hook's `cwd` is that checkout.

**Cause:** `is_aegis_merge_enabled` reads `repo_root / CONFIG_NAME` from the filesystem. The baseline specifies the target branch as fetched from the remote. Nothing in the guard fetches, and nothing reads a Git object, so the file it consults is the one the current branch or worktree supplies. Combined with the file being tracked (F4), the authority value is part of a pull request's content.

F13 belongs here because the file tools are the other route to the same file, and the only live control over them is narrower than every artifact describing it. It also belongs under C7, and needs both: a remote read would make local tampering moot without removing the dead branch or the test that asserts it.

**Contributing conditions:** the design constraint that was written down and tested — "Repository root resolved from `.git` alone", with test 9 as its regression — addresses a config placed in a *subdirectory*. Closing that path makes the self-grant question look answered, and the two threats are different: one is about where the root is, the other about which revision the file comes from. `c638c9a`'s attempt to remove the file from version control was inert, and had it worked it would have made the baseline's read path unsatisfiable, so neither state of the repository is consistent with the governing text.

### C3 — One recognizer and one gate serve several distinct actions

**Trigger:** the policy covers one delegable action, merging a pull request, inside a scope that explicitly excludes direct pushes, admin overrides, release and deployment.

**Cause:** `MERGE_CMD_RE` is a single recognizer whose three alternatives feed a single decision at lines 95-110. A direct push to `develop` and a pull-request merge arrive at the same gate, so the key that opens it for one opens it for the other — which is how F7 turns the merge opt-in into push authority. In the other direction the three alternatives are narrower than the real command surface: `--admin` and `--auto` are modifiers the regex does not inspect, a non-`HEAD:` refspec is a push it does not match, and a local merge followed by a plain push never resembles any alternative.

**Contributing conditions:** ADR-004 records curl, the GraphQL mutation and an SDK script as accepted uncovered gaps. F7, F8, F9, F10 and F11 are not among them, and three artifacts state that direct push is covered.

### C4 — The recognizer decides "is this a command?" from adjacent characters

**Trigger:** ordinary investigation and documentation work names the commands under discussion, and ordinary shell usage includes redirections and substitutions.

**Cause:** `MERGE_CMD_RE`'s prefix group and `CONFIG_SHELL_WRITE_RE`'s unanchored filename-plus-verb proximity test both examine neighbouring characters rather than parsing the command. A space before `gh pr merge` reads as an invocation even inside quoted prose; `2>&1` after a filename reads as a write; a filename alone reads as a target wherever on the filesystem it sits; and `$(`, a backtick and a `/` path prefix do not read as command positions at all. The failure is symmetric by construction: the same test that produces the false positives produces the false negatives.

**Contributing conditions:** test 12 asserts the prose carve-out using the single fixture `echo "gh pr merge 1"`, where the quote abuts `gh`. That is the only shape in which the carve-out holds, so the test states a general property it demonstrates only in its narrowest instance.

### C5 — Agent identity is a display name compared by exact equality

**Trigger:** the guard must separate three actors — the owner, Aegis, every other agent — using one optional payload field.

**Cause:** `resolve_agent` collapses "no identity supplied" and "the owner" into the single value `default`, and the gate `agent != "aegis"` requires an exact string the harness is not contracted to produce. The live observation that `agent_type` is `bones-merge-guard` rather than `bones` shows the field carries a spawn-time instance name. ADR-004 records that a `PreToolUse` hook receiving `agent_type` is the only documented mechanism that distinguishes one agent from another; that mechanism cannot represent the owner at all.

### C6 — Installed by symlink into a feature branch's working tree, with an undeclared dependency

**Trigger:** the installation method was chosen to match how `rules/` is already installed.

**Cause:** `~/.claude/hooks/policy_guard.py` resolves into the repository working tree, so there is no build, no release and no artifact distinct from the checkout. The deployed policy is a function of which branch is checked out, and the branch that carries it is unmerged. The registration invokes bare `python3` from `PATH`, and the guard imports PyYAML, which no manifest declares — so the deployed behaviour is also a function of which interpreter the shell resolves.

### C7 — Narrower propositions than the contract, and no automatic execution

**Trigger:** the suite was authored alongside the guard, from the guard's own command patterns.

**Cause:** each of the 13 tests is true of the implementation and silent about the contract. Test 5 exercises cross-repo blocking only with a genuinely different repository, so it reads as correct while locking in F1. Test 10 exercises direct push only as `coder`, so it never asks whether the opt-in grants a push to `aegis`. Test 7 asserts a file-tool protection the deployed registration never invokes (F13). Test 12 asserts a general carve-out from its narrowest instance. No test runs the invocation `WORKFLOW.md:35` prescribes, and no test derives from the baseline text at all. With no workflow in `.github/`, nothing executed the suite on any commit, and the stale run instruction in the file's own docstring survived the move that invalidated it.

F13 appears here and under C2, and needs both: removing the unreachable branch and the test that asserts it does not by itself establish a live control over the authority file.

### C8 — The config contract is stated as literal text but evaluated on the parsed value

**Trigger:** a YAML scalar that is not the characters `true` but parses to boolean true.

**Cause:** the contract is written twice in prose — in the file's own comment and in ADR-004 — as a statement about the text, "any non-`true` value means no override". The check at line 69 is `data.get("allow_aegis_merge") is True`, a statement about the parsed value. Under PyYAML 6.0.3, `true`, `True`, `yes`, `Yes` and `on` all parse to boolean true, while `y`, `Y`, `1` and a quoted `"true"` do not. The two propositions differ on four scalars, and on those the grant is wider than the documented one. Reading the file from the remote target branch would not change this, which is why it is its own cause rather than part of C2.

## What did not fail

The guard never failed open. Across every probe run in this investigation, every outcome was exit 0 or exit 2; exit 1 was never observed. A missing config, a malformed YAML document, a non-mapping document, an empty file, `allow_aegis_merge: 'true'` quoted, `allow_aegis_merge: 1`, and a missing PyYAML module all exit 2.

The subdirectory self-grant is genuinely closed. `find_repo_root` tests only for `.git`, and a config written to `packages/thing/` grants nothing when the command runs from there. Test 9 reproduces it.

Non-integration agents are blocked in the forms the regex recognises. `gh pr merge`, `gh api -X PUT repos/o/r/pulls/1/merge`, the `gh api` full-URL form, `bash -c "gh pr merge 1"`, `sh -c 'gh pr merge 1'`, a command after `&&`, an env-prefixed invocation, an `xargs` form and a second command after a newline are all denied for `coder`.

Ordinary work is not blocked. `ls -la`, `git status`, `gh pr view 1`, `gh pr list` and `git push origin claude/some-branch` all pass.

The four prohibition sources were reduced to pointers, as ADR-004 claims. `rules/repo-versioning.md:11` points at `destructive-actions`; the collaboration memory's first bullet reads "Merging PRs — see the `destructive-actions` rule"; `git-rules-reminder.sh:13-15` names the config file and the Permission overrides section. None restates its own version of the prohibition.

ADR versioning is correct and complete. 0.0.1 and 0.0.2 each carry a `# [DEPRECATED]` h1, 0.0.3 is Accepted, and the pointer document names 0.0.3 with a three-entry version history. The folder is named descriptively.

The deployed artifacts match their source. The installed `WORKFLOW.md` is byte-identical to the repository copy, and the installed rules and agent definitions resolve through `~/.agents` into this repository.

STATE.md's delegation flags are correctly framed. `skills/agentflow/references/STATE.md:38` keeps `merge_strategy` and `delegated_merge_enabled` as a record that a delegation is expected and states plainly that they grant nothing.

No merge occurred. The repository's config holds `allow_aegis_merge: false`, PR #36 is open against `develop`, and nothing has been merged by an agent — so none of the aegis-and-opted-in failures above has been reached in this repository, and no pull request was merged under a defective gate. Issue #37, which tracks layer 4, is open.

Not investigated, and not implicated: the engineering producer and tracking-contract sections of WORKFLOW.md, the integration sequence's check-run and eligibility logic, RECOVERY.md and OBSERVABILITY.md.

## Detection

F1 was reported by a person. Archie reproduced exit 2 in a sandbox repository with the opt-in present, between 2026-12-09 16:49:18 and 21:37 — so within about five hours of the guard going live at 16:26, and against the revision that is still on the branch. The system did report the denial, legibly, with its reason; what no part of the system reported was that the denial was wrong. That distinction is the whole of F1's detection story: the mechanism worked exactly as built and said so clearly, and only a reviewer comparing the message against `WORKFLOW.md:35` could tell that the correct behaviour was a defect.

F12 was reported by the system, four times, to this investigation, in the form of its own denial messages. It is the only failure here that the deployed mechanism surfaced on its own, and it surfaced as an obstruction rather than as a finding.

The remaining eighteen were found only during this investigation: F2, F3, F4, F5, F6, F7, F8, F9, F10, F11, F13, F14, F15, F16, F17, F18, F19, F20.

None of them could have been reported by the system, and this is a separate finding from the failures themselves. The guard writes one stderr line when it denies and nothing when it allows. There is no log, metric, journal or counter of permitted merge-shaped commands, so F2, F7, F8, F9, F10 and F11 would each execute silently and leave no record that the guard had seen the command at all. A merge of a pull request in another repository, a direct push to `develop`, and an admin override are indistinguishable, from the guard's records, from a command it never saw.

The test suite reported health throughout. It passes, it passed on every commit above, and it is consistent with all twenty failures. Nothing ran it automatically (F19), and its own documented run command errors (F20), so even its narrow propositions were only ever checked by hand.

Introduction times differ per failure, and the aggregate is not meaningful. F6's branch-scope requirement entered with `8422c3e` at 2026-12-09 14:31. F3's read-path requirement entered with `bbdf792` at 14:40. The guard's own failures — F1, F2, F7 to F12, F14 to F17 — entered with `a6e91e4` at 16:26, when the symlink went live. F20 entered with `52f32af` at 16:33. F5 entered with `c638c9a` at 2026-12-10 14:16, minutes before this investigation found it. F18 and F19 are properties of the repository rather than of a commit. The guard has been live in every session on this machine since 2026-12-09 16:26, and remains so.

## Open questions

What value the harness sends in `agent_type` when Aegis is dispatched through `skills/aegis/SKILL.md`. Never observed. `"Aegis"` is denied and this investigation's own value is `bones-merge-guard`, the spawn-time instance name rather than the definition name, so the exact-match gate may or may not admit a real Aegis. Establishing it: dispatch Aegis and record the payload the hook receives.

Whether a `permissions.deny` entry written as `Edit(...)` also governs `Write` and `MultiEdit`. The deny list holds only the two `Edit` entries, and the guard's own file-tool branch is unreachable under the Bash-only registration (F13), so this determines whether any live control protects the config against a file tool. ADR-004 records the counterfactual as untested and notes that the refusal it observed named a denied directory rather than a denied file, which the rule's form does not explain. Establishing it: a disposable repository at a path the pattern covers, attempting `Write` and `MultiEdit`. Not tested here, because a `Write` against the real file cannot be made non-destructive and would overwrite the owner's policy.

What the harness does with a dangling hook path registered for `Bash` with `onFailure: block`. This decides the operational consequence of F18 when the repository is on `develop`. Establishing it would require checking out `develop` in the live repository, which would change the deployed policy mid-investigation; not done.

Whether `rules/destructive-actions.md:45` is intended as a hard gate when read with line 49 — in which case no delegated merge can proceed until a mechanism enforces branch scope — or whether the rule's scope requirement is to be narrowed. The rule and ADR-004 answer this differently and nothing reconciles them. This is a decision, not a fact to be established by inspection.

Whether the `gh api` versus `gh pr` contradiction between `git-rules-reminder.sh:11` and `WORKFLOW.md:35` belongs to this unit of work. Both predate it, and the guard made the choice between them load-bearing. Recorded as a contributing condition on C1 rather than as a failure of this work.
