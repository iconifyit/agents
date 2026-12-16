# CR-001 design: the state-obligation component

**Status:** Proposed, awaiting the owner decisions in §14.
**Answers:** [CR-001](CR-001-state-as-first-class.md) gaps 1–6
**Baseline:** [DESIGN.md](DESIGN.md) §3, [REQUIREMENTS.md](REQUIREMENTS.md) R3/R8/R14, [OBSERVABILITY.md](../../../skills/agentflow/references/OBSERVABILITY.md), [STATE-CONTRACT.md](../../../skills/agentflow/references/STATE-CONTRACT.md), [WORKFLOW.md](../../../skills/agentflow/references/WORKFLOW.md)
**Scope:** Design only. This document changes no adopted file; §13 lists the statements an implementer must change and where.

## 1. What this component owns

One architectural responsibility: **every durable record of what the workflow did is written by the agent that did it, at the moment it did it, in a form a reader can validate and replay.**

Storage already exists. This component owns the obligation and the contract on top of it: who must write, what they must write, when they must write it, what a reader may assume, and what fails when a required record is absent.

It does not own the records themselves. `work-items.json`, `targets/<key>.json` and the lock remain where STATE-CONTRACT.md puts them. It adds no new store and no new process.

## 2. The structural decision: two event classes

STATE-CONTRACT.md:74 already distinguishes two kinds of record — a transition event that carries the next registry revision and is paired with the registry replacement under the lock, and a diagnostic event that may follow without advancing the revision. That distinction is the backbone of this design, promoted from an aside to the organizing rule. Every decision below follows from it.

**Transition event.** A write to durable coordination state: the registry, `targets/<key>.json`, or a pause record. Appended under the registry lock, before the records it describes are replaced, and carrying the complete post-transition image of every record it writes (§4.1). Only an agent that holds the lock can emit one, which means only the Orchestrator and Aegis ever do.

**Observation event.** A first-hand account of an agent's own work that changes no durable record. Appended without the lock, by any dispatched agent, about itself. It never projects into the registry and never advances a revision.

The separation is what makes the rest coherent. One class needs a total order and gets it from the lock it is already inside. The other needs no order at all and therefore needs no mutex. One class is the source of truth for state; the other cannot corrupt state no matter who writes it or when.

```mermaid
%%{init: {'theme':'base','themeVariables':{'fontFamily':'system-ui, sans-serif','primaryColor':'#e3cff3','primaryBorderColor':'#730FC3','primaryTextColor':'#293845','lineColor':'#788896','clusterBkg':'#ffffff','clusterBorder':'#788896','edgeLabelBackground':'#ffffff'}}}%%
flowchart LR
  subgraph W["Writers that hold the registry lock"]
    direction TB
    orch[Orchestrator]:::house
    aegis[Aegis]:::house
  end

  subgraph D["Dispatched agents — no lock, no registry write"]
    direction TB
    codee[Codee A / Codee B]:::house
    rev[Archie / Koala / Tess<br/>only when dispatch carries AgentFlow context]:::house
  end

  lock{{"registry lock<br/>held for one transition"}}:::house
  events[("events.jsonl<br/>authoritative for registry state")]:::house
  items[("work-items.json<br/>projection, rebuildable")]:::house
  targets[("targets/key.json + pause records<br/>authoritative for themselves")]:::house

  orch --> lock
  aegis --> lock
  lock ==>|"1 transition event<br/>full post-image"| events
  lock -->|"2 atomic replace"| items
  lock -->|"2 atomic replace"| targets
  events ==>|"fold by registry_revision<br/>last post-image per item wins"| items
  events -. "roll forward one transition only,\nnever rebuilt from" .-> targets

  codee -.->|"observation event<br/>lock-free single append"| events
  rev -.->|"observation event<br/>lock-free single append"| events

  classDef house fill:#e3cff3,stroke:#730FC3,stroke-width:2px,color:#293845;
```

The solid path is the transition protocol: append the event, then replace each record it names, all inside one lock span. The thick projection edge is decision 4. The dotted appends are the obligation CR-001 found missing, and they are deliberately outside the lock, because nothing an observation says can change what the registry holds.

## 3. Who carries which obligation, and why it has to be that agent

| Agent | May emit | Holds the lock | Reason the boundary falls here |
| --- | --- | --- | --- |
| Orchestrator | Transition + observation | Yes | Owns every engineering transition in WORKFLOW.md's producer table. Has no agent file; its obligation lives in that table. |
| Aegis | Transition + observation | Yes | Owns the integration claim and every transition from `integrating` through `integrated`. |
| Codee | Observation only | No | Owns no state transition. Its handoff is the Orchestrator's input, not a registry write. It can write files, but capability is not authority. |
| Archie, Koala, Tess | Observation only, conditional | No | They run on every PR outside AgentFlow under `objective-review-agent`. An unconditional obligation would break those runs. |

Two facts about the reviewers constrain this and are worth stating because they are easy to get wrong. Archie and Koala are declared `tools: Read, Grep, Glob, Bash` — no `Write`, no `Edit` — so invoking the append wrapper from `Bash` is the only mechanism available to them, which is also the only mechanism this design permits (§10.2). Tess is declared with `Edit` and `Write`, so capability is not what constrains her; §10.2's prohibition on using those tools against the log is, and it binds every writer equally. And WORKFLOW.md:16 has the reviewers read the candidate from an isolated extraction of its revision, which need not be a git checkout, so none of them can resolve the log path themselves.

Therefore: **the Orchestrator supplies the absolute `events.jsonl` path and the full identity set in every dispatch.** A dispatched agent appends to the path it was given, or, when it was given none, appends nothing and behaves exactly as it does today. This makes the obligation conditional without making it unverifiable — the Orchestrator knows whether it supplied the context, so it knows whether a missing event is a miss or a non-AgentFlow run.

Every role writes about itself — four worker and reviewer roles emitting first-hand accounts, across as many concurrent instances as the two engineering slots allow, plus two roles emitting transitions. That is what the owner's "each agent" requires. No agent writes an event on another agent's behalf under that agent's name.

## 4. Decision — `events.jsonl` is authoritative for registry state

`work-items.json` is a projection of the log. The registry is rebuilt by folding transition events that write the registry, in `registry_revision` order, taking the last post-image per item and deriving the file's three top-level fields as §9.2 specifies. The fold is idempotent, so a rebuild is safe to re-run and safe to interrupt.

This inverts OBSERVABILITY.md:13 and it is the one decision here that changes an adopted statement rather than adding to it.

**Why.** The concrete payoff is not purity, it is that a two-write transition stops being ambiguous. Today an interrupted transition leaves a log and a registry that disagree, and STATE-CONTRACT.md:75 sends that to manual reconciliation in both directions. With the log authoritative the two directions become one rule each:

- **Event present, registry behind.** The transition is committed. Roll the registry forward from the log. No human decision, no lost work.
- **Registry ahead of the log.** The log is damaged, because the protocol writes the event first. Stop and have the owner repair it, exactly as STATE-CONTRACT.md:75 already requires. Manual cases do not disappear — §4.2 adds a second, a compare-and-set mismatch on a shared record — but each is now reached by rule rather than by judgment, which is the part that was missing.

**What it costs.** A transition event must carry the full post-image of the record, not STATE-CONTRACT.md:74's "enough detail to reconcile." Lines get larger. That is the price of replay and it is the whole point; an event that needs the previous registry to interpret cannot rebuild one.

**The boundary, stated so nobody over-claims it.** `targets/<key>.json` and `integration-pause.json` are **not** projections and must never be rebuilt from a log. They are clone-wide and span cooperating instances, so no single instance's log contains all the writes, and `registry_revision` establishes no order across instances. They remain authoritative for themselves — a lease table protected by the lock, not derived state. Their transition events are evidence for reconciliation and takeover, which is what STATE-CONTRACT.md:68 requires them for.

So the claim this design makes is narrow and true: **the registry is rebuildable from the log; the clone-wide coordination records are not, and do not need to be.**

### 4.1 A transition that writes two records

