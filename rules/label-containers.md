---
trigger: always_on
---

# label-containers

Every Docker container an agent starts carries four labels, so anyone can tell what is running, who started it and whether it is still needed:

| Label | Value |
| --- | --- |
| `owner` | `agent:<name>` for an agent (for example `agent:codee`); `scott` for long-lived containers the owner runs |
| `project` | the project it belongs to, for example `vectoricons-v1-db` or `image-ingestion` |
| `purpose` | one line saying what it is for, for example `integration-test database (port 5436)` |
| `stop-after` | `YYYY-MM-DD` for anything temporary; omit it for long-lived harnesses and for containers a test run recreates every time |

Set them with `--label` on `docker run`, or under `labels:` in a compose file. Compose files in repositories the owner maintains carry `owner`, `project` and `purpose` on every service.

An agent stops every container it starts when its work is done, as the `resource-stewardship` rule requires. It never stops, removes or recreates a container it did not start; that is the owner's call. Labels on a running container change only when the container is recreated, so an agent adds them to the file and leaves recreation to the owner.

`list-containers` (in `~/bin`) shows every running container with its labels, ports, memory and age, and flags anything without an `owner` label or past its `stop-after` date. Run it before starting containers and before reporting work finished.

**Why:** on 2026-12-20 Docker's memory slowed the owner's laptop to a crawl, and nobody could say which of fifteen containers, some up for 23 months, were still in use or who had started them. Labels make that a one-command answer.
