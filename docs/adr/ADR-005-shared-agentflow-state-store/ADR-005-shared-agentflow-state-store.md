# ADR-005: One Shared AgentFlow State Store

This is a pointer document that always reflects the **current accepted version** of this ADR. When the decision is revised, create a new versioned file in this folder and update this pointer.

## Current version

[ADR-005-shared-agentflow-state-store-0.0.3.md](./ADR-005-shared-agentflow-state-store-0.0.3.md) — Accepted (Scott, 2026-12-16)

## Version history

- **0.0.3** (2026-12-16) — Accepted. Sets the lock span by what the write promises: an observation append takes no lock, while a transition holds it across read, append and replacement, so a refused transition can promise nothing was written. Resolves the clone root as the parent of the Git common directory, and mints event identifiers as ULIDs for the consolidation ordering.
- **0.0.2** (2026-12-16) — [DEPRECATED], superseded by 0.0.3. Accepted. Narrows the lock to the registry, since the measured append corruption came from the shell rather than from append mode. Adds the wrapper command as the single write path for both writers, projections as the answer to single-instance views, replay as the answer to consolidation, and records lock sharding by repository and target as the deferred scaling path.
- **0.0.1** (2026-12-16) — [DEPRECATED], superseded by 0.0.2. Proposed. One state store per designated clone, shared by every instance and worktree, with the instance as a field on each work item and event rather than a directory in the path.