That boundary is not sufficient on its own, because one transition can write two different records. WORKFLOW.md's planned→reserved row requires the reservation in `targets/<key>.json` and the item's branch and worktree names in the registry **in the same transition**. STATE-CONTRACT.md:74 specifies the write-ahead protocol for the registry change alone and says nothing about the second file, and STATE-CONTRACT.md:75's restart check compares the registry revision and the last transition event ID, then reconciles reservations against the branch and worktree that physically exist. Neither covers the window between the two atomic replacements.

That window is a real hole. A process that dies after replacing the registry and before replacing the targets file leaves the slot reading as free while the registry believes it is held. The next reservation then raises the live count past the limit of two, violating R3's prohibition on a third active engineering item — and nothing detects it, because each record is individually well-formed.

The rule that closes it, and the reason it does not weaken §4's boundary:

- A transition event carries the post-image of **every** record it writes, naming each one.
- On restart, compare the live copy of each record the last transition event names against that event's post-image, and roll forward any record that is behind. This extends STATE-CONTRACT.md:75's comparison from the registry revision to every record the event names.
- Perform the replacements in a fixed order, registry last, so a partial transition is always detectable as "a named record is behind" rather than as a registry that has moved past records nobody can account for.

`targets/<key>.json` therefore stays non-reconstructible from any single instance's log — that boundary is unchanged — while being **repairable forward by exactly one transition** from the event that was about to write it. The two statements are consistent because they answer different questions: a log cannot tell you the full contents of a clone-wide lease table, but the last event that wrote it can tell you the one change that may be missing from it.

The same window exists wherever a transition touches two records, so the rule is stated once and applies to all of them: the reservation at planned→reserved, the slot release after durable admission, the claim lifecycle, and a pause record written alongside an item's `blocked` transition.

### 4.2 Rolling forward a record a sibling instance may have changed

A blind roll-forward is safe for `work-items.json`, which only its own instance writes. It is **not** safe for `targets/<key>.json`, which cooperating instances share, and this is a blocking defect in the §4.1 rule as first stated.

The sequence: instance A crashes mid-transition, after writing the reservation to the target and before replacing its registry. Its lock is cleared. Instance B then reserves the other slot legitimately. A restarts, finds a record named in its last transition event, and writes that event's post-image over the live file — discarding B's reservation. The live count now reads one while two items are active, and the next reservation makes three, breaking R3's prohibition on a third active engineering item.

STATE-CONTRACT.md:76 does not close this. It requires the owner to confirm the prior writer inactive and reconcile its last operation **before permitting another integration pass** — integration only. Nothing gates a sibling engineering reservation against an unreconciled crash, so the window is open.

**The roll-forward of a shared record is a compare-and-set, not a write.** The transition event records what it read for that record, and the roll-forward applies the post-image only while nothing has intervened. The procedure is below.

**A mismatch blocks that record's roll-forward and nothing else.** The registry is written by one instance only, so its roll-forward is never contended and proceeds regardless. Scoping the failure to the record keeps the common case automatic: A writes its reservation, crashes, B legitimately reserves the other slot, A restarts. A's contribution is already present in the shared record, B's addition is correct, and the right action is to leave the shared record alone and roll A's registry forward. Escalating the whole repair there would park a recoverable item on the owner for a condition the design anticipates.

What goes to the owner under STATE-CONTRACT.md:75 is narrower: a mismatch where the shared record does **not** contain this transition's own contribution, because then it is genuinely unclear whether the contribution was lost or deliberately removed.

**Both clone-wide records are in scope, not just the targets file.** `integration-pause.json` carries the identical hazard: STATE-CONTRACT.md:3 makes it a cross-instance record and STATE-CONTRACT.md:54 lets any instance write it, and §4.1's roll-forward explicitly reaches a pause record. Run the same sequence against it and the direction of the damage is worse — A dies after appending `pause.cleared`, B writes a live target pause, A restarts and blind-writes its post-image, **erasing B's pause**. Integration resumes while the owner intended it stopped, and STATE-CONTRACT.md:44 makes a coordinated pause the mechanism for revoking merge delegation mid-merge. So the compare-and-set applies to every clone-wide record the roll-forward can reach.

**The roll-forward decides by three ordered tests, and the order is what makes them total.** A shared record can be absent as well as present — §9.3 removes a pause record when cleared, and STATE-CONTRACT.md:60 creates `targets/<key>.json` only on first reservation — so "the revision still matches" is not by itself a decision procedure. Each transition event therefore records, per shared record, **what it read**: a revision, or `null` meaning the record did not exist at read time. The roll-forward then applies, in this order:

1. **Live state already equals the post-image** — the write landed. Do nothing. This makes the roll-forward idempotent and safe to repeat. Equality here is equality of the canonically serialized record as §9.2 defines it; without that definition the test has no meaning for two JSON objects, so it is load-bearing for this procedure and not only for contract 1.
2. **Otherwise, live state still equals what the event read** — nothing has intervened. Apply the post-image.
3. **Otherwise** — something wrote since this transition read. Reconcile; never overwrite.

**Step 1 compares the record, not its revision number.** Where absence was read, a revision check alone is wrong: STATE-CONTRACT.md:60 has the file created on first reservation, so two instances racing to create it would each mint the same first revision, and comparing revisions would let a sibling's file pass as this transition's own write. Step 1 holds only when the live record *is* the post-image.

**The order is load-bearing, not stylistic.** Testing "does the live state match what was read" first would misfire on a completed `pause.cleared`: the event read a pause at revision R, the delete landed, and the live record is now absent — which matches the post-image but not what was read, so a read-first rule would escalate a transition that had already succeeded. Step 1 catches it. Equally, testing only the post-image would never detect a sibling's intervening write. Both tests are needed.

**The precise claim is that this order is correct without assuming the post-image differs from what was read.** The reverse order is outcome-equivalent only while that assumption holds, and it does not always hold: `recovery.reconciled` is specified as leaving the registry "unchanged, or corrected" (§8), so a transition may name a record it does not alter, and an idempotent re-apply on a shared record is the same shape. There, post-image equals what was read, step 1 correctly reports that nothing is needed, and a read-first rule would instead apply. That apply is not a harmless rewrite: it bumps the shared record's revision, which invalidates the `read_states` a concurrent sibling has already recorded and manufactures a reconciliation out of nothing.

**What the enumeration establishes, stated precisely.** The procedure is total by construction, since step 3 is an unconditional else — so totality is not what the table below demonstrates and it would be an empty claim. What the rows buy is the stronger and non-automatic property: that no state resolves to the *wrong* step. Enumerating what the post-image expects against what is live:

| Post-image expects | Live state | Step | Disposition |
| --- | --- | --- | --- |
| absence | absent | 1 | do nothing |
| absence | present at the revision read | 2 | apply, deleting the record |
| absence | present at any other revision | 3 | reconcile |
| a record | that record | 1 | do nothing |
| a record | absent, and absence was read | 2 | apply |
| a record | absent, and a revision was read | 3 | reconcile |
| a record | present at the revision read | 2 | apply |
| a record | present, absence was read — including at the same first revision | 3 | reconcile |
| a record | present at any other revision | 3 | reconcile |

Two rows deserve naming because each is a defect this rule exists to prevent.

**The first-reservation race.** A reads `targets/<key>.json` as absent, appends, and crashes before writing it. Its lock is cleared, and sibling B performs *its* own first reservation, creating the file with B's row. A restarts and finds a record present where it read absence. Step 2 fails, so step 3 reconciles. Without the record of what was read, A has no revision to compare, falls through a revision-based test, and an implementation that resolves the fall-through as an apply overwrites the file with its single-row post-image — losing B's lease and under-counting the cap. That is the original §4.2 defect resurfacing in precisely the case that "apply" opens up.

**A record absent where a revision was read** cannot happen under the baseline, since nothing in STATE-CONTRACT.md or WORKFLOW.md deletes either shared record. It reconciles rather than applying, because if it does occur, something has acted outside the design's assumptions and applying a post-image would resurrect rows that may have been legitimately released.

