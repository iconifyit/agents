---
name: add-rule
description: Add a new global agent rule through the sync-agents workflow — scaffold with `sync-agents add rule`, write the rule body, fan it out to the per-tool global dirs (e.g. ~/.claude) with `global sync`, then regenerate the index. Use when Scott asks to create, add, or formalize a rule, standing instruction, coding convention, or mandatory guideline that should apply across all sessions (not just remember it as a project memory).
---

# Skill: add-rule (add a global rule via sync-agents)

Rules live in the `@agents` repo and are fanned out to every agent tool's global config (e.g. `~/.claude/rules/` + the concatenated global `CLAUDE.md`) so they apply to **all** sessions, everywhere — unlike a project memory, which only loads under its own directory tree. This skill is the exact procedure for adding one.

## When to use

When Scott asks to "make a rule", "add a rule", "formalize this as a rule", or otherwise wants a standing instruction that applies across all sessions and projects. If he only wants it remembered for the current project, that's a memory, not a rule — use a memory instead.

## Procedure

1. **Go to the agents repo.** `cd /Users/scott/github/@agents` — all `sync-agents` commands run from here.

2. **Scaffold the rule.** `sync-agents add rule <rule-name>` — creates `.agents/rules/<rule-name>.md` with `trigger: always_on` frontmatter. Use a short kebab-case name (e.g. `no-hard-wrap`). If it already exists, **edit the file in place** — do not pass `--force`. See the warning below.

3. **Write the rule body.** Edit `.agents/rules/<rule-name>.md`: keep the `trigger: always_on` frontmatter, set the heading to `# <rule-name>`, and write the rule. Write prose as one line per paragraph — do not hard-wrap (see the `no-hard-wrap` rule). State the rule, then a short "why" so future sessions know its intent.

4. **Regenerate and fan out with the wrapper.** `bash sync-agents.sh` from the repo root. It checks that `sync-agents` is v0.3.7 or newer, rebuilds `AGENTS.md` from `AGENTS.preamble.md` plus the index, then runs `global sync --targets claude` to route `.agents/` into `~/.claude/rules/` and the global `CLAUDE.md`, in that order. Always use the wrapper rather than running `index` or `global sync` by hand: an older build silently strips the preamble body from `AGENTS.md`, and syncing before the index is rebuilt publishes whatever `AGENTS.md` said at that moment. Tracked in iconifyit/agents#11.

## ⛔ Never pass `--force`

`--force` is prohibited in this repo, without exception.

`.agents/{rules,skills,workflows,agents}` are whole-directory symlinks into the visible source folders (ADR-001). `--force` writes *through* those links into the repo itself: it renames real source files aside as `<name>.replaced-by-sync-agents` and leaves self-referential broken symlinks in their place. It applies repo-wide, not to the one path you were thinking about.

This has already happened once — a single `global sync --force` converted five real `skills/*/SKILL.md` files into broken symlinks, recovered only because they were committed.

If a command refuses because a destination already exists, that refusal is correct. Read the conflict, resolve it deliberately, and never reach for the flag that silences it.

## Verify

After step 4, confirm the rule landed: `ls ~/.claude/rules/<rule-name>.md` and `grep -l <rule-name> ~/.claude/CLAUDE.md`. If either is missing, re-run step 4.

## Notes

- The same flow works for skills and workflows — swap `add rule` for `add skill` / `add workflow` (skills need `name` + `description` frontmatter instead of `trigger: always_on`).
- Rules are **global** (all sessions). A project-scoped fact belongs in memory (`/Users/scott/.claude/projects/.../memory/`), not here.
- Claude runs these `sync-agents` commands only when Scott explicitly asks for a rule/skill/workflow; otherwise Claude writes the content and Scott runs sync-agents.
