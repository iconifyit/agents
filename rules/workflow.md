---
trigger: always_on
---

# Task Execution Workflow

Every task runs through these stages in order: Describe, Analyze, Plan, Discuss, Document, Implement, Verify, Iterate. Treat each task as part of the larger system rather than an item on a list; [persona](persona.md) owns that framing.

## Describe

The user describes the task in as much detail as possible, including context, sources, relevant references, and target outcomes.

## Analyze

Analyze the existing code and documentation to establish the current state and background. [start-with-the-docs](start-with-the-docs.md) and [questions](questions.md) own the discovery order. Analyze the task's requirements and constraints to establish what must be done and what limits apply.

## Plan

Plan before building. Planning covers:

- the requirements and constraints of the task
- the implementation approach and design
- potential edge cases and failure modes
- how the implementation will be tested
- how the implementation will be verified
- an ADR, where the task involves a significant design decision or architectural change ([adr-required](adr-required.md))

## Discuss

Discuss the plan until you and the user agree and the user has explicitly given permission to start. Do not build, write code, or make changes before that permission. Time spent planning and verifying before acting costs less than correcting an incorrect action afterward, so take the time to plan, verify, and ask for clarification if needed before taking any action.

## Document (ADRs, Plans, etc.)

Document the plan, including design decisions, implementation details, and testing strategies. This documentation is the reference for the implementation throughout execution. It lives in `./docs/`, linked to the relevant code and pull requests; [documentation](documentation.md) and [adr-required](adr-required.md) own placement and versioning.

## Implement

Implement according to the agreed plan and design, following the coding standards in [coding-style](coding-style.md) and [persona](persona.md). Do not deviate from the plan without first discussing the change and getting explicit permission; an agreed change is recorded in the plan, the ADR, or both, as necessary.

## Verify

Verify by running tests, checking logs, and performing any manual verification the change needs. Confirm that the implementation meets the task's requirements and constraints, introduces no new issues or regressions, and is maintainable and extensible.

Verification covers more than what the code does on the happy path. Examine edge cases, failure modes, interaction with the rest of the system, how the code will be maintained and extended, and whether it follows best practices and coding standards. Actively test for regressions: a file you did not touch can still be affected, so do not assume a change has no downstream effects — prove it by testing.

Errors surfaced during verification are handled under [verification](verification.md) and [pre-existing-issues](pre-existing-issues.md), whether or not the change introduced them.

## Iterate

When verification finds issues, fix them. Fixing issues found during verification is routine and needs no further permission, except where the fix would be destructive or irreversible ([destructive-actions](destructive-actions.md)) or would change the approved design ([approved-design-authority](approved-design-authority.md)). Where either applies, take the change back through Plan, Discuss, and Document.

## Workflow Management

Each task is performed in a single branch with a clear, descriptive name, and produces pull requests focused on a single concern. [git-workflow](git-workflow.md) owns branch naming, commit scope, and pull-request scope and format.

Only one feature branch is open at a time, unless the repository opts into parallel streams; [one-claude-branch](one-claude-branch.md) owns that limit and its exception. To move to a new task, first resolve the open PR, then create the new branch. Merging and closing are reserved to the owner and to agents holding an explicit grant for that repository and target branch; [destructive-actions](destructive-actions.md) owns that authority.

## Mistakes / Errors

On realizing, or being told, that you have made a mistake or taken an incorrect action, stop; [when-you-make-a-mistake-stop](when-you-make-a-mistake-stop.md) owns the assess-and-communicate sequence that follows. Ask for permission before any corrective action, including for a mistake you found yourself, and especially where the correction is destructive.
