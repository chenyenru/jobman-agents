---
name: vis-della-no-bucket-reads
description: "The vis-della controller (outside GCP) must never read from GCS buckets directly — no gcloud storage cat/cp/ls, gsutil, or client-library reads; bucket access happens in-region on TPU VMs"
metadata:
  type: feedback
---

The controller on vis-della (della-vis2, user rc1254, outside Google Cloud) must not read from any GCS bucket directly (user, 2026-10-28: "we want to prohibit this controller reading from the bucket directly"). That covers `gcloud storage cat/cp/ls/rsync`, `gsutil`, `google-cloud-storage` client reads, and gcsfuse mounts, including small files such as manifests, READMEs and status JSON.

**Why:** a bucket read from vis-della is internet egress out of GCP (~$0.12/GB, about 6× an in-GCP cross-region copy) and moves data out of its region, which the user treats like a cross-region transfer ([[no-cross-region-test-staging]], [[daily-gcp-budget-cap]]).

**How to apply:** do bucket reads on a TPU VM in the bucket's region over SSH and bring back only the small result (a step number, a hash, a line count). Uploads into GCP (code staging, SSH commands) are ingress and not covered by this rule. The Phase 2 migration bundle must not be downloaded from `gs://` on vis-della; move it another way the user approves. One violation happened before the rule was stated: on 2026-10-28 a Phase 1 check ran `gcloud storage cat gs://rebecca_east5/controller-archive-20261027/README.md | head -5` (a few KB).
