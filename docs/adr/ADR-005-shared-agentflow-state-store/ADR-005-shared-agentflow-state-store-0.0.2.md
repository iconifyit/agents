# [DEPRECATED]

Superseded by [0.0.3](./ADR-005-shared-agentflow-state-store-0.0.3.md), which revises the lock span.

# ADR-005: One Shared AgentFlow State Store

- **Status:** Superseded by 0.0.3
- **Version:** 0.0.2
- **Author:** Scott Lewis (with Claude as collaborator)
- **Supersedes:** 0.0.1
- **Related:** [AgentFlow MVP design](../../../proposed/workflows/agentflow/DESIGN.md), [CR-001 state as a first-class artifact](../../../proposed/workflows/agentflow/CR-001-state-as-first-class.md), [STATE-CONTRACT.md](../../../skills/agentflow/references/STATE-CONTRACT.md)

## Context

AgentFlow coordinates its agents through a blackboard rather than through messages between them: an append-only event log, a registry projected from it, a lock held only for the span of one transition, separate lease records for durable ownership, and optimistic concurrency on a registry revision.

The storage layout splits those records across a boundary. Each workflow instance holds its own configuration, queue and audit log under `instances/<instance-id>/`. The records that could not be kept per instance — the lock, the per-target slot and integration-claim records, the integration pause — sit directly above the instance folders in the shared root.

Several invariants reach across instances: one active item per pull request, at most two engineering reservations per repository and exact target branch, one integration claim per repository and target. Item state lives on the per-instance side of the boundary while those invariants span it, so correctness depends on every writer opening every sibling instance's records under the lock and reconciling them before acting.

That has already failed in practice. Aegis found sibling instances recording items 1 and 5 as `implementing` on the branches behind pull requests 1 and 2, while the live instance held the same items queued with reviews at the current heads. One sibling registry was internally inconsistent as well, holding a revision its own event log did not support and reserving slots for a repository no instance configures. The record is in `proposed/workflows/agentflow/OPEN-ITEMS.md` section 9.

The design already concedes that the boundary is in the wrong place for anything shared. The lock, the target records and the pause were lifted out of the instance folders for precisely this reason. Item state was left behind and has the same property.

### Verified constraints

- Linked worktrees share one Git common directory; a path resolved against the working directory of the moment does not. Each Codee receives its own worktree, provisioned per item and removed when the item finishes, so anything written inside one is lost with it. The store must therefore sit at a path every worktree resolves identically — `.agentflow/` at the designated clone's root, as `STATE-CONTRACT.md` specifies.
- **An append does not need the lock, provided it is one `write(2)` on a descriptor opened for append.** The corruption measured in `CR-001-state-obligation-design.md` section 10.1 came from the shell, not from append mode: a `printf` longer than the stdio buffer is flushed as several writes, and another writer's flush lands between them. A single `write(2)` on an `O_APPEND` descriptor held at every size tested, measured the same way. The filesystem therefore serializes appends already.
- Only two agents write state. Helios maintains the authoritative state, checkpoints and execution records; Aegis owns the item-to-branch-to-PR association and the integration-side records. Every other agent reports, and the orchestrator records on its behalf. Both writers reference `STATE-CONTRACT.md` as authoritative rather than restating the layout, so a change to the contract reaches both without editing either.
- The records are consumed by agents, not read by people. Reliable reconstruction of what happened and why is the requirement; human readability is not.

## Decision

**One state store per designated clone, at `<repo>/.agentflow/`, shared by every instance and every worktree.**

- One registry, one event log, one lock, one set of per-target records.
- The instance becomes a **field** on each work item and each event — the `workflow_id` that `OBSERVABILITY.md` already defines — rather than a directory in the path.
- `instances/<instance-id>/` ceases to exist as a storage boundary. Per-instance configuration remains per instance as a single file rather than a tree.
- Optimistic concurrency stays on the one registry revision.

**The lock covers the registry, not the log.** A writer appends its event without the lock, as a single write in append mode, and takes the lock only for the registry read-modify-write: read the affected state, replace the registry, release. This narrows the lock to the one operation that genuinely cannot interleave.

