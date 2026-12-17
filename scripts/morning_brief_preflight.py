#!/usr/bin/env python3
"""0-Token 1-shot Morning Brief Preflight + Anti-Bloat Guard for Paseo.

Strictly read-only, zero external dependencies. Collects in <0.5s:
  1. Anti-Bloat Guard: active sessions >=12 turns or >=50% context, error agents,
     Bot live provider/thinking drift, and oversized memories.json (>15 KB)
  2. All Paseo schedules' last run status
  3. Recent file changes (last 72h) across any --watch-dir directories
  4. Compact TASKS.md preview (first 70 lines)

Usage:
  python3 scripts/morning_brief_preflight.py
  python3 scripts/morning_brief_preflight.py --watch-dir <PROJECT_A> --watch-dir <PROJECT_B>
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "raw_data", ".DS_Store", "archive"}


def expand(path_str: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(path_str))).resolve()


def run_json(cmd: list[str]):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=12)
        if r.returncode == 0 and r.stdout.strip():
            return json.loads(r.stdout)
    except Exception:  # noqa: BLE001
        pass
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="0-Token Morning Brief preflight + Anti-Bloat Guard.")
    parser.add_argument("--paseo-home", default="~/.paseo", help="Paseo home dir (default: ~/.paseo)")
    parser.add_argument("--watch-dir", action="append", default=[], help="Project directory to scan for recent changes (repeatable)")
    parser.add_argument("--hours", type=float, default=72.0, help="Lookback window in hours for file changes (default: 72)")
    parser.add_argument("--bloat-turns", type=int, default=12, help="Turn threshold for bloat alert (default: 12)")
    parser.add_argument("--bloat-ctx", type=float, default=50.0, help="Context %% threshold for bloat alert (default: 50)")
    args = parser.parse_args()

    paseo_home = expand(args.paseo_home)
    pa_dir = paseo_home / "plugin-data" / "personal-assistants"
    tu_dir = paseo_home / "plugin-data" / "better-paseo" / "turn-usage"

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"=== MORNING BRIEF PREFLIGHT ({now_str}) ===")

    agents = run_json(["paseo", "agent", "ls", "--json"]) or []
    agents_by_id = {a["id"]: a for a in agents if isinstance(a, dict) and "id" in a}

    bloat_alerts = []
    error_alerts = []
    for a in agents:
        aid = a.get("id", "")
        sid = a.get("shortId") or aid[:8]
        name = (a.get("name") or sid)[:38]
        if a.get("status") == "error":
            error_alerts.append(f"{sid} ({a.get('provider')}) {name}")
        tu_p = tu_dir / f"{aid}.json"
        if tu_p.exists():
            try:
                tl = json.loads(tu_p.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                tl = []
            turns = len(tl)
            ctx_pct = 0.0
            if tl:
                u = tl[-1].get("usage") or {}
                cmax = int(u.get("contextWindowMaxTokens") or 0)
                cused = int(u.get("contextWindowUsedTokens") or 0)
                if cmax > 0:
                    ctx_pct = (cused / cmax) * 100.0
            if turns >= args.bloat_turns or ctx_pct >= args.bloat_ctx:
                bloat_alerts.append(
                    f"{sid} | turns={turns} | ctx={ctx_pct:.0f}% | {a.get('provider')}({a.get('thinking')}) | {name}"
                )

    drift_alerts = []
    mem_warns = []
    ass_p = pa_dir / "assistants.json"
    if ass_p.exists():
        for b in json.loads(ass_p.read_text(encoding="utf-8")):
            cfg = b.get("agentConfig") or {}
            aid = b.get("agentId")
            mp = pa_dir / "bots" / b["id"] / "memories.json"
            if mp.exists() and mp.stat().st_size > 15_000:
                mem_warns.append(f"{b.get('name')}({mp.stat().st_size / 1024:.1f}KB)")
            if not aid or aid not in agents_by_id:
                continue
            live = agents_by_id[aid]
            exp_prov = f"{cfg.get('provider')}/{cfg.get('model')}"
            live_prov = str(live.get("provider") or "")
            exp_th = str(cfg.get("thinkingOptionId") or "")
            live_th = str(live.get("thinking") or "")
            if (exp_prov and live_prov and exp_prov != live_prov) or (exp_th and live_th and exp_th != live_th):
                drift_alerts.append(
                    f"Bot '{b.get('name')}': cfg={exp_prov}({exp_th}) != live={live_prov}({live_th})"
                )

    print(f"\n[1. Anti-Bloat & Health Guard] active_agents={len(agents)}")
    print(f"  error_agents ({len(error_alerts)}): {error_alerts or 'NONE'}")
    print(f"  bloat_handoff_needed ({len(bloat_alerts)}):")
    for x in bloat_alerts[:10]:
        print(f"    - {x}")
    if not bloat_alerts:
        print("    - NONE")
    print(f"  bot_model_drift ({len(drift_alerts)}): {drift_alerts or 'NONE'}")
    print(f"  memory_bloat_gt_15kb ({len(mem_warns)}): {mem_warns or 'NONE'}")

    print("\n[2. Schedules Status]")
    scheds = run_json(["paseo", "schedule", "ls", "--json"]) or []
    for s in scheds:
        d = run_json(["paseo", "schedule", "inspect", s["id"], "--json"]) or {}
        runs = d.get("runs") or []
        last = runs[-1] if runs else {}
        print(
            f"  - {d.get('name')} ({s['id'][:8]}): status={d.get('status')} | "
            f"last={str(last.get('startedAt', '?'))[:16]} ({last.get('status', 'never')})"
        )

    if args.watch_dir:
        print(f"\n[3. Watched Dirs Recent Changes ({args.hours:g}h)]")
        cutoff = time.time() - args.hours * 3600.0
        for raw_d in args.watch_dir:
            dp = expand(raw_d)
            if not dp.is_dir():
                print(f"  - {raw_d}: MISSING")
                continue
            hits = []
            for cur_root, dirs, files in os.walk(dp):
                cur = Path(cur_root)
                dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".")]
                if len(cur.relative_to(dp).parts) > 3:
                    dirs[:] = []
                    continue
                for fn in files:
                    if fn.startswith(".") or fn == ".DS_Store":
                        continue
                    fp = cur / fn
                    try:
                        mt = fp.stat().st_mtime
                        if mt >= cutoff:
                            hits.append((mt, str(fp.relative_to(dp))))
                    except OSError:
                        continue
            hits.sort(reverse=True)
            top_s = ", ".join(f"{rel} ({datetime.fromtimestamp(mt).strftime('%m-%d %H:%M')})" for mt, rel in hits[:3])
            print(f"  - {dp.name} ({len(hits)} files): {top_s or 'no changes'}")

    tasks_p = pa_dir / "bots" / "primary" / "workspace" / "TASKS.md"
    if tasks_p.exists():
        lines = tasks_p.read_text(encoding="utf-8", errors="replace").splitlines()
        print(f"\n[4. TASKS.md ({len(lines)} lines)]")
        print("\n".join(lines[:70]))

    return 0


if __name__ == "__main__":
    sys.exit(main())
