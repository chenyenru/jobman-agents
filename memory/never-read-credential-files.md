---
name: never-read-credential-files
description: "Never open API key / credential / env files, even to print only lengths or booleans; diagnose from API errors and give the user a command instead."
metadata:
  node_type: memory
  type: feedback
  originSessionId: 586010c1-023b-4018-953f-dd4969bfd117
  modified: 2026-10-07T04:39:02.204Z
---

Do not read the contents of the user's key or credential files (e.g. `~/.config/deepseek/deepseek.env`, `~/.config/openrouter/*`, any `*.env`, token files) in any form — not even "metadata-only" scripts that print lengths, prefixes or true/false checks. Checking permissions with `ls -l`/`stat` is fine; opening the file is not.

**Why:** On 2026-10-07 a "safe" format check I ran on `~/.config/openrouter/openrouter.env` printed the user's full DeepSeek key into the transcript (the line had no `=`, so the key landed in the field I printed). The user then objected to me reading the key file at all.

**How to apply:** When an API call fails with 401/auth errors, report what the API said (status, masked key suffix it returns) and give the user a self-check command to run themselves (e.g. a `grep -c '^DEEPSEEK_API_KEY=sk-' file` they run). Let runners consume keys only via environment (systemd EnvironmentFile), never by me cat-ing or parsing the file. Related: [[tpu-health-checks-rebecca-only]] is unrelated; no linked memories yet.