**Why "apply" at step 2 is safe where the record is absent, and why it is necessary.** For `integration-pause.json` the case is ambiguous — the write never landed, or a sibling cleared the pause — and the tie goes to safety: re-creating a cleared pause costs an owner one clearing action, while failing to create an intended one leaves a target open to integration, and WORKFLOW.md:36 makes that pause the mechanism which stops integration after a post-merge failure. For `targets/<key>.json` there is no ambiguity: STATE-CONTRACT.md:60 creates it on first reservation and nothing deletes it, so an absent file has never existed, no sibling row is at risk, and a one-row post-image cannot breach a cap of two.

Necessary, because declining would leave an unresolvable state once §4.2's registry rule is taken into account. A targets write that never landed implies the registry write never landed either, under §4.1's registry-last ordering — so on its own, declining would leave nothing inconsistent. But the registry rolls forward unconditionally, being single-writer, and declining on the shared record while proceeding on the registry produces a registry holding a reservation and slot token against a file that does not exist. The baseline describes no way to resolve that. Applying instead lands in a state it already handles: STATE-CONTRACT.md:64 counts rows left by invocations that have ended, and STATE-CONTRACT.md:68 requires reconciling ownership before any takeover.

**The cap belongs to step 3, not step 2.** Adding a row to a file that already exists is an intervening-write case, which reconciles — that is where re-adding a row a sibling legitimately removed could put three items in flight against R3's limit of two. Attaching the cap argument to an absent record would argue from a row-level case against a test that fires on a whole missing file.

An instance pause is outside all of this: STATE-CONTRACT.md:32 keeps it in the registry, which one instance writes, so it rolls forward with the registry and never reaches these tests.

For the pause record this changes the stated cause rather than the safety outcome: the crash there belongs to an integration pass, and STATE-CONTRACT.md:76 already requires owner confirmation before another is permitted — the same gate that, as §4.2 notes, does not extend to engineering reservations.

This requires a `revision` on `targets/<key>.json` and on `integration-pause.json`, which STATE-CONTRACT.md:62 and :54 do not currently define. That is a change to the record, and it is the smallest one available: optimistic concurrency on a revision number is the mechanism the registry already uses, so this reuses the established pattern rather than introducing a second one. The alternative — carrying a full pre-image of the shared record in every transition event and comparing it field by field — costs more and detects the same condition less precisely.

## 5. Decision — the lock stays for transitions and goes for observations

CR-001 change 5 proposed dropping the lock for appends generally, ordered by timestamp and `event_id`. That is wrong as written, and the reason matters: a transition event is the write-ahead record of a registry transition. If two writers could append it without the lock, both could claim revision N+1, and the gapless order that decision 4's replay depends on would not exist. Transition appends are inside the lock already — STATE-CONTRACT.md:72 holds it across read, append, replace, release — so keeping them there costs nothing and buys the total order.

What is dropped is the lock on **observation** appends only. Four or more agents appending a line each on every boundary have no reason to serialize against each other or against a transition, and OBSERVABILITY.md:3 as written makes them do both. The change therefore reconciles OBSERVABILITY.md:3 with STATE-CONTRACT.md:72 rather than contradicting either.

**The ordering consumers actually need**, which is less than it first appears:

| Consumer | Order required | Source |
| --- | --- | --- |
| Registry projection | Total, gapless, per instance | `registry_revision` on registry transitions |
| Coordination records | Serialized writes | The lock; read the record, not the log |
| "Which two worktrees are active" | None | Each instance's own registry. The targets record holds the owning instance (STATE-CONTRACT.md:62), not the worktree (STATE-CONTRACT.md:50), so this is a read of each sibling registry rather than of one projection |
| Observations | Deterministic replay only | File position, or `(timestamp, event_id)` for a merged view |
| Across instances | None | Cross-instance coordination goes through the lock and the targets file, never through log order |

**One cross-instance log read the table does not cover, because it is resolution rather than order.** A claim takeover must establish whether the prior pass already called GitHub (STATE-CONTRACT.md:68, :76). The route is the sibling registry's merge intent event ID (STATE-CONTRACT.md:52) to that event's `details`, because §9.3 deliberately keeps the intent's content out of the registry. That is a lookup of one named event in one named sibling log, which needs no order between instances — but it does require that a sibling's log be readable and that `merge.intended` be findable by ID, so the takeover path depends on both.

No question at OBSERVABILITY.md:11 needs more than this. "Which agent owns each item" and "which merges were verified" are registry questions answered by the projection. "Which PR and revisions each reviewer covered" is answered by `review.completed` records keyed on item and SHA, where relative order is irrelevant.

Lock-free appending has two prerequisites CR-001 does not mention, and both are load-bearing rather than incidental. `event_id` cannot be a sequence like `e-001`, because allocating one requires reading the log, which requires the lock it is meant to avoid. And the append must be one write of one complete line. §7 specifies both.

## 6. Decision — enforce at the writer and at the reader, and gate on one thing only

CR-001 change 6 proposes refusing to advance an item whose required events are absent, and asks the owner to accept the stall that creates. The narrowing below rests on necessity: one gate is enough to make R7 checkable, so further blocking gates would be unearned. The §4 argument establishes something narrower than a verdict on the idea — CR-001's rule as written had no defined recovery, which is why it is not adopted in that form. So the enforcement is split three ways, each with a stated recovery, and the blocking gate is narrowed to the one place where the missing record is itself the evidence the workflow requires.

**1. Append-time self-validation, at the writer.** Before appending, the writer checks its record against its vocabulary row: known event, every envelope field present, every required field non-null, `registry_revision` exactly prior plus one, `workflow_id` matching the directory. A failure aborts the transition, because STATE-CONTRACT.md:74 already requires a successful audit write before the next operation. *New failure mode:* a writer defect stalls its own item. It is deterministic, local to the writer, and surfaces at the point of the bug rather than three stages later. *Recovery:* fix the writer. The registry has not moved, and the rejecting writer **releases the lock before failing**, so tier 1's claim to be local to the writer holds rather than converting a bad record into a held lock. STATE-CONTRACT.md:72 and :76 already govern release; this states which path takes it.

**2. One blocking gate: `item.queued` must establish review coverage of the final head.** The transition into `queued` must account for the final PR head in one of exactly three forms, and cannot advance without one:

- **At the head.** A `review.completed` whose `reviewed_sha` equals the final head, cited by `event_id`.
- **`rechecked`.** For a delta a reviewer rechecked, the `event_id` of that reviewer's `review.completed` on the delta, plus the delta's SHA range. This is the Tess path, where Archie's recheck produces exactly such an event, so the covering disposition is a citation rather than an assertion.
- **`no_recheck_required`.** For a delta that no reviewer rechecks, the delta's SHA range, the basis for judging it neither unrelated nor substantive, and the Orchestrator as the deciding authority.

**The forms compose, and the composition is the gate.** One or more of them, taken together, must account for every revision between each required reviewer's cited disposition and the final PR head, with no unaccounted span. A `rechecked` citation must resolve to a `review.completed` whose `reviewed_sha` lies in the range it names. An unaccounted span is a refusal, exactly as an absent citation is. Without this, "one of three forms" reads as choose-one, and a head carrying two deltas — one cited, one simply unmentioned — would satisfy the gate while leaving the head uncovered. The span is decidable from the record, which is what makes it the gate's business.

**What this gate does not check, and where that is checked instead.** Whether the Orchestrator judged a delta correctly is not decidable here: the deciding authority is the agent writing the record, so the gate verifies the form's completeness, not the judgment's correctness. A misjudged delta is well-formed at this gate by construction and is caught downstream, where the adopted rules already put it — WORKFLOW.md:33 has Aegis re-verify the final reviewed scope and unresolved review requirements against GitHub before integrating, and WORKFLOW.md:18 keeps GitHub's required approvals and checks as a merge gate. The third form's safety rests on attribution plus those later gates, not on `item.queued` second-guessing a judgment it cannot evaluate.

