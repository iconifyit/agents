# ADR-005 implementation plan

**Governing decision:** [ADR-005 0.0.2](../ADR-005-shared-agentflow-state-store-0.0.2.md), Accepted 2026-12-16.

This PR does one thing: bring the AgentFlow state layer into line with ADR-005, and nothing else.

Each step below is one commit. Steps 1 to 4 change instruction artifacts only. Step 5 introduces the first executable code in this layer. Step 6 touches live data and is gated separately.

## Implementation order

- [ ] **1. `STATE-CONTRACT.md` — the layout.** One registry, one event log, one lock and one set of per-target records per designated clone. The instance becomes a field on each work item rather than a directory; per-instance configuration becomes a single file. State that a single-instance or single-target view is a projection rebuilt from the log and never written to directly, detectable as stale by comparing its last-event pointer against the log's tail. Name the wrapper command as the write path.

  State the lock's scope as approved in 0.0.3: **an observation append takes no lock; a transition's read, append and replacements all sit inside the lock span.** Resolve the clone root as the parent of the Git common directory, **not** `--show-toplevel`, which returns the worktree from inside a linked worktree and would reinstate the per-worktree registry this ADR exists to remove.

  Also carries two record changes that no adopted artifact defines and that have no other home: a `revision` field on `targets/<key>.json` and `integration-pause.json`, which the wrapper's compare-and-set has nothing to stamp without; and the representation of a **cleared** pause, since clearing updates the record rather than removing it and a reader must be able to tell cleared from live.
  *Verify:* no remaining reference to `instances/<instance-id>/` as a directory; no instruction anywhere to read a sibling instance's records; both shared records carry a revision field and a defined cleared state.

- [ ] **2. `OBSERVABILITY.md` — the record contract.** `workflow_id` becomes a required field on every registry entry and every event, so the instance survives as data. Record that an observation append is one write on a descriptor opened for append and takes no lock, citing the measurement in CR-001 section 10.1. Replace the `e-001` example identifier with a ULID. Adopt CR-001's record contract in the parts this layer depends on — the closed event vocabulary (section 8), the envelope presence rule (9.1), post-image granularity and the derived top-level fields (9.2), the per-event required keys (9.3) — since tier-1 validation is per event and cannot exist without them.
  *Verify:* the example record carries `workflow_id` and a ULID identifier; the lock statement distinguishes an observation append from a transition's append rather than placing every append outside the lock; the event vocabulary and the per-event required keys are present and closed.

- [ ] **3. `WORKFLOW.md` — the transitions.** Remove the sibling-instance checks from the engineering table and from the integration consumer steps, replacing each with a single-registry read under the lock. The limits themselves do not change.
  *Verify:* every transition that previously required reconciling siblings now reads one registry, and the two engineering reservations and one integration claim per repository and target still appear verbatim.

- [ ] **4. `RECOVERY.md` — reconciliation.** Reconciliation becomes one registry against one log. State that divergence is resolved by replaying the log rather than merging registries, and that a conflict surfaces as a replay error at a named event.
  *Verify:* no instruction to reconcile across instances remains.

- [ ] **5. The wrapper command.** Build to [the approved component contract](./ADR-005-state-wrapper-contract.md) rather than re-deriving it: stdlib Python 3 at `skills/agentflow/scripts/agentflow-state`, two subcommands, the transition sequence with a compare-and-set on every replaced record and the registry replaced last. Designed by Knuth, approved by Floyd on 2026-12-16 after three verification passes. The contract carries the full test list; its three load-bearing properties are no lost write to a shared record, registry-last detectability, and byte-identity between the logged image and the record on disk.
  *Verify:* those three properties are each demonstrated by a test. The shell-redirect comparison is a one-off verification recorded here, not a retained test, because tearing is probabilistic and the assertion would be flaky.

- [ ] **6. Consolidation of existing instance folders.** A replay, not a merge: order the sibling logs by event identifier, replay into one registry, then discard the superseded registries. Destructive, so it runs under the `destructive-actions` gates with per-action approval, after the replay is verified against a copy. Applies only where a live checkout actually holds instance folders.
  *Verify:* the replayed registry reproduces every item's current state, and the original folders are untouched until that is confirmed.

## Sequencing

Steps 1 to 4 are independent of 5 and 6 and can land first; the artifacts then describe the target layout while the wrapper is still being written. Step 6 runs last, because consolidating before the contract is settled would replay into a layout that may still change.

This work starts on its own branch after PR #40 merges. PR #40 carries the accepted decision; it does not carry the implementation.

## Out of scope

**CR-001's record contract is adopted** in the parts this layer depends on, through step 2 (Scott, 2026-12-16). What remains out of scope is CR-001's *obligation* change — making the append required rather than optional — which is a separate defect in the same layer and depends on the wrapper from step 5.

Lock sharding by repository and target is deferred by the ADR and is not implemented here.

## Decisions settled

- **The lock span.** An observation append takes no lock; a transition's read, append and replacements sit inside the lock span. This departs from ADR-005 0.0.2, which placed the read and the append outside it, and supersedes by version: the governing decision becomes **0.0.3**. The alternative deposits an event claiming a revision that never happened into the file the ADR makes authoritative.
- **Event identifiers.** ULID, because the consolidation procedure in step 6 orders sibling logs by event identifier, which a random identifier cannot satisfy.
- **CR-001's record contract**, in the parts enumerated in step 2.
- **The wrapper's language and location**, settled by the approved component contract.

One caveat for step 6: existing logs hold `e-NNN` identifiers that predate the wrapper, so consolidation cannot order those by identifier whatever the wrapper mints. Step 6 states how it orders them.
