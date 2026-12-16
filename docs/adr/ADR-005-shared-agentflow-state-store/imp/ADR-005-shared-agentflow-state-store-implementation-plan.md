# ADR-005 implementation plan

**Governing decision:** [ADR-005 0.0.2](../ADR-005-shared-agentflow-state-store-0.0.2.md), Accepted 2026-12-16.

This PR does one thing: bring the AgentFlow state layer into line with ADR-005, and nothing else.

Each step below is one commit. Steps 1 to 4 change instruction artifacts only. Step 5 introduces the first executable code in this layer. Step 6 touches live data and is gated separately.

## Implementation order

- [ ] **1. `STATE-CONTRACT.md` — the layout.** One registry, one event log, one lock and one set of per-target records per designated clone. The instance becomes a field on each work item rather than a directory; per-instance configuration becomes a single file. State the lock's new scope: it covers the registry read-modify-write, not the append. State that a single-instance or single-target view is a projection rebuilt from the log and never written to directly, detectable as stale by comparing its last-event pointer against the log's tail. Name the wrapper command as the write path.
  *Verify:* no remaining reference to `instances/<instance-id>/` as a directory, and no instruction anywhere to read a sibling instance's records.

- [ ] **2. `OBSERVABILITY.md` — the record contract.** `workflow_id` becomes a required field on every registry entry and every event, so the instance survives as data. Record that an append is one write on a descriptor opened for append and is not taken under the lock, citing the measurement in CR-001 section 10.1.
  *Verify:* the example record carries `workflow_id`, and the lock statement no longer covers the append.

- [ ] **3. `WORKFLOW.md` — the transitions.** Remove the sibling-instance checks from the engineering table and from the integration consumer steps, replacing each with a single-registry read under the lock. The limits themselves do not change.
  *Verify:* every transition that previously required reconciling siblings now reads one registry, and the two engineering reservations and one integration claim per repository and target still appear verbatim.

- [ ] **4. `RECOVERY.md` — reconciliation.** Reconciliation becomes one registry against one log. State that divergence is resolved by replaying the log rather than merging registries, and that a conflict surfaces as a replay error at a named event.
  *Verify:* no instruction to reconcile across instances remains.

- [ ] **5. The wrapper command.** The single write path for Helios and Aegis: resolve the designated clone's root, append one record as a single write in append mode, acquire and release the registry lock around the projection, bump the revision, validate the record, fail fast with a legible reason. **Blocked on one owner decision — language and location (see Open questions).** Tests must cover concurrent appends at the record sizes CR-001 measured as failing under a shell redirect, lock contention between two writers, and a writer interrupted between its append and its registry replacement.
  *Verify:* the concurrent-append test fails against a raw shell redirect and passes against the wrapper.

- [ ] **6. Consolidation of existing instance folders.** A replay, not a merge: order the sibling logs by event identifier, replay into one registry, then discard the superseded registries. Destructive, so it runs under the `destructive-actions` gates with per-action approval, after the replay is verified against a copy. Applies only where a live checkout actually holds instance folders.
  *Verify:* the replayed registry reproduces every item's current state, and the original folders are untouched until that is confirmed.

## Sequencing

Steps 1 to 4 are independent of 5 and 6 and can land first; the artifacts then describe the target layout while the wrapper is still being written. Step 6 runs last, because consolidating before the contract is settled would replay into a layout that may still change.

This work starts on its own branch after PR #40 merges. PR #40 carries the accepted decision; it does not carry the implementation.

## Out of scope

`CR-001-state-as-first-class.md` — making the append an obligation rather than an option — is a separate defect in the same layer. It depends on the wrapper from step 5 but is not part of this plan.

Lock sharding by repository and target is deferred by the ADR and is not implemented here.

## Open questions

1. **The wrapper's language and location.** A shell script keeps the dependency surface at zero but makes the atomic single-write and the validation awkward; Python makes both straightforward and is already how `hooks/policy_guard.py` is written, with its tests under `tests/hooks/`. Which, and where does it live so both a dispatched agent and a standalone run can reach it?
