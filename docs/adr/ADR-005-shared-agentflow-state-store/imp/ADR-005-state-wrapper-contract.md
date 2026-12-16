# AgentFlow state-write wrapper — approved component contract

**Status:** Approved by Floyd, 2026-12-16, after three verification passes. Designed by Knuth under ADR-005 0.0.2.
**Implements:** step 5 of the [ADR-005 implementation plan](./ADR-005-shared-agentflow-state-store-implementation-plan.md).

The single write path for the two agents that write AgentFlow state, Helios and Aegis. They hand it a record; it owns the store's layout, the atomicity of the write, the shape of the record and the concurrency check.

## Language, location and discovery

Python 3, standard library only, **3.9 floor** — `/usr/bin/python3` is 3.9.6 while the pyenv shim is 3.12.2, and a non-interactive run may not get the shims. So no `match`, no `datetime.UTC`, and `from __future__ import annotations`. Invoked as `python3 <absolute path>`, following `skills/copilot-reviews/resolve-threads.py`, so it does not depend on the executable bit surviving a sync.

It lives at `skills/agentflow/scripts/agentflow-state`, which is live at `~/.claude/skills/agentflow/scripts/agentflow-state` on commit through the existing symlink chain — no sync run, no new symlink, no PATH change. Its path is named once, in `STATE-CONTRACT.md`, beside the store location that document already governs; Helios and Aegis reference the contract and restate nothing.

Tests live at `tests/skills/agentflow/test_state_wrapper.py`, stdlib `unittest`, matching `tests/hooks/`.

## Two subcommands, one process per call

`append` writes an observation: no lock, no registry, and it never advances a revision. `transition` runs the sequence below. There are no lock and unlock verbs, because each Bash call is its own process and a lock held across calls strands the moment the agent stops.

The record arrives as one JSON object on stdin, in a quoted heredoc, **pretty-printed with one top-level key per line**. That is not cosmetic. The policy guard inspects each line of a shell command and refuses any line that names the merge-authority configuration file beside a token it reads as a write. A merge-intent record has to cite that file, so a compact one-line record is refused whenever the same line also carries `rm`, `mv` or `>`. Measured: four of six realistic records are blocked, including any whose branch is named `claude/rm-legacy` or `claude/mv-store`. The wrapper is indifferent to the input's formatting and always writes one compact canonically serialized line, so this costs the single-write requirement nothing.

The same interaction reaches any **document** written about the authority mechanism through a shell command, not only the records. Prose describing it trips the guard the same way, for the same reason: the guard cannot distinguish a command that edits that file from one that merely names it in a paragraph. Write such documents with a file tool rather than a shell heredoc.

## The transition sequence

1. Resolve the clone root as the parent of `git rev-parse --path-format=absolute --git-common-dir`. **Not `--show-toplevel`**, which returns the worktree from inside a linked worktree — the per-worktree registry ADR-005 forbids. Resolution is internal and non-overridable, which is what makes one store per clone a property of the tool rather than a protocol the callers honor.
2. **Gate, before anything is created.** The instance's configuration must already exist at that root, and its configured repository must match the resolved clone's remote. The wrapper never creates an instance configuration; a missing one is exit 4, naming the resolved root. Agent Bash calls reset to the session's start directory, so without this gate a call from the wrong place would create a store in an unrelated repository. Missing `targets/` directories and an absent log file are created, which keeps the contract's create-rather-than-fail rule scoped to what initialization may legitimately have omitted.
3. **Validate (tier 1).** Known event; every envelope field present and every required field non-null, per event; `registry_revision` exactly the prior revision plus one where `records` includes the registry, and null otherwise; no `revision` in any shared record's post-image; `workflow_id` naming the configured instance.
4. Acquire the lock by `os.mkdir` on `<clone>/.agentflow/lock`, writing owner metadata inside.
5. Re-read every record `records` names and compare each against the caller's `read_states` — a revision per shared record, or null where absence was read. **Any movement refuses the whole transition**, exit 3, nothing written.
6. Derive and stamp each shared record's revision: the successor of the `read_states` value just verified, or a fixed initial value where absence was read.
7. Append the event as **one `os.write` of one compact canonical line on an append-mode descriptor**, carrying the stamped post-images. A short write is a hard failure and is never retried — retrying is what tears the line.
8. Replace each shared record in `records` order, then merge the item entry into the registry and derive its three top-level fields, then **replace the registry last**.
9. Release the lock in a `finally`.

**Why the lock spans the append.** This is an approved deviation from ADR-005 0.0.2, which places the read and the append outside it. Exit 3 must promise nothing was written, so the compare-and-set has to precede the append; and an append before a failed check deposits an event claiming a revision that never happened into the file the ADR makes authoritative, where the recovery fold would apply two events claiming one revision. Observation appends — the high-volume class — stay lock-free, which preserves the benefit where it matters.

