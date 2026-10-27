---
name: gemma-grpo-fp32-restart
description: "Gemma4 26B-A4B GSM8K GRPO was restarted 2026-10-01 as stopturn4096-fp32-v5p64-20261001 with fp32 master weights because bf16 weights could not absorb 5e-7 Adam updates; v5p-64 only, waiting on the east5-a v5p-64 request"
metadata:
  node_type: memory
  type: project
  originSessionId: 383f339e-67c0-4ef7-81d9-55d524501b7a
  modified: 2026-10-01T06:53:54.477Z
---

Experiment `gemma4-26b-a4b-gsm8k-grpo-stopturn4096-fp32-20261001`, directory
`grpo-gsm8k-20260912/stopturn4096-fp32-v5p64-20261001`, unit `gemma-grpo-stopturn4096-fp32.service`,
central-recovery workload `gemma_grpo_stopturn4096_fp32`. Started 2026-10-01 in `PENDING_CAPACITY`
on the standing `east5-v5p64-extra-20260915:0` request (us-east5-a). Fresh start from the base model,
233 steps, stop-turn fix + 4096 context kept, `weight_dtype/mu_dtype/grad_dtype=float32` (bf16 compute),
checkpoint every 5 steps keep 2 (~312 GB each), `hbm_utilization_vllm=0.6`.

**Why:** the bf16 runs (stopturn4096 to step 115 in central1 — its controller-state under-reports 27; base-start v5p-64 to step 99) could not learn —
a 5e-7 Adam step is far below bf16's rounding interval for any |w| above ~1e-4, so ~0.5% of weights
changed in 35 steps (tensor diff by the "RL-Zero and RLVR evaluation results" session). The base-start
run's KL climb to 3.2 was a resume artifact (KL exactly 0 before the first restore), not learning.

**How to apply:** the old `gemma-grpo-stopturn4096.service` also prefers v5p-64; the user must stop it
so the two controllers do not compete (the classifier blocks me from stopping/pausing it). Expected
v5p-64 step time 10–14 min (bf16 1024-ctx measured 4.0 min/step); first-step evidence to check:
KL rising above ~1e-3 within a few dozen steps and the changed-weight fraction growing past 0.5%.
Unit tests run locally through `conftest.py` JAX stubs. See [[daily-gcp-budget-cap]] for the storage
constraint that set the 5-step/keep-2 cadence.

Rollout evidence (12,800 saved stopturn rollouts, steps 27–114, re-tokenized): 74% end on `<turn|>`,
13% on `<eos>`, 5% on `<|turn>`, **7.9% hit the 3840 budget** (half degenerate repetition, half
rambling); median completion 187 tokens, 70% under 256. The base model closes its turn unprompted, so
turn-token stops are the right EOS for Gemma; an `<eos>`-only stop would leave ~87% running to budget.
Reward: +1.0 correct answer (last `<answer>` block, math-verify), +0.1 full tag format, all penalties 0.
Candidate follow-up protocol change if the fp32 run's truncation rate stays ~8%: truncation penalty.

**Result (2026-10-02):** production run 5aeae43030ed on zhuangl-v5p-64 (us-central1-a) learns: train acc
58% -> 76% and KL 2e-5 -> 1e-2 in 50 steps, completions 534 -> 311 tokens; the bf16 run was flat. Two
fixes were needed besides fp32: tunix shard_input row duplication (see [[grpo-vllm-offload-required]])
and fp32-aware vLLM engine dtype. lr 5e-7 is sufficient with fp32 master weights.

**Completed 2026-10-03:** final checkpoint actor/232 in rebecca_central1 (tunix logs steps 0-based: 233
updates = 'Train step 232'); train acc plateau ~80-84% from step ~100, KL ~2e-2. Held-out eval not yet run.
