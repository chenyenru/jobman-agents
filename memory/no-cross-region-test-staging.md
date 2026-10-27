---
name: no-cross-region-test-staging
description: "Run tests/smoke runs only on capacity in the same region as the controller and data (us-east5); don't stage code or data to other regions for testing"
metadata:
  node_type: memory
  type: feedback
  originSessionId: f2aecef0-fa0e-4819-9301-bfd5a4f27032
  modified: 2026-10-24T05:58:53.072Z
---

Keep test and smoke runs in-region: on 2026-10-10 the user objected ("make sure ... no communication between europe and us east's tpu because that will be cross region transfer") when a Qwen3.5 resident-mode smoke test was staged on an idle europe-west4 v6e-8 from the us-east5 controller (~0.32 GB of code bundles over SSH; no TPU-to-TPU traffic).

**Why:** the user treats any us-east5 ↔ other-region transfer as a cost/policy problem, not just bucket copies (AGENTS.md Cloud Storage rules).
**Exception (user-approved 2026-10-24):** the Qwen3.8 ChartQA eval ([[qwen38-vero-chartqa-eval]]) may run on unowned europe-west4 slots as a fallback ("Add Europe as fallback"), accepting SSH control + ~25 MB of results crossing; no cross-region bucket copies. Approval is specific to that eval.

**How to apply:** pick idle capacity in the controller's region (us-east5) for tests; if none is idle, wait rather than use another region. Related: [[cross-region-resume-10-step-rule]], [[qwen35-deepscaler-grpo-run]].
