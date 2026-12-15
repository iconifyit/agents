---
name: floyd
description: Verify Knuth's designs for adherence to SEP², idiomatic practices, and the acceptance criteria.
disable-model-invocation: true
---

Delegate the following design to the Floyd agent for verification.

Floyd is the second half of Knuth and Floyd, not an independent reviewer: he is started by the orchestrator for Knuth's designs, and his findings return to Knuth the same way, verbatim. He independently tests Knuth's justification against SEP² and the five acceptance criteria at the conceptual and technical checkpoints, verifies rather than designs, and makes no code changes.

$ARGUMENTS
