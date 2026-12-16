# [DEPRECATED]

Superseded by [0.0.2](./ADR-005-shared-agentflow-state-store-0.0.2.md).

# ADR-005: One Shared AgentFlow State Store

**Status**: Proposed
**Date**: 2026-12-16
**Deciders**: Scott (owner)

## Context

AgentFlow coordinates its agents through a blackboard rather than through messages between them: an append-only event log, a registry projected from it, a lock held only for the span of one transition, separate lease records for durable ownership, and optimistic concurrency on a registry revision.

The storage layout splits those records across a boundary. Each workflow instance holds its own configuration, queue and audit log under `instances/<instance-id>/`. The records that could not be kept per instance — the lock, the per-target slot and integration-claim records, the integration pause — sit directly above the instance folders in the shared root.

Several invariants reach across instances: one active item per pull request, at most two engineering reservations per repository and exact target branch, one integration claim per repository and target. Item state lives on the per-instance side of the boundary while those invariants span it, so correctness depends on every writer opening every sibling instance's records under the lock and reconciling them before acting.

That has already failed in practice. Aegis found sibling instances recording items 1 and 5 as `implementing` on the branches behind pull requests 1 and 2, while the live instance held the same items queued with reviews at the current heads. One sibling registry was internally inconsistent as well, holding a revision its own event log did not support and reserving slots for a repository no instance configures. The record is in `proposed/workflows/agentflow/OPEN-ITEMS.md` section 9.

The design already concedes that the boundary is in the wrong place for anything shared. The lock, the target records and the pause were lifted out of the instance folders for precisely this reason. Item state was left behind and has the same property.

### Verified constraints

- Linked worktrees share one Git common directory; a path resolved against the working directory of the moment does not. Each Codee receives its own worktree, provisioned per item and removed when the item finishes, so anything written inside one is lost with it. The store must therefore sit at a path every worktree resolves identically — `.agentflow/` at the designated clone's root, as `STATE-CONTRACT.md` specifies.
- The audit log is append-only by convention. Concurrent appends corrupt records at the sizes this design produces, measured with three concurrent writers at 500 records each in `CR-001-state-obligation-design.md`, so appends must be serialized by the lock.
- The records are consumed by agents, not read by people. Reliable reconstruction of what happened and why is the requirement; human readability is not.

## Decision

**One state store per designated clone, at `<repo>/.agentflow/`, shared by every instance and every worktree.**

- One registry, one event log, one lock, one set of per-target records.
- The instance becomes a **field** on each work item and each event — the `workflow_id` that `OBSERVABILITY.md` already defines — rather than a directory in the path.
- `instances/<instance-id>/` ceases to exist as a storage boundary. Per-instance configuration remains per instance as a single file rather than a tree.
- A view of one instance is a filter on that field.
- Optimistic concurrency stays on the one registry revision, and the lock discipline is unchanged: read the affected state, append the transition event, replace the registry, release.

Cross-instance checking stops being a procedure a writer has to remember. There is nothing to reconcile, because there is one of each record.

### What this does not change

Instances remain a real grouping: several independent efforts in one clone, with their own configuration, filtered views and separate reporting. The limits themselves, the lease records, the event-sourcing model and the location of the store are all unchanged.

## Rationale

Correctness becomes a property of the storage rather than a protocol the participants must honor. The recorded failure cannot be expressed in the new layout: there is no sibling registry to disagree with.

The invariants are clone-wide, so the records that enforce them belong clone-wide. The present split puts related records on both sides of a boundary, which is why half of them have already been moved across it.

Recovery after an interruption inspects one registry against one log, using the revision and last-event pointer already defined for that purpose, instead of N registries whose mutual consistency no single one can establish.

## Consequences

### Positive

- Disagreement between instances becomes structurally impossible rather than a condition to detect and repair.
- Interruption recovery has a single pair of artifacts to reconcile.
- Slot and claim limits hold without any writer cooperating by reading another's records.

### Negative

- One lock for the clone serializes every transition across all instances, where in principle two instances could previously transition without contending. Transitions are short by contract, so the contention is bounded, but it is real and it grows with the number of concurrent efforts.
- One registry grows with every item in the clone rather than per effort, and any single-instance view costs a filter.
- Existing instance folders have to be consolidated. What they hold is the only record of past runs.

### Neutral

- The records stay machine-oriented. Readability is explicitly not a goal.

## Alternatives Considered

### Keep per-instance records and strengthen the reconciliation rule

Rejected. This is the current design, and the recorded failure is what it produces. A rule requiring every writer to read every sibling before acting fails the first time a run is interrupted mid-write, and no single instance's records can establish whether it held.

### Return the store to the Git common directory

Rejected as a fix for this problem. It addresses location, not boundary: sibling instances inside the common directory disagree exactly as they do now. It remains the stronger answer for sharing across worktrees, which is why the clone-root path carries an explicit requirement to resolve against the clone's root.

### One registry per repository and target branch

Rejected. The one-active-item-per-pull-request invariant spans targets, and an instance may hold items for more than one target, so this reintroduces the same split on a different axis.

### A database or a coordinating daemon

Rejected. The system coordinates file-based agents with no running service, and the blackboard already provides the semantics required. A service adds an operational dependency and a new failure mode for no gain at this scale.

## Code being removed

None. No code implements the state layer; it is specified in instruction artifacts. What this decision supersedes is the per-instance storage boundary specified in `skills/agentflow/references/STATE-CONTRACT.md`, replaced there on acceptance. Instance folders in a live checkout are data rather than code, and are consolidated rather than deleted, under the `destructive-actions` gates.

## Implementation status

Not started. Acceptance requires the revised layout in `STATE-CONTRACT.md`, `workflow_id` as a required field on registry entries and events, the transitions in `WORKFLOW.md` updated where they instruct a writer to check sibling instances, and a consolidation pass for existing instance folders.

`CR-001-state-as-first-class.md` addresses a different defect in the same layer — that agents may append to the log but are not required to. The two are independent and compatible.
