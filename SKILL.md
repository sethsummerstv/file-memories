---
name: file-memories
description: Migrate a bloated monolithic memory.md (or any large knowledge file) into a slim INDEX + per-topic files pattern. Cuts session-start token cost by ~93% by lazy-loading topic content only when relevant. Use when an agent's memory.md has grown above ~10KB, when a CLAUDE.md is bloating session context, when a multi-agent team has expensive identical preambles, or when any "one giant context file is eating my tokens" problem appears. Trigger phrases include "/FileMemories", "/file-memories", "split this memory file", "shrink my memory.md", "make this lazy-load", "graphify-style memory", "my agents are loading too much at session start", "convert this monolith to an index pattern".
---

# file-memories

Migrate a monolithic `memory.md` (or any oversized knowledge file) into a graphify-style **slim index + per-topic files** layout. The agent reads the small index at session-start, then lazy-loads specific topic files only when the task references them.

## The pattern

**BEFORE** — one bloated file loaded on every session start:
```
agent_folder/
├── CLAUDE.md
└── memory.md          ← 30-100KB monolith, all topics inline, ~8-15K tokens
```

**AFTER** — slim index + lazy-loaded topic files:
```
agent_folder/
├── CLAUDE.md          ← updated rule: "memory.md is your INDEX, lazy-load topic files"
├── memory.md          ← ~2KB index, one bullet per topic, ~500 tokens
└── memory/
    ├── topic_a.md     ← full content, loaded only when topic A is relevant
    ├── topic_b.md
    └── ...
```

Typical session-start savings: **93-97%**. A 35KB monolith becomes a 2.5KB index. The agent reads the same total knowledge over a workflow, but only the parts it needs, when it needs them.

## When to use this skill

Use this skill when any of:
- An agent's `memory.md` has grown above ~10KB and is loaded on every turn.
- A multi-agent team has 20+ agents each carrying identical bloated preambles.
- A `CLAUDE.md` file is past 30KB and most of it is reference content, not core rules.
- A personal knowledge base file is being read into context every session.
- Any conversation hits "we're burning tokens reloading the same big file."

Do NOT use this skill when:
- The memory file is already small (<5KB) — just leave it as a flat file.
- The content is genuinely needed in full, every turn (rare — check first).
- A different agent or process owns the file and may be mid-edit (check for `.lock` files or active sessions).

## How to use this skill

### Step 1 — Identify the target

Ask: which folder has the bloated file? Common targets:
- `team/<agent>/memory.md` for multi-agent team folders
- `~/.claude/projects/<slug>/memory/MEMORY.md` for personal global memory (already an index in most setups)
- Any project's `KNOWLEDGE.md` / `NOTES.md` / oversized `CLAUDE.md`

If unsure which file, run a size scan:
```bash
find <folder> -name "*.md" -size +10k -printf "%s %p\n" | sort -rn | head
```

### Step 2 — Pick the source mode

The script supports two modes for finding topic content:

**Mode A — `--from-existing` (default for migration):** Parse the existing monolith. Topics are detected from `## ` <filename>` headers (or `## <topic name>` if no filename pattern). Best when the file is already accumulated and is the source of truth.

**Mode B — `--from-source <dir>`:** Pull individual files from a curated source directory (one .md per topic) and concatenate references into the index. Best when topic content lives outside the agent folder and is shared across multiple agents.

### Step 3 — Run the migration

The migration script is at `scripts/memory_index.py` in this skill. Run with the target folder:

```bash
# Single folder, parse its existing monolith
python scripts/memory_index.py --target <folder>

# Multi-folder batch (e.g. all agent folders in an AI team)
python scripts/memory_index.py --target-glob "team/*" --from-existing

# Dry-run first, always — shows the index that would be written, no file changes
python scripts/memory_index.py --target <folder> --dry-run

# Pull from a curated source instead
python scripts/memory_index.py --target <folder> --from-source <source_dir>
```