**The required-reviewer set the gate quantifies over**, since "each required reviewer" is otherwise undefined and the gate cannot be implemented without it. From R5, R6 and WORKFLOW.md:18: Archie and Koala are always required, in that order. Tess is required only when `.agent-review` contains a case-insensitive `[Tess]` section. Archie's delta recheck is required only when Tess updated documentation. A reviewer that is not required for an item does not appear in the accounting, and `omitted_stages` records why — which is the other half of what WORKFLOW.md:18 asks to be recorded.

**Tess's disposition is not a review disposition, and the contract must not pretend otherwise.** Archie and Koala return a conformance or correctness verdict on a revision. Tess returns one of `NO CHANGE`, `UPDATED`, `DISCREPANCY` or `BLOCKED` — a statement about documentation, not about the candidate. So `review.completed`'s `disposition` is drawn from the role's own vocabulary rather than one shared set, and `reviewed_sha` for Tess is the revision she examined. `DISCREPANCY` and `BLOCKED` are not coverage and cannot satisfy the gate; WORKFLOW.md:18 requires them resolved before admission, so they route to `item.blocked` rather than into a `coverage_basis`.

**Why the third form exists, and why it is not the fabrication this section forbids.** WORKFLOW.md:18 sends only "unrelated or substantive" changes back to the responsible reviewers. A related, non-substantive delta — a rebase onto a moved base, a lint fixup before queueing — is therefore covered by the Orchestrator's own judgment and by no reviewer disposition at all. A gate that demanded a reviewer disposition for it would be unsatisfiable on a path the adopted workflow sanctions, which is B1's failure mode in a smaller form. Recording the Orchestrator's own decision is its own first-hand record under trigger 2; asserting a disposition on another agent's behalf is what §3 prohibits, and the discriminated form keeps the two apart instead of letting prose blur them.

**The gate tests coverage, not SHA equality, and the distinction is load-bearing.** R7 requires recording "why any later delta remains covered," which is coverage by justification. WORKFLOW.md:18 is more specific: Tess commits after Archie and Koala converge, and **only Archie** rechecks her delta. On any item where Tess runs, Koala's `reviewed_sha` therefore cannot equal the final head. A gate demanding SHA equality would refuse `item.queued` on that path, send the recovery route to re-dispatch Koala over a documentation commit, consume the review budget in RECOVERY.md:8, and block on exhaustion — stranding the compliant path, which is the outcome this section opens by disqualifying.

*Recovery, bounded and defined:* where a required reviewer has neither form of coverage, the Orchestrator appends `obligation.missed` naming the agent and the absent event, and re-dispatches that reviewer within the review budget in RECOVERY.md:8. On exhaustion that path terminates where RECOVERY.md:8 and R13 send it — block and escalate to a named owner with the smallest decision needed — so it ends in an owner decision rather than a loop. What the Orchestrator must never do is write a `review.completed` under the reviewer's name, because a fabricated first-hand record is worse than a missing one.

**3. Read-time validation, at every reader.** No daemon validates this log; rejection can only happen when something reads it. The projection and every gate read therefore validate as they go, and an unknown `event`, an unrecognized `schema_version`, a missing envelope field, a `registry_revision` gap, or a `workflow_id` mismatch stops the reader and flags the instance for reconciliation under STATE-CONTRACT.md:75. **A reader never silently skips a record it cannot interpret.** Skipping an unreadable transition produces a registry that looks valid and is wrong, which is the one outcome this component exists to prevent.

**There is no exception, including for a torn final line.** STATE-CONTRACT.md:75 puts a partial line and invalid JSON in the same class as a missing transition: each "requires reconciliation before any new merge," and a corrupt line goes to explicit owner repair. A crash during the wrapper's single write can leave a torn final line, so the condition is reachable — but the baseline's response to it is reconciliation, not tolerance, and contract 3 tests that. What §4's registry-ahead check adds is the ability to say *which* reconciliation applies: a torn final line with the registry already behind is a roll-forward, while a torn line with the registry ahead is the owner-repair case.

**An unrecognized `schema_version` stops the reader for the same reason an unknown `event` does.** Every writer on this deployment runs from one release on one machine (§10.3), so a mixed-version log is not a rolling-upgrade condition to tolerate but a sign that something is wrong. A vocabulary or schema change is therefore a coordinated change across the writers and the readers, not an increment one writer makes alone.

**A writer that cannot append is a denied permission, not a missing event.** RECOVERY.md:10 routes "missing authority, denied permission, exhausted budget or unresolved gate" to block the item and report the exact failed gate, and explicitly forbids substituting another route. So a dispatched agent that holds the log path and cannot write — no execute permission, the wrapper absent from its environment, a read-only mount — does not go to the re-dispatch path above, because re-dispatching a deterministic environment failure is that forbidden substitution and it would spend Archie and Koala passes on a condition no further attempt can change. The agent reports the failure, and the Orchestrator records `obligation.missed` with `response: capability_failure` and routes it to RECOVERY.md:10's gate.

This is why `work.started` matters more than it appears: it is the earliest point at which an agent can demonstrate the wrapper works in its environment, so a capability failure surfaces before any work is done rather than after.

**What is deliberately not enforced.** An absent `work.progress` blocks nothing. The dispatcher records `obligation.missed` and the item proceeds. Blocking real work on a missing audit line buys no safety, and the pilot needs the miss *rate* as evidence — a blocking gate would suppress the runs that produce that evidence.

This narrows CR-001's decision 2 for the owner: he is being asked to accept one blocking gate, on review citation, with a bounded recovery, rather than a general refuse-to-advance rule.

## 7. Decision — the mandatory trigger, and what the pilot must observe before any cadence

**Three triggers, which §8's table is the enumeration of.** An append is mandatory on:

1. **Every write to durable coordination state** — appended before the record is replaced, inside the lock.
2. **Every decision another agent or the owner would otherwise have to infer** — the selection basis, each deferral and its reason, a failed gate, merge intent before the external call, a pause, a takeover, a reconciliation.
3. **Every dispatched agent's own boundaries** — `work.started` once its assignment is confirmed, and exactly one of `work.finished`, `work.blocked` or `review.completed` before it returns.

**Not fixed: the cadence between the boundaries in trigger 3.** The owner left this open pending the pilot and it should stay open, because one fact bounds what a cadence could ever be worth. STATE-CONTRACT.md:68 states that an expired timer alone cannot establish that a reservation or claim owner is inactive. A heartbeat therefore can never feed a takeover decision. It can only serve human-readable status and failure localization, and whether it is worth its cost is an empirical question about how long the gaps actually are.

**What the pilot must observe**, per item and per stage:

- **(a)** The longest interval between consecutive events while an item is `implementing` and while it is `reviewing`.
- **(b)** After a deliberate restart mid-stage, which of the OBSERVABILITY.md:11 questions could not be answered, and whether a gap between events was the cause.
- **(c)** The `obligation.missed` count, by agent and by event.
- **(d)** Log growth in lines and bytes per item.

**Fix a cadence only if (b) fails because of a gap.** Choose the interval from (a)'s observed distribution rather than guessing one, and size it against (d).

**One interpretation this rule cannot settle, which belongs to the owner.** The requirement says state must be updated "on an ongoing basis," with frequency determined by experiment. Trigger 3's boundaries satisfy "each agent writes about itself," and §10.2's wrapper makes a periodic `work.progress` nearly free because the single write path already exists. What the boundaries do **not** establish is that an agent is still alive between them, and R14's "Scott must be able to tell what is running" is about exactly that. Reading "frequency to be determined" as "possibly no cadence at all" is therefore an interpretation of the requirement rather than a finding from it, and it is the owner's to make. The decision procedure above stands either way; what the owner settles is whether an empty result retires the question or leaves a minimum cadence required.

**A constraint on how any cadence may be used.** The absence of an observation is never evidence that an agent is inactive. STATE-CONTRACT.md:68 is explicit that an expired timer alone cannot establish that a reservation or claim owner is inactive, and §4 names events as takeover evidence — so a gap in the log is a prompt to reconcile, never itself the reconciliation.

## 8. The closed event vocabulary

