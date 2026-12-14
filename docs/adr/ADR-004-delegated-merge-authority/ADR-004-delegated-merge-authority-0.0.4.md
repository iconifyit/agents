# ADR-004: Delegated Merge Authority for AgentFlow

- **Status:** Accepted (Scott, 2026-12-14)
- **Version:** 0.0.4
- **Author:** Scott Lewis (with Claude as collaborator)
- **Supersedes:** 0.0.3
- **Related:** [AgentFlow MVP requirements](../../../proposed/workflows/agentflow/REQUIREMENTS.md) R11 (scoped merge authority) and R12 (verified completion). [Issue #37](https://github.com/iconifyit/agents/issues/37) tracks the deferred GitHub App.

## Context

AgentFlow's pilot acceptance criterion requires Aegis to merge two independently reviewed pull requests and verify each result. During the MVP verification run Aegis blocked at the authority gate and refused to merge. That refusal was correct, and it exposed two problems.

**The prohibition was real but scattered, and no rule stated it as written.** Four sources carried it, and none said only the human may merge:

| Source | Text | Effect |
| --- | --- | --- |
| `rules/destructive-actions.md:19` | `- Merging PRs` | Required per-action approval via step 5 and the closing line |
| `rules/repo-versioning.md:9` | "Never publish, tag, or merge unless explicitly authorized" | Same shape, release scope |
| `~/.claude/hooks/git-rules-reminder.sh:14` | "...deleting unmerged or remote branches, merging PRs" | Injected into every Bash call |
| `memory/feedback_collaboration.md:12` | "**NEVER merge PRs.** Merging is the human's exclusive action." | The only exclusivity statement, and a project memory rather than a global rule |

`agents/aegis.md:11` stops before merging if *any* applicable instruction blocks it, so all four had to be addressed or Aegis would still block.

**No harness-level control existed.** `~/.claude/settings.json` had no `permissions` key, and `.claude/settings.local.json` lists `Bash(gh pr *)` under `allow`. The command would have passed. The entire prohibition was instructional.

### Verified constraints

From Claude Code's documentation:

- Permission rules evaluate deny, then ask, then allow, and specificity does not change the order. "An allow rule can't carve an exception out of a deny rule." A broad deny plus a narrow allow does not express a carve-out.
- Permission rules are session-wide. Subagent frontmatter offers `tools` and `disallowedTools` only, and a `disallowedTools` entry with a specifier removes the whole tool from that subagent rather than the matching commands.
- A `PreToolUse` hook receives `agent_type` and can deny a call. It is the only documented mechanism that distinguishes one agent from another.
- Bash permission patterns "aren't a security boundary around the program", and the documentation directs using the permission system rather than a hook to enforce a hard allow or deny.

From GitHub's documentation, for the deferred App in issue #37: merging requires **Contents: write**, GitHub Apps are eligible ruleset bypass actors with a "For pull requests only" mode, no ruleset rule restricts which actors may merge, and installation tokens expire after one hour.

## Decision

Three layers, with the fourth deferred.

**1. A closed override list in `rules/destructive-actions.md`.** A `## Permission overrides` section names the actions the owner may authorize in advance, with merging a pull request as the only entry. The list is closed where the destructive-action list above it is open-ended, because treating more actions as destructive is safe and treating more as delegable is not. `rules/repo-versioning.md` gains a pointer to it, and `memory/feedback_collaboration.md` is reduced to a pointer plus a one-line summary rather than asserting its own version of the rule.

**2. `.agentflow.yml` at the repository root.** The owner's per-repository AgentFlow configuration file. It is the single place for AgentFlow settings and for every exception the owner grants to an agent rule, so that all owner-granted exceptions live in one file under one mechanism. It is absent in most repositories, and no agent ever writes it. Agents read it to learn which exceptions apply.

Each key is defined by the rule it modifies. A missing file, a missing key, or any value other than `true` means the rule applies unmodified.

| Key | Rule modified | Effect when `true` |
| --- | --- | --- |
| `allow_aegis_merge` | `rules/destructive-actions.md`, Permission overrides | Aegis may merge pull requests in this repository (layer 3 enforces the scope). |
| `allow_parallel_streams` | `rules/one-claude-branch.md` | The repository may hold several `claude/` branches at once, under the stream rules of the repository's adopted ADR. |

A new key enters the file only with a change to the rule it modifies, and that rule names the key. The override list in layer 1 stays closed: a key that relaxes a destructive-action prohibition must also be added there.

**3. A `PreToolUse` guard, `hooks/policy_guard.py`, symlinked to `~/.claude/hooks/policy_guard.py`.** The repository holds the source so the guard and its tests are versioned and reviewable; the symlink matches how `rules/` is already installed. Registered for `Bash` only. It recognises merge-shaped commands, checks the calling agent against `agent_type` (or `AGENTFLOW_AGENT` for standalone runs), confirms the repository has opted in, and exits 2 with a reason otherwise. Command patterns live in the code rather than in the config: the YAGNI trade is deliberate, taken because a configurable policy engine is not needed for one boolean.

**4. A dedicated GitHub App for Aegis — deferred.** Tracked in issue #37 with its verified requirements. The decision is to run without it and observe how the local guard holds.

Layer 3 is best-effort by construction. Its purpose is to stop an agent from attempting what policy forbids and to return a legible reason; it is not a boundary, and deferring layer 4 means the design currently has no boundary at all. That is an accepted, recorded position rather than an oversight.

### Design constraints the guard must satisfy

- **Registered for `Bash` only.** Registering it for `Write`, `Edit` and `MultiEdit` as well makes a broken or missing guard block every file write, including the writes needed to repair it. That happened during implementation and halted all work. The file-tampering half moves to `permissions.deny` instead, which the harness evaluates with no script to fail.
- **Repository root resolved from `.git` alone.** Treating the config filename as a root marker would let a config in a subdirectory define its own root and grant itself merge rights.
- **Fail closed.** Every error path exits 2. A guard that cannot evaluate does not pass.
- **Never edited in place.** Changes are developed as a separate file, tested, then swapped in, so the registered path always holds a known-good version.

## Consequences

Merging is prohibited by default in every repository, enforced by a guard that denies the command rather than by instruction alone, and the owner opts a single repository in with one line. The four scattered prohibition sources are reduced to one rule that owns the decision, with the others pointing at it.

Rule exceptions other than merging are enforced by instruction, not by the guard. `allow_parallel_streams` is read by `~/.claude/hooks/git-rules-reminder.sh`, which states the branch rule that applies to the current repository before every git command. Creating a second branch is not destructive, so a missed reading costs a branch to clean up, not lost work.

Known limits, accepted:

- The guard matches command text, so `curl`, the GraphQL mutation, and an SDK script are uncovered. This is the gap issue #37 exists to close.
- It cannot enforce a target branch: a pull-request number does not name its base branch.
- It cannot distinguish the owner running a command from the main session's agent running one.
- `permissions.deny` protects the config against the file tools; the documentation notes `sed` and `python` can still write files, which the guard's shell-write check covers only for recognised shell verbs.

## Alternatives considered and rejected

**A scope table in `~/.claude/rules/`.** Drafted and rejected. A global rule file is no less agent-writable than a repository file, and it is neither per-repository nor reviewable in a pull request.

**`permissions.deny` on merge commands plus a narrow `allow`.** Does not work. Deny precedes allow and specificity does not change the order, so the allow is dead text.

**A per-permission registry with match patterns in the config.** Designed, then dropped as over-engineering for a single boolean.

**Registering the guard for all four file-writing tools.** Rejected after it locked the session out of every write tool. The verified alternative is `permissions.deny` for the config file, confirmed empirically to refuse that path while leaving every other write working.

**`disallowedTools` with a command specifier on the non-integration agents.** Rejected: it removes the whole tool, so restricting Codee's merge access would remove Bash and stop it running tests.

**A configurable missing-test policy.** Specified in 0.0.2 as `on_missing_tests` and `no_tests_exit_code` in `.agentflow.yml`, with a wrapper translating a runner's empty-suite exit code to success. Rejected before implementation. The empty suite was an artifact of `iconifyit/agentflow-verify`, the disposable repository used for the MVP verification run, and does not arise in a project whose target branch already has tests. A repository with no tests fails its own required check, and that failure is accurate. The correct response is to give the repository a test.

The decisive objection is permanence. The empty suite is a one-time setup state: once a test exists on the target branch it stays there, and the condition cannot recur. A configuration key outlives the condition, so a repository set to `pass` during setup keeps a standing exemption from its own verification gate. Every adequate alternative expires instead — a template repository that already meets the minimum, a required check relaxed for the duration of setup, or simply committing the first test to the target branch. Nothing reads these keys and no wrapper exists.

**Auto-merge in place of a delegated merge.** Viable and simpler, but it makes GitHub the merging actor, which does not satisfy the pilot criterion as written. Recorded as the fallback.

## Code being removed

- `proposed/workflows/agentflow/AGENT-CONFIG.md` — a superseded design for this decision.
- `proposed/workflows/agentflow/drafts/agentflow-merge-delegation.md`, `destructive-actions.patch.md`, `settings-permissions.md`, `baseline-pointers.md` — the rejected global-rule approach, including a `settings.json` construction this ADR records as non-functional.

## Implementation status

**0.0.4.** `rules/one-claude-branch.md` names `allow_parallel_streams`. `~/.claude/hooks/git-rules-reminder.sh` reads the key from the repository root and states the applicable branch rule, and `~/.claude/hooks/rules-digest.sh` states the condition. The hook's no-grant path is tested. Its grant path is untested, because the guard refuses any shell command that writes the file, including into a scratch directory, so a fixture must be created by the owner.

**0.0.3 and earlier.**

Layers 1 to 3 are implemented, verified and committed on `claude/rename-state-rule` (pull request #36): `8422c3e` added the override, `bbdf792` pointed the AgentFlow baseline at it, `a6e91e4` brought the guard under version control and `52f32af` placed its tests to mirror the source tree.

`rules/destructive-actions.md` and `rules/repo-versioning.md` are live through the `~/.claude/rules` symlink chain. The guard is `hooks/policy_guard.py`, symlinked to `~/.claude/hooks/policy_guard.py` and verified to still block a merge command after the symlink replaced the copy. Its tests are `tests/hooks/test_policy_guard.py`, 13 cases passing, including regressions for the subdirectory self-grant and a direct push to a protected branch. `~/.claude/settings.json` registers the guard for `Bash` and denies the file tools against `.agentflow.yml`. All four prohibition sources now point at the owning rule, including `~/.claude/hooks/git-rules-reminder.sh`.

The `permissions.deny` rule was exercised with an `Edit` against the real file, using an `old_string` absent from it so a permission refusal is distinguishable from a no-match failure; the refusal was a permission error. **The counterfactual remains untested:** the rule has not been removed to confirm access returns, so another mechanism cannot be fully excluded, and the refusal message names a denied directory rather than a denied file, which the rule's form does not explain.

The merge path has policy permission and no server-side enforcement, and has never run: nothing has yet been merged by an agent, so the pilot's acceptance criterion is unproven.

Layers 1 to 3 were implemented under the owner's direct instruction before this record existed, so this ADR documents a decision already in effect. Layer 4 is deferred to issue #37.
