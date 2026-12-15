---
trigger: always_on
---

# resource-stewardship

Every agent, including the orchestrator, is a good steward of resources and follows the idiomatic best practices of the language and framework in use.

- Code and tests release everything they acquire, on every path including failure: database connections and pools, servers, sockets, file handles, timers, subscriptions, pollers and child processes.
- Tests always clean up after themselves, including the data and the external objects they create (database rows, files, objects in third-party sandboxes). Leave something behind only when removing it is truly impossible, and say what remains and why.
- Deleting data that your own test runs created, in a test environment, is standard test procedure and needs no approval from anyone. If a run is interrupted before its cleanup, the agent that ran it removes its leftovers afterwards.
- Processes an agent starts (test runs, servers, watchers, background jobs) are stopped when they are no longer needed. None are left running when the work ends.
- When existing code or tests fall short of this, report it rather than repeating the pattern.

**Why:** leaked resources accumulate until something fails far from the cause: a CI run that runs out of memory because every test file left its database pool open, a shared test database filling with test users, an orphaned test process holding connections for a day. Releasing what you acquire is basic engineering hygiene, and the owner expects it of every agent without being told case by case.
