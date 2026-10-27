---
name: qwen3vl-8b-geo3k-grpo-run
description: "Qwen3-VL-8B Geo3K GRPO baseline (4096 tok + DAPO, no dynamic sampling) on zhuangl-v5p-64; stopped at step 160 by design to compare with a dynamic-sampling run at matched steps; TPU until Sun 2026-10-11 night"
metadata:
  node_type: memory
  type: project
  originSessionId: ca737d3e-dddf-43a4-b7c1-8a8f3d60fd3b
  modified: 2026-10-10T06:09:10.180Z
---

Experiment `qwen3vl-8b-geo3k-v5p64-20261009`, dir `/home/rebecca/geo3k-8b-v5p64-20261009`, started 2026-10-09 10:24 UTC on zhuangl-v5p-64 (us-central1-a). Manifest `protocol-train.json` records every decision; supervisor `geo3k-8b-v5p64-20261009-supervisor.service` (status `supervisor-status.json`, events `supervisor-events.jsonl`, `START_AUTHORIZED`/`PAUSE` files) owns launch and recovery. W&B project `yec01764/qwen3vl-8b-geo3k`, one run per attempt.

User decisions (2026-10-09): Qwen3-VL-8B-Instruct; 4096-token budget + DAPO soft overlong penalty (buffer 1024, penalty 1.0) after a 2048 baseline (34% truncated) and a 4096 diagnostic; 240 optimizer steps (60 rollout batches, ~14.6 epochs); rollout batch 16 (vision caps 16384/17/16384); completion micro-batch 1 (micro-batch 2 crashes on ragged Geo3K images — the old v5p-128 failure); checkpoints every 80 steps to gs://rebecca_central1/... keep 2 (user accepted losing up to ~80 steps on failure); NO Hugging Face publishing; NFS not used (boot disk too small).

Step-0 held-out at 4096: 340/601 (56.6%), 174 truncated. First rollout batch: ~52 min total (rollout ~29 min, 4 updates ~20 min incl. first compile); steady state ~38 min/batch => ~40 h total, expected finish ~2026-10-11 early UTC. First checkpoint at step 80 (~12-13 h in).

**Stopped 2026-10-09 17:12 UTC (user decision):** attempt a4a0f147 killed at optimizer step 36, no checkpoint (~7 h discarded) — rollout was ~77% of time and decode ~19 ms/step vs ~2.6 ms memory-bound estimate (decode is one jitted call, so overhead is inside the compiled program). Experiment lifecycle PAUSED, supervisor stopped+disabled, PAUSE file present, START_AUTHORIZED moved aside, Jobman attempt LOST, W&B run tagged stopped-deliberately. Plan chosen: profile decode, then optimize (rollout batch 64, decode-loop fixes, per-process compile cache keyed by JAX rank, length-grouped training), then restart fresh. Held-out so far: step0 340/601, step20 341/601. ~50% of GRPO groups had zero reward variance (no dynamic sampling). JAX persistent compile cache is off because of JAX #38004 (multi-host crash), not slowness; fix = per-process dir named by jax.process_index.

