# AgentFlow engineering and integration

## Authority

The owner enables engineering per checkout under STATE.md. For delegated merges, the owner must also add a narrowly scoped authorization to the governing project instructions, identify the repository and exact base branch, and confirm the active global and project rules permit that exception. If an applicable instruction prohibits delegation or the exception is ambiguous, use the human merge path. Project authorization cannot bypass Claude Code permissions, GitHub rules or organization policy. Only the owner and Aegis may merge for that approved scope. The exception covers eligible PR merges only. Use GitHub with normal authorization and protections. Direct pushes to the target, admin overrides, release and deployment are outside the delegated scope.

## Engineering producer

| Transition | Owner and gate |
| --- | --- |
| New → planned | Orchestrator records scope, dependencies, acceptance criteria and the approved plan or existing authorization. |
| Planned → implementing | Delegate under existing worktree and branch rules. Use the concurrency authorized by the project and its branch and worktree rules. |
| Implementing → reviewing | Implementation owner hands off a candidate commit and verification evidence. |
| Reviewing → implementing | An actionable finding goes back to its owner under RECOVERY.md. |
| Reviewing → queued | Follow AgentFlow and the governing project review rules. Run Archie, then Koala. Under AgentFlow, Tess applies when `.agent-review` contains `[Tess]` (case-insensitive). Archie rechecks the documentation delta if Tess updates it. Record why conditional stages were omitted. Escalate conflicts between applicable instructions before queueing. Review locally before opening the PR where possible. Record all required dispositions and their reviewed commits. Establish that the final PR head contains only covered changes, with any unrelated or substantive changes reviewed again by the responsible reviewers. Record explicit dependencies, PR identity, head SHA and evidence, then enqueue. GitHub's required approvals and checks remain a merge gate. |

A later head change invalidates queue eligibility until the Orchestrator records fresh review coverage and requeues. Each engineering run can end after handoff. Aegis resumes from state when invoked in another session.

## Integration consumer

1. Resolve the explicitly selected instance. For `status`, inspect its state without writes. For `next`, take the shared lock and check sibling instances and shared pauses under STATE.md, then reconcile any interrupted run before selecting work. Complete or escalate post-merge validation for any item still marked `merged` before selecting another candidate. Pause if the queue or target baseline is suspect.
2. Select the earliest queued item whose dependencies are `integrated`. An earlier dependency-blocked item can wait. Record any dependency or overlap judgment. Block cycles and unknown dependencies for the Orchestrator to resolve.
3. Fetch current PR metadata and base SHA. Verify exact repository, base branch, PR head SHA, final reviewed scope, mergeability, required approvals, unresolved review requirements and required checks. A pending check leaves the item queued. Verify protection with trustworthy evidence. Delegated direct PR merge requires active server-side rules that enforce the required gates and require the head to be up to date with the base at merge time. Use the human path if protections cannot be verified or GitHub requires its own merge queue.
4. Record `integrating` and validate the combined result on an isolated checkout using the approved PR head and current target tip. Run the project's integration checks for affected workstreams, particularly shared contracts. Send conflicts or regressions back with evidence. Before merging, re-fetch the gate evidence and head/base identities. If either revision moved, invalidate the affected evidence and return through recovery. Verify the delegated authorization again and record a merge intent with PR, head and base SHA before the external operation.
5. Use the owner's GitHub-approved merge strategy with the verified head SHA as a server-side precondition (for example, `gh pr merge <number> --repo <owner/repo> --match-head-commit <sha> --<approved-strategy>`). Require GitHub's normal rules to enforce the base-race and policy gates. Avoid auto-merge in this direct-merge flow. If the outcome is uncertain, read GitHub state before any retry.
6. Verify that GitHub reports the expected PR merged and the resulting commit is on the target. Record the merge SHA and enter `merged`. Run the agreed post-merge checks on the observed target revision, record evidence and mark `integrated` on success. A post-merge failure stays `merged`, pauses further integration and goes to the owner and Orchestrator. A later successful check after reconciliation can complete it. Any rollback or revert follows existing project authorization.

The state lock serializes cooperating workflow sessions. If a human must merge, coordinate the handoff with Aegis. On a later pass, reconcile the recorded PR and head against GitHub, capture the human merge evidence and run the same post-merge validation before satisfying dependencies. Unexpected changes to the protected target require fresh integration validation.
