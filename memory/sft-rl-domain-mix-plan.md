---
name: sft-rl-domain-mix-plan
description: "SFT-vs-RL ratio project (deadline end Jan 2027, experiments by early Dec 2026) — per-domain dataset picks, two-teacher design, SCP-116K chosen for science"
metadata:
  node_type: memory
  type: project
  originSessionId: fed6c17d-b30c-4f10-833d-2988840ebb26
  modified: 2026-10-22T09:41:20.714Z
---

SFT/RL ratio study across domains on gemma4-26b-a4b and qwen3.5-4b-base; 10k prompts per domain, split between SFT (teacher CoT) and RL (verifier). Deadline end of January 2027, experiments done by early December 2026. Plan artifact: "Post-training Domain Mix" (https://claude.ai/artifact/AYsNYjG73c3UrLQ1purCmr), local copy chris-domain-mix-20261011/domain-mix.html.

Design: one dataset per domain where every prompt has both a verified teacher trace and a verifier (no within-domain mixing); two teachers per domain, DeepSeek-R1 traces from public data plus a second teacher (Kimi/GLM) distilled on the same prompts via free NRP models; all-domain mixture as one extra condition.

Picks (2026-10-22): math OpenR1-Math-220k default; code SYNTHETIC-1 verifiable_code ∩ DeepCoder primeintellect; logic SYNTHETIC-2 reasoning_gym + distilled Reasoning Gym; IF: R1 side still open (Dolci Precise IF is QwQ-32B; SYNTHETIC-2 ifeval rows or AM `if` are R1-0528); science **SCP-116K** (user's choice): 47,238 science rows with R1 trace + reference under the extended domain mapping (chris-domain-mix-20261011/scp116k_domain_map_extension.tsv); traces not yet graded against references — judge run pending.

**Why:** the ratio experiment needs the same prompt pool on both sides; public verified traces exist for math/code/IF but not physics, logic, factual QA.
**How to apply:** don't re-propose OSR-2 or TextbookReasoning for science (MCQ / DeepSeek-V3 teacher); report verified counts as traces, not unique problems; decontaminate against MATH-500/AIME, GPQA/MMLU-Pro, LiveCodeBench window, IFBench. See [[never-publish-to-huggingface]], [[gsm8k-budget-metrics]].
