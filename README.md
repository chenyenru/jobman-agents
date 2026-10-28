# jobman-agents

Instructions and memory for the agents that run rebecca's Jobman TPU
experiments, kept here so a new controller (vis-della) starts with the same
context as the old us-east5 controller (`rebecca-us-east5-jobman-controller-2`).

| Path | What it is | Where it lives on a controller |
|---|---|---|
| `AGENTS.md` | Global agent rules: experiments, capacity, checkpoints, storage, evaluation | `~/AGENTS.md` |
| `memory/` | Claude Code auto-memory: `MEMORY.md` index plus one file per fact | `~/.claude/projects/<home path with / as ->/memory/` |
| `skills/exp-status/` | `exp-status` skill (one-command experiment status) | `~/.claude/skills/exp-status/` |
| `storage/controller-archive-20261027/` | Map of the 2026-10-27 cleanup: what was archived to `gs://rebecca_east5`, what stayed, which GitHub branches hold the code | read in place |

Moving to a new controller: follow `MIGRATION-VIS-DELLA.md`.

Start with `storage/controller-archive-20261027/STORAGE-MAP.md` when looking for
an old experiment folder or the code a run used.

## Installing on a controller

```bash
git clone git@github.com:chenyenru/jobman-agents.git ~/jobman-agents
ln -s ~/jobman-agents/AGENTS.md ~/AGENTS.md
mkdir -p ~/.claude/skills ~/.claude/projects/"$(echo $HOME | tr / -)"
ln -s ~/jobman-agents/memory ~/.claude/projects/"$(echo $HOME | tr / -)"/memory
ln -s ~/jobman-agents/skills/exp-status ~/.claude/skills/exp-status
```

Paths inside these files still say `/home/rebecca/...` (the old controller);
adjust them when the vis-della layout is settled.

## Rules for this repo

- Private. Never commit credentials, tokens, keys or `.env` files.
- Memory files change as agents learn; commit and push them after edits so
  every controller sees the same facts.
