---
trigger: always_on
---

# one-claude-branch

NOTE: This rule applies ONLY to the local workspace, not to the origin, and it applies PER-REPOSITORY. 

**Exception:** a repository whose root `.agentflow.yml` sets `allow_parallel_streams: true` may hold several claude/ or claude-cowork/ branches, under the stream rules of that repository's adopted ADR. Agents read that file but never create or modify it. A missing file or any other value means this rule applies unmodified (`docs/adr/ADR-004-delegated-merge-authority`).

Otherwise, there can only be ONE branch prefixed with claude/ or claude-cowork/ at any given time. This is to prevent confusion about which branch is the "real" one, and to prevent merge conflicts. Before creating a new branch prefixed with claude/ or claude-cowork/, you must resolve the existing branch by examining the status and merge it. If it cannot be merged, then STOP and ask the user for instructions on how to proceed including an explanation and details on the existing branch's status.