# AgentFlow open items

Work and decisions outstanding after the MVP implementation and verification run. Ordered by what blocks the most.

## 1. Permission carve-outs for the agentic workflow

**Owner: Scott. Blocks: the pilot's merge acceptance criterion, and every delegated merge.**

Aegis refused to merge the verification PR, correctly. The only evidence of its authority was material the orchestrator produced: a `CLAUDE.md` delegation committed under a synthetic Git identity, and an instance `project.json`. Verified alongside that refusal: no file in `~/.claude/rules/` mentions `aegis`, `agentflow` or a delegated merge, and `destructive-actions.md` lists "Merging PRs" as requiring explicit per-action approval with no exceptions.

The gap is structural rather than a missing setting. **The delegation channel the baseline specifies — authorization text in the project instructions plus flags in `project.json` — is entirely orchestrator-writable.** An orchestrator could manufacture every piece of its own authorization, and Aegis cannot distinguish owner consent from orchestrator assertion because everything reaches it through the orchestrator.

Decisions needed:

- Where may a delegation live such that the orchestrator cannot write it? The global rules under `~/.claude/rules/` are the obvious candidate, since the orchestrator is forbidden to add rules unasked.
- What is the scope wording? A carve-out naming the authorized role, exact repository and exact branch, rather than a general permission to merge.
- Does the carve-out name specific repositories, or state a form that each project's own instructions then instantiate?
- Should `destructive-actions.md` reference the exception, so the two rules do not contradict each other?

Until this is resolved, Aegis blocks at the authority gate and records the failed gate, which is the designed behavior.

## 2. State the authority channel in the baseline

**Owner: implementation, after item 1 is decided.**

`WORKFLOW.md` currently requires the owner to place the authorization in the governing project instructions and confirm the active rules permit it. It does not say that an orchestrator-writable location cannot carry that authority. Once item 1 settles where delegation lives, `WORKFLOW.md` and `STATE.md` should say so, so the next reader does not rebuild the same unenforceable path.

## 3. The orchestrator has no permitted refused-merge probe

**Owner: Scott, then implementation.**

Verifying that the platform refuses a stale expected head requires attempting a merge that is expected to fail. `WORKFLOW.md` permits only the owner and Aegis to merge in a delegated scope, so the orchestrator making that attempt violates the text even though the attempt is a deliberate no-op and the owner asked for it. Either carve out a probe whose expected outcome is refusal, or state that only Aegis performs it.

## 4. The test-plan ordering gate is not auditable from the repository

**Decided: leave `codee.md` as written. Recorded as a known limitation.**

Two Codee instances independently committed the test plan together with the implementation and tests, so `git log` shows one commit and cannot establish that the plan came first. `codee.md` requires saving the plan before coding, which both satisfied; it does not require a separate commit. The consequence is that the gate rests on agent self-report and file mtimes rather than durable repository evidence. Requiring the plan in its own commit would make it provable, if that becomes worth the extra commit.

## 5. Test-plan location and format are not pinned

**Owner: implementation.**

`codee.md` says to use the project's existing artifact location and format when available. With none available, the two agents diverged: one produced a versioned plan with a pointer document per the `documentation` rule, the other produced the versioned file alone. Decide whether AgentFlow pins a default location and whether test plans follow the pointer-document convention.

## 6. A required check must pass on a baseline with no tests

**Owner: implementation, per project.**

In the verification repository the required check fails on the target branch because the runner exits non-zero when it discovers no tests. Any project whose target branch can legitimately have an empty or partial suite will see its first delegated merge blocked by its own required check. The project's check command needs to treat "no tests" as a pass, or the required context needs to tolerate it.

## 7. Decisions the requirements leave open

**Owner: Scott.** From `REQUIREMENTS.md` section 6, none yet recorded:

- The pilot repository and exact target branch, adopted architecture reference, first component pair, and that pair's pre- and post-merge checks.
- Confirmation that a slot releases at durable enqueue and a dependency becomes eligible only at verified integration, and when blocked or abandoned items relinquish a slot.
- The pilot's shared files and contracts needing coordinated ownership or serialized edits.
- Whether `/aegis next` stays explicit per candidate or triggers automatically on enqueue.
- Whether Scott retains sole authority over recovery outside an item's approved scope.

## 8. Housekeeping

- `skills/agentflow/bak-SKILL.md` is a stale duplicate of `SKILL.md`, committed because the setup instruction said to commit the working tree. Delete it; git holds the history.
- The verification repository `iconifyit/agentflow-verify` is public and disposable. Decide when it is deleted.
- Instance state left by the verification harness in that repository is internally inconsistent by design of the interruption tests and declares a repository no instance configures. Aegis correctly reported it rather than modifying sibling state. Clean it before any further run against that checkout.
- The acceptance criteria written for the throwaway slug component are silent on collapsing interior hyphen runs. Closed as out of scope; the component is not a deliverable.

## 9. The VectorIcons pilot gate

**Owner: Scott. Not started.**

The handoff treats activation as a separate step requiring the confirmed repository and target branch, adopted architecture revision, first two compatible components, shared-file boundaries, pre- and post-merge checks, and explicit merge delegation. Item 1 is a prerequisite, since the pilot passes only when Aegis itself merges and verifies both reviewed PRs in sequence.

## Verified and not blocking

State protocol against real Git, 29 checks. Two concurrent Codee runs in separate worktrees with overlapping windows, each inside its write scope, the reserved shared file untouched on both branches. Both candidates independently verified from isolated extractions. Interrupted-merge reconciliation and stale-evidence handling against a labelled GitHub simulation, 13 checks. Branch protections applied and read back from GitHub, and a stale expected head refused by GitHub with HTTP 409.
