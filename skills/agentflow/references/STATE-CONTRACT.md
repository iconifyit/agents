# Project-local activation and state

Workflow state lives in `.agentflow/` at the root of the designated clone. Each persistent workflow instance has its own config, queue and audit log under `<repo>/.agentflow/instances/<instance-id>/`. Records that coordinate across instances live directly under `<repo>/.agentflow/`. **Resolve `<repo>` as the designated clone's root, never as the working directory of the moment**, so every worktree of that clone reads and writes one shared tree; a path resolved per worktree gives each its own registry and the lock then serializes nothing. **Create the directories at runtime where they are absent rather than failing.** Creating them is not activation: an instance is active only when its configuration says so. Supply the instance ID explicitly on every workflow command. Use a stable lowercase ID beginning with a letter or digit and containing only ASCII letters, digits and hyphens. A workflow instance can span many invocations and workstreams. `workflow_id` equals the instance ID, and `execution_id` identifies one invocation.

Linked worktrees share this tree and its coordination records, because all of them resolve to the designated clone's root. Independent clones have separate state. Designate one clone for each repository and base. Keep state off version control and out of `~/.claude`.

## First use

Confirm the repository and target branch with the owner. From that checkout, choose a new instance ID and run the following in a POSIX shell. An existing instance directory makes initialization stop. If setup is interrupted, inspect the directory before completing it manually.

```sh
(
  set -eu
  umask 077
  instance_id=example-project
  case "$instance_id" in
    ''|-*|*[!abcdefghijklmnopqrstuvwxyz0123456789-]*)
      echo "Invalid AgentFlow instance ID" >&2
      exit 1 ;;
  esac
  repo_root=$(git rev-parse --path-format=absolute --show-toplevel)
  workflow_dir="$repo_root/.agentflow"
  instances_dir="$workflow_dir/instances"
  mkdir -p "$instances_dir" "$workflow_dir/targets"
  state_dir="$instances_dir/$instance_id"
  mkdir "$state_dir"
  cd "$state_dir"
  cat > project.json <<JSON
{"version":1,"workflow_id":"$instance_id","repository":"","base_branch":"","authorization_ref":null,"engineering_enabled":false,"delegated_merge_enabled":false,"merge_strategy":null,"integration_checks":[],"post_merge_checks":[]}
JSON
  cat > work-items.json <<'JSON'
{"version":1,"revision":0,"last_transition_event_id":null,"paused":null,"items":{}}
JSON
  : > events.jsonl
)
```

The initializer sets `workflow_id` from the directory ID. Reject a mismatch. The owner fills `repository` with the exact `owner/repo` from the project GitHub remote and `base_branch` with the authorized target, and populates `integration_checks` and `post_merge_checks` with the agreed commands for this project. The owner sets `engineering_enabled` to true when ready. Match the live PR repository and branch to this configuration. If checkout identity, workflow ID, version, configuration or authorization is missing or mismatched, stop. For delegated merges, the owner also sets `merge_strategy` to `merge`, `squash` or `rebase` and enables `delegated_merge_enabled`. These flags record that a delegation is expected. **They do not grant it.** Authority comes only from `allow_aegis_merge: true` in the target repository's root `.agentflow.yml`, which the owner writes:

```yaml
allow_aegis_merge: true
```

Point `authorization_ref` at that file and cite it in merge intent events. Verify it on every pass, reading it from the target branch as fetched from the remote rather than from the PR head or a worktree. Where it is absent or not `true`, leave delegated merges disabled; WORKFLOW.md states what happens at that gate. The owner revokes delegation by removing the file or the key, using a coordinated pause if a merge is in progress.

## Registry

Use immutable item IDs as the keys in `items`. Each value records `execution_id` (latest run), `workstream_id`, `scope`, `plan_ref`, `owner`, `state`, `updated_at`, `depends_on` (item IDs), `attempts` (by stage), and `revision_cycles`.

Record engineering identity from reservation onward, before any branch, worktree or PR exists: `architecture_ref`, `acceptance_criteria`, `write_scope` (the paths and contracts the item may affect), `branch`, `worktree`, `base_sha` (the approved starting revision), `candidate_sha`, and `slot` (the reservation token held for this item). Reserve `branch` and `worktree` as names before creating either, so an interrupted provisioning step is recognizable. Record `test_plan_ref` and its revision when Codee reports the plan, and `verification_evidence` and `independent_verification_evidence` as review proceeds.

Add `queued_at` (UTC, sort by timestamp then item ID), `pr` (number, URL, repository, base branch and full head SHA), `reviews` (role, disposition, reviewed SHA and evidence), and verification references at handoff. Record `validated_base_sha`, merge intent event ID, `merge_sha`, and post-merge evidence as they become known. For blocked work record the reason, owner, and resume stage.

