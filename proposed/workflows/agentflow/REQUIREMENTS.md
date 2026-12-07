# AgentFlow MVP requirements

**Status:** Draft for Scott's review  
**Pilot:** vectoricons.net v2 API subsystem and component delivery

## 1. Scope and governing baseline

**R1. Approved inputs.** An explicitly activated run for a configured project must use that project’s adopted architecture, an approved implementation scope or plan, the target repository's governing instructions, and its owner-controlled `.agent-review`. Before dispatch, the Orchestrator must record the governing architecture revision and each item's scope, acceptance criteria, dependencies, and shared contracts or files it may affect. Missing approval, conflicting instructions, or a material architectural decision outside the approved baseline must be escalated before affected work proceeds.

**R2. MVP boundary.** One Orchestrator coordinates two parallel engineering slots and a separate, serialized integration consumer. The normal route starts from approved architecture and scope. Discovery, greenfield design, generalized workflow engines, dynamic agent topology, releases, and deployments are outside this pilot.

## 2. Engineering and review

| ID | Requirement |
| --- | --- |
| R3 | Run up to two independent work items concurrently. Each must have its own branch and Git worktree. The one-Claude-branch convention does not apply to AgentFlow pilot workstreams. Preserve existing user changes. Serialize work with incompatible writes or unfulfilled dependencies. Never launch a third active engineering item, including across resumed or overlapping invocations. |
| R4 | The Orchestrator owns scheduling, handoffs, remediation routing, and queue admission. Delegate all implementation, testing, and code remediation to **Codee**, the implementing agent defined in `agents/codee.md`. Each handoff must include the approved scope, governing baseline, worktree and branch, acceptance criteria, and any prior findings. Codee returns the candidate revision and verification evidence. |
| R5 | **Archie** checks architectural conformance first. After Archie converges, **Koala** independently reviews implementation correctness, security, and verification. Return actionable code findings to Codee. If remediation changes an architectural guarantee, return the affected delta to Archie and renew any other evidence the change invalidates. Keep re-review focused on prior findings, remediation, and materially affected behavior. |
| R6 | Apply the repository's existing `.agent-review` scope, exclusions, delivery rules, and defaults. After both reviews converge, invoke **Tess** only when a case-insensitive `[Tess]` section exists. Tess may update eligible descriptive documentation within authorized paths. Archie checks a Tess documentation delta when one exists. Record why Tess or the delta check was skipped. Route a discrepancy or blocker to the Orchestrator and resolve it before queue admission. |
| R7 | Admit only a PR whose final head is covered by required reviews and verification. Record review dispositions, reviewed revisions, and why any later delta remains covered. Subsequent head changes invalidate queue eligibility until applicable coverage is re-established. Review locally before opening a PR where governing instructions permit. |

## 3. Queue and integration

**R8. Durable handoff.** Reuse the project-local Integration workflow's persistent queue and work-item registry. Persist item identity, repository and target branch, assigned branch and worktree, scope, dependencies, PR and head, applicable evidence, lifecycle state, current stage, ownership, retry counts, and any blocker. Record admission durably before releasing the engineering slot. A restart must recover work and ownership without duplicate admission or treating an incomplete handoff as confirmed. The draft uses durable enqueue as the slot release point and verified integration as the dependency boundary, pending Scott's review.

**R9. Serialized consumer.** **Aegis**, the existing Integrator, owns active and queued branch and PR tracking, queue selection, and integration. The Orchestrator supplies each item’s branch identity at assignment and PR identity when available. Aegis maintains the durable association between each work item, branch, and PR through verified integration or closure, and reconciles it against repository and PR state after interruptions. At most one integration attempt may own a repository and exact target branch at a time across cooperating invocations. Select the earliest eligible queued item. Pending checks or incomplete dependencies can leave an item waiting while independent eligible work proceeds. Surface unknown or cyclic dependencies for resolution. Record selection and deferral reasons.

**R10. Current-target validation.** For a candidate, verify PR identity, exact head and base, review coverage, mergeability, required approvals and repository checks. Validate the combined result against the current target tip in isolation, including checks for shared contracts affected by the change. Reconfirm head, base, and gates immediately before merge. Movement invalidates affected evidence and requires renewed validation. Return conflicts or regressions with actionable evidence.

**R11. Scoped merge authority.** Aegis may merge an eligible PR only under explicit owner delegation naming the authorized role, exact repository, and exact target branch, and only where governing instructions and platform protections permit it. The merge must use the approved strategy and normal protections that enforce the required checks and protect against head or base races. Where authority or enforcement is absent or unverifiable, block the pilot merge and report the exact gate to Scott and the Orchestrator. Pilot acceptance requires Aegis itself to complete an authorized merge and verify the result. Direct pushes, policy overrides, release, deployment, and automatic rollback are outside this delegation. Review convergence establishes eligibility for integration.

