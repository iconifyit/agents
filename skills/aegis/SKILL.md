---
name: aegis
description: Inspect the integration queue for a configured project or explicitly ask Aegis to process one candidate.
disable-model-invocation: false
---

Delegate this request to the named `aegis` agent. With no argument, use `status`. Accept `status` for inspection or `next` for one integration pass. For any other argument, show the two supported commands. Pass the selected mode and current checkout context. The agent must independently verify scope and authority. Summarize its evidence and disposition. If the named agent is unavailable, report the blocker.

$ARGUMENTS
