---
name: gemma4-e4b-aime26-repro
description: "Gemma-4-E4B-IT AIME 2026 no-tools reproduction (target 42.5% model card); run dir, protocol, pool slot"
metadata:
  node_type: memory
  type: project
  originSessionId: d14cf4e1-6c5c-4fab-b471-882d14ead175
  modified: 2026-10-25T23:18:04.716Z
---

Started 2026-10-25: reproduce Gemma-4-E4B-IT's AIME 2026 no-tools result (model card 42.5%). This is the user's second job, running alongside the Qwen3.8 SFT distillation.

- **Run dir:** /home/rebecca/gemma4-e4b-it-aime26-repro-20261025
- **Unit:** gemma4-e4b-it-aime26-repro.service
- **Jobman experiment:** gemma4-e4b-it-aime26-repro-20261025
- **Pool:** run AIME, second after VEROSFT, v5p-32/v5p-64 only.
- **Protocol** (manifest v1, 17cd5731):
  - MathArena AIME 2026 instruction, then "\n\n", then the problem.
  - Thinking on via `enable_thinking=True`; sampling temperature 1.0, top_p 0.95, top_k 64.
  - 16 samples per problem, 32,768 new tokens.
  - Engine: vllm-torchtpu, one TP1 engine per host.
  - Metric: avg@16 is primary.
- **Code:** adapted from the qwen38 trace supervisor.
- **Prior attempts:** the September attempts (e4b-aime26-*) never produced scores.

**Why:** Google publishes no prompt, sample count or token budget for this benchmark, so the protocol is disclosed as MathArena's.

**How to apply:**
- Report avg@16 against 42.5%, along with the truncation rate.
- If truncation is high, announce any budget change as a new manifest version.

Related: [[pool-tpus-per-region]].