**Why registry-last.** A partial transition is then always detectable as "a record the last transition event names is behind," never as a registry that has moved past records nothing accounts for.

**Post-image granularity.** For the registry, the affected item's entry, complete, plus the instance-level paused value when a pause event writes it; the wrapper merges it under the lock and derives revision, last-transition-event id and paused. It never accepts a whole-registry image, which would clobber sibling items. For the target and pause records, the complete record less its revision, which the wrapper owns.

**Why the stamped image goes in the log.** The logged post-image and the on-disk record are byte-identical by construction. Recovery decides "the write landed" by comparing them under canonical serialization, so a logged image carrying nothing — or the caller's value — would compare against a revision never written and misfire on exactly the transition that test exists to recognize.

**Event identifiers** are ULIDs minted by the wrapper. ADR-005's consolidation orders sibling logs by event identifier, which a random identifier cannot satisfy and a ULID can.

**The lock is never broken on age.** `fcntl.flock` is wrong despite being more convenient, because the kernel releases it on crash, destroying the stranded lock that forces reconciliation.

**A pause record is updated to a cleared state, never removed.** The wrapper has no unlink path at all.

## Exit codes

| Code | Meaning | Nothing written? | Caller's action |
| --- | --- | --- | --- |
| 0 | Written; stdout carries the event id and revision | — | Continue |
| 1 | Validation rejected the record | Yes | Fix the record; the item is resumable at its prior state |
| 2 | Lock busy; owner metadata reported | Yes | Retry once. A lock whose owner cannot be confirmed active routes to owner confirmation, not to another attempt |
| 3 | A named record moved since the caller read it | Yes | Re-read and reconcile |
| 4 | Environment or store failure | **No promise** | Stop; route to recovery |

One line on stderr names the reason, and no caller parses prose. **Exit 4 is the one non-zero code that makes no nothing-written promise**, because a short write can leave a torn final line.

**Stated non-guarantee:** append plus replace is not atomic. Recovery rolls forward from the event's post-image.

## Division of labour with the recovery procedure

A roll-forward is itself a transition, so it returns through the wrapper holding a logged post-image that structurally contains a stamped revision. Two rules, because the general one does not fit this caller:

- **A recovery caller strips the stamped revision and lets the wrapper re-derive it.** Resubmitting the logged image verbatim is exit 1. Where nothing intervened the re-derivation reproduces the identical value. The rejection rule exists because a caller supplying the field has a wrong model of the contract; this is the one place that does not apply, so the strip is specified rather than inferred.
- **Deciding whether the write already landed is the caller's test, performed before invoking the wrapper.** The wrapper applies a transition where the record still matches what was read and refuses otherwise; it does not decide not to write at all. A recovery caller that skips that test and invokes the wrapper on an already-landed write takes a gratuitous revision bump, which invalidates a concurrent sibling's recorded read state.

## Scope boundary

The wrapper owns layout, atomicity, record shape and the concurrency check. Policy stays in WORKFLOW.md: the two-reservation and one-claim limits, selection and the gates are the caller's, counted on a read that the compare-and-set then validates at write time.

## Tests

The plan's three cases, plus: clone-root resolution from a linked worktree and from one outside the clone tree; a transition from a directory outside the configured clone refused at exit 4 with no store created anywhere; stale-revision refusal; a validation failure leaving every file byte-identical; a busy lock reporting its owner without breaking it; a short write treated as failure; a transition refused on a stale read state for the target record with the sibling's row intact; and two sequential transitions against one shared record asserting the second's read state matches what the first actually left.

Three properties the suite must demonstrate: no lost write to a shared record, registry-last detectability, and byte-identity between the logged image and the record.

The shell-redirect comparison stays a one-off verification recorded in the plan, not a retained test, because tearing is probabilistic and the assertion would be flaky.

## Residual risks, recorded not fixed

The stable path runs whatever branch the `@agents` working tree has checked out, as the policy guard and every skill already do. The install path is machine-specific. An absent interpreter surfaces as a capability failure routed to recovery.

## Prerequisites

**Settled:** the lock-span deviation; ULID event identifiers; and the adoption of CR-001's record contract in the parts this design depends on — the replacement order, the compare-and-set and read states, the closed event vocabulary, the envelope presence rule, post-image granularity, the per-event required keys, and ULID minting (Scott, 2026-12-16).

**Carried into plan step 1**, because no adopted artifact defines them: a revision field on `targets/<key>.json` and `integration-pause.json`, which the compare-and-set has nothing to stamp without; and the representation of a cleared pause, which decides whether two readers can disagree about whether a target is paused.
