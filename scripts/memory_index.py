"""FileMemories migration: monolithic memory.md → slim INDEX + per-topic files.

Pattern (graphify-style):
  <folder>/memory.md             # SLIM INDEX — 1 line per topic, ~2KB
  <folder>/memory/<topic>.md     # full content per topic, lazy-loaded

Two source modes:
  --from-existing (default): Parse the folder's CURRENT memory.md and split it.
    Detects topics by `## \\`<filename>.md\\`` headers OR `## <Title>` headers.
  --from-source <dir>:       Pull individual .md files from a curated source dir.

Idempotent: skips folders whose memory/ subfolder already contains files.
Backs up the original monolith to memory.md.pre-index.bak (first run only).
Optionally updates the folder's CLAUDE.md hard-rule wording with --update-claude-md.

Usage:
  python memory_index.py --target <folder>
  python memory_index.py --target-glob "team/*" --from-existing
  python memory_index.py --target <folder> --from-source <source_dir>
  python memory_index.py --target <folder> --dry-run
  python memory_index.py --target <folder> --update-claude-md
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import shutil
import sys
from pathlib import Path

# Topic-header patterns (in priority order):
#   `## \`<filename>.md\``  — the agent-folder monolith pattern
#   `## <Title>`            — generic markdown section
TOPIC_FILENAME_RE = re.compile(r"^## `([^`]+\.md)`\s*$", re.MULTILINE)
TOPIC_HEADER_RE = re.compile(r"^## (.+?)\s*$", re.MULTILINE)


def parse_frontmatter(text: str) -> dict[str, str]:
    """Pull simple key:value pairs from a YAML frontmatter block."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    out: dict[str, str] = {}
    for line in text[3:end].strip().splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            out[k.strip()] = v.strip()
    return out


def slugify_title(title: str) -> str:
    """A clean filename from any heading text."""
    s = re.sub(r"[^\w\s-]", "", title.lower())
    s = re.sub(r"[\s_-]+", "_", s).strip("_")
    return (s or "topic")[:60]


def parse_existing_monolith(text: str) -> list[tuple[str, str, str]]:
    """Parse a monolith memory.md into [(filename, title, content), ...].

    Tries the `## \\`<filename>.md\\`` pattern first (filename-header format), falls
    back to plain `## <Title>` sections.
    """
    fname_matches = list(TOPIC_FILENAME_RE.finditer(text))
    if fname_matches:
        out: list[tuple[str, str, str]] = []
        for i, m in enumerate(fname_matches):
            fname = m.group(1)
            body_start = m.end()
            body_end = fname_matches[i + 1].start() if i + 1 < len(fname_matches) else len(text)
            body = text[body_start:body_end].strip()
            if body.endswith("---"):
                body = body[:-3].rstrip()
            fm = parse_frontmatter(body)
            title = fm.get("name", fname[:-3].replace("_", " ").title() if fname.endswith(".md") else fname)
            out.append((fname, title, body))
        return out

    # Fallback: plain ## section headers (skip H1 preamble)
    matches = list(TOPIC_HEADER_RE.finditer(text))
    if not matches:
        return []
    out = []
    for i, m in enumerate(matches):
        title = m.group(1).strip()
        body_start = m.end()
        body_end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[body_start:body_end].strip()
        slug = slugify_title(title)
        fname = f"{slug}.md"
        out.append((fname, title, body))
    return out


def load_from_source(source_dir: Path, only: list[str] | None = None) -> list[tuple[str, str, str]]:
    """Pull individual .md files from a source dir as topics."""
    out: list[tuple[str, str, str]] = []
    files = sorted(source_dir.glob("*.md"))
    if only is not None:
        only_set = set(only)
        files = [f for f in files if f.name in only_set]
    for f in files:
        try:
            content = f.read_text(encoding="utf-8")
        except Exception as e:
            content = f"(could not read {f.name}: {e})"
        fm = parse_frontmatter(content)
        title = fm.get("name", f.stem.replace("_", " ").title())
        out.append((f.name, title, content))
    return out