**R12. Verified completion.** Record merge intent before the operation. Reconcile the actual PR outcome, resulting commit, and target ancestry. Record the item as merged, then run agreed post-merge checks against the observed target revision. Mark it integrated only after those checks pass. A post-merge failure keeps the distinction visible, pauses integration on that target, and alerts Scott and the Orchestrator. Dependents stay blocked until verification succeeds.

## 4. Bounded recovery and observability

**R13. Recovery.** Classify failures, persist budgets across sessions, and resume at the earliest affected stage while retaining valid evidence. Apply the existing recovery defaults of two retries after the initial attempt for transient failures, with 5 and 15 seconds of backoff, and two revision cycles for other correctable workflow failures. For Archie and Koala, preserve the three-pass normal budget and five-pass autonomous ceiling under existing convergence rules. Pending CI remains queued. Retry only idempotent actions or actions whose previous outcome has been reconciled. After an ambiguous merge, inspect the PR and target before any retry. Pause if uncertainty persists or shared state is suspect. Escalate exhausted budgets, unexplained failures, and authority conflicts with evidence, an owner, and the smallest decision needed. Resume after the blocker is resolved and record any authorized reset or pause clearance.

**R14. Observability.** Provide durable current status and a structured audit trail that correlate workflow, invocation, workstream, item, agent, stage, attempt, and timestamp. Record outcomes, state changes, review and test evidence, queue decisions, PR and revision identifiers, merge intent and result, blocks, retries, pauses, and who cleared them. Scott must be able to tell what is running, waiting, blocked, merged, or verified and trace each decision after a restart. Omit secrets and sensitive raw logs.

## 5. Acceptance criteria

| Case | Observable pass condition |
| --- | --- |
| Pilot scope and concurrency | Given three eligible items and two free slots, two Codee assignments overlap in distinct branches and worktrees. The third waits until a slot is available. Both branches can remain open concurrently. Aegis can identify both work items and their branches during implementation, associate each PR when available, and recover these associations after a restart. A conflicting item or one with unresolved dependencies waits while independent work can proceed. |
| Review and documentation | Archie precedes Koala. A materially architectural remediation goes back to Archie. With no `[Tess]`, Tess is skipped. With `[Tess]`, a documentation change receives Archie delta review, while `NO CHANGE` proceeds without it. A Tess blocker prevents admission. |
| Durable admission and serialization | Interrupt during handoff and resume. Exactly one queue record exists for the candidate, the engineering slot follows durable admission, and competing integration invocations cannot process candidates concurrently for the same target. |
| Stale candidate and combined regression | With reviews recorded, change the PR head or target tip during validation. Aegis reacquires the evidence affected by the change before merging. A regression that appears only in the combined result blocks integration and is reported with evidence. |
| Authority | Aegis takes the two pilot PRs through the queue, merges them one at a time on the authorized repository and branch, and verifies each result under R12. Missing delegation, a different target branch, or unverifiable protections blocks the merge and records the failed gate. |
| Restart and recovery | Restart after a transient error, an exhausted review cycle, and an interrupted merge. Counts survive. An already completed merge is reconciled without submitting a second one. An unresolved merge outcome pauses the target. |
| Post-merge verification and audit | Inject a post-merge failure. The item remains merged, the target pauses, dependent work stays blocked, and Scott can trace the decision from the status and audit records. A verified recovery records clearance and allows dependents to proceed. |

## 6. Decisions for Scott

1. Confirm the pilot repository and exact target branch, the adopted architecture reference, the first component pair, and the pre- and post-merge checks for that pair.
2. Confirm that a slot is released at durable enqueue and a dependency becomes eligible only after verified integration. Decide when blocked or abandoned engineering items relinquish their slot.
3. Identify the pilot’s shared files and contracts that require coordinated ownership or serialized edits.
4. Confirm whether the MVP should retain the current explicit `/aegis next` invocation for each candidate or allow an automatic trigger on enqueue.
5. Before the pilot, approve Aegis’s merge delegation for the exact repository and target branch, including the permitted strategy and required protections under governing rules.
6. Decide whether Scott retains sole authority to approve recovery outside an item's approved scope or delegates a defined subset of those decisions. Until Scott approves a delegation, route those decisions to him.

## Draft basis

- [Agentic Editorial Workflow discussion](chatgpt-conversation://6abd8207-5008-83e9-9145-f24e4f59f3d6)
- The local `@agents` working copies of `skills/agentflow/SKILL.md`, its workflow, recovery and observability references, and the current definitions in `agents/codee.md`, `agents/aegis.md`, and `skills/aegis/SKILL.md`. The checkout contains in-progress AgentFlow changes. These sources informed the draft and do not establish pilot approval.
