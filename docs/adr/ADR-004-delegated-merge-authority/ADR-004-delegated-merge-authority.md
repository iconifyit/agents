# ADR-004: Delegated Merge Authority for AgentFlow

This is a pointer document that always reflects the **current accepted version** of this ADR. When the decision is revised, create a new versioned file in this folder and update this pointer.

## Current version

[ADR-004-delegated-merge-authority-0.0.1.md](./ADR-004-delegated-merge-authority-0.0.1.md) — Proposed (2026-12-09)

## Version history

- **0.0.1** (2026-12-09) — Proposed. Records the four-layer approach to delegated merge authority: a closed override list in `destructive-actions.md`, a repository-root `.agent-config.yml`, a generic `PreToolUse` evaluator, and a dedicated GitHub App as the enforcing boundary. Records the verified Claude Code and GitHub constraints that rule out the alternatives, and the implementation applied before the ADR existed.