Derived from the occurrences OBSERVABILITY.md:9 already requires recording, so the set is traceable rather than invented. The derivation column names the clause each event comes from; the worker-boundary events at the end have no clause because today no worker writes anything, which is the gap the owner's requirement adds.

**Transition events** — written under the lock, before the records they describe are replaced.

| `event` | Writes | State change | Owner | Derived from |
| --- | --- | --- | --- | --- |
| `item.planned` | registry | new → planned | Orchestrator | stage transitions |
| `item.reserved` | target, registry | planned → reserved | Orchestrator | stage transitions; slot reservations |
| `item.implementing` | registry | reserved → implementing; reviewing → implementing on remediation | Orchestrator | stage transitions |
| `item.reviewing` | registry | implementing → reviewing | Orchestrator | stage transitions |
| `review.recorded` | registry | reviewing → reviewing | Orchestrator | review outcomes — the registry's only writer for `reviews` and `independent_verification_evidence` |
| `item.queued` | registry | reviewing → queued | Orchestrator | stage transitions; enqueue |
| `slot.released` | target | none | Orchestrator | slot releases |
| `slot.taken_over` | target | none | Orchestrator | ownership changes |
| `claim.acquired` | target | none | Aegis | integration claims |
| `claim.released` | target | none | Aegis | claim release |
| `claim.taken_over` | target | none | Aegis | claim takeover |
| `item.integrating` | registry | queued → integrating | Aegis | stage transitions; selection decisions |
| `merge.intended` | registry | integrating → integrating | Aegis | merge intent |
| `item.merged` | registry | integrating → merged | Aegis | merge result; the separate `merged` outcome |
| `item.integrated` | registry | merged → integrated | Aegis | the separate `integrated` outcome; post-merge validation |
| `item.blocked` | registry | any → blocked | Orchestrator or Aegis | blocks; escalations |
| `item.resumed` | registry | blocked → recorded resume stage | Orchestrator or Aegis | recovery |
| `item.closed` | registry | any → closed | Orchestrator | stage transitions — **`closed` is a new state this design introduces; it appears nowhere in STATE-CONTRACT.md** (§13) |
| `pause.started` | registry or pause | instance or target pause | Orchestrator or Aegis | pauses |
| `pause.cleared` | registry or pause | pause lifted | Orchestrator or Aegis | who cleared them |
| `recovery.reconciled` | registry, target or pause — whichever the reconciliation corrects, named in `records` | unchanged, or corrected | whoever reconciles | recovery |

**Observation events** — lock-free, change no durable record, never project.

| `event` | Owner | Derived from |
| --- | --- | --- |
| `review.completed` | Archie, Koala, Tess | review outcomes |
| `item.deferred` | Aegis | deferral reasons |
| `gate.failed` | Orchestrator or Aegis | gates |
| `obligation.missed` | Orchestrator or Aegis | enforcement (§6) |
| `work.started` | Codee, and reviewers under AgentFlow dispatch | worker boundary |
| `work.progress` | any dispatched agent | worker boundary; trigger-defined, cadence open (§7) |
| `work.finished` | Codee | worker boundary |
| `work.blocked` | any dispatched agent | worker boundary |

**Two occurrences deliberately get no event of their own.** *Retries* ride the `attempt` field on the transition that re-enters the stage, together with that transition's reason — a separate retry event would record the same fact twice and give a projection two places to disagree. *Escalations* ride `item.blocked` with its `decision_needed` field, because under R1 and RECOVERY.md:10 an escalation that does not stop the work is not an escalation; it stops the item, and a stopped item is blocked.

**Why `review.recorded` is a transition and not a duplicate of `review.completed`.** STATE-CONTRACT.md:50 records `verification_evidence` and `independent_verification_evidence` "as review proceeds," and STATE-CONTRACT.md:52 records `reviews` with each role, disposition and reviewed SHA. Those are registry fields, and a registry field can only be written by a transition event — §2 makes observations unable to project. The only registry transitions otherwise in the review window are `item.reviewing`, which happens before any review, and `item.queued`, which happens after all of them. Without this event those adopted fields have no writer at all: they would be unreachable, and contract 1's replay equality would be false the moment a live implementation populated them.

It is also the narrower of two available readings. Carrying the dispositions only at `item.queued` would leave the registry blank through the entire review phase, so a crash mid-review would project `reviewing` with no record of which reviewers had passed — which is one of the five questions OBSERVABILITY.md:11 requires answering after a restart. Recording each disposition as it arrives answers it from the projection rather than only from the log.

It does not breach §3's rule against writing under another agent's name. `review.completed` stays the reviewer's own first-hand record; `review.recorded` is the Orchestrator's record of receiving it, and it cites the reviewer's `event_id` rather than restating a disposition as its own.

**The post-merge-failure composition, named because it is the largest transition in the design and every other example is smaller.** WORKFLOW.md:36 requires a failed post-merge check to keep the item `merged`, pause further integration on that target, and hold every dependent blocked. That is one transition writing three kinds of record across two files: the target pause, the item left at `merged` with its failure evidence, and a `blocked` entry per dependent. It is `pause.started` with `records` naming both the pause record and the registry, carrying a post-image per affected item, accompanied by a `gate.failed` observation naming the check. §4.1's fixed replacement order and §4.2's compare-and-set both apply, and this is the case that exercises them hardest.

**The sibling-instance check has no field, and it needs one.** STATE-CONTRACT.md:54 requires checking other instances before queueing a PR or claiming it, and WORKFLOW.md:31 requires checking siblings for unresolved integration on the same target. Neither check leaves a record under the vocabulary as otherwise specified, so nothing establishes that it happened. `item.queued` and `claim.acquired` therefore carry `sibling_check` — the instances examined and what each held for the PR or target. OPEN-ITEMS.md §9 records a real incident at exactly this seam, where sibling registries held items as `implementing` against PRs the live instance had queued, so the absence of this record is not hypothetical.

**Unknown values are not accepted.** A reader meeting an `event` outside this table stops and flags the instance for reconciliation under §6 tier 3. Extending the vocabulary is a change to this table and to `schema_version`, not something a writer does unilaterally.

## 9. The record contract

### 9.1 Envelope, on every record

| Field | Type | Nullable |
| --- | --- | --- |
| `schema_version` | integer | no |
| `timestamp` | RFC 3339 UTC, millisecond precision | no |
| `event_id` | ULID | no |
| `workflow_id` | string, equal to the instance directory name | no |
| `execution_id` | string | no |
| `agent` | string, the writing agent | no |
| `event` | a value from §8 | no |
| `work_item_id` | string | yes — only for a target-scoped pause and for `claim.acquired` before selection |
| `workstream_id` | string | yes — until assigned |
| `stage` | string | yes — before the item has a stage |
| `attempt` | integer | yes |
| `outcome` | string | yes |
| `duration_ms` | integer | yes |
| `details` | object, possibly empty | no |

**The presence rule, which is the part OBSERVABILITY.md:9 cannot currently express.** Every envelope field is *present* on every record; an unavailable *value* is an explicit `null`. A field the event's row requires is present and non-null. A field that is simply missing is a malformed record, not an unavailable value.

The distinction is the whole point: today "use null for unavailable IDs" leaves a forgotten field and a genuinely unknown value looking identical, so no reader can tell a writer defect from a value that does not exist yet. With the rule, §6 tier 1 and tier 3 both have something to check.

### 9.2 Transition events add

| Field | Type | Contract |
| --- | --- | --- |
| `records` | array of `registry` \| `target` \| `pause` | Every record this transition writes, in replacement order, registry last (§4.1) |
| `read_states` | object keyed by shared record name | What the transition read for each shared record: its `revision`, or `null` meaning the record did not exist at read time. §4.2's three tests are undecidable without it |
| `post_images` | object keyed by record name | The post-transition image at that record's **write granularity**, defined below — not the whole file for the registry |
| `prior_state`, `next_state` | string | Required when `records` includes `registry`; equal when the record changes without a state change |
| `registry_revision` | integer | Required when `records` includes `registry`; exactly the prior revision plus one. `null` otherwise — a `slot.*`, `claim.*` or target pause transition writes no registry change, so **the gaplessness check in §6 tier 3 is defined over registry-writing events only** |

