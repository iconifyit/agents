# ADR-004: Delegated Merge Authority for AgentFlow

This is a pointer document that always reflects the **current accepted version** of this ADR. When the decision is revised, create a new versioned file in this folder and update this pointer.

## Current version

[ADR-004-delegated-merge-authority-0.0.2.md](./ADR-004-delegated-merge-authority-0.0.2.md) — Accepted (2026-12-09)

## Version history

- **0.0.2** (2026-12-09) — Accepted. Adds the missing-test policy to `.agentflow.yml` (`on_missing_tests`, `no_tests_exit_code`) and records that a required status check, not the guard, is what the policy must reach. Records the guard and its tests moving into the repository.
- **0.0.1** (2026-12-09) — [DEPRECATED], superseded by 0.0.2. Proposed. Records the four-layer approach to delegated merge authority: a closed override list in `destructive-actions.md`, a repository-root `.agentflow.yml`, a generic `PreToolUse` evaluator, and a dedicated GitHub App as the enforcing boundary. Records the verified Claude Code and GitHub constraints that rule out the alternatives, and the implementation applied before the ADR existed.
