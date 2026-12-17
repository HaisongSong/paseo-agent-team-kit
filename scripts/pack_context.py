#!/usr/bin/env python3
"""1-second compact workspace context packer (replaces 20+ sequential ls/Read calls).

Strictly read-only, zero external dependencies.

Usage:
  python3 scripts/pack_context.py <workspace_dir> [--depth 2] [--recent 10]
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

IGNORE_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "raw_data",
    ".DS_Store", ".pytest_cache", ".mypy_cache", "dist", "build", ".next",
    ".obsidian", ".trash", "archive",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="1-second compact workspace context packer.")
    parser.add_argument("directory", nargs="?", default=".", help="Target project directory")
    parser.add_argument("--depth", type=int, default=2, help="Tree max depth (default: 2)")
    parser.add_argument("--recent", type=int, default=10, help="Top N recently modified files")
    parser.add_argument("--status-lines", type=int, default=55, help="Max STATUS.md lines to print")
    args = parser.parse_args()

    root = Path(os.path.expandvars(os.path.expanduser(args.directory))).resolve()
    if not root.is_dir():
        print(f"[ERR] Not a directory: {root}")
        return 1

    print(f"=== CONTEXT PACK: {root.name} ===")

    print(f"\n[Tree depth<={args.depth}]")
    tree_lines = []
    for cur_root, dirs, files in os.walk(root):
        cur = Path(cur_root)
        rel_parts = cur.relative_to(root).parts if cur != root else ()
        depth = len(rel_parts)
        dirs[:] = sorted(d for d in dirs if d not in IGNORE_DIRS and not d.startswith("."))
        if depth >= args.depth:
            dirs[:] = []
        indent = "  " * depth
        if depth > 0:
            tree_lines.append(f"{indent}{cur.name}/")
        vis_files = sorted(f for f in files if not f.startswith(".") and f != ".DS_Store")
        for fn in vis_files[:12]:
            tree_lines.append(f"{indent}  {fn}")
        if len(vis_files) > 12:
            tree_lines.append(f"{indent}  ... (+{len(vis_files) - 12} more files)")
        if len(tree_lines) >= 65:
            tree_lines.append("  ... (tree truncated)")
            break
    print("\n".join(tree_lines))

    recent_files: list[tuple[float, int, str]] = []
    for cur_root, dirs, files in os.walk(root):
        cur = Path(cur_root)
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".")]
        if len(cur.relative_to(root).parts) > 4:
            dirs[:] = []
            continue
        for fn in files:
            if fn.startswith(".") or fn == ".DS_Store":
                continue
            fp = cur / fn
            try:
                st = fp.stat()
                recent_files.append((st.st_mtime, st.st_size, str(fp.relative_to(root))))
            except OSError:
                continue
    recent_files.sort(reverse=True)
    print(f"\n[Top {args.recent} Recently Modified]")
    for mtime, sz, rel in recent_files[: args.recent]:
        ts = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
        sz_s = f"{sz / 1024:.1f}K" if sz >= 1024 else f"{sz}B"
        print(f"  {ts} | {sz_s:>7} | {rel}")

    sp = root / "STATUS.md"
    if sp.is_file():
        lines = sp.read_text(encoding="utf-8", errors="replace").splitlines()
        print(f"\n[STATUS.md (first {min(len(lines), args.status_lines)}/{len(lines)} lines)]")
        print("\n".join(lines[: args.status_lines]))

    ag = root / "AGENTS.md"
    if ag.is_file():
        print(f"\n[AGENTS.md] exists ({ag.stat().st_size}B)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