**Write granularity, because the registry and the small records differ.** `work-items.json` holds every item, so "the complete image of the record" would mean carrying the entire registry in every event — O(items) bytes per append, and a fold that cannot be expressed per item. The granularity is therefore stated per record:

| Record | Post-image granularity |
| --- | --- |
| `registry` | The affected **item's** entry, complete. Plus the instance-level `paused` value when a pause event writes it. |
| `target`, `pause` | The complete record. Both are small and whole-record scoped, and a sibling instance may hold concurrent state in them, so a partial image would not support §4.2's compare-and-set. |

**Canonical serialization, which both contract 1 and §4.2's step 1 compare against, is defined here so each comparison is runnable:** UTF-8, object keys sorted lexicographically at every depth, no insignificant whitespace, integers emitted without a decimal point, and no trailing newline inside the value. A rebuild equals the live registry when their canonical forms are byte-identical. Without this the comparison would fail on key order alone.

The registry's three remaining top-level fields are derived rather than carried: `revision` is the event's `registry_revision`, `last_transition_event_id` is the event's own `event_id`, and `paused` comes from the most recent pause event. A per-item image plus those three reconstructs the file exactly, which is what contract 1 asserts.

### 9.3 Required `details` keys

**The rule that decides what belongs here: `details` carries only what no post-image holds.** A transition event already carries the complete post-transition image of every record it writes, and STATE-CONTRACT.md:48–52 puts most of an item's identity in the registry entry — `architecture_ref`, `acceptance_criteria`, `write_scope`, `depends_on`, `slot`, `branch`, `worktree`, `base_sha`, `candidate_sha`, `pr`, `queued_at`, `merge_sha`, the blocker's reason, owner and resume stage, and the evidence references. Restating any of those in `details` would create two places that can disagree about one fact, which is the same objection that denies retries an event of their own (§8).

So `details` holds the *decision* and the *cross-reference* — what the post-image cannot say because it is not part of the record's state.

| `event` | Required in `details` | Why it is not in a post-image |
| --- | --- | --- |
| `item.planned` | `approval_ref` | The authorization the item derives from, not a field of the item |
| `item.reserved` | — | Everything required is in the registry and target post-images |
| `item.implementing` | `dispatch_owner`, `log_path_supplied`; `reason` on a remediation re-entry | Who was dispatched, and why the stage was re-entered. `log_path_supplied` records that the dispatch carried the log path, without which pilot observable (c) cannot tell reviewer non-compliance from dispatcher omission — the distinction the observable exists to measure |
| `item.reviewing` | — | Candidate, plan and evidence are registry fields |
| `review.recorded` | `review_event_id` | Cites the reviewer's own first-hand `review.completed`. The disposition, reviewed SHA and evidence land in the item's `reviews` entry in the post-image, so they are not restated here |
| `item.queued` | `review_event_ids`, `coverage_basis`, `omitted_stages` | `review_event_ids` cites each `review.completed` at the final head. `coverage_basis` accounts for any delta not covered that way, as a discriminated form rather than free text — `rechecked` with the reviewer's `event_id` on the delta and its SHA range, or `no_recheck_required` with the SHA range, the basis for judging the delta neither unrelated nor substantive, and the Orchestrator as deciding authority (§6). `omitted_stages` records why a conditional stage was skipped, which WORKFLOW.md:18 requires and no other event holds |
| `slot.released`, `slot.taken_over` | `prior_owner`; `reconciliation_evidence` for a takeover | The displaced owner is absent from the post-image by construction |
| `claim.acquired` | — | The claim record is the post-image |
| `claim.released`, `claim.taken_over` | `prior_owner`; `reconciliation_evidence` for a takeover | As above |
| `item.integrating` | `selection_basis` | Why this candidate and not an earlier one |
| `merge.intended` | `pr`, `head_sha`, `base_sha`, `authorization_ref`, `merge_strategy` | The registry holds only this event's ID; the intent's content lives here |
| `item.merged` | — | `merge_sha` and the intent event ID are registry fields |
| `item.integrated` | `post_merge_checks`, `observed_target_sha` | The commands actually run and the revision they ran against |
| `item.blocked` | `decision_needed`, `evidence` | The smallest decision that unblocks it, which is not item state |
| `item.resumed` | `blocker_resolution_evidence` | The resume stage is `next_state`; the evidence is not a field |
| `item.closed` | `authority_ref` | The project authority that closed it |
| `pause.started` | `scope` (`instance` \| `target`), `reason`, `owner`, `evidence`; `originating_instance`, `repository`, `base_branch` for a target pause | A pause record can be removed when cleared, so the log must stand alone |
| `pause.cleared` | `cleared_by`, `evidence` | As above |
| `recovery.reconciled` | `discrepancy`, `resolution`, `evidence` | What disagreed and how it was resolved |

**The roll-forward is itself a write, so it is itself a transition.** §4.1 and §4.2 replace a durable record, which trigger 1 makes an append-before-replace. That append is a `recovery.reconciled` event naming in `records` every record the roll-forward touched, so a reader can never find a durable record changed by a step the log does not contain.
| `review.completed` | `role`, `disposition`, `reviewed_sha`, `evidence` | Observation; there is no post-image. `disposition` is drawn from the role's own vocabulary — a conformance or correctness verdict for Archie and Koala, one of Tess's four statuses for Tess (§6) |
| `item.deferred` | `reason`, `candidate_item_id` | Observation |
| `gate.failed` | `gate`, `evidence`, `next_owner` | Observation |
| `obligation.missed` | `missing_event`, `missing_agent`, `response` (`redispatched` \| `recorded_only` \| `capability_failure` \| `budget_exhausted`) | Observation. `capability_failure` covers an agent that held the log path and could not write; `budget_exhausted` is the terminal value that hands the item to RECOVERY.md:8's block-and-escalate |
| `work.started` | `assignment_confirmed` (item, branch, worktree, base revision) | Observation; the worker's own confirmation, distinct from the Orchestrator's claim |
| `work.progress` | `activity` | Observation |
| `work.finished` | `candidate_sha`, `test_plan_ref`, `evidence`, `disposition` | Observation; first-hand, before the Orchestrator records `item.reviewing` |
| `work.blocked` | `reason`, `decision_needed`, `evidence` | Observation |

`work.finished` is the one place the rule tolerates an apparent overlap. Its `candidate_sha` and `test_plan_ref` also reach the registry through the Orchestrator's `item.reviewing` transition, but they are two different claims: the worker's account of what it produced and the Orchestrator's record of what it accepted. A disagreement between them is a finding, not a defect in the schema.

**There is no `class` field**, even though §2's two classes would seem to want one. A reader meeting an unknown `event` stops under §6 tier 3 rather than proceeding, so nothing ever needs to classify an event it does not recognize. `schema_version` tells a reader whether it can interpret a *known* event's field set, and §6 tier 3 states what a reader does when it cannot — stop and flag, rather than proceed on a guess. Without that rule the field would be as inert as a `class` field would have been.

## 10. The append mechanism

**The append is a wrapper command, not a raw shell redirect.** This is the one place the design prescribes a mechanism rather than a contract, and it does so because the obvious mechanism is measurably wrong.

### 10.1 Why a raw shell redirect is unsafe

The obvious mechanism, `printf '%s\n' "$line" >> "$log"`, corrupts records at the sizes this design produces. Measured with three concurrent writers, 500 records each, on macOS with bash 3.2, writing to an APFS volume — the same volume the Git common directory resolves to on the machine measured:

| Record size | Lines written | Malformed lines |
| --- | --- | --- |
| 532 B | 1500 | 0 |
| 1032 B | 1500 | 184 |
| 2032 B | 1500 | 71 |
| 4072 B | 1500 | 458 |
| 8032 B | 600 (2 writers) | 21 |

`O_APPEND` guarantees that each `write(2)` lands at the current end of file. It does not guarantee that the shell issues *one* `write(2)` for one `printf`: the builtin's output goes through buffered stdio, so a line larger than the buffer is flushed in several writes and another writer's flush can land between them. The failure is silent — every count is right, and only the content is torn. A transition event carrying a full post-image is comfortably in the failing range, so this would have corrupted the log that §4 makes authoritative.

