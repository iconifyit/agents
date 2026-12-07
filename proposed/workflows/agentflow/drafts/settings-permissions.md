# Proposed harness permission entries

This is the enforcing control, and it is the piece the rule file cannot provide. Agents do not edit `~/.claude/settings.json`, so a deny recorded here is not something an agent can talk its way past.

Scott applies these. The shape, for a single authorized scope:

```json
{
  "permissions": {
    "deny": [
      "Bash(gh pr merge:*)",
      "Bash(gh api -X PUT repos/*/pulls/*/merge*)",
      "Bash(gh api --method PUT repos/*/pulls/*/merge*)"
    ],
    "allow": [
      "Bash(gh api -X PUT repos/OWNER/REPO/pulls/*/merge*)"
    ]
  }
}
```

Points to settle before applying:

- **Deny breadth.** The deny patterns must cover every spelling of a merge an agent could reach for, including `gh pr merge`, both `-X PUT` and `--method PUT` forms, and the GraphQL mutation. A deny that misses a spelling is not a control.
- **Precedence.** Confirm against the installed Claude Code version that a narrower `allow` overrides a broader `deny`; if deny always wins, the authorized scope needs its own allowance expressed differently rather than as an exception to a deny.
- **Blast radius.** These entries apply to every agent in every session, not only Aegis, so the allowed pattern should name one repository and ideally one branch.
- **Verification.** After applying, confirm a merge outside the allowed scope is actually refused, rather than assuming the pattern matched.

Commit signing is the other technical control available and is currently off. If you enable it with a key an agent cannot use unattended, then a delegation commit signed by you becomes genuinely unforgeable and GitHub reports its verification status, which Aegis could check. That is a larger change than this item needs, so it is noted rather than proposed.
