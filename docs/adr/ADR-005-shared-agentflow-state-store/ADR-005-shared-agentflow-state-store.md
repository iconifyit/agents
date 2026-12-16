# ADR-005: One Shared AgentFlow State Store

This is a pointer document that always reflects the **current accepted version** of this ADR. When the decision is revised, create a new versioned file in this folder and update this pointer.

## Current version

[ADR-005-shared-agentflow-state-store-0.0.1.md](./ADR-005-shared-agentflow-state-store-0.0.1.md) — Proposed, awaiting owner review

## Version history

- **0.0.1** (2026-12-16) — Proposed. One state store per designated clone, shared by every instance and worktree. The instance becomes a field on each work item and event rather than a directory in the path, so cross-instance disagreement is structurally impossible instead of a condition to detect and repair.