A single `write(2)` on an `O_APPEND` descriptor holds at every size that matters, measured the same way:

| Record size | Lines written | Malformed lines |
| --- | --- | --- |
| 8 KB | 1200 | 0 |
| 65 KB | 1200 | 0 |
| 200 KB | 1200 | 0 |

Contract 4 in §11 states the procedure. The result is an empirical property of the libc and filesystem rather than a standard guarantee, so it must be reproduced on any platform the workflow is enabled on before being relied on there.

### 10.2 The wrapper

Appending therefore goes through one command that the skill ships, and SEP² principle 9 makes that command the canonical execution path. It is the smallest wrapper that removes the hazard, and it absorbs three other obligations that would otherwise be restated in five agent files:

- **Mints the `event_id`.** A ULID, for the reason §5 requires: a sequence like the current `e-001` cannot be allocated without reading the log, and reading the log to allocate an ID needs the lock that §5 removes from observation appends. A ULID is collision-free without coordination and sorts lexicographically by time, which is the deterministic replay order §5's table asks of observations.
- **Performs §6 tier 1 validation** before writing — known event, every envelope field present, every required field non-null, `registry_revision` exactly prior plus one, `workflow_id` matching the directory. A rejected record is not appended and the caller fails.
- **Writes the record in one `write(2)`** on an `O_APPEND` descriptor, then reports success. The transition protocol's requirement that the audit write succeed before the next operation (STATE-CONTRACT.md:74) has something definite to check.

**No agent writes `events.jsonl` by any other route.** In particular, never with the `Write` or `Edit` tools: they replace the whole file from a snapshot and silently discard every append another agent made since that snapshot was taken. With two Codee runs, two review passes and an integration pass writing concurrently, that is the largest hazard in this design, and the prohibition is a rule rather than a matter of judgment.

The wrapper is also what makes the obligation in §3 expressible as a single line in each agent file, which is the difference between an obligation an agent carries and a reference it never opens.

### 10.3 Size and scope

Evidence goes in by reference — a path or a URL — never inline, which OBSERVABILITY.md:13 already prefers for a different reason. A record is capped at 8 KiB. **That cap is log hygiene, not a safety limit**: §10.1 shows the wrapper is atomic well past it, so the cap exists to keep lines readable with standard JSON tools and to bound log growth, which is trigger-7 observable (d). Overriding it is a judgment call with no correctness consequence, unlike the mechanism itself.

**Local filesystem only, which is a deployment fact rather than an assumption.** This variant of AgentFlow runs on a single machine with local disk, with multiple processes across the worktrees of one clone. No network filesystem is in scope, which matters because a network filesystem invalidates the append guarantee §10.1 measures. A second AgentFlow implementation on LangGraph is planned for more demanding deployments; the mechanism here is scoped to this variant and should not be assumed to carry over to a server-backed sibling, where the ordering and atomicity properties would come from the store instead.

A crash during the single write can leave a torn final line. STATE-CONTRACT.md:75 classes a partial line with a missing transition and invalid JSON — all requiring reconciliation — so a reader reconciles it rather than tolerating it, as §6 tier 3 and contract 3 both state.

### 10.4 Two feasibility questions, settled rather than assumed

The lock-free conclusion in §5 and the enlarged transition lines in §4 both depend on facts about the environment rather than about the design, so neither is left as an assumption.

**Can one write carry the largest post-image?** Yes. §10.1 measures it clean at 8 KB, 65 KB and 200 KB through a single `write(2)`, which is well past the 8 KiB cap and past any plausible item entry. This is what makes the cap hygiene rather than a correctness boundary.

**Can a dispatched agent append to an absolute path outside its working directory?** Observed yes, with a stated limit on what that proves. A dispatched reviewer reads the candidate from an isolated extraction (WORKFLOW.md:16) while the log sits under the Git common directory, so the append necessarily crosses out of the agent's working directory. A subagent holding only `Bash` has been observed writing to an absolute path outside its working directory on this machine, so the capability exists and is not blocked by default.

What that does **not** establish is that the pilot's dispatch configuration will permit it, because sandboxing is configurable per invocation and a future configuration could refuse it. That residual is a configuration check at pilot time, not a design unknown — and §6 is already correct either way: a first append that fails surfaces at `work.started` and routes to RECOVERY.md:10's gate, so a refusing sandbox halts the agent immediately instead of being discovered after a full review has been spent.

## 11. Acceptance contracts

Testable statements, each falsifiable without reading the implementation.

| # | Contract | Observable pass condition |
| --- | --- | --- |
| 1 | Replay equality | After a sequence of transitions, a rebuild from the log equals the live registry under canonical serialization, including the three derived top-level fields (§9.2). |
| 1a | Every registry field has a writer | For each field STATE-CONTRACT.md:48–52 defines, name the event that writes it and show it surviving a rebuild. `reviews` and `independent_verification_evidence` come from `review.recorded`; a field with no writer is a defect, not an empty value. |
| 2 | Roll-forward across a two-record transition | Interrupt between the target replace and the registry replace. On restart the record that is behind rolls forward from the event's post-image, and the live reservation count for the target matches it (§4.1). |
| 2a | Roll-forward does not clobber a sibling | Interrupt instance A mid-transition, let instance B reserve the other slot, then restart A. A's compare-and-set fails on the changed revision, B's reservation survives, and the condition is reported for reconciliation rather than overwritten (§4.2). |
| 2b | The shared-record procedure resolves each state to the right step | Interrupt before **either** replacement, so the shared record has not been written at all. On restart the post-image is applied and the resulting reservation or claim count is correct. Run it four times: with the file present at the revision read, applying; with it absent where absence was read, applying; with it present where absence was read — the first-reservation race — which must reconcile and leave the sibling's row intact; and with a completed `pause.cleared`, where the live record is absent, equals the post-image, and differs from what was read, which must do nothing. The fourth is the row a read-first ordering would resolve wrongly, which is why it is tested rather than argued. Contracts 2 and 2a both start past the shared-record write, so neither reaches any of the four. |
| 3 | Registry-ahead detection | Truncate the log. The reader stops and flags the instance for owner repair. It does not skip the record and does not advance the registry. |
| 4 | Concurrent append integrity | Three agents each append K records of 8 KiB concurrently through the wrapper. The log holds exactly 3K lines and every line parses. Measured in §10.1; re-measure on each platform the workflow is enabled on. |
| 5 | Unknown event | Inject an `event` outside §8. The projection stops and flags; the registry does not advance. |
| 6 | Citation gate and its recovery | Suppress a reviewer's append. `item.queued` is refused, `obligation.missed` names the agent and the absent event, and a re-dispatch inside RECOVERY.md:8's budget completes the transition. Then exhaust the budget on a second item and confirm it terminates in a recorded block-and-escalate naming an owner, not a loop. |
| 6a | Coverage by recheck | Run an item where Tess commits after Koala's disposition. `item.queued` succeeds on a `rechecked` `coverage_basis` citing Archie's `review.completed` on the documentation delta, without re-dispatching Koala (§6). |
| 6b | Coverage without a recheck | Rebase a reviewed candidate onto a moved base before queueing, producing a delta no reviewer rechecks. `item.queued` succeeds on a `no_recheck_required` `coverage_basis` naming the SHA range and the Orchestrator's basis. Then omit one delta's SHA range from `coverage_basis` and confirm the gate refuses the transition on an unaccounted span — so the form admits a recorded judgment and not an unmentioned delta. A delta the Orchestrator misjudges as non-substantive is well-formed here by construction and is caught at WORKFLOW.md:33's re-verification of final reviewed scope, not at this gate (§6). |
| 6c | A denied append blocks rather than re-dispatches | Remove execute permission on the wrapper for one dispatched agent. It reports at `work.started`, `obligation.missed` records `response: capability_failure`, and the item routes to RECOVERY.md:10's block-and-report gate. **The contract fails if any Archie or Koala pass is consumed**, since that is the substituted route RECOVERY.md:10 forbids (§6). |
| 6d | Unrecognized schema_version stops the reader | Append a record carrying a `schema_version` the reader does not know. The reader stops and flags the instance; it does not skip the record and does not advance the registry (§6). |
| 6e | Post-merge failure writes one composed transition | Fail a post-merge check. One `pause.started` transition names both the pause record and the registry, the item stays `merged`, every dependent gains a `blocked` entry, and a `gate.failed` observation names the check. A rebuild reproduces all of it (§8). |
| 7 | Validation failure cannot reach a record | Make a writer emit a record that fails §6 tier 1. Assert the stronger property rather than the outcome: because the wrapper validates before its single write and every append precedes every replace, **no durable record can be changed by a transition whose event failed validation**. The lock is free afterwards and the item is resumable at its prior state. |
| 8 | Non-AgentFlow review unaffected | Invoke Archie and Koala under `objective-review-agent` with no AgentFlow log path. Neither writes anything and both behave as they do today. |
| 9 | Restart answers the five questions | After a deliberate restart mid-stage, each question at OBSERVABILITY.md:11 is answered from the projection and the log. **The contract fails if any one of the five cannot be answered** — it is not satisfied by recording which could not. Note that "which two worktrees are active" needs the sibling registries, not the targets record: STATE-CONTRACT.md:62 keeps the owning instance there while STATE-CONTRACT.md:50 keeps the worktree in that instance's registry, so this question is answered per instance and requires reading each one. |