The script:
1. Parses topics out of the existing monolith (or pulls from source dir).
2. Writes `<folder>/memory/<topic>.md` for each topic — full content.
3. Writes `<folder>/memory.md` as the slim index — one bullet per topic with title, description, and a link.
4. Backs up the old monolith to `<folder>/memory.md.pre-index.bak` (only on first run, never overwrites an existing backup).
5. Reports per-folder bytes-before, bytes-after, and savings %.

The script is **idempotent** — safe to re-run. It detects already-migrated folders (a `memory/` subfolder with files in it) and skips them with a notice.

### Step 4 — Update the agent's CLAUDE.md

The agent's CLAUDE.md needs one rule update so it reads the index correctly. The script can do this automatically with `--update-claude-md`, OR apply the change manually:

**Find a rule like this (or any "Check your memory first" wording):**
```
4. **Check YOUR scoped memory first** at `./memory.md` — it has only the knowledge relevant to your lane.
```

**Replace with:**
```
4. **`./memory.md` is your INDEX** — a 1-page list of topics you know about. Load a specific topic file from `./memory/` only when the task references it. Don't bulk-read — pull only what's relevant.
```

If the CLAUDE.md doesn't have a memory-loading rule at all, add one in the hard-rules section. Without this update the agent won't understand why `memory.md` is so short and may try to fetch the backup file or fail to find topics.

### Step 5 — Verify

After migration, spot-check:
1. `<folder>/memory.md` is small (<5KB) and renders as a clean bullet list of topic links.
2. `<folder>/memory/` exists with one file per topic.
3. `<folder>/memory.md.pre-index.bak` exists as the safety net.
4. Open a sample topic link — content should be intact.

### Rollback

If something breaks, every migrated folder has its original monolith preserved:
```bash
mv <folder>/memory.md.pre-index.bak <folder>/memory.md
rm -rf <folder>/memory/
```

## Concrete examples

### Example 1 — A bloated agent in a multi-agent team
**Trigger:** "My finance agent's memory.md is 35KB and we burn 8K tokens every time it boots."

```bash
python scripts/memory_index.py --target team/cole --dry-run
# Verify the preview index looks right, then:
python scripts/memory_index.py --target team/cole
```

Result: `team/cole/memory.md` becomes a 2.2KB index of 10 topic links. Topic content lives in `team/cole/memory/`. Session-start cost drops 93%.

### Example 2 — Batch migrate every agent in a team
**Trigger:** "Run this on all 30 agents in my team folder, but skip the ones already migrated."

```bash
python scripts/memory_index.py --target-glob "team/*" --from-existing
```

The script iterates each subfolder, applies the migration, and reports a per-agent summary table. Already-migrated folders are skipped automatically.

### Example 3 — Migrating from a curated source folder
**Trigger:** "I have all my topic content in `~/.claude/projects/foo/memory/` (already split into files). I want each agent in `team/*` to have an index pulling from that source."

```bash
python scripts/memory_index.py \
  --target-glob "team/*" \
  --from-source "~/.claude/projects/foo/memory" \
  --agent-map agent_topic_map.json
```

Where `agent_topic_map.json` lists which topic files each agent should reference (a subset of the source folder for relevance).

## Related patterns (don't include but worth knowing)

- **Anti-bluff prompt updates** (`apply_prompt_updates.py` pattern) — separate from this skill. Adds "I don't know" / verify-first / disagree-when-evidence rules and softens all-caps yelling. Sometimes shipped together with FileMemories migration but conceptually distinct.
- **graphify** skill — handles arbitrary input → knowledge graph. FileMemories is essentially graphify's pattern applied to text-only memory files: split + lazy-load.
- **Cleanup-agent automation** — in multi-agent teams, a dedicated hygiene agent can run this skill weekly, flag stale topic files, and verify index links. The skill doesn't bake this in — it's a usage pattern around the skill.

## Bundled resources

- `scripts/memory_index.py` — the migration script. Idempotent, supports dry-run, single folder or glob, two source modes, and `--update-claude-md` to fix the hard-rule wording in one shot.
- `references/pattern.md` — extended notes on the pattern: token math, when it doesn't work, how to handle topic-renaming and stale-link cleanup over time.
