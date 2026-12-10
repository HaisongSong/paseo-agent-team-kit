#!/usr/bin/env python3
"""Read-only token usage & snowball session auditor for Paseo.

Inspects:
  - <paseo-home>/plugin-data/better-paseo/turn-usage/*.json
  - paseo agent ls --all --json (optional metadata enrichment)
  - <paseo-home>/plugin-data/follow-up/ai-jobs.jsonl

Strictly read-only: never modifies Paseo data.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def expand(path_str: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(path_str))).resolve()


def fmt_tokens(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def parse_timestamp_ms(val: Any) -> float | None:
    if isinstance(val, (int, float)):
        return float(val) if val > 1e12 else float(val) * 1000.0
    if isinstance(val, str):
        try:
            dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
            return dt.timestamp() * 1000.0
        except ValueError:
            return None
    return None


def load_agents(use_cli: bool) -> dict[str, dict[str, Any]]:
    if not use_cli:
        return {}
    try:
        res = subprocess.run(
            ["paseo", "agent", "ls", "--all", "--json"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if res.returncode == 0 and res.stdout.strip():
            data = json.loads(res.stdout)
            if isinstance(data, list):
                return {a["id"]: a for a in data if isinstance(a, dict) and "id" in a}
    except Exception:  # noqa: BLE001
        pass
    return {}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only token usage & snowball session auditor for Paseo."
    )
    parser.add_argument(
        "--paseo-home",
        default="~/.paseo",
        help="Path to Paseo home directory (default: ~/.paseo)",
    )
    parser.add_argument(
        "--hours",
        type=float,
        default=48.0,
        help="Lookback window in hours; 0 for all time (default: 48)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=15,
        help="Number of top token-burning sessions to display (default: 15)",
    )
    parser.add_argument(
        "--snowball-turns",
        type=int,
        default=12,
        help="Flag sessions with >= N turns in the window (default: 12)",
    )
    parser.add_argument(
        "--snowball-cached-m",
        type=float,
        default=5.0,
        help="Flag sessions with >= X million cached input tokens (default: 5.0)",
    )
    parser.add_argument(
        "--no-cli",
        action="store_true",
        help="Skip paseo CLI metadata enrichment",
    )
    args = parser.parse_args()

    paseo_home = expand(args.paseo_home)
    tu_dir = paseo_home / "plugin-data" / "better-paseo" / "turn-usage"
    fu_jobs_path = paseo_home / "plugin-data" / "follow-up" / "ai-jobs.jsonl"

    now_ms = time.time() * 1000.0
    cutoff_ms = 0.0 if args.hours <= 0 else now_ms - (args.hours * 3600.0 * 1000.0)
    window_label = "ALL TIME" if args.hours <= 0 else f"Last {args.hours:g}h"

    print(f"Paseo Token & Snowball Audit ({window_label})\n  paseo_home: {paseo_home}")

    agents = load_agents(not args.no_cli)

    if not tu_dir.is_dir():
        print(f"\n[WARN] Turn-usage directory not found: {tu_dir}")
        return 0

    sessions: list[dict[str, Any]] = []
    by_provider: dict[str, dict[str, int]] = defaultdict(
        lambda: {"sessions": 0, "turns": 0, "inp": 0, "cached": 0, "out": 0}
    )

    total_turns = 0
    total_inp = 0
    total_cached = 0
    total_out = 0
    bg_sessions = 0
    bg_turns = 0
    bg_tokens = 0

    for fp in sorted(tu_dir.glob("*.json")):
        agent_id = fp.stem
        try:
            turns = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(turns, list):
            continue

        matched_turns = []
        for t in turns:
            if not isinstance(t, dict):
                continue
            ts = parse_timestamp_ms(t.get("endedAt") or t.get("startedAt"))
            if cutoff_ms > 0 and ts is not None and ts < cutoff_ms:
                continue
            matched_turns.append(t)

        if not matched_turns:
            continue

        s_inp = 0
        s_cached = 0
        s_out = 0
        max_ctx_pct = 0.0
        for t in matched_turns:
            u = t.get("usage") or {}
            s_inp += int(u.get("inputTokens") or 0)
            s_cached += int(u.get("cachedInputTokens") or 0)
            s_out += int(u.get("outputTokens") or 0)
            cmax = int(u.get("contextWindowMaxTokens") or 0)
            cused = int(u.get("contextWindowUsedTokens") or 0)
            if cmax > 0:
                max_ctx_pct = max(max_ctx_pct, (cused / cmax) * 100.0)

        meta = agents.get(agent_id) or {}
        prov = meta.get("provider", "unknown")
        thinking = meta.get("thinking") or "default"
        name = meta.get("name") or agent_id[:8]
        short_id = meta.get("shortId") or agent_id[:8]
        is_bg = bool(meta.get("background")) or "memory extractor" in name.lower()

        s_total = s_inp + s_cached + s_out
        sessions.append(
            {
                "agentId": agent_id,
                "shortId": short_id,
                "name": name,
                "provider": prov,
                "thinking": thinking,
                "turns": len(matched_turns),
                "inp": s_inp,
                "cached": s_cached,
                "out": s_out,
                "total": s_total,
                "max_ctx_pct": max_ctx_pct,
                "background": is_bg,
            }
        )

        key = f"{prov} ({thinking})"
        by_provider[key]["sessions"] += 1
        by_provider[key]["turns"] += len(matched_turns)
        by_provider[key]["inp"] += s_inp
        by_provider[key]["cached"] += s_cached
        by_provider[key]["out"] += s_out

        total_turns += len(matched_turns)
        total_inp += s_inp
        total_cached += s_cached
        total_out += s_out
        if is_bg:
            bg_sessions += 1
            bg_turns += len(matched_turns)
            bg_tokens += s_total

    grand_total = total_inp + total_cached + total_out
    cache_ratio = (total_cached / (total_inp + total_cached) * 100.0) if (total_inp + total_cached) else 0.0

    print("\n=== 1. Overall Summary ===")
    print(f"  Active sessions : {len(sessions)}")
    print(f"  Total turns     : {total_turns}")
    print(f"  Uncached input  : {fmt_tokens(total_inp)}")
    print(f"  Cached input    : {fmt_tokens(total_cached)} (cache ratio: {cache_ratio:.1f}%)")
    print(f"  Output tokens   : {fmt_tokens(total_out)}")
    print(f"  Grand total     : {fmt_tokens(grand_total)}")

    print("\n=== 2. Breakdown by Provider & Thinking Tier ===")
    print(f"  {'Provider (Thinking)':<40} {'Sess':>5} {'Turns':>6} {'Uncached':>10} {'Cached':>10} {'Output':>10}")
    for key, v in sorted(
        by_provider.items(), key=lambda kv: kv[1]["inp"] + kv[1]["cached"] + kv[1]["out"], reverse=True
    ):
        print(
            f"  {key[:40]:<40} {v['sessions']:>5} {v['turns']:>6} "
            f"{fmt_tokens(v['inp']):>10} {fmt_tokens(v['cached']):>10} {fmt_tokens(v['out']):>10}"
        )

    sessions.sort(key=lambda s: s["total"], reverse=True)
    print(f"\n=== 3. Top {min(args.top, len(sessions))} Token-Consuming Sessions ===")
    print(
        f"  {'ID':<9} {'Provider/Think':<22} {'Turns':>5} {'Uncached':>9} {'Cached':>9} "
        f"{'Output':>8} {'Ctx%':>6}  Name"
    )
    for s in sessions[: args.top]:
        pt = f"{s['provider']}/{s['thinking']}"[:22]
        ctx_str = f"{s['max_ctx_pct']:.0f}%" if s["max_ctx_pct"] > 0 else "-"
        print(
            f"  {s['shortId']:<9} {pt:<22} {s['turns']:>5} {fmt_tokens(s['inp']):>9} "
            f"{fmt_tokens(s['cached']):>9} {fmt_tokens(s['out']):>8} {ctx_str:>6}  {s['name'][:42]}"
        )

    snowball_cached_thresh = int(args.snowball_cached_m * 1_000_000)
    snowballs = [
        s
        for s in sessions
        if s["turns"] >= args.snowball_turns or s["cached"] >= snowball_cached_thresh
    ]
    print(
        f"\n=== 4. Snowball Sessions (>= {args.snowball_turns} turns or >= {args.snowball_cached_m:g}M cached) ==="
    )
    if not snowballs:
        print("  [OK] No snowball sessions detected in this window.")
    else:
        for s in snowballs:
            print(
                f"  [WARN] {s['shortId']} ({s['provider']}/{s['thinking']}): "
                f"{s['turns']} turns, cached={fmt_tokens(s['cached'])}, "
                f"out={fmt_tokens(s['out'])} | {s['name'][:48]}"
            )

    print("\n=== 5. Background Helpers (Memory Extractor & Follow-up AI Jobs) ===")
    print(
        f"  Background agent sessions : {bg_sessions} sessions, {bg_turns} turns, {fmt_tokens(bg_tokens)} tokens"
    )
    if fu_jobs_path.exists():
        fu_count = 0
        fu_ok = 0
        fu_in = 0
        fu_out = 0
        fu_cost = 0.0
        by_job: dict[str, int] = defaultdict(int)
        for line in fu_jobs_path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                job = json.loads(line)
            except json.JSONDecodeError:
                continue
            ts = parse_timestamp_ms(job.get("at"))
            if cutoff_ms > 0 and ts is not None and ts < cutoff_ms:
                continue
            fu_count += 1
            if job.get("ok"):
                fu_ok += 1
            fu_in += int(job.get("inputTokens") or 0)
            fu_out += int(job.get("outputTokens") or 0)
            fu_cost += float(job.get("costUsd") or 0.0)
            by_job[f"{job.get('name', '?')} ({job.get('provider', '?')})"] += 1
        print(
            f"  Follow-up AI jobs         : {fu_count} runs ({fu_ok} ok), "
            f"in={fmt_tokens(fu_in)}, out={fmt_tokens(fu_out)}, cost=${fu_cost:.4f}"
        )
        for jname, cnt in sorted(by_job.items(), key=lambda kv: kv[1], reverse=True)[:5]:
            print(f"    - {jname}: {cnt} runs")
    else:
        print("  Follow-up AI jobs         : ai-jobs.jsonl not present")

    print("\n=== 6. Actionable Savings Tips ===")
    tips = []
    if snowballs:
        tips.append(
            f"Hand off {len(snowballs)} snowball session(s) to fresh sessions after 12-15 turns "
            "to stop cached-prefix amplification."
        )
    high_keys = [k for k in by_provider if "(high)" in k.lower() or "(max)" in k.lower()]
    if high_keys:
        tips.append(
            "Verify whether daily/triage sessions in "
            f"{', '.join(high_keys)} can drop to 'medium' thinking (typically saves 35-50% tokens)."
        )
    if total_turns > 40 and cache_ratio > 80.0:
        tips.append(
            f"High cache-prefix ratio ({cache_ratio:.1f}%) across {total_turns} turns: "
            "batch multi-file inspections into single Python/shell commands and offload bulk reads to a 1M/fast tier."
        )
    if not tips:
        tips.append("Token profile looks healthy for this window.")
    for idx, tip in enumerate(tips, start=1):
        print(f"  {idx}. {tip}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