def build_index(folder_name: str, topics: list[tuple[str, str, str]]) -> str:
    """Build the slim memory.md index content."""
    lines = [
        f"# {folder_name} — Memory Index",
        "",
        f"Index of {len(topics)} topic file(s). Load a specific topic from `memory/`",
        "only when the task references it. Don't bulk-read — pull only what's relevant.",
        "",
    ]
    for fname, title, content in topics:
        fm = parse_frontmatter(content)
        desc = fm.get("description", "").strip()
        if desc and len(desc) > 120:
            desc = desc[:117].rstrip() + "..."
        slug = fname[:-3] if fname.endswith(".md") else fname
        if desc:
            lines.append(f"- [{title}](memory/{slug}.md) — {desc}")
        else:
            lines.append(f"- [{title}](memory/{slug}.md)")
    return "\n".join(lines) + "\n"


# ---------- CLAUDE.md hard-rule updater ----------

OLD_RULE_PATTERNS = [
    re.compile(
        r"\*\*Check YOUR scoped memory first\*\* at `\./memory\.md`[^\n]*",
        re.IGNORECASE,
    ),
    re.compile(
        r"Check (?:your )?(?:scoped )?memory first at `?\./memory\.md`?[^\n]*",
        re.IGNORECASE,
    ),
]
NEW_RULE_TEXT = (
    "**`./memory.md` is your INDEX** — a 1-page list of topics you know about. "
    "Load a specific topic file from `./memory/` only when the task references it. "
    "Don't bulk-read — pull only what's relevant."
)


def update_claude_md(folder: Path) -> str:
    """Replace any 'check memory first' rule with the index-pattern version. Returns status."""
    claude_md = folder / "CLAUDE.md"
    if not claude_md.exists():
        return "no CLAUDE.md"
    text = claude_md.read_text(encoding="utf-8")
    if "is your INDEX" in text:
        return "already-updated"
    new_text = text
    for pat in OLD_RULE_PATTERNS:
        new_text, n = pat.subn(NEW_RULE_TEXT, new_text, count=1)
        if n:
            claude_md.write_text(new_text, encoding="utf-8")
            return "updated"
    return "no-pattern-found (manual edit needed)"


# ---------- Main migration ----------

