#!/usr/bin/env python3
"""0-Token Automatic Archiver & Bot Rotator for Paseo.

Runs nightly via macOS launchd / cron (0 LLM tokens, 100% reversible Paseo archive) or on demand.

Rules:
  1. Bot Main Sessions: if status != running, idle >= --bot-idle-hours (default 4h), and
     (turns >= --bot-turns [10] or ctx >= --bot-ctx [45%]), archive bloated session,
     push to bot.history, reset agentId=null, and reload personal-assistants.
  2. Superseded Foreground Sessions: in the same workspace cwd, if a newer active agent exists
     and the older one is status == 'closed' (e.g., quota-failed/replaced thread) and idle >= 12h
     (or >= 6 turns / >= 45% ctx), auto-archive the older superseded thread.
  3. Stale Closed Sessions: any non-bot foreground session with status == 'closed' and untouched
     for >= --stale-days (default 3d) -> auto-archive.
  4. TASKS.md Self-Healing: automatically scrubs newly archived UUIDs from TASKS.md.
  5. Safety Shield: NEVER archive status == 'running', NEVER archive 'idle' foreground sessions
     touched within the last 48h.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path


def expand(path_str: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(path_str))).resolve()


def parse_iso_ts(s: str | None) -> float | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def get_usage_stats(tu_dir: Path, agent_id: str) -> tuple[int, float]:
    tu_p = tu_dir / f"{agent_id}.json"
    if not tu_p.exists():
        return 0, 0.0
    try:
        tl = json.loads(tu_p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return 0, 0.0
    if not isinstance(tl, list) or not tl:
        return 0, 0.0
    u = tl[-1].get("usage") or {}
    cmax = int(u.get("contextWindowMaxTokens") or 0)
    cused = int(u.get("contextWindowUsedTokens") or 0)
    ctx_pct = (cused / cmax * 100.0) if cmax > 0 else 0.0
    return len(tl), ctx_pct


def log_line(log_path: Path, msg: str) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with log_path.open("a", encoding="utf-8") as f:
        f.write(f"[{ts}] {msg}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="0-Token Paseo auto-archiver & Bot rotator.")
    parser.add_argument("--paseo-home", default="~/.paseo", help="Paseo home dir (default: ~/.paseo)")
    parser.add_argument("--apply", action="store_true", help="Apply archiving (default: dry-run)")
    parser.add_argument("--bot-turns", type=int, default=10, help="Bot rotation turn threshold (default: 10)")
    parser.add_argument("--bot-ctx", type=float, default=45.0, help="Bot rotation context %% threshold (default: 45)")
    parser.add_argument("--bot-idle-hours", type=float, default=4.0, help="Minimum idle hours before Bot rotation (default: 4)")
    parser.add_argument("--stale-days", type=float, default=3.0, help="Closed foreground stale days (default: 3)")
    args = parser.parse_args()

    paseo_home = expand(args.paseo_home)
    pa_dir = paseo_home / "plugin-data" / "personal-assistants"
    tu_dir = paseo_home / "plugin-data" / "better-paseo" / "turn-usage"
    log_path = paseo_home / "logs" / "auto-archive.log"

    now = time.time()
    r = subprocess.run(["paseo", "agent", "ls", "--json"], capture_output=True, text=True, timeout=15)
    if r.returncode != 0:
        print(f"[WARN] paseo daemon unavailable: {(r.stderr or r.stdout).strip()}")
        return 0
    agents = json.loads(r.stdout or "[]")
    agents_by_id = {a["id"]: a for a in agents if isinstance(a, dict) and "id" in a}

    ass_p = pa_dir / "assistants.json"
    bots = json.loads(ass_p.read_text(encoding="utf-8")) if ass_p.exists() else []
    bot_by_aid = {b["agentId"]: b for b in bots if b.get("agentId")}

    actions: list[tuple[str, str, str, str]] = []
    bots_modified = False

    for b in bots:
        aid = b.get("agentId")
        if not aid or aid not in agents_by_id:
            continue
        a = agents_by_id[aid]
        if a.get("status") == "running":
            continue
        upd = parse_iso_ts(a.get("updatedAt") or a.get("createdAt")) or now
        idle_h = (now - upd) / 3600.0
        turns, ctx_pct = get_usage_stats(tu_dir, aid)
        if idle_h >= args.bot_idle_hours and (turns >= args.bot_turns or ctx_pct >= args.bot_ctx):
            actions.append((
                "BOT_ROTATE",
                aid,
                b.get("name", aid[:8]),
                f"turns={turns}, ctx={ctx_pct:.0f}%, idle={idle_h:.1f}h",
            ))

    by_cwd: dict[str, list[dict]] = defaultdict(list)
    for a in agents:
        aid = a.get("id")
        if not aid or aid in bot_by_aid or a.get("background"):
            continue
        cwd = a.get("cwd") or ""
        if cwd:
            by_cwd[cwd].append(a)

    for cwd, group in by_cwd.items():
        group.sort(key=lambda x: parse_iso_ts(x.get("updatedAt") or x.get("createdAt")) or 0.0, reverse=True)
        newest_ts = parse_iso_ts(group[0].get("updatedAt") or group[0].get("createdAt")) or 0.0
        for idx, a in enumerate(group):
            aid = a["id"]
            st = a.get("status")
            if st == "running":
                continue
            upd = parse_iso_ts(a.get("updatedAt") or a.get("createdAt")) or now
            age_h = (now - upd) / 3600.0
            turns, ctx_pct = get_usage_stats(tu_dir, aid)

            if st == "idle" and age_h < 48.0:
                continue

            if idx > 0 and st == "closed" and (newest_ts - upd) >= 60.0:
                if turns >= 6 or ctx_pct >= 45.0 or age_h >= 12.0:
                    actions.append((
                        "SUPERSEDED_CLOSED",
                        aid,
                        (a.get("name") or aid[:8])[:40],
                        f"newer thread exists in {Path(cwd).name}, turns={turns}, ctx={ctx_pct:.0f}%, age={age_h:.1f}h",
                    ))
                    continue

            if st == "closed" and age_h >= args.stale_days * 24.0:
                actions.append((
                    "STALE_CLOSED",
                    aid,
                    (a.get("name") or aid[:8])[:40],
                    f"closed for {age_h / 24.0:.1f}d (>={args.stale_days:g}d), turns={turns}, ctx={ctx_pct:.0f}%",
                ))

    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"=== Paseo Auto-Archive ({mode}) | active={len(agents)} | candidates={len(actions)} ===")
    if not actions:
        print("  [OK] Nothing to archive right now.")
        return 0

    archived_ids: list[str] = []
    for kind, aid, name, reason in actions:
        if args.apply:
            ar = subprocess.run(["paseo", "agent", "archive", aid], capture_output=True, text=True)
            ok = ar.returncode == 0
            tag = "ARCHIVED" if ok else f"ERR({ar.returncode})"
            if ok:
                archived_ids.append(aid)
            if ok and kind == "BOT_ROTATE" and aid in bot_by_aid:
                b = bot_by_aid[aid]
                hist = b.setdefault("history", [])
                if aid not in hist:
                    hist.insert(0, aid)
                b["agentId"] = None
                bots_modified = True
            log_line(log_path, f"{tag} [{kind}] {aid[:8]} | {name} | {reason}")
        else:
            tag = "WOULD_ARCHIVE"
        print(f"  [{tag:<13}] [{kind:<17}] {aid[:8]} | {name} | {reason}")

    if args.apply and archived_ids:
        tasks_p = pa_dir / "bots" / "primary" / "workspace" / "TASKS.md"
        if tasks_p.exists():
            ttxt = tasks_p.read_text(encoding="utf-8")
            orig = ttxt
            for aid in archived_ids:
                ttxt = ttxt.replace(f" / `{aid}`", "").replace(f"`{aid}` / ", "").replace(f"`{aid}`", "`create_agent` on demand")
            if ttxt != orig:
                tasks_p.write_text(ttxt, encoding="utf-8")
                log_line(log_path, f"CLEANED {len(archived_ids)} archived UUID(s) from TASKS.md")

    if args.apply and bots_modified:
        ass_p.write_text(json.dumps(bots, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        subprocess.run(["paseo", "plugin", "reload", "personal-assistants"], capture_output=True)
        log_line(log_path, "RELOADED personal-assistants after Bot auto-rotation")
        print("  [OK] Reloaded personal-assistants after Bot rotation.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
