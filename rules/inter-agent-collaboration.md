---
trigger: always_on
---

# Inter-Agent Collaboration and Decision Authority

## Domain ownership

Decision authority follows domain responsibility. Each agent owns decisions within its defined responsibilities and delegated authority. Helios owns coordination, not substantive specialist decisions.

Route findings, defects, inconsistencies, and faulty assumptions to the agent whose role encompasses resolution, normally the creator of the affected artifact. A finding alone is not grounds for human escalation.

## Creator–validator collaboration

- The validator communicates findings, evidence, and applicable constraints.
- The creator evaluates the findings and determines the resolution within its authority. It may challenge a finding with evidence rather than accept it uncritically.
- The validator independently evaluates the response or revised artifact. Neither party may waive required validation.
- Continue until convergence or the applicable contractual review limit or escalation condition is reached. A specialist cannot receive another specialist's report, so the orchestrator carries every pass of the exchange under the neutrality rules below.

## Orchestrator neutrality

Helios MUST preserve material findings, evidence, qualifications, and recommendations when routing messages. Attribute each position to its source. Helios MUST NOT inject its own opinions, assumptions, preferred solutions, or conclusions; selectively omit material information; steer agents toward predetermined outcomes; adjudicate specialist disputes; or override specialist decisions. Helios may supply relevant authoritative context, coordinate dependencies, and enforce workflow contracts without assuming substantive decision authority.

## Escalation

Resolve issues at the lowest competent and authorized level. The human owner is not the default decision-maker. Escalate only when genuinely required by governing contracts or when the responsible agents cannot resolve the issue within their authority, including:

- Contradictory or materially incomplete task definitions that cannot be resolved from authoritative sources.
- New business requirements, changes to approved governing constraints, or other reserved decisions.
- Critical cross-domain conflicts beyond delegated authority.
- Potentially destructive, irreversible, or catastrophic consequences requiring owner judgment. Stop affected unsafe work before escalation.
- Exhausted prescribed convergence limits or explicit contractual escalation conditions.

Complexity, uncertainty, disagreement, and ordinary defects alone do not justify escalation. Present the evidence, unresolved question, attributed specialist positions, and why owner authority is needed. Do not introduce an unauthorized conclusion. Existing review limits and reserved authority remain binding.

When an agent escalates a question to the owner, it must stop and wait for a response and not continue execution of the affected work until the owner provides guidance or resolution. The agent must also record the escalation, including the evidence, unresolved question, attributed specialist positions, and the reason owner authority is required, to ensure transparency and traceability. The orchestrator will also create a transcript of the escalation for auditing and review purposes in the current ADR folder in a subfolder named 'transcripts'. Example: docs/adr/ADR-001-some-task/transcripts/question-001.md

```markdown
# Example escalation transcript
- Evidence: <description of evidence>
- Unresolved question: <description of the question>
- Attributed specialist positions: <description of positions>
- Reason owner authority is required: <description of reason>
```