def migrate_folder(
    folder: Path,
    from_existing: bool = True,
    source_dir: Path | None = None,
    only_topics: list[str] | None = None,
    dry_run: bool = False,
    update_claude: bool = False,
) -> dict:
    if not folder.is_dir():
        return {"folder": str(folder), "error": "not a directory"}

    memory_md = folder / "memory.md"
    memory_subdir = folder / "memory"
    backup = folder / "memory.md.pre-index.bak"

    # Already migrated?
    if memory_subdir.exists() and any(memory_subdir.iterdir()):
        return {"folder": str(folder), "skipped": "already migrated (memory/ has files)"}

    # Resolve topics
    if source_dir:
        if not source_dir.is_dir():
            return {"folder": str(folder), "error": f"source dir not found: {source_dir}"}
        topics = load_from_source(source_dir, only=only_topics)
    elif from_existing:
        if not memory_md.exists():
            return {"folder": str(folder), "skipped": "no memory.md to parse"}
        try:
            existing = memory_md.read_text(encoding="utf-8")
        except Exception as e:
            return {"folder": str(folder), "error": f"read failed: {e}"}
        topics = parse_existing_monolith(existing)
        if not topics:
            return {"folder": str(folder), "skipped": "no topic headers found in memory.md"}
    else:
        return {"folder": str(folder), "error": "no source mode given"}

    index_content = build_index(folder.name, topics)
    total_topic_size = sum(len(c) for _, _, c in topics)
    index_size = len(index_content)
    savings = 100 - int(100 * index_size / total_topic_size) if total_topic_size else 0

    result = {
        "folder": str(folder),
        "topics": len(topics),
        "index_size": index_size,
        "total_topic_size": total_topic_size,
        "savings_pct": savings,
    }

    if dry_run:
        result["dry_run"] = True
        result["preview_index"] = index_content
        return result

    # Backup, write topic files, write index
    if memory_md.exists() and not backup.exists():
        shutil.copy2(memory_md, backup)
        result["backup"] = str(backup)
    memory_subdir.mkdir(exist_ok=True)
    for fname, _title, content in topics:
        (memory_subdir / fname).write_text(content, encoding="utf-8")
    memory_md.write_text(index_content, encoding="utf-8")

    if update_claude:
        result["claude_md"] = update_claude_md(folder)

    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    src = ap.add_argument_group("target selection")
    src.add_argument("--target", help="Single folder to migrate")
    src.add_argument("--target-glob", help='Glob pattern, e.g. "team/*"')

    mode = ap.add_argument_group("source mode")
    mode.add_argument("--from-existing", action="store_true",
                      help="Parse the folder's existing memory.md (default if neither given)")
    mode.add_argument("--from-source", help="Pull topic files from this source directory")
    mode.add_argument("--agent-map",
                      help="JSON file mapping folder-name → list of topic filenames (with --from-source)")

    misc = ap.add_argument_group("options")
    misc.add_argument("--dry-run", action="store_true", help="Preview only, no writes")
    misc.add_argument("--update-claude-md", action="store_true",
                      help="Also update CLAUDE.md hard rule to reference the index pattern")
    misc.add_argument("--skip", nargs="*", default=[], help="Skip these folder names")

    args = ap.parse_args()

    if not args.target and not args.target_glob:
        ap.error("must give --target or --target-glob")

    # Resolve target folders
    targets: list[Path] = []
    if args.target:
        targets.append(Path(args.target).expanduser().resolve())
    if args.target_glob:
        targets.extend(Path(p).resolve() for p in glob.glob(args.target_glob))
    targets = [t for t in targets if t.name not in set(args.skip)]
    targets.sort()

    if not targets:
        print("[FileMemories] no target folders found")
        return 1

    # Default to from-existing if no source mode given
    from_existing = args.from_existing or not args.from_source
    source_dir = Path(args.from_source).expanduser().resolve() if args.from_source else None

    # Per-folder topic map (only with --from-source)
    folder_topic_map: dict[str, list[str]] = {}
    if args.agent_map:
        folder_topic_map = json.loads(Path(args.agent_map).read_text(encoding="utf-8"))

    print(f"[FileMemories] migrating {len(targets)} folder(s) — dry_run={args.dry_run} from_existing={from_existing} source={source_dir}")
    print()

    counts = {"migrated": 0, "skipped": 0, "errored": 0}
    for folder in targets:
        only = folder_topic_map.get(folder.name) if folder_topic_map else None
        r = migrate_folder(
            folder,
            from_existing=from_existing,
            source_dir=source_dir,
            only_topics=only,
            dry_run=args.dry_run,
            update_claude=args.update_claude_md,
        )
        if "error" in r:
            print(f"  {folder.name:25} ERROR: {r['error']}")
            counts["errored"] += 1
            continue
        if "skipped" in r:
            print(f"  {folder.name:25} skipped ({r['skipped']})")
            counts["skipped"] += 1
            continue
        n = r["topics"]
        idx = r["index_size"]
        full = r["total_topic_size"]
        sav = r["savings_pct"]
        cmd = r.get("claude_md", "")
        suffix = f" | claude_md: {cmd}" if cmd else ""
        print(f"  {folder.name:25} {n:3} topics | index {idx:>6}B | total {full:>7}B | savings: {sav}%{suffix}")
        counts["migrated"] += 1

    print()
    print(f"[FileMemories] {counts}")

    if args.dry_run and len(targets) == 1:
        print()
        print("=" * 70)
        print(f"PREVIEW of new memory.md for {targets[0].name}:")
        print("=" * 70)
        result = migrate_folder(
            targets[0],
            from_existing=from_existing,
            source_dir=source_dir,
            dry_run=True,
        )
        print(result.get("preview_index", "(none)"))

    return 0


if __name__ == "__main__":
    sys.exit(main())
