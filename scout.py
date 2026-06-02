#!/usr/bin/env python3
"""scout — scan source code for annotation markers (TODO, FIXME, HACK, ...)."""

import argparse
import json
import os
import re
import sys
from pathlib import Path

# Default tags to search for
DEFAULT_TAGS = ["TODO", "FIXME", "HACK", "XXX", "NOTE", "BUG", "OPTIMIZE"]

# Regex with word boundaries to avoid false positives (e.g. "Debug" matching BUG)
TAG_PATTERN = re.compile(
    r"\b(?P<tag>" + "|".join(re.escape(t) for t in DEFAULT_TAGS) + r")\b"
    r"[\s:.,;!?-]*"
    r"(?P<text>.*)$",
    re.IGNORECASE,
)

# File extensions we skip entirely (binary formats)
BINARY_EXTENSIONS = frozenset({
    ".pyc", ".pyo", ".o", ".so", ".dll", ".dylib",
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg",
    ".pdf", ".zip", ".tar", ".gz", ".bz2", ".xz",
    ".woff", ".woff2", ".ttf", ".eot",
    ".db", ".sqlite", ".sqlite3",
    ".exe", ".bin", ".class", ".jar",
})

# Directories to skip by default
SKIP_DIRS = frozenset({
    ".git", "__pycache__", "node_modules", ".venv",
    "venv", "env", ".tox", ".eggs", "egg-info",
    ".svn", ".hg", ".bzr",
    "target", "build", "dist",
})


def walk_files(paths, exclude=None, skip_hidden=True):
    """Yield (Path) for every non-binary, non-excluded file under paths."""
    exclude_patterns = []
    if exclude:
        for pat in exclude:
            exclude_patterns.append(re.compile(pat))

    for start in paths:
        root = Path(start).resolve()
        if not root.exists():
            print(f"scout: warning: {start} does not exist", file=sys.stderr)
            continue
        if root.is_file():
            if _should_scan(root, exclude_patterns):
                yield root
            continue
        # Walk directory
        for dirpath, dirnames, filenames in os.walk(root):
            # Prune skip dirs in-place
            dirnames[:] = [
                d for d in dirnames
                if d not in SKIP_DIRS
                and not (skip_hidden and d.startswith("."))
            ]
            for fn in filenames:
                fp = Path(dirpath) / fn
                if skip_hidden and fn.startswith("."):
                    continue
                if _should_scan(fp, exclude_patterns):
                    yield fp


def _should_scan(path, exclude_patterns):
    """Return True if path is a text file we should scan."""
    if path.suffix.lower() in BINARY_EXTENSIONS:
        return False
    for pat in exclude_patterns:
        if pat.search(str(path)):
            return False
    return True


def scan_file(path, tags=None):
    """Scan a single file for annotation markers.

    Returns list of dicts: {file, line, tag, text}
    """
    tag_filter = frozenset(t.upper() for t in (tags or DEFAULT_TAGS))
    results = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except (OSError, UnicodeDecodeError):
        # Binary or unreadable, skip silently
        return results

    for lineno, line in enumerate(text.splitlines(), 1):
        m = TAG_PATTERN.search(line)
        if m:
            tag = m.group("tag").upper()
            if tag in tag_filter:
                rest = m.group("text").strip()
                results.append({
                    "file": str(path),
                    "line": lineno,
                    "tag": tag,
                    "text": rest,
                })
    return results


def format_text(results, show_context=False):
    """Format results as human-readable text."""
    if not results:
        return "scout: no annotations found."

    # Group by file
    by_file = {}
    for r in results:
        by_file.setdefault(r["file"], []).append(r)

    lines = []
    total = len(results)
    for fpath in sorted(by_file):
        items = by_file[fpath]
        lines.append(f"")
        lines.append(f"{fpath}  ({len(items)})")
        lines.append("-" * len(fpath))
        for r in items:
            ctx = "  # " + r["text"] if show_context and r["text"] else ""
            lines.append(f"  {r['line']:>5d}: [{r['tag']}]{ctx}")
        lines.append("")
    lines.append(f"Total: {total} annotations")
    return "\n".join(lines)


def format_json(results):
    """Format results as JSON."""
    return json.dumps({"annotations": results, "count": len(results)}, indent=2)


def main():
    p = argparse.ArgumentParser(
        description="scout - scan source code for annotation markers",
        epilog="Default tags: " + ", ".join(DEFAULT_TAGS),
    )
    p.add_argument(
        "paths", nargs="*", default=["."],
        help="Files or directories to scan (default: current directory)",
    )
    p.add_argument(
        "-t", "--tags",
        help="Comma-separated tags to search for (default: all)",
    )
    p.add_argument(
        "-f", "--format", choices=["text", "json"], default="text",
        help="Output format (default: text)",
    )
    p.add_argument(
        "-c", "--context", action="store_true",
        help="Show annotation text after tag",
    )
    p.add_argument(
        "-e", "--exclude", action="append", default=[],
        help="Regex pattern to exclude files (can be repeated)",
    )
    p.add_argument(
        "--no-skip-hidden", action="store_true",
        help="Do not skip hidden files and directories",
    )
    p.add_argument(
        "--count", action="store_true",
        help="Only show count per tag type",
    )
    args = p.parse_args()

    tags = None
    if args.tags:
        tags = [t.strip().upper() for t in args.tags.split(",") if t.strip()]

    all_results = []
    for fp in walk_files(args.paths, args.exclude, not args.no_skip_hidden):
        all_results.extend(scan_file(fp, tags))

    if args.count:
        counts = {}
        for r in all_results:
            counts[r["tag"]] = counts.get(r["tag"], 0) + 1
        if not counts:
            print("scout: no annotations found.")
        else:
            total = sum(counts.values())
            for tag in sorted(counts):
                print(f"{tag}: {counts[tag]}")
            print(f"---\nTotal: {total}")
        return

    if args.format == "json":
        print(format_json(all_results))
    else:
        print(format_text(all_results, args.context))


if __name__ == "__main__":
    main()
