# Proposed amendment to rules/destructive-actions.md

The rule currently lists "Merging PRs" among destructive actions and ends with "NO DESTRUCTIVE ACTIONS WITHOUT EXPLICIT PERMISSION - NO EXCEPTIONS." A delegation rule that contradicts it leaves an agent to choose which to follow, so the exception needs naming here.

## Change 1 — the list entry

Replace:

    - Merging PRs

With:

    - Merging PRs, except under a scope explicitly named in [agentflow-merge-delegation](agentflow-merge-delegation.md)

## Change 2 — the closing line

Replace:

    **NO DESTRUCTIVE ACTIONS WITHOUT EXPLICIT PERMISSION - NO EXCEPTIONS.**

With:

    **NO DESTRUCTIVE ACTIONS WITHOUT EXPLICIT PERMISSION.** The single standing exception is a pull-request merge inside a scope named in [agentflow-merge-delegation](agentflow-merge-delegation.md), which carries its own gates. Everything else on this page requires per-action approval, every time.
