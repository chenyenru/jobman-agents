---
name: qwen38-vero-chartqa-eval
description: "Qwen3.8-27B ChartQA eval (Vero chartqa_reasoning protocol, vLLM-TPU 0.31.0) — TOP of the us-east5 pool since 2026-10-23; supervisor qwen38-27b-vero-chartqa.service"
metadata:
  node_type: memory
  type: project
  originSessionId: d14cf4e1-6c5c-4fab-b471-882d14ead175
  modified: 2026-10-24T05:58:54.918Z
---

Started 2026-10-23. User: "can you try running Qwen3.8-27B vllm on v6e-8 for chartqa"; protocol "Vero600k's ChartQA"
(= tpu-vero-eval `chartqa_reasoning`, the Vero-8I task: bare question, image first, no system prompt, T=0.6 top_p 0.95,
16384 max new tokens inside max_model_len 16384, relaxed accuracy); capacity "Join the east5 pool too"; priority
"i want you to prioritize this as top 1" → pool.json priority CHARTQA first (backup pool.before-chartqa-top-20261023.json).
The completed EVAL's two us-east5 v6e-8 slots were moved to it with [[capacity-handoff-tool]].

Run dir /home/rebecca/qwen38-27b-vero-chartqa-20261023 (code/, manifest v1 c8f7c2be, supervisor-status.json, results/).
Experiment qwen38-27b-vero-chartqa-20261023; W&B yec01764/qwen38-vero-chartqa. Model Qwen/Qwen3.8-27B@1d4bf0f
(Qwen3_5ForConditionalGeneration, hybrid GDN attention; dense multimodal "untested" in tpu-inference — first launch is the test).
Each host runs its own engine (TP4 split env on multi-host slices, TP8 on v6e-8); the first placement runs only host 0 on
an 8-doc inspection job. Weights and dataset come from HF straight to each TPU host (controller disk had only 5.3 GB free).
On completion the supervisor sets COMPLETED and removes CHARTQA from pool.json priority itself.

10-23 evening: three slices lost to spot preemption mid-precompile (~30 min); added a regional create-once XLA compile cache.
10-24: user chose "Add Europe as fallback" — unowned europe-west4 v6e-8/v6e-16/v6e-32, one non-pool placement at a time,
us-east5 preferred, compile cache in rebecca_europe_west4 (see [[no-cross-region-test-staging]] exception).

**Why:** user wants this finished before the other pool runs. **How to apply:** don't preempt running pool work for it;
if the runtime fails to load the model, fix with a new manifest version (e.g. vllm-tpu 0.32.0). Related: [[pool-tpus-per-region]].