Use a single active item per PR across instances. Under the registry lock, check other instances before queueing a PR or claiming it for integration. Dependencies refer to items in the selected instance. Queued registry entries are the queue. `merged` and `integrated` are distinct states: `merged` records a verified merge commit on the target, and `integrated` records that the agreed post-merge checks then passed. A completed dependency has state `integrated`. An instance pause records its reason, owner and evidence. A pause that affects a whole target uses `.agentflow/integration-pause.json` and also records the originating instance and affected repository and base.

Legacy records gain missing engineering details only when verified against the actual branch, worktree and revision.

## Engineering reservations and the integration claim

Engineering slots and integration ownership are scoped to a repository and exact target branch, not to an instance, so cooperating instances in one clone cannot exceed the limits between them. Keep both in `.agentflow/targets/<key>.json`, where `<key>` is the repository and target branch reduced to the registry's ID character set. Create the file on first reservation and read it under the registry lock.

The file records `repository`, `base_branch`, `reservations` and `integration_claim`. Each reservation records its token, owning instance, item ID, `execution_id`, session or owner identity, and acquisition time. The claim records the same identity fields plus the claimed item ID and the stage it has reached.

- **At most two reservations may exist for one repository and target at any time.** Count them across every instance in the file, including reservations left by invocations that have ended. A third item waits. Reserve before creating a branch or worktree and before starting a worker, and record the reservation and the item's branch and worktree names in the same transition.
- **At most one integration claim may exist for one repository and target.** Aegis reserves the claim under the registry lock at selection, holds it through final disposition, and re-reads and verifies it is still its own before every integration write. A second integration pass that finds a live claim reports the owner and stops without writing.
- The reservations and the claim are independent. An integration pass holding the claim does not prevent either engineering workstream from recording progress, because neither holds the registry lock for longer than one transition.
- Release a reservation after durable queue admission, or under the blocked-work rules in WORKFLOW.md. Release the claim when the item reaches `integrated`, when integration is blocked or paused, or when the pass is abandoned after reconciliation.
- An expired timer alone cannot establish that a reservation or claim owner is inactive. Reconcile ownership and any external outcome before taking either over, and record the takeover with its evidence.

## Serialization and interrupted runs

- Acquire the clone-wide registry lock by creating `<repo>/.agentflow/lock` with plain `mkdir`. Continue only if creation succeeds. Write instance ID, owner/session, unique token and acquisition time into the directory. **Every writer, engineering and integration alike, holds this lock only for the span of one state transition: read the affected state, append the transition event, replace the registry, release.** Never hold it while an agent runs tests, performs GitHub operations, or waits on anything external. A busy writer waits for a later attempt. Never clear a lock based on age alone.
- Durable ownership that must outlive a single transition lives in the reservation and claim records above, not in the lock.
- With the lock owned, re-read the selected instance state. Before selecting a merge, read any target pause and check the sibling registries for unresolved integration or post-merge validation on the same target. Reconcile in the owning instance. If the shared state cannot be established, stop before merging. For each registry change, append a transition event first, including its next registry revision and enough detail to reconcile the change. Then replace the registry using a validated temporary JSON file in the same directory and atomic rename. Update `revision` and `last_transition_event_id`. Diagnostic events may follow without advancing the registry revision. Require successful registry and audit writes before performing the next operation. For a merge, persist the intent event and its registry reference before calling GitHub.
- On restart, parse the registry and log and compare the last transition event ID and revision, even if the latest log lines are diagnostics. A missing or extra transition, partial line, invalid JSON, or `integrating` item requires reconciliation before any new merge. Compare each reservation against the branch and worktree that actually exist, and each claim against the recorded merge intent and GitHub, before repeating provisioning, dispatch or a merge. Preserve the original evidence, verify GitHub before resolving an uncertain merge, and record recovery before resuming. If a line is corrupt, preserve the original log in the state directory and have the owner explicitly repair or restore it and document the repair.
- Release only the lock your session owns after saving its disposition. After a crash, the owner must confirm the prior writer is inactive and inspect and reconcile its last operation before permitting another integration pass. If the previous merge could still be pending, keep integration paused.

## Existing single-instance state

If the workflow root already contains the earlier flat registry/config/log, pause all sessions and reconcile any in-flight merge before migrating. Have the owner back up the files and assign them to one instance. Retain the original workflow ID as the directory name if it meets the ID rules. If a new ID is required, preserve and document the old audit ID as an alias. Update the migrated configuration to match the chosen directory and preserve the old JSONL entries. Verify the migrated revision and transition ID before removing flat files from active use. Stop workflow runs while an unresolved flat layout remains.
