# AgentFlow MVP implementation handoff

**Implementer:** Claude Code  
**Source checkout:** `~/github/@agents`  
**Approved baseline:** [Requirements](REQUIREMENTS.md) and [design](DESIGN.md) in this directory.

Implement the project-independent AgentFlow MVP described by the approved baseline. VectorIcons v2 is the first live pilot.

## How an operator runs the workflow

1. **Configure the project.** Record the repository and target branch, approved architecture and component scope, verification checks, and Aegis’s scoped merge authority.
2. **Start engineering with `/agentflow start <scope>`.** The Orchestrator selects eligible items, creates separate branches and worktrees, and dispatches up to two Codee assignments. Each starts with a versioned test plan, then implements and records test evidence. Use `/agentflow resume <work-item-id>` to resume an interrupted item.
3. **Review and queue.** The Orchestrator routes each candidate through Archie, Koala’s independent verification, and conditional Tess and documentation review. It coordinates authorized PR publication, then queues the exact reviewed PR head and releases the engineering slot.
4. **Integrate a queued PR.** Use `/aegis status` to inspect the queue or `/aegis next` to start one integration pass. Aegis selects an eligible PR, validates it against the current target, merges it under scoped authority, and verifies the result. Run another pass for the second eligible PR.

## Before editing

1. Read the governing global and repository instructions, then both baseline documents. Inspect the current diff and untracked files. Preserve in-progress work and use the project’s applicable branch and worktree procedures.
2. Inspect `agents/codee.md`, `agents/koala.md`, `agents/aegis.md`, `skills/agentflow/SKILL.md` and its references, and `skills/aegis/SKILL.md`. Codee and Aegis have existing registrations. Use the current agent definitions as the starting point.
3. Identify applicable conflicts between the baseline and installed instructions. The current references describe a long-held clone lock and a human merge path. The MVP needs separate integration ownership and short state writes, and only Aegis’s own verified merges satisfy pilot acceptance. Surface conflicts in governing authority before proceeding with the affected work. Continue independent authorized work.

## Implementation order

| Step | Deliverable |
| --- | --- |
| 1. Establish shared state and ownership | Extend the existing registry and audit history under the designated clone’s Git common directory. Preserve existing entries and reconcile interrupted writes. Enforce two engineering reservations and one separate integration claim per configured repository and target. Keep state writes brief so engineering can report progress during an integration pass. |
| 2. Implement engineering orchestration | Reserve before creating worktrees or starting workers. Give each Codee assignment its own branch and worktree. Reconcile after interruption before repeating provisioning or dispatch. Enforce dependency and conflicting-write constraints. Release the slot after durable queue admission or under the design’s blocked-work rules. |
| 3. Carry review evidence through to the queue | Require a versioned component test plan before implementation and red/green evidence or documented alternative evidence. Run Archie before Koala. Give Koala the approved criteria, plan, test changes, evidence, and exact candidate revision so it can independently rerun relevant checks. Route findings through the Orchestrator. Apply conditional Tess and Archie documentation review according to the design and `.agent-review`. Queue only the reviewed PR head. |
| 4. Complete Aegis tracking and integration | Track work-item and branch associations from assignment and add PR identity when available. Reuse the persistent queue. Keep status read-only and advance at most one candidate per explicit `next` pass. Verify live head, target, review coverage, integration checks, authorization, and server-side protections. Persist merge intent before merging. Reconcile uncertain outcomes before retrying. Record `merged` before verification and `integrated` only after it succeeds. |
| 5. Align entry points and verify | Align operative agent and skill instructions with the approved design. Verify the installed entry points resolve to the intended definitions. Exercise the workflow through its normal entry points in a controlled repository and capture the evidence below. |

Follow the approved recovery budgets and escalation paths. Keep registry and audit evidence sufficient to resume after interruption and explain decisions without exposing secrets. If a test uses a simulated GitHub response, identify that in the results.

## Verification to return

- Demonstrate that two Codee worktrees run concurrently. A third assignment waits. Show a shared-write exclusion and a dependency wait.
- Demonstrate a test plan saved before implementation, traced acceptance checks, and Koala’s independent results on the exact reviewed revision. Exercise the applicable and skipped Tess paths.
- Interrupt branch or PR handoff and queue admission. Show that the resumed workflow preserves assignments, produces one queue record per item and PR, and keeps slot counts correct.
- Run competing Aegis passes and show that only one can claim the target while engineering can still save progress. Exercise stale head or target evidence, a combined regression, and a merge blocked by missing or mismatched authority.
- Exercise an interrupted merge and failed post-merge verification. Show reconciliation before retry, a recorded pause, and blocked dependents until verified recovery.

Return the changed files, verification commands and outcomes, references to workflow evidence, and any requirement still unverified. Flag material design changes for review before adopting them.

## Live pilot gate

Treat VectorIcons v2 activation as a separate step requiring Scott’s confirmed repository and target branch, adopted architecture revision, first two compatible components, shared-file boundaries, pre- and post-merge checks, and explicit merge delegation to Aegis. This handoff grants implementation scope only. The live pilot passes when Aegis merges and verifies both independently reviewed PRs in sequence, validating the second against the target that includes the first.
