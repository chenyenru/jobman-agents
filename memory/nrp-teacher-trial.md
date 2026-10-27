---
name: nrp-teacher-trial
description: "NRP free-LLM second-teacher trial (2026-10-22/23) — endpoint, fair-use + 20-min gateway limits, per-model results, recommendation (MiniMax-M2.7; no NRP model reaches 50k traces in time)"
metadata:
  node_type: memory
  type: project
  originSessionId: 1fb0ba2f-1845-4e4e-b746-14d6ff21ebe1
  modified: 2026-10-23T07:13:55.835Z
---

Trial dir /home/rebecca/nrp-llm-distill-20261022 (comparison.md = table + recommendation; STATUS.md = changes/findings). Same 200 prompts + unchanged grade.py (e0970dbc) as the 2026-10-07 gpt-oss/DeepSeek pilots. Kimi run was still finishing on 2026-10-23 (136/200).

Endpoint https://ellm.nrp-nautilus.io/v1 (model list public; chat needs a token). Key reaches runs only via systemd EnvironmentFile /home/rebecca/.config/nrp-llm/nrp.env (NRP_API_KEY); never read it ([[never-read-credential-files]]).

Hard limits found: the gateway closes every request at 1200 s (trace length ≤ 1200 × decode speed; run.py saves these as finish_reason gateway_timeout, no retry); fair use = per-user concurrency 2 (kimi, glm-5, deepseek-v4-flash) / 8 / 16 and all in-flight requests ≤ 35% of context; NRP-wide stream resets every 20–60 min. Throughput was 8–30 traces/h per model → 2–7 weeks per 10k traces.

Results (DeepScaleR / Sim2Reason of 100 each, traces/h): GLM-5.3 65/25, 11.6 (65/200 cut at 20 min); Kimi-K2.7-Code 72/partial, 8.2 (17 tok/s); DeepSeek-V4-Flash-Vision-Exp 71/40, 23.7; MiniMax-M2.7 76/22, 13.4; Qwen3.8-Flash-Next 76/22, 11.8 (62 cut); Qwen3.8-27B 74/34, 20.1; gpt-oss 71/20, 29.5; Gemma-4-31B 78/31, 22.6 (short traces). Aliases gemma4-small/gemma4-12b/qwen3-vl/gemma-vl duplicate other models; gemma-small (12B) is served with thinking off.

**Why:** the [[sft-rl-domain-mix-plan]] second teacher (Kimi/GLM-class, same prompts as R1) was meant to come from free NRP models.
**How to apply:** don't plan 50k NRP traces by early December; MiniMax-M2.7 is the only viable free non-DeepSeek large teacher; GLM/Kimi at volume needs an NRP higher-volume session (SDSC/Internet2 route) or a paid API. Lower reasoning effort for GLM-5.3/Qwen3.8 was untested. No HF publishing ([[never-publish-to-huggingface]]).
