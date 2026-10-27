---
name: deepseek-v41-flash-domains-run
description: "2026-10-23 DeepSeek V4.1 Flash teacher run, 200 questions x 5 domains from the candidate mixtures; off-peak only, $20 cap, $10 balance"
metadata:
  node_type: memory
  type: project
  originSessionId: 05fec15c-0449-4570-a204-a954c5232e74
  modified: 2026-10-23T05:59:39.140Z
---

Dir /home/rebecca/deepseek-v41-flash-domains-20261023; user unit `deepseek-v41-flash-domains-20261023` (relaunch with ./launch.sh, resumable; key via EnvironmentFile ~/.config/deepseek/deepseek.env — never read it). 1,000 prompts (math/code/logic/if/science, 200 each, even split over each mixture's gradable datasets, seed 0, Nemotron ARC skipped), deepseek-flash max effort, top_p 0.95, max_tokens 393216. run.py gates new requests to off-peak (not 01-04/06-10 UTC weekdays, 30 min guard); grade.py = rule-based graders (bwrap sandbox for code/AutoIF), TextbookReasoning ungraded. Account balance was $10 vs $20 cap, so HTTP 402 may pause it.

**Why:** second-teacher traces + pass rates for the domain-mix study ([[sft-rl-domain-mix-plan]]).
**How to apply:** check status.json/run.log, then `.venv/bin/python -I grade.py` → summary.json. Builder lessons: HF parquet API rate-limits (429/resets) above ~6 threads; PrimeIntellect verifiable-coding-problems test column has 832 MB row groups (OOM even at 3 GB cap) so S1 code tests came from open-r1 vcp; run heavy builders under systemd-run MemoryMax since the VM hosts controllers.

Result (graded 2026-10-23 10:41 UTC): math 158/200, code 172/200, logic 127/200, IF 133/200, science (OSR-2) 64/100; textbook ungraded. OpenR1 57.6% understated (Math-Verify misses verbose/text answers); kalomaze unscramble 13/66 exact (ambiguous orders). Balance left $5.88.
TextbookReasoning judged by NRP qwen3 (judge.py, judge_manifest edce2d1c): 70/100 (chem 8/12, med 19/27, cs 12/14, phys 18/24, bio 13/23). Viewer artifact: https://claude.ai/artifact/J5BkdP1sbFDcoMibgu8aup (rebuild data with build_viewer.py).
