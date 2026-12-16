# CR-001: State as a first-class artifact

**Status:** Proposed, awaiting owner review
**Baseline:** [AgentFlow MVP design](DESIGN.md) §3, [OBSERVABILITY.md](../../../skills/agentflow/references/OBSERVABILITY.md), [STATE-CONTRACT.md](../../../skills/agentflow/references/STATE-CONTRACT.md)
**Depends on:** the STATE-CONTRACT.md ignore collision (PR #36 blocker 2). None of this is reviewable until that file is under version control.

## Motivation

AgentFlow already implements the established pattern for shared state in a multi-agent system: a blackboard that agents coordinate through instead of messaging each other, an append-only event log with a projected current-state registry, a lock held only for the span of one transition, durable ownership in separate lease records, and optimistic concurrency on a revision number.

What is missing is not storage. It is obligation. Every agent *may* append to the log; none is *required* to, and nothing fails when one does not. A blackboard that some participants do not write to cannot answer the questions it exists to answer.

## Target architecture

```mermaid
%%{init: {'theme':'base','themeVariables':{'fontFamily':'system-ui, sans-serif','primaryColor':'#e3cff3','primaryBorderColor':'#730FC3','primaryTextColor':'#293845','lineColor':'#788896','clusterBkg':'#ffffff','clusterBorder':'#788896','edgeLabelBackground':'#ffffff'}}}%%
flowchart LR
  backlog[/"Eligible items<br/>item-1 ... item-N"/]:::house
  orch[Orchestrator]:::house
  slot{Engineering slot<br/>free? max 2}:::house
  wait([Waits: no slot, unmet dependency,<br/>or write-scope conflict]):::house

  backlog --> orch --> slot
  slot -. no .-> wait

  subgraph WA["Workstream A — own branch + worktree"]
    direction LR
    codeeA[Codee A]:::house
    revA[Archie / Koala / Tess]:::house
    a1[Reserved]:::house --> a2[Implementing]:::house --> a3[Reviewing]:::house --> a4[Queued]:::house
    codeeA ==> a2
    revA ==> a3
    a3 -. findings .-> a2
  end

  subgraph WB["Workstream B — own branch + worktree"]
    direction LR
    codeeB[Codee B]:::house
    revB[Archie / Koala / Tess]:::house
    b1[Reserved]:::house --> b2[Implementing]:::house --> b3[Reviewing]:::house --> b4[Queued]:::house
    codeeB ==> b2
    revB ==> b3
    b3 -. findings .-> b2
  end

  slot -->|slot 1| a1
  slot -->|slot 2| b1

  queue[("Shared queue<br/>queued registry entries")]:::house
  a4 --> queue
  b4 --> queue

  subgraph IN["Integration — one claim per target, serialized"]
    direction LR
    aegis[Aegis]:::house
    claim{Integration claim<br/>free? max 1}:::house
    integrating[Integrating]:::house
    auth{Authority<br/>verified?}:::house
    merged[Merged]:::house
    integrated([Integrated]):::house
    blocked([Blocked / Paused]):::house

    claim -->|claimed| integrating --> auth
    auth -->|yes| merged --> integrated
    auth -. failed gate .-> blocked
    merged -. post-merge check failed .-> blocked
    aegis ==> integrating
  end

  queue --> claim

  subgraph ST["Shared state: git common dir / agentflow-workflow/"]
    direction TB
    events[("events.jsonl<br/>append-only log, the truth")]:::house
    items[("work-items.json<br/>projected current state")]:::house
    targets[("targets/key.json<br/>2 slots + 1 claim")]:::house
    events ==>|project| items
  end

  orch -. append .-> events
  codeeA -. append .-> events
  codeeB -. append .-> events
  revA -. append .-> events
  revB -. append .-> events
  aegis -. append .-> events

  classDef house fill:#e3cff3,stroke:#730FC3,stroke-width:2px,color:#293845;
```

The structure the diagram makes visible is that engineering is parallel and integration is not. Two workstreams run concurrently, each in its own branch and worktree with its own Codee and its own review pass, and they converge on one shared queue. From there a single integration claim serializes everything: one Aegis pass per repository and target branch, one candidate per pass.

The backlog is `item-1 ... item-N` and the waiting state is reached whenever there is no free slot, an unmet dependency, or a write-scope conflict, so the picture generalizes past the two lanes drawn. It generalizes in items, not in lanes: `REQUIREMENTS.md` R3 caps concurrency at two and says never to launch a third active engineering item, and `STATE-CONTRACT.md:64` enforces that as at most two reservations per repository and target. Items three through N wait for a slot rather than opening a third lane.

Both limits are enforced by one record. `targets/<key>.json` holds the two slots and the single claim, which is why the state layer is not bookkeeping around the workflow — it is the concurrency control the workflow runs on. Solid edges are ownership of a stage. Dotted edges into `events.jsonl` are the appends this change request makes mandatory; today only the Orchestrator and Aegis write anything at all, and with two live workstreams that means two Codees and two review passes leave no trace of their own.

## Gaps

1. **No agent carries a state obligation.** `agents/codee.md`, `archie.md`, `koala.md`, `tess.md` and `aegis.md` contain zero references to `events.jsonl`, to appending an event, or to recording a transition. Verified by grep across all five files. The requirement exists only in `OBSERVABILITY.md:9`, written in the passive voice and addressed to no one.

2. **No closed event vocabulary.** `OBSERVABILITY.md:6` gives one example value, `review.completed`. Line 9 lists in prose what to record. Nothing enumerates the valid `event` values, so two agents writing the same occurrence can name it differently and no consumer can match on it.

3. **No required-field contract.** The example record carries fourteen fields. Which are mandatory, which are nullable, and which are required only for particular event types is unstated.

4. **The log is subordinated to the registry.** `OBSERVABILITY.md:13` says the registry supplies current state and the log supplies history. Event sourcing inverts that: the log is the truth and the registry is a projection of it. As written, a registry corrupted or lost cannot be authoritatively rebuilt, which is the main thing the pattern buys.

5. **Appends are required to hold the global lock.** `OBSERVABILITY.md:3` says to write each line under the shared lock. With four or more agents appending on every transition, that serializes agents against each other for an operation that does not need a mutex — a single-line append opened `O_APPEND` is atomic. It also sits awkwardly beside `STATE-CONTRACT.md:72`, which requires the lock to be held only for the span of one state transition and never while an agent is working.

6. **Nothing fails on a missing append.** There is no check, at any gate, that the expected events for a stage are present before the item advances.

## Proposed changes

1. **Make the obligation explicit in each agent's own file.** Add a short, identical state section to `codee.md`, `archie.md`, `koala.md`, `tess.md` and `aegis.md` naming the events that agent must append and when. The obligation belongs where the agent reads its instructions, not only in a reference it may not open.

2. **Specify a closed event vocabulary** in `OBSERVABILITY.md` as a table of `event` values with their required fields and owning agent. Derive the initial set from the occurrences already listed at `OBSERVABILITY.md:9` — stage transitions, slot reservation and release, integration claim and release, review outcomes, enqueue, selection and deferral, gates, retries, ownership changes, merge intent and result, post-merge validation, blocks, pauses, escalations and recovery. Reject an unrecognized `event` value rather than accepting it.

3. **State the required and optional fields** for every event, and that an unavailable identifier is `null` rather than absent.

4. **Invert the stated precedence.** Say in `OBSERVABILITY.md` and `STATE-CONTRACT.md` that `events.jsonl` is authoritative and `work-items.json` is a projection, and require that the registry be reconstructible from the log at any revision. Keep the existing `revision` and `last_transition_event_id` mechanism, which already supports this.

5. **Drop the lock requirement for appends.** Require the lock only for the registry replacement that accompanies a transition, as `STATE-CONTRACT.md:72` already does. Appends to the log are lock-free and ordered by their timestamp and `event_id`.

6. **Fail the gate on missing events.** Define, per stage transition, the events that must be present for an item to advance, and have the Orchestrator and Aegis refuse to advance an item whose required events are absent. This is what turns the obligation into something other than a comment.

7. **Fix the trigger, defer the cadence.** The mandatory trigger is a state transition or a decision that changes what another agent would do. A periodic heartbeat for long-running work is deliberately left unspecified until the pilot shows whether one is needed.

## Out of scope

Per-agent narrative state files. They were considered and rejected: N agents maintaining N private documents gives no ordering between them, no way to distinguish current from stale, and no way to reconstruct a sequence of events. A human-readable view of the system's state is a rendering of the log, not a separate record.

## Decisions required from the owner

1. Approve or reject the inversion in change 4. It is the one item that changes an adopted statement rather than adding to it.
2. Approve change 6. Refusing to advance an item on a missing event is a new failure mode and will stall work that would otherwise proceed.
3. Confirm whether this lands as a revision to `DESIGN.md` §3 or as its own ADR. It changes an architectural contract, so `adr-required` points at an ADR.
