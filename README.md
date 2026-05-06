# file-memories

A Claude Code skill that migrates a bloated monolithic `memory.md` (or any large knowledge file) into a **slim INDEX + per-topic files** pattern. Cuts session-start token cost by ~93% by lazy-loading topic content only when the agent needs it.

```
BEFORE                          AFTER
agent/                          agent/
├── CLAUDE.md                   ├── CLAUDE.md
└── memory.md  (35 KB,          ├── memory.md  (2 KB, slim index)
    loaded every               └── memory/
    session)                       ├── topic_a.md  (loaded only when relevant)
                                   ├── topic_b.md
                                   └── ...
```

Built for [Claude Code](https://claude.com/claude-code) but the pattern works anywhere context size matters.

## Why this exists

Multi-agent Claude Code teams quickly hit a problem: every agent loads a giant `memory.md` at session-start, even when 95% of that knowledge is irrelevant to the current task. With 30 agents and 50 KB of memory each, you're burning ~400 K tokens per round of session boots before any actual work happens.

This skill applies the **graphify pattern** — keep a tiny index, lazy-load topic content — to memory files specifically. The agent reads the same total knowledge over a workflow, but only the parts it needs, when it needs them.

## Install

Drop the folder into your Claude Code skills directory:

```bash
# macOS / Linux
git clone https://github.com/<you>/file-memories ~/.claude/skills/file-memories

# Windows (PowerShell)
git clone https://github.com/<you>/file-memories $env:USERPROFILE\.claude\skills\file-memories
```

Restart Claude Code so the skill is picked up. Trigger it with `/file-memories` or any of the trigger phrases in `SKILL.md`.

## Usage

### Single folder

```bash
# Dry-run first to preview the new index
python ~/.claude/skills/file-memories/scripts/memory_index.py --target path/to/agent --dry-run

# Run for real
python ~/.claude/skills/file-memories/scripts/memory_index.py --target path/to/agent
```

### Batch (every subfolder)

```bash
python ~/.claude/skills/file-memories/scripts/memory_index.py --target-glob "team/*" --from-existing
```

### Pull from a curated source folder

If your topic content lives in a separate source-of-truth directory (e.g., a global memory folder), use `--from-source`:

```bash
python ~/.claude/skills/file-memories/scripts/memory_index.py \
  --target-glob "team/*" \
  --from-source ~/.claude/projects/my-project/memory \
  --agent-map agent_topic_map.json
```

### Auto-update CLAUDE.md

Pass `--update-claude-md` to also patch the agent's hard-rule wording in one shot:

```bash
python ~/.claude/skills/file-memories/scripts/memory_index.py --target-glob "team/*" --update-claude-md
```

The script looks for any "check your memory first" rule and rewrites it to the index pattern.

## Safety

- **Idempotent** — re-running on a migrated folder is a no-op (detects the populated `memory/` subfolder).
- **Backup** — every first-run migration writes the original to `<folder>/memory.md.pre-index.bak` before overwriting. Rollback is one move + delete.
- **No destructive writes** — the script never modifies topic content, only splits and re-writes the index.
- **Dry-run mode** — `--dry-run` previews the new index and reports byte savings without touching files.

## Supported source formats

The migration script auto-detects two monolith formats:

1. **Filename-header pattern** (most common in agent-folder builds):
   ```markdown
   ## `topic_a.md`

   ...content...

   ## `topic_b.md`

   ...content...
   ```

2. **Plain section headers** (generic Markdown):
   ```markdown
   ## Topic A

   ...content...

   ## Topic B

   ...content...
   ```

If neither matches, the folder is skipped with a notice.

## Rollback

If something breaks, every migrated folder has its original preserved:

```bash
mv path/to/agent/memory.md.pre-index.bak path/to/agent/memory.md
rm -rf path/to/agent/memory/
```

## Companion patterns (not included)

- **graphify** — same index-and-lazy-load idea applied to arbitrary input (code, docs, papers). The conceptual parent of this skill.
- **Hygiene-agent automation** — for multi-agent teams, dedicate one agent to running `file-memories` weekly, flagging stale topic links, archiving old `.pre-index.bak` files.

## License

MIT — see [LICENSE](LICENSE).
