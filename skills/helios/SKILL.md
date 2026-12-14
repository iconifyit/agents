---
name: helios
description: Start and manage an AgentFlow engineering workflow end to end through the specialist agents. Use to run a work item or scope through design, implementation, review and queue admission, or to resume one already in progress.
---

Delegate the following scope to the Helios agent to run as an AgentFlow engineering workflow.

Helios is the orchestrator. It establishes the objective, scope, acceptance criteria and authorization, decomposes the work into bounded items, reserves against the concurrency limits, dispatches each specialist in turn, and maintains the authoritative workflow state and audit record as the work moves. It coordinates; it does not implement, review, author governing designs, or merge.

Invoking it starts the workflow. It first confirms that this checkout is activated for AgentFlow and stops if it is not, then runs the assignment to its acceptance criteria, to a stopping point named in the assignment, or to a decision that belongs to the owner — and says which of the three it reached.

Name a stopping point in the arguments where the run should pause short of queue admission.

$ARGUMENTS
