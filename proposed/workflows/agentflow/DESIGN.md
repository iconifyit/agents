# AgentFlow MVP design

**Status:** Draft for Scott’s review  
**Baseline:** [AgentFlow MVP requirements](REQUIREMENTS.md)  
**First use:** VectorIcons v2 component delivery. The workflow takes repository, target branch, architecture, and checks from the configured project.

## 1. Execution boundaries

| Owner | Responsibility |
| --- | --- |
| Orchestrator | Validate the approved scope, activate or resume the instance, reserve eligible engineering slots, provision worktrees, dispatch Codee and reviewers, coordinate remediation, and admit reviewed PRs to the queue. |
| Codee | Write a versioned component test plan before changing code or tests. Implement, test, and remediate in the assigned worktree. Return the plan, candidate commit, and verification evidence to the Orchestrator. |
| Archie, Koala, Tess | Archie reviews architecture first, then Koala reviews implementation and independently verifies the candidate. After both converge, Tess runs only when the repository’s `.agent-review` makes it applicable. Archie verifies the documentation delta when Tess changes documentation. |
| Aegis | Own the branch and PR tracking record from assignment through verification or closure. Select a queued candidate, validate it against the current target, merge under scoped authority, and verify the result. |
| Scott and project authorities | Establish the approved architecture and scope, authorize the exact pilot merge scope, and resolve decisions beyond delegated authority. |

The proposed MVP entry points are `/agentflow start <scope>`, `/agentflow resume <work-item-id>`, `/aegis status`, and `/aegis next`. Each resolves an explicit workflow instance and validates the configured repository and target. `status` reports current state. For this design, `next` is explicitly triggered and advances at most one candidate per call. Scott can initiate a pass while engineering continues. Aegis owns candidate selection through post-merge verification.

## 2. Engineering and handoffs

1. **Reserve.** The Orchestrator reads the approved architecture and scope, records acceptance criteria, dependencies, and any intersecting writes or shared contracts. Under the registry lock, reserve up to two engineering slots across active invocations for the authorized target in the designated clone. Reserve a stable branch name and worktree path per item before creating either. A dependency must reach `integrated` before dependent work starts. Serialize items with incompatible write scope. The one-Claude-branch limit does not apply to these AgentFlow workstreams.
2. **Provision and dispatch.** Create each branch and worktree from the approved starting revision in the same clone. Record the provisioned paths and revision before dispatch. After interruption, compare the reservation with the actual worktree and branch before retrying. Record dispatch ownership before starting an agent. On resume, reconcile whether the prior worker is still active before dispatching a replacement for that worktree. Give each Codee instance its own working directory, item ID, architecture reference, scope, starting revision, acceptance criteria, and shared-file constraints. This is also the initial observation for Aegis’s tracking record.
3. **Review.** Record the candidate and its test artifacts. The test plan maps acceptance criteria and affected contracts to checks and expected outcomes. Record red and green evidence for new behavior or fixes, or a justification and alternative evidence where a red run is impractical. Review locally where the governing instructions permit. Run Archie, then Koala, using `.agent-review`. Give Koala the approved criteria, test plan, test changes, recorded results, and exact candidate revision. Koala evaluates coverage, independently reruns relevant checks, and probes material gaps. The Orchestrator sends actionable findings to Codee. Reacquire affected review evidence when the candidate changes. After convergence, run Tess when applicable, followed by Archie if Tess changed documentation. Record conditional outcomes and evidence against the revisions covered.
4. **Publish and admit.** The Orchestrator coordinates PR publication by the actor already authorized by the project. Reconcile the PR against the assigned branch and candidate, including after a publication interruption. Confirm the final PR head is covered by the required reviews and verification. Record the repository, target branch, PR number, exact head, evidence, and queue admission together. Release the engineering slot once admission is durable.
5. **Resume or close.** A blocked engineering item records its owner and resume stage. Retain its slot while there is a live writer or unresolved ownership. The Orchestrator may release it after confirming the writer is inactive and preserving work and evidence, then re-reserve before resuming. Item closure follows project authority. Branch and PR records remain available after the slot is released.

Aegis owns the tracking contract. The Orchestrator supplies branch, worktree, and candidate observations as engineering proceeds and adds PR identity when available. Aegis uses the same durable records for status and integration, reconciles them against Git and GitHub, and reports mismatches without silently assigning a PR to a different item. This lets Aegis track two branches before both PRs exist.

## 3. State and coordination

Extend the existing state under the designated clone’s Git common directory. Keep `project.json`, `work-items.json`, and `events.jsonl` as configuration, current state, and audit history. Worktrees in that clone share the same records. Treat queued registry entries as the queue. Preserve existing registry entries and event history when adding engineering reservation and branch tracking fields. Legacy records gain missing engineering details only when verified.

| Record | Required information |
| --- | --- |
| Project | Instance ID, exact repository and target branch, activation, authorization reference, approved merge strategy, and integration checks. |
| Engineering item | Stable item ID, stage and state, dependency IDs, approved scope and architecture, branch, worktree, starting and candidate revisions, slot ownership, and blocker or resume stage. |
| Review and queue | Required dispositions, covered revisions, applicable documentation outcome, test plan revision, implementation verification evidence, independent verification evidence, PR identity and exact head, enqueue order, and selection or deferral reason. |
| Integration | Claimed item and owner, validated head and target revisions, merge intent, observed merge commit, post-merge evidence, pause state, and persistent attempt counters. |

