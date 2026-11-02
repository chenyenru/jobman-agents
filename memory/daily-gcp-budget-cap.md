---
name: daily-gcp-budget-cap
description: "Hard cap on daily GCP spend for project vision-mix — must stay under $10/day (account gets banned above), target under $5/day; TPUs are free under TRC so the bill is storage, ops, and possibly Compute VMs"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 383f339e-67c0-4ef7-81d9-55d524501b7a
  modified: 2026-10-17T20:31:49.953Z
---

Daily billed GCP cost for `vision-mix` (rebecca's share) must stay **below $10/day — above that the
account gets banned — and ideally below $5/day** (stated 2026-09-29). TPUs are covered by the TPU
Research Cloud program and cost nothing; what bills is GCS storage at rest ($0.02/GiB-month regional),
GCS operations (Class A $0.005/1k, Class B $0.0004/1k), internet egress (HF uploads, ~$0.12/GB), and
Compute Engine VMs/disks if they are not credited (unconfirmed as of 2026-09-29 — ask before assuming).

**Why:** on 2026-09-28 a one-off inventory + deletion of 11.9 TB cost ~$2 in operations on top of
~$10 storage, pushing the day to ~$12 — over the limit. Recursive listings (`ls -R`) issue one Class A
call per directory and Orbax trees have hundreds of thousands of directories; `gcloud storage rm -I`
HEADs every object. "Cents" estimates for bucket-wide operations were wrong by ~10x.

**How to apply:** before any bucket-wide listing, deletion sweep, publication, or new VM/disk, estimate
the dollar cost against the day's running total and say it out loud; prefer prefix-level
`gcloud storage rm -r` / `du -s` on a few known prefixes over recursive bucket listings; never publish
to HF without quoting egress cost; keep total rebecca GCS storage around 2 TB (~$1.3/day) with a
keep-last-K-plus-every-Nth retention on every training run; every-step checkpointing at 94 GB/step
(stopturn) is fine only because it keeps the last 3. Related: [[cross-region-resume-10-step-rule]],
[[maxtext-inference-kv-cache-scales-with-slice]].

**Billing data (checked 2026-10-05):** BigQuery `vision-mix.billing_export_us` is billing account 017331-…, which
covered vision-mix only until 2026-08-10; the project now bills to 013B78-C37939-963D54 with no export, so recent cost
must be estimated (Cloud Monitoring storage/request metrics + resource list) or read in the console. Re-checked 2026-10-11:
`gcp_billing_export_resource_v1_017331_B5D939_87F923` is the only table; last usage 2026-09-19 (agent-mix only), vision-mix last
2026-08-10. The user's saved BigQuery templates (per-SKU/resource breakdown, internet egress, inter-zone transfer) query that
table and have no `project.id` filter; they'll only work for recent days once 013B78 gets an export (add `project.id='vision-mix'`).
Dry-run first; a month of the table scans ~1.6 GB (free tier). The controller VM
(e2-custom-10-16384, NOT credited; billing 2026-10-03 shows E2 Custom core $4.40/day + RAM ~$0.9) was CPU-saturated by
per-resource `gcloud describe` polling (~1.6 CPU-s per call). 2026-10-05 fixes: board reconcile, adopted-slot queue
supervisors (shared cache ~/.local/state/jobman/zone-listings; uncommitted in repo/jobman) and fleet_dispatch.py all use
one TPU list per zone; duplicate jobman-fleet-autostart disabled. Busy cores 10 -> ~2.4, and the user resized the
controller to e2-standard-4 on 2026-10-05 (~2.3/4 cores busy). After any controller reboot, queue supervisors outside
recover_all_ongoing targets must be re-adopted (`jobman queue start --adopt-existing`), and SIGTERM at shutdown can
mark a queue STOPPED. The user's billing tool attributes cost per user; its "(other)" column = SKUs outside the top 9.

**2026-10-16 analysis + cleanup:** 10-14 bill $9.08 = controller VM ~$3.5, bucket storage ~$3.2, ops ~$1.44 (133k/day
ListObjects in rebecca_east5 ≈ $0.66), egress $0.73. Cheap sizing method: Cloud Monitoring `storage/total_bytes` per bucket
(free) + capped JSON-API objects.list with timeCreated aggregation (checkpoints are only ~200-700 objects each; whole
analysis = 229 list calls ≈ $0.001). Growth leak: Qwen3.5 GRPO supervisors keep 2 per *attempt* folder, so every
preemption orphans ~98 GiB (pruning fix proposed as its own session). Tier 1 deleted (925.8 GiB, record
/home/rebecca/storage-cleanup-20261016/); Tier 2 deleted on 2026-10-17 (1,046.6 GiB: Geo3K baseline 160 / DS 80 / v2 240 finals, Gemma
09-19 production run actor/55-57 (paused bf16 base-start run, so it now has no resume point), sft80-v6e32 actor/110, the
September qwen3vl-geo3k / verl-parity / ngu-sync-grpo files). The Qwen restore points are left to the pruning supervisor
(checkpoint-retention/ in each run dir).

**10-15 bill = $9.99 (1 cent under the ban line):** the user-approved 84 GiB central1→east5 copy was billed in full as
"Network Data Transfer GCP" $1.68 ($0.02/GiB, **no free 100 GiB tier**). Without it the day was $8.31. Quote any
inter-region transfer at $0.02/GiB against the day's running total; a ~$8.3 baseline leaves <$1.7 headroom.
`storage/total_bytes` is measured about once a day, so it lags deletions by up to a day.

**2026-10-23 cut toward $7 (10-21 bill $9.32):** deleted Tier 1 September leftovers (507.8 GiB), optimizer_state of the
finished rlzero r1 233 / sft80 153 / sft160 73 / stopturn 233 (691.9 GiB; weights kept), RLVR A/B step-50 optimizer
(~346 GiB) ≈ $1.02/day → ~$8.3. Pending user decision: whole-checkpoint deletes (r1 230, r2 35, v5pstep2, DeepScaleR old
steps), RLVR latest-2, Nearline for cold checkpoints; list in /home/rebecca/storage-cleanup-20261023/CANDIDATES.md. A
Gemma 26B checkpoint = 84 GiB weights + 173 GiB optimizer: strip optimizer from finished runs first.

**2026-10-25:** 10-23 bill $8.93, but east5 regrew to ~7.96 TB (RLVR C + OpenR1 SFT) → ~$10/day trajectory. Cut 1,705 GiB
(old whole ckpts 850, SFT 1872/2106/3822 346, RLVR latest-2 510; record /home/rebecca/storage-cleanup-20261025/README.md)
→ expected ~$9/day. Four 26B runs checkpointing into east5 at ~254 GiB/ckpt outgrow any one-off cleanup; watch
`storage/total_bytes` daily. The storage-cleanup-20261016/20261023 record folders were deleted by someone else on 10-25.
**2026-10-26:** 10-24 bill $10.05 (over the line, pre-cut; Class A $0.45 from ~70k checkpoint writes). Stripped the finished pt98k SFT's 6
optimizer states (469 GiB). Measured sizes (listing, not the lagging metric): east5 ~5.74 TB after strip, central1 631, euw4 201,
tokyo 63 → quiet day ~$8.5 with RLVR paused. Controller VM ~$3.35/day stays (load 4–7 on 4 cores even with RLVR paused).
User declined (10-26): RLVR keep-1-verified, Nearline.
**2026-10-26 batch 3:** 981 GiB more (RLVR A 116, B 100 opt, OpenR1 3900 + 3910 opt, Qwen GRPO 214/215/232, Qwen SFT opt, r2 step-40 opt) → east5 ~4.76 TB, quiet day ~$7.9. User declined: group of unreferenced old weights (sft80/160 finals, sft-cot6144-inputs, DeepScaleR 190/192, eager-validated base, eval-pin, human-ref input), RLVR keep-1-verified.
**2026-10-26 RLVR A/B/C cancelled:** kept final weights only (−2.8 TB). east5 ~1.94 TB, central1 631, euw4 201, tokyo 63 → quiet day ≈ $5.8–6 (VM ~$3.35 now the largest item). Capacity reservations naming A/B/C still unassigned (user to decide).
**2026-11-01 billing export is live again:** `vision-mix.billing_export_us.gcp_billing_export_resource_v1_017331_B5D939_87F923` has vision-mix usage from 2026-10-28 on (filter `project.id='vision-mix'` and `_PARTITIONTIME`; ~8 MB per week scanned), a few hours behind. It is project-wide, so it supersedes the "no export" note above. rebecca-named items 10-29..31 were flat at ~$5.25/day (controller $3.39, buckets $1.86); TPU-host internet egress ($7-11/day, project) and Network Intelligence Center ($5-17/day, project) are per t1v-n host or per region and not split by user. The user's per-user tool does split them: 10-30 Rebecca $11.23 incl. $5.19 internet (HF model re-downloads, see [[qwen38-vero-sft-distillation]]; regional-bucket fix 11-01). Inter-region lines 10-28..31 were not rebecca's: 10-31 $4.12 = 206 GiB read from taiming_us_central1, 10-28 $3.29 = taiming_us_central1 + sk7524-tinker-tpu-us-east5.

**2026-10-26 controller load:** ~55-60 gcloud calls/min (~1.6 CPU-s each). Sources: jobman-board-reconcile timer (30 s; ~22/min),
22 Jobman queue supervisors (`jobman _supervise` in tmux, each holds a capacity request; ~19/min; never stop them —
`jobman queue stop` deletes capacity), budget-rerun controller (~7/min while PENDING_CAPACITY). Stopped+disabled 6
completed-run supervisors (openr1 SFT, pt98k SFT + regen309, Qwen GSM8K GRPO + main SFT, RL-Zero GSM8K eval); pool
priority now VEROSFT > SAMP > KL. Board consumers: Qwen3.8 trace supervisor (reads board every 100 s for READY/healthy
verdicts), exp-status/digest, AGENTS.md status flow.

