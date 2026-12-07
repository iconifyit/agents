# Observability and audit

Use the selected instance’s `events.jsonl`. Write one compact JSON object per line under the shared lock. Use UTC timestamps and stable identifiers across restarts. Use the instance ID as `workflow_id` and identify each invocation separately so an item can span multiple engineering or integration runs.

```json
{"timestamp":"2026-12-07T14:00:00Z","event_id":"e-001","workflow_id":"example-project","execution_id":"run-12","workstream_id":"ws-02","work_item_id":"item-14","agent":"koala","stage":"reviewing","event":"review.completed","attempt":1,"outcome":"approved","duration_ms":42000,"details":{"head_sha":"<full-sha>","evidence":"<durable-review-reference>"}}
```

Record stage transitions, review outcomes, enqueue and selection decisions, gates, retries, ownership changes, merge intent and result, validation, blocks, escalations and recovery. Include prior/next state for transitions and record PR, head/base SHA, merge SHA and evidence references where relevant. Use null for unavailable IDs or measurements. Include cost or tokens only if observed. Use durable links or local evidence files with sensitive values omitted.

The registry supplies current state, queue depth and blockers. GitHub supplies PR, check and merge truth. JSONL supplies decision and transition history and can be inspected with standard JSON tools. The log is local and append-only by convention. Back it up with the registry if the checkout may be retired. Avoid credentials, environment dumps and raw logs containing secrets.
