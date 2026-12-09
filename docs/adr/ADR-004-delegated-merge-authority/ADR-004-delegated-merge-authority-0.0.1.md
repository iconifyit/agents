# [DEPRECATED]

# ADR-004: Delegated Merge Authority for AgentFlow

- **Status:** Proposed (2026-12-09)
- **Version:** 0.0.1
- **Author:** Scott Lewis (with Claude as collaborator)
- **Supersedes:** None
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

**2. `.agentflow.yml` at the repository root.** A single boolean, `allow_aegis_merge: true`, opts one repository in. Missing file, missing key, or any non-`true` value means no override. Owner-authored; absent in most repositories.

**3. A `PreToolUse` guard, `~/.claude/hooks/policy_guard.py`.** Registered for `Bash` only. It recognises merge-shaped commands, checks the calling agent against `agent_type` (or `AGENTFLOW_AGENT` for standalone runs), confirms the repository has opted in, and exits 2 with a reason otherwise. Command patterns live in the code rather than in the config: the YAGNI trade is deliberate, taken because a configurable policy engine is not needed for one boolean.

**4. A dedicated GitHub App for Aegis — deferred.** Tracked in issue #37 with its verified requirements. The decision is to run without it and observe how the local guard holds.

Layer 3 is best-effort by construction. Its purpose is to stop an agent from attempting what policy forbids and to return a legible reason; it is not a boundary, and deferring layer 4 means the design currently has no boundary at all. That is an accepted, recorded position rather than an oversight.

### Design constraints the guard must satisfy

- **Registered for `Bash` only.** Registering it for `Write`, `Edit` and `MultiEdit` as well makes a broken or missing guard block every file write, including the writes needed to repair it. That happened during implementation and halted all work. The file-tampering half moves to `permissions.deny` instead, which the harness evaluates with no script to fail.
- **Repository root resolved from `.git` alone.** Treating the config filename as a root marker would let a config in a subdirectory define its own root and grant itself merge rights.
- **Fail closed.** Every error path exits 2. A guard that cannot evaluate does not pass.
- **Never edited in place.** Changes are developed as a separate file, tested, then swapped in, so the registered path always holds a known-good version.

## Consequences

Merging is prohibited by default in every repository, enforced by a guard that denies the command rather than by instruction alone, and the owner opts a single repository in with one line. The four scattered prohibition sources are reduced to one rule that owns the decision, with the others pointing at it.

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

**Auto-merge in place of a delegated merge.** Viable and simpler, but it makes GitHub the merging actor, which does not satisfy the pilot criterion as written. Recorded as the fallback.

## Code being removed

- `proposed/workflows/agentflow/AGENT-CONFIG.md` — a superseded design for this decision.
- `proposed/workflows/agentflow/drafts/agentflow-merge-delegation.md`, `destructive-actions.patch.md`, `settings-permissions.md`, `baseline-pointers.md` — the rejected global-rule approach, including a `settings.json` construction this ADR records as non-functional.

## Implementation status

Layers 1 to 3 are implemented and verified. `rules/destructive-actions.md` and `rules/repo-versioning.md` are modified and live through the `~/.claude/rules` symlink chain. `~/.claude/hooks/policy_guard.py` exists with `~/.claude/hooks/test_policy_guard.py` covering 13 cases, all passing, including regression tests for the subdirectory self-grant and a direct push to a protected branch. `~/.claude/settings.json` registers the guard for `Bash` and denies the file tools against `.agentflow.yml`. The guard was confirmed by observing a real block carrying its own message. The `permissions.deny` rule was exercised with an `Edit` against the real file, using an `old_string` absent from it so that a permission refusal is distinguishable from a no-match failure; the refusal was a permission error. A one-character-different filename at the same path wrote successfully, and the blocked filename tracked the rule when the configuration name changed. **The counterfactual is still untested:** the rule has not been removed to confirm access returns, so another mechanism cannot be fully excluded, and the refusal message refers to a denied directory rather than a denied file, which the rule's form does not explain. Nothing is committed.

Implementation followed the owner's direct instruction for each step rather than this record, so this version is revised in place rather than superseding an accepted decision. One prohibition source remains untouched: `~/.claude/hooks/git-rules-reminder.sh:14`.