Use short registry locks to reserve work, check state transitions, and record events. Hold a separate exclusive integration claim for the repository and exact target from selection through final disposition. Reserve that claim under the registry lock and verify it at each integration write. Do not hold the registry lock while an agent runs tests or GitHub operations. This allows both engineering workstreams to record progress while Aegis owns the integration claim. Check in-flight and merged-but-unverified work across instances for the same target before selecting another candidate.

Record each state transition with its next registry revision, then atomically replace the registry and record the transition event ID. Reconcile an interrupted two-write transition before acting on it. Record merge intent durably before invoking the external merge. An expired timer alone cannot establish that the owner is inactive. Reconcile ownership and external outcomes before taking over a claim.

## 4. Aegis integration pass

1. Resolve the selected instance, check pauses and outstanding integration, and reconcile previous interrupted operations. Select the earliest queued item whose dependencies are verified, ordered by enqueue time and stable item ID. Defer items waiting on dependencies or CI. Record cycles, unknown dependencies, and conflicting ownership for the Orchestrator.
2. Read the live PR and target. Confirm repository, target branch, PR head, revision-specific review coverage, approvals, checks, mergeability, delegated authority, and platform enforcement. Pending checks leave the item queued. Missing authority or unverifiable enforcement blocks the merge with a recorded reason.
3. In an isolated integration checkout, test the candidate combined with the observed target, including project checks for affected contracts. Return a conflict or regression to the Orchestrator. If the target or head moves, discard affected evidence and repeat only the necessary stages. A head change requires renewed review coverage before a candidate can reenter the queue.
4. Recheck the live gates and record the intent with repository, target, PR, head and base revisions, and authorization reference. Merge using the approved strategy with a server-side head precondition and target-branch rules that enforce freshness and required checks. If enforcement is unavailable, stop at that gate.
5. Verify the recorded PR merge and that the resulting commit is on the target, then record `merged`. Run the agreed post-merge checks on the observed target revision. On success record `integrated` and release dependents. On failure retain `merged`, pause integration on that target, and report evidence to Scott and the Orchestrator. The second pilot PR must be validated with the first integrated result present.

If an external merge call is interrupted, query GitHub for actual PR state and target ancestry before considering another attempt. If it already merged, resume verification. If the prior operation is conclusively absent, reenter at the eligibility checks within the existing budget. If the outcome remains uncertain, pause. A human merge does not satisfy the pilot’s acceptance criterion.

## 5. Recovery, status, and acceptance

Keep the existing recovery budgets and persist counts across sessions. Retain review passes per reviewer and retries per stage. Correctable failures return to the earliest stage whose evidence is invalid. Missing authority, exhausted budgets, or unexplained failures identify the responsible owner and required decision. Follow the existing investigation route when diagnosis is needed. Record an authorized reset or pause clearance with its evidence.

Make the registry and structured audit trail sufficient to answer which agent owns each item, which two worktrees are active, what is waiting or blocked, which PR and revisions were checked, and which merges were verified. Record state transitions, selection decisions, review and check evidence, attempts, claims, merge intent and outcome, and pause decisions with stable instance, execution, and item IDs.

| Verification | Evidence to capture |
| --- | --- |
| Parallel engineering and review | Two overlapping Codee assignments in distinct worktrees in one clone, with a third test item unable to claim a slot. For each item, verify that the test plan predates implementation, acceptance criteria map to checks, and Koala independently reruns relevant checks on the exact candidate revision. Record the Archie, Koala, and applicable Tess outcomes. Exercise a shared-write exclusion and a dependency wait. |
| Persistent tracking and handoff | Restart between branch assignment and PR creation, and again during queue admission. Show one durable record per item and PR, accurate slot usage, and successful reconciliation. |
| Serialized integration | Competing Aegis passes cannot both own the same target. Engineering can record progress while Aegis validates. On the pilot path Aegis merges both reviewed PRs in sequence, with fresh target validation for the second. |
| Race and policy gates | Exercise head/base movement, a combined regression, and missing or mismatched authorization. Confirm stale evidence is replaced or the merge is blocked with the failed gate recorded. |
| Interrupted merge and failed verification | Exercise an interrupted merge response and a failing post-merge check in a controlled test. Confirm no duplicate merge, an auditable pause, and no dependent work until verified recovery. |

## 6. Implementation review points

- Reconcile the currently installed AgentFlow references with the MVP. They describe a single long-lived clone lock and human-merge fallback. The design requires separate integration ownership and short state writes, and Aegis must perform both qualifying pilot merges.
- Align Aegis’s operating instructions with active branch and PR tracking, including before PR creation. Keep its agent and command project-independent.
- Apply the workstream branch convention to the pilot in the governing project instructions before enabling parallel dispatch. Verify project authority and GitHub protections before enabling delegated merges.
- For the first run, record the exact repository and target, adopted architecture revision, first two compatible components, shared-file ownership, verification commands, and Scott’s merge delegation. The explicit integration trigger and blocked-slot release rule are proposed design defaults for review. Scott retains approval of recovery beyond existing scope unless he delegates it.