## 12. Self-evaluation against the five criteria

This is the designer's own assessment. It is not a review verdict, and nothing here should be read as one.

| Criterion | Verdict | Basis |
| --- | --- | --- |
| Sufficient | PASS | CR-001 gaps 1–6 are each answered and traceable: R3 at §4.1/§4.2, R7 and WORKFLOW.md:18 at §6, R13 at §6's recovery, R14 at §8/§9. §8 derives every event from a clause of OBSERVABILITY.md:9 and names the two occurrences deliberately left without one. §6's three composing forms account for every path WORKFLOW.md:18 sanctions, over the full revision span. |
| Sound | PASS | The lock already spans the transition, so transition order is free; no consumer needs observation order; the fold is idempotent. Both interruption windows are closed — the shared records by the compare-and-set at §4.2, the roll-forward's own write by `recovery.reconciled`. The available overclaim, that all state is rebuildable from the log, is refused at §4. |
| Feasible | PASS | No new store, process or daemon. The append wrapper is invocable from `Bash`, which is the only write mechanism the most constrained writers have — verified at `agents/archie.md:4` and `agents/koala.md:4`. Two feasibility questions the design turned on are settled in §10.4 rather than assumed. The span check is set arithmetic over SHAs the record already carries. |
| Reasonable | PASS | One responsibility, on the agents that already hold the lock. Retries and escalations are denied events of their own, there is no `class` field, and the shared-record hazard, the roll-forward's append, the enum gaps and the coverage forms each reuse an existing mechanism rather than adding an entity. |
| Economical | PASS | One line per boundary and a larger transition line, against a manual reconciliation that becomes a rule and a mutex removed from the hot path. The 8 KiB cap is hygiene, not safety, and is labelled as such. |

**One claim this design deliberately does not make.** `item.queued` does not verify that the Orchestrator judged a delta correctly, because the deciding authority is the agent writing the record. That judgment is checked where the adopted rules already check it, at WORKFLOW.md:33's re-verification of final reviewed scope. Saying so is the difference between a gate that is trusted for what it does and one that is assumed to do more.

## 13. Statements an implementer must change

This design modifies no adopted file. The list is what has to change for it to hold, with the reason.

| Location | Current | Required |
| --- | --- | --- |
| OBSERVABILITY.md:3 | Every append is written under the shared lock | Under the lock for transition events only (§5) |
| OBSERVABILITY.md:6 | `event_id` example `e-001`; no append mechanism | A ULID, minted by the append wrapper, which is the only route to the log (§10) |
| OBSERVABILITY.md:9 | Prose list of occurrences to record | The closed vocabulary table with per-event required fields |
| OBSERVABILITY.md:13 | The registry supplies current state | The registry is a projection; the log is authoritative for it (§4) |
| STATE-CONTRACT.md:74 | "enough detail to reconcile the change"; the protocol covers the registry write only | The complete post-image of every record the transition writes, in a fixed replacement order (§4, §4.1) |
| STATE-CONTRACT.md:75 | The restart check compares the registry revision and last transition event ID | It compares every record the last transition event names against that event's post-image (§4.1) |
| STATE-CONTRACT.md:50, :52 | `reviews` and `independent_verification_evidence` are recorded with no stated writer | `review.recorded` writes them as each disposition arrives (§8) |
| STATE-CONTRACT.md:62, :54 | Neither `targets/<key>.json` nor `integration-pause.json` carries a revision | Both carry a `revision`, for the compare-and-set in §4.2 |
| STATE-CONTRACT.md:76 | The owner reconciles a crash before another **integration pass**; nothing gates a sibling engineering reservation | The compare-and-set in §4.2 carries it, and the owner gate is not widened. These are not equivalent and the design takes the weaker one knowingly: the gate would prevent, the compare-and-set only detects afterwards. A sibling may legitimately reserve against an unreconciled crash, and that is correct rather than merely tolerated — what the compare-and-set prevents is the overwrite that would make the count wrong (§4.2) |
| WORKFLOW.md producer and consumer sections | No event named per transition | Each transition names the event it must append (§3) |
| SKILL.md:38, :46 | Both describe Archie and Koala as read-only reviewers | The description accommodates the conditional append, or the append routes elsewhere. Their agent files are not the only place the read-only characterization lives (§3) |
| SKILL.md:23 | Points at OBSERVABILITY.md for audit records | States the Orchestrator's own appends and the identity set it must pass to every dispatched agent (§3) |
| `agents/codee.md` | No state obligation | The events it owns, the trigger, and that the log path arrives in its dispatch (§3) |
| `agents/aegis.md` | Reads OBSERVABILITY; no event list | The events it owns (§3) |
| `agents/archie.md`, `koala.md`, `tess.md` | No state obligation | A conditional `review.completed` obligation, active only when the dispatch supplies a log path (§3) |

Unchanged and relied upon: STATE-CONTRACT.md:68 (a timer cannot establish inactivity), :72 (the lock spans one transition), :75 (restart reconciliation and owner repair of a corrupt line), :60–67 (the targets record and its limits).

## 14. For the owner

**This list supersedes CR-001's "Decisions required from the owner."** That list asked about a gate and an inversion as CR-001 framed them; this one asks about what the design actually does, and two of the three questions have changed shape. Answer these.

1. **Approve the inversion in §4.** It is the one decision that changes an adopted statement rather than adding to it. The payoff is that an interrupted transition rolls forward by rule instead of by judgment, and the remaining manual cases are each reached by rule.
2. **Approve the single blocking gate in §6.** Narrower than CR-001 change 6 asked for: one gate on review coverage, with three composing forms and a recovery that terminates in an owner decision, rather than a general refuse-to-advance rule. The new failure modes it introduces are a writer defect that stalls its own item at tier 1, and a refusal when no form accounts for part of the head's revision span.
3. **Two consequences reported rather than asked, because the alternative loses data.** `targets/<key>.json` and `integration-pause.json` each gain a `revision`, so a crash roll-forward cannot discard a sibling instance's reservation or erase a live pause (§4.2). Appends go through a wrapper command, because a raw shell redirect corrupts records at the sizes this design produces (§10.1, measured).
4. **Confirm the vehicle.** This changes an architectural contract, so `adr-required` points at an ADR rather than a revision to DESIGN.md §3. CR-001 asks the same question; it needs one answer, not two.
5. **Confirm nothing here depends on the STATE-CONTRACT.md ignore collision being resolved first.** CR-001 names that as a blocker on reviewability. This design cites STATE-CONTRACT.md by line throughout, so the collision governs when the changes in §13 can land, not whether they are right.