**Attempt 2 (ec467177) started 2026-10-09 18:33 UTC with profiled speedups** (manifest 57415afe): rollout on all 4 local chips via local FSDP (rollout.fsdp=true; TP1 was a May-2026 workaround for a vision-scatter bug under tp sharding — tp4 still unverified), per-image vision attention in rollout (QWEN3VL_VISION_WINDOW_MAX=1024; the old FullMask Splash over all images was quadratic: 33.5 s of 35.7 s prefill at 64 images; TPU differences equal the existing path's own padding noise floor), rollout batch 64, longest-first training micro-steps + buckets 2048/3072/4096/5120. Per-rank compile cache NOT used (JAX 0.9.2 writes cache only from process 0). Gate passed: step-0 held-out 341/601 (attempt 1: 340). First batch: rollout 488 s vs 1,722 s; eval 5.3 min vs 13.5; steady state est. ~15 min/batch => finish ~2026-10-10 10:00-12:00 UTC; step-80 checkpoint ~00:00 UTC Oct 10. Profile write-up: profile/RESULTS.md.

**Baseline ends at step 160 (user decision 2026-10-10 ~06:00 UTC):** TPU is only available until Sunday 2026-10-11 night, so the no-dynamic-sampling baseline stops after the step-160 checkpoint + held-out eval (PAUSE file says "Do not resume") and is compared against a fresh dynamic-sampling run at matched optimizer steps. Baseline trend to step 152: train answer acc 0.553->0.575, total reward 0.24->0.30 (mostly DAPO penalty shrinking; truncation 23%->18.5%), held-out flat 56.6-58.2% through step 140; ~52% zero-variance groups throughout. Plan order: paged-decode TPU benchmark (pause_bench_resume.py, bench_paged.py, results in profile/paged-bench/), then other speedups (decode wall ~20 ms/step vs ~6 ms TPU busy in xprof; training completion micro-batch 1 -> 2-4), then dynamic sampling. Dev code lives in dev-paged/source (paged decode, QWEN3VL_PAGED_DECODE=1).

**No automatic recovery needed (user, 2026-10-10):** zhuangl-v5p-64 is a standard (non-spot) node, so this experiment is excluded from Jobman auto-resume planning; don't add fallback capacity or a recovery path for it.

**2026-10-10 outcome:** baseline final step 160 held-out 348/601 (141 truncated); lifecycle PAUSED, supervisor disabled. Paged decode (JAX Pallas paged_attention) benchmarked 4.5x SLOWER than dense (93 vs 20 ms/step) -> not used. Dynamic-sampling run = new experiment `qwen3vl-8b-geo3k-ds-v5p64-20261010`, dir /home/rebecca/geo3k-8b-ds-v5p64-20261010, unit geo3k-8b-ds-v5p64-20261010-supervisor.service, config rollout.dynamic_sampling_rounds=2 (128 prompts/host, keep 64 groups with non-constant total reward, fill with zero-variance), 160 steps, launched 07:31 UTC attempt 7202cb93; source = dev-paged/source (paged decode off). Codex review: no code defects.

**DS run status (2026-10-10 10:10 UTC):** attempts 7202cb93 and 970129f0 hit NaN at optimizer step 1 (finite gate, no update); attempt 8eb05ca1 with QWEN3VL_DEBUG_NONFINITE=1 (per-micro-step host sync) trains fine -> suspected async-dispatch race; diagnostic left on; notes in INCIDENTS.md. Step-1 DS stats: 47% groups informative by total reward but only 30% by answer correctness (17% kept only for length-penalty variance); 7% of kept groups filled.

**v2 (2026-10-10 19:50 UTC, attempt e560d333):** DS run stopped at step 96 (user; durable 80, held-out 343 at 80, no gain over baseline). Diagnosis: baseline policy barely moved (KL-to-ref 0.0014 after 160 steps, clipfrac 0.2%) -> LR 1e-6 too low; 27% questions always right; wrong answers are long wandering reasoning (median 3697 tok vs 529 correct). v2 = experiment qwen3vl-8b-geo3k-v2-v5p64-20261010, dir /home/rebecca/geo3k-8b-v2-v5p64-20261010, unit geo3k-8b-v2-v5p64-20261010-supervisor.service: LR 3e-6 + 10-step warmup, clip 0.2/0.28, token-mean, KL 0.01, 8 answers x 48 prompts/host (96 prompts/update), 569 always-right questions removed (1532 kept), no DS, 240 steps, ckpt 80/160/240, NaN diagnostic on; ETA ~Sun 17:00 UTC. Reproduce: DS-dir clone_v2_experiment.py then v2_adjust_8x48.py.

**fp32 master weights (2026-10-10 23:42 UTC, attempt 2e1fcc49, fresh from step 0):** Codex found the actor was trained as bf16 params with plain optax.adamw: measured on real weights, one full Adam step changes only 1.7% (1e-6) / 3.3% (3e-6) of weights, LayerNorm never -> all earlier runs (baseline, DS, bf16 v2) effectively trained ~2-4% of the model. Fix: training.master_weights_dtype=float32 (actor fp32, bf16 compute via training.compute_view, bf16 cast before rollout sync, restore guard require_master_dtype). bf16 v2 (aa972f78) reached 350/601 at steps 20 and 40 (truncated 139, 124) before being stopped. v2 also has KL 0 (user, DAPO). Checkpoints now ~96 GB each.

**v2 fp32 outcome (completed 2026-10-11 17:25 UTC):** held-out 341,377,401,429,410,433,391,458(step140, best, not checkpointed),397,136,134,100,63 -> collapse: greedy answers repeat "Final Answer: \boxed{..}" until cut mid-box (extraction failures 519/601) while T=1 training acc stayed 0.65-0.70; entropy 0.51->1.54; causes: reward blind to repetition (+ greedy/sampling mismatch), no KL + real LR 3e-6 + clip-higher, token-mean amplifying. Format reward is always 0 (requires <think> tags the model never writes). Lesson: checkpoint more often and act on held-out extraction-failure jumps.
**v3 (launched 2026-10-11 20:40 UTC, attempt 08ea99c3, from step 0):** v2 + LR 1e-6, training reward correct only with exactly one \boxed (held-out scoring unchanged), checkpoints every 40; KL 0 and token-mean kept (user). Dir /home/rebecca/geo3k-8b-v3-v5p64-20261011; guard_v3.py stops+pauses on held-out extraction failures >60 or logp_mean < -0.92.

**v3 LR change:** user restarted v3 at LR 2e-6 at 21:46 UTC (attempt 51eca75b); the 1e-6 attempt 08ea99c3 stopped at step ~6, no checkpoint.
**v3 stopped 2026-10-11 23:10 UTC (user: "optimize first")** at step ~8, no checkpoint; PAUSE in v3 dir. Work in progress: dev-opt/source adds model.KV_WRITE_MODE (per_row|shared|shared_cond, env QWEN3VL_KV_WRITE) to replace the vmapped per-row KV-cache write (~7.5 ms of the ~20 ms decode step per profile); TPU benchmark analysis/bench_kv_run.py; causal-mask test vs HF on worker 7 CPU (/home/rebecca/mask-test): our decoder mask is built from M-RoPE time positions (bidirectional inside images) while HF/MaxText use index causal.
**TPU deadline:** user works until 11:59pm PDT 2026-10-11 = 06:59 UTC 2026-10-12. The 06:45 UTC deadline_stop.py auto-kill was removed at user request (2026-10-12 ~02:05 UTC: "no need for this"); do not re-arm it.

**Why:** context for resuming monitoring, answering status questions, or recovering the run without re-deriving the decisions.
**How to apply:** check supervisor-status.json and the board first; seven Codex review rounds are in codex-review*.md; accepted supervisor limitations are in protocol-train.json supervisor.known_limitations (worst case: recovery needs a human).

Related: [[zhuangl-v5p-64-released]], [[daily-gcp-budget-cap]], [[cross-region-resume-10-step-rule]]

**2026-10-12 optimization pass (v3 paused; user: "fine to go over the time, more important to optimize"):**
dev-opt merged into v3 source (index causal mask + QWEN3VL_KV_WRITE=shared_cond; protocol 55def086; staged, NOT yet relaunched).
Training-update profile (analysis/train-prof/, reviewed by Codex+Fable): warm update ~115-120 s = 96 micro-steps x ~1.25 s;
grad program ~0.78-0.82 s device (matmul 36%, all-reduce 32% incl. fsdp weight-grad all-reduce from weight_sharding
constraints in model.py project()); ~0.4 s/micro is trainer-loop overhead (eager loss/aux merge ~37 tiny SPMD programs +
DEBUG_NONFINITE probes; mechanism = waiting on a late party, unproven). Startup compile ~16 min (updates 1-2).
Training uses decoder_attention: xla (dense 5120x5120); splash-position-gqa-v1 exists. xla micro-batch 1 peaks at
88.4/95.7 GiB HBM at the 5120 bucket. completion_micro_batch_size 2 is NOT config-only: vision row-owner packing needs
per-row padding (vision.with_row_owner_axis). Controller VM has 15 GB RAM: never convert big xprof traces there
(OOM-killed the session twice); use worker 1 (/home/rebecca/xprof-venv). Don't re-arm the deadline stop.
**2026-10-12 ~06:00 UTC handoff:** user declined restarting v3 ("continue optimization, in a new thread"); full state in
/home/rebecca/geo3k-8b-v3-v5p64-20261011/analysis/OPTIMIZATION-HANDOFF.md. Training stalls (~38 s per 111 s update) = Python
gen-2 GC (3.1M objects/host, 1.5 s pauses); gc.freeze() removes them but a +0.46 s periodic slowdown remained in the bench.
Splash training attention is 63% slower than xla; realistic peak HBM ~40 GiB; mb2 blocked by per-row vision padding.
**2026-10-12 optimization session (v3 still PAUSED):** goal agreed with user in analysis/GOAL.md: correctness gate first
(C1-C8 vs a true fp32 reference), then speed; stop when the next idea is worth <5% of the rollout step; ask BOTH Fable and
Codex (read-only) to review code, the correctness evidence, and the merge. User approved per-row sampling seeds (grouped decode).
Work is on branch geo3k-v3-opt-20261012 of chenyenru/qwen3vl-tpu (worktree /home/rebecca/repo/qwen3vl-tpu-geo3k-v3-opt;
commit 9508094 = v3 source snapshot, fc72292 = changes); dev tree dev-opt3/source. Results: GC stalls fixed (warm update
111->74 s), + reduce-scatter grads/grouped decode/1 vision bucket at mb1 = ~590 s per rollout step vs ~860 (-31%,
analysis/integ-timing). mb2 precision defect = bf16 LM-head logits (XLA fuses to f32 only for mb1); QWEN3VL_LOGITS_F32=1
fixes it. Open: on-policy gradient check, outlier tokens, NaN race behind QWEN3VL_DEBUG_NONFINITE sync (C8).
**2026-10-12 ~20:40 UTC:** candidate merged into v3 source/ (branch geo3k-v3-opt-20261012 @ a1576a9; manifest 9b2d458caf58;
launcher flags QWEN3VL_GC=update GRAD_SHARDING=param DECODE_GROUP=2 ACTOR_VISION_MIN_PATCHES=1024 LOGITS_F32=1 DEBUG_NONFINITE=0;
config completion_micro_batch_size=2), restaged + hash-verified; est. ~530 s/rollout step vs ~860. v3 still PAUSED pending user go.
Open (non-blocking): C2/C3/C4 formal benches not run; bf16-vs-fp32 gradient cosine ~0.69-0.87 (pre-existing).
**2026-10-12 ~21:00 UTC:** user asked to continue optimizing in a new thread; full state in
/home/rebecca/geo3k-8b-v3-v5p64-20261011/analysis/OPTIMIZATION-HANDOFF-2.md (branch head b60c3cc incl. experiments/geo3k-v3/).
**2026-10-12/13 optimization round 4 (dev-opt4/source, local git; v3 still PAUSED):** user chose continuous batching
(CB) for generation; correctness benches correctness3/c4 "before any merge". CB = ring KV cache + per-row step keys +
16-row admissions + compaction (QWEN3VL_DECODE_CB_SLOTS=128 ADMIT=16 SEGMENT=32 MIN_SLOTS=32); Fable+Codex code and
evidence reviews: no blockers (analysis/reviews/review5-*, review6-*). Measured: rollout step 547.8 -> 474.1 s (CB) ->
423.5 s (+ rollout.prompt_length 384, buckets [1024,1536,3072,4096,4480], max_sequence_length 4480; real prompts <= 350
train / 345 test). Results: analysis/cb-check, integ-cb, integ-p384, bucket-bench. Pitfalls hit again: editing files
while a run.py stages them; two units waiting on each other; stale pgrep patterns in old run.py copies; bench decode
timing needs a THIRD call (2nd call recompiles: committed inputs). Pending: c4cb/c4p384/correctness3 benches,
eval-width decision (QWEN3VL_EVAL_PROMPT_LEN), merge procedure.
**2026-10-13 02:21 UTC merge applied (v3 still PAUSED):** CB + rollout prompt width 384 (eval kept at 1024 via
QWEN3VL_EVAL_PROMPT_LEN, user) merged into source/ (manifest ff6eb8c65afd), preflight 13/13, 13 files sha-verified on 8
workers; branch commit 6767eb8 local, not pushed. Gate: C2/C3/C4/C7 PASS (correctness3, correctness3b, c4cb, c4p384).
User said stop optimizing. guard_v3.py repointed to /home/rebecca/.venvs/wandb-guard. Notes: analysis/merge-20261013/NOTES.md.
**v3 restarted 2026-10-13 02:55 UTC (user go), attempt e78ceaa6, fresh from step 0** with user-chosen geometry: 256 answers
per update (32 prompts x 8), 1 update per rollout (on-policy), dynamic sampling off, 48 updates = one pass over the 1,532
pool; LR 2e-6/10 warmup kept; eval every 8 updates (width 1024); ckpt 40 + final; manifest 954d3cc177da (change staged in
analysis/batch256-20261013, supervisor TOTAL=48). Step-0 held-out 350/601. Steady ~85 s/update (gen ~45, train ~18).
Guard unit geo3k-v3-guard-20261013 (guard.log). W&B run ...-train-seed0-e78ceaa6. Per-host "rewards mean" log line is local.
Branch geo3k-v3-opt-20261012 @ 6767eb8 pushed (code merge); the batch change is experiment config only (not on branch yet).
**v3 COMPLETED 2026-10-13 04:39 UTC** (attempt e78ceaa6, 48 updates, ~1 h 44 min incl. evals): held-out 350 (step 0), 338, 354,
377 (step 24, best, NOT checkpointed), 364, 361 (ckpt 40), 356/601 (step 48 final, ckpt gs://rebecca_central1/
qwen3vl-8b-geo3k-v3-v5p64-20261011/checkpoints/48); truncation 141 -> 10. Guard extraction threshold set to 197 by user
(old 60 < baseline 137). TPU idle after completion.
**v3 continuation (user, 2026-10-13 05:40 UTC):** resume from ckpt 48 to 192 updates total (4 passes), same geometry, as a new
Jobman shard train-seed0-cont192 (a SUCCEEDED shard can't be re-claimed; Jobman lifecycle set COMPLETED->ACTIVE); attempt
25fad8d0, W&B ...-train-seed0-25fad8d0-r48; eval every 16, ckpt every 32 + final (max_to_keep 2), supervisor TOTAL=192 with
final-receipt recovery in verify_completion; manifest d57ecd3f1fe2 (analysis/cont192-20261013). Restore verified (re-eval at
48 = 356/601 identical). Guard unit restarted with GUARD_EXTRACTION_MAX=197 (it exits when the supervisor phase is completed).
**v3 continuation COMPLETED 2026-10-13 08:58 UTC** (attempt 25fad8d0, 192 updates = 4 passes): held-out 356 (48), 379, 381,
389 (96), 392, 410 (128), 408, 405 (160), 397, 422/601 (192, 70.2%, best); truncation 9-34. Checkpoints kept: 160, 192
(gs://rebecca_central1/qwen3vl-8b-geo3k-v3-v5p64-20261011/checkpoints/192). Matched-data vs v2: v2 429 at 3.75 passes.
