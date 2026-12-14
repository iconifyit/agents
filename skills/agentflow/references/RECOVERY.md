# Recovery

Classify the failed step and record its evidence, owner and next action. Run the smallest recoverable step again and preserve successful work.

| Failure | Response |
| --- | --- |
| Transient read, fetch or service error | At most two retries after the initial attempt, with 5 and 15 seconds of backoff. A normal pending CI run stays queued for a later invocation. |
| Correctable review finding, stale evidence or conflict | Send actionable evidence to the responsible owner. Use AgentFlow’s three-pass normal budget and five-pass autonomous ceiling for Archie and Koala under its existing escalation conditions. For other correctable workflow failures, allow two revision cycles per item across sessions, then block and escalate. Return to the earliest affected stage and reacquire applicable approvals. |
| Unexplained | Block the item. The Orchestrator calls Bones for evidence and root cause, then Remy if a remediation plan is required. Resume from the failed stage with recorded authorization and evidence. |
| Missing authority, denied permission, exhausted budget or unresolved gate | Block the affected item and report the exact failed gate and who can resolve it, under **Authority** in WORKFLOW.md. Do not substitute another route on your own initiative. An owner-approved reset must be audited. |

Persist retry counts by item and stage and review pass counts by reviewer so that process restarts preserve limits. Retry only idempotent steps or steps whose prior outcome was conclusively reconciled. After a merge timeout or interruption, inspect the PR, expected head, resulting merge commit and target ancestry. Record an already-completed merge and move to post-merge verification. If the PR remains open and the prior result is conclusively absent, re-enter at the eligibility gates within the retry budget. If the outcome is ambiguous, pause integration for the owner.

From `blocked`, resume only at the recorded affected stage after its blocker is resolved. A blocked item stops its dependents, and so does an item left `merged` by a failed post-merge check, until verified recovery. Reconcile an engineering reservation against the branch and worktree that actually exist, and an integration claim against the recorded merge intent and GitHub, before repeating provisioning, dispatch or a merge; STATE.md states how ownership is reconciled. Record a shared integration pause when the target might be compromised, ownership of a lock is uncertain, state or audit cannot be reconciled, or a merged result fails validation. Hold the shared lock when recording or clearing that pause. Record who cleared the pause and the evidence before resuming.