**Both writers go through one wrapper command rather than writing the files directly.** The wrapper resolves the clone root, performs the atomic append, acquires and releases the lock, bumps the revision and validates the record. An agent hands it a record and knows nothing further about the layout. This is the operational-wrapper principle in SEP² section 9, and the mechanism `CR-001` section 10 already prescribes for the append.

**A view of one instance, or of one target, is a projection.** The log is the source of truth and any number of views may be derived from it. A derived view is rebuilt from the log and never written to directly; its staleness is detectable by comparing its last-event pointer against the log's tail, and is repaired by replaying.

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
- The lock is held for a registry replacement only, so logging never waits on it.
- The storage layout lives in the wrapper and the contract, not in the agent definitions, so it can change without editing an agent.

### Negative

- Registry transitions across all instances serialize on one lock. At the stated caps — two engineering reservations and one integration claim per repository and target — the contention is negligible, and the known remedy if it ever is not appears under **Alternatives**.
- Consolidating existing instance folders is required before the new layout is authoritative.

### Neutral

- The registry grows with every item in the clone. Reads that want one instance or one target use a projection rather than filtering the whole registry at read time.
- The records stay machine-oriented. Readability is explicitly not a goal.

## Consolidation

Consolidating the existing instance folders is a replay, not a merge. Order the sibling logs by event identifier, replay them into one registry, and discard the divergent registries rather than reconciling them. A genuine conflict then surfaces as a replay error at a named event instead of as silent disagreement, which is the failure mode this decision exists to remove. Instance folders in a live checkout are data, so the `destructive-actions` gates apply and nothing is deleted until the replay is verified.

## Alternatives Considered

### Keep per-instance records and strengthen the reconciliation rule

Rejected. This is the current design, and the recorded failure is what it produces. A rule requiring every writer to read every sibling before acting fails the first time a run is interrupted mid-write, and no single instance's records can establish whether it held.

### Return the store to the Git common directory

Rejected as a fix for this problem. It addresses location, not boundary: sibling instances inside the common directory disagree exactly as they do now. It remains the stronger answer for sharing across worktrees, which is why the clone-root path carries an explicit requirement to resolve against the clone's root.

### Shard the lock by repository and target branch

**Deferred, not rejected — this is the known scaling path.** If registry contention ever becomes real, the idiomatic step is to shard the lock by the invariants' own scope, repository and target branch, so that transitions which cannot conflict do not serialize. That is the single-writer-per-partition move, and it is specifically what the superseded layout got wrong: it sharded by instance, a grouping orthogonal to the invariants, which is how the two drifted apart. It is deferred because dependencies between items can cross targets, so a dependency check during a transition would need a consistent read across shards, and that complexity buys nothing at the current caps.

### One registry per repository and target branch

Rejected as the starting layout, for the same reason the sharded lock is deferred: the one-active-item-per-pull-request invariant spans targets and an instance may hold items for more than one target, so adopting it now reintroduces a split before there is any contention to justify it.

### A queue service or a dedicated logging agent

Rejected. An agent has to be running, and this system coordinates file-based agents with no service; if it stopped, writes would disappear silently, which is the failure class this decision removes. A dispatched agent also reports to the orchestrator rather than to its caller, so it could not confirm a write to the agent that requested it. The work itself — take a lock, append a line — needs no judgment, and the wrapper command above covers the same intent deterministically.

### A database as the store

Rejected. The blackboard already provides the semantics required, and a database adds an operational dependency and a new failure mode for no gain at this scale.

## Code being removed

None yet. No code implements the state layer; it is specified in instruction artifacts. What this decision supersedes is the per-instance storage boundary specified in `skills/agentflow/references/STATE-CONTRACT.md`, replaced there on acceptance. The wrapper command this ADR introduces is new code with no predecessor to remove.

## Implementation status

Not started. Acceptance requires:

- the revised layout in `STATE-CONTRACT.md`, including the lock covering the registry rather than the log;
- `workflow_id` as a required field on registry entries and events;
- the transitions in `WORKFLOW.md` updated where they instruct a writer to check sibling instances;
- the wrapper command, with tests covering concurrent appends and lock contention;
- a verified replay to consolidate existing instance folders.

`CR-001-state-as-first-class.md` addresses a different defect in the same layer — that agents may append to the log but are not required to. The two are independent and compatible, and both depend on the wrapper.
