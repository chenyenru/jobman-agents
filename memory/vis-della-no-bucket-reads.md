---
name: vis-della-no-bucket-reads
description: "The vis-della controller (outside GCP) makes no GCS calls at all — no object reads and no metadata calls (buckets/objects describe, ls); any bucket work runs on an in-region TPU VM"
metadata:
  type: feedback
---

The controller on vis-della (della-vis2, user rc1254, outside Google Cloud) makes **no Cloud Storage calls at all** (user, 2026-10-28). It first said "we want to prohibit this controller reading from the bucket directly". Asked whether the ~1 KB `gcloud storage buckets describe` region check was an exception, the user said no: "we can let the spot vms do them" and "no GCS calls at all from vis-della".

That bans `gcloud storage` (cat/cp/ls/rsync/describe), `gsutil`, `google-cloud-storage` client calls and gcsfuse mounts on vis-della, metadata included. TPU API calls (`gcloud compute tpus ...`) are not GCS and are allowed, within the egress budget in `MIGRATION-VIS-DELLA.md` §5.

**Why:** anything that comes back from GCP to vis-della is billed internet egress (~$0.12/GB), and the user wants a clean rule rather than a list of small exceptions ([[no-cross-region-test-staging]], [[daily-gcp-budget-cap]]).

**How to apply:**
- Put bucket work on a TPU VM in the bucket's region, inside an SSH script the controller already runs, and bring back only an exit code or a short line.
- Done for Jobman: `chenyenru/jobman` branch `vis-della` (commit 2ac5009) moved `validate_bucket_region` into the TPU prepare script as `bucket_region_check_script`.
- In the Phase 3.3 egress audit, flag every `gcloud storage`, `gsutil`, `storage.Client` and `gcsfuse` use that runs on the controller, not only data copies.
- Uploads into GCP (code staging, SSH commands) are ingress and are fine.
- One violation happened before the rule was stated: on 2026-10-28 a Phase 1 check ran `gcloud storage cat gs://rebecca_east5/controller-archive-20261027/README.md | head -5` (a few KB).
