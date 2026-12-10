# bones: delegated merge authority for AgentFlow (ADR-004, layers 1-3)

This is a pointer document that always reflects the **current version** of this incident record. A substantive correction creates a new versioned file in this folder, marks the superseded one `[DEPRECATED]`, and updates this pointer.

## Current version

[bones-2026-12-09-delegated-merge-authority-0.0.1.md](./bones-2026-12-09-delegated-merge-authority-0.0.1.md) — 2026-12-10

## Filed under `c638c9a`

The repository expresses no version: there is no `VERSION` file, no package manifest and no tags. Under the `documentation` rule an incident record belongs in `docs/releases/<release>/`, so this one is filed under the commit SHA that identifies the state investigated — `c638c9a`, the head of `claude/rename-state-rule` and of PR #36, which is the revision the live hook symlink serves.

## Version history

- **0.0.1** (2026-12-10) — Twenty failures in ADR-004 layers 1-3 as shipped on `claude/rename-state-rule`, grouped under eight causes. The prescribed merge invocation is denied; repository scope, target-branch scope and the merge-versus-push boundary are unenforced; the opt-in is read from mutable working-tree state, so a pull request head or a worktree can grant itself authority; and commands that cannot merge anything, including `gh pr merge --help`, are blocked.
