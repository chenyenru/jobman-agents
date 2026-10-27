---
name: evals-use-repo-maxtext-tunix
description: "New MaxText evals must run on the sft-rl-code MaxText/tunix fork submodules, not the old standalone cc79eb8b eval runtime"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 8ac3ace4-b558-4ee9-9238-930e2a65fe07
  modified: 2026-10-20T10:45:12.853Z
---

On 2026-10-20 the user said "remember to use maxtext tunix that we've been using" while I was adapting the old Gemma 4 OfflineEngine eval. Build new eval runners on the [[sft-rl-code-repo]] submodules (third_party/maxtext and third_party/tunix, the same commits the training recipe uses). Do not reuse the old `/home/rebecca/gemma4-cot6144-eval-runtime` (MaxText cc79eb8b plus copied cache-fix files).

**Why:** the user wants one reviewable code base. Fixes belong in fork commits, not runtime copies or monkeypatches.

**How to apply:**
- Port anything the old runtime patched into a fork commit on its own branch, then bump the submodule on the eval branch. For the PostTraining9.8k eval this was the Gemma 4 sliding-window decode-cache fix and synchronous detokenization (branch `sft-rl/gemma4-eval`, see [[gemma4-pt98k-eval-runner]]).
- Build the host runtime with the same recipe as the SFT hosts. JetStream's tensorflow_text import needs tensorflow 2.20.0 with tensorflow-text 2.20.1: the lowest-resolved 2.21.0 text wheel fails with an undefined `icudt77_dat` symbol.
