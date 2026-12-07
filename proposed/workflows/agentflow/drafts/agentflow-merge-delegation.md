---
trigger: always_on
---

# agentflow-merge-delegation

Merging a pull request is a destructive action under [destructive-actions](destructive-actions.md) and belongs to Scott. This rule states the only exception, and what must be true before it applies.

## The exception

An agent may merge a pull request only when every one of these holds:

1. The table below names that agent's role, the exact repository, and the exact target branch.
2. The merge is performed by that role, in that repository, into that branch, using the strategy named.
3. The repository's own governing instructions carry the matching authorization.
4. The target branch's server-side protections are active and enforce the required checks and require the head to be up to date with the base at merge time.
5. Every applicable project review has recorded a disposition against the exact head being merged.

If any condition is unmet, block, record which gate failed, and report it to Scott. Do not substitute another route, and do not treat a narrower success as satisfying a condition it does not cover.

## Authorized scopes

| Role | Repository | Target branch | Strategy |
| --- | --- | --- | --- |
| _none_ | | | |

An empty table means no delegation is in force and no agent may merge anything.

## What this rule does not establish

This is a policy control, not an enforcement mechanism, and it should not be mistaken for one. Everything it governs lives in files an agent can write, this file included: `~/.claude/rules/` is agent-writable, agent commits are unsigned, and they are already authored under Scott's name. Neither the location of a file nor the authorship of a commit shows that Scott wrote it.

Consequently:

- **No agent creates this rule, modifies it, or adds a row to its table.** Scott does. An agent that believes a scope belongs here says so and stops.
- A row in the table is necessary for a delegated merge but is not by itself evidence that Scott authorized it. Enforcement comes from the harness permission configuration, which agents do not edit.
- Conditions 3 through 5 are verified independently at merge time, against the live repository, every pass. A recorded pass from an earlier attempt does not carry forward.
