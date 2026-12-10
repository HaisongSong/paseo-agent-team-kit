#!/usr/bin/env python3
"""Read-only configuration & consistency auditor for Paseo multi-agent teams.

Checks:
  1. Bot roster (assistants.json) vs live Paseo agents
  2. Bot-owned schedules (cwd == <paseo-home>/plugin-data/personal-assistants/bots)
  3. Agent Profiles (daemon.agentProfiles) & Follow-up security flags
  4. Global cross-provider skills.json & Bot private symlink traps
  5. Shared blackboard (TASKS.md) active agent handles
  6. Non-archived agents stuck in status=error
  7. Cross-file rule drift (USER.md, TASKS.md, HEARTBEAT.md, assistants.json, memories.json)

Strictly read-only: never modifies Paseo config, memory, or workspace files.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

UUID_RE = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
)
NEGATION_RE = re.compile(
    r"(禁止|禁用|严禁|不要|不得|切勿|避免|停用|不准|不再|弃用|废弃|淘汰|替代|"
    r"never|do\s+not|don't|ban|banned|banning|forbid|avoid|disable|no\s+longer|deprecated|instead\s+of)",
    re.IGNORECASE,
)


def run_json_cli(cmd: list[str]) -> tuple[Any | None, str | None]:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    except FileNotFoundError:
        return None, f"CLI not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return None, f"Command timed out: {' '.join(cmd)}"
    if res.returncode != 0:
        err = (res.stderr or res.stdout).strip().splitlines()
        return None, f"{' '.join(cmd)} exited {res.returncode}: {err[0] if err else 'unknown error'}"
    text = res.stdout.strip()
    if not text:
        return [], None
    try:
        return json.loads(text), None
    except json.JSONDecodeError as exc:
        return None, f"Invalid JSON from {' '.join(cmd)}: {exc}"


def load_json(path: Path) -> tuple[Any | None, str | None]:
    if not path.exists():
        return None, f"Missing file: {path}"
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except Exception as exc:  # noqa: BLE001
        return None, f"Failed to parse {path}: {exc}"


def expand(path_str: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(path_str))).resolve()


class AuditReport:
    def __init__(self) -> None:
        self.oks: list[str] = []
        self.warns: list[str] = []
        self.errors: list[str] = []

    def ok(self, msg: str) -> None:
        self.oks.append(msg)
        print(f"  [OK]   {msg}")

    def warn(self, msg: str) -> None:
        self.warns.append(msg)
        print(f"  [WARN] {msg}")

    def err(self, msg: str) -> None:
        self.errors.append(msg)
        print(f"  [ERR]  {msg}")


def audit_bots(
    pa_dir: Path,
    agents_by_id: dict[str, dict[str, Any]],
    has_cli: bool,
    report: AuditReport,
) -> list[dict[str, Any]]:
    print("\n=== 1. Bot Roster & Live Agent Binding ===")
    ass_path = pa_dir / "assistants.json"
    data, err = load_json(ass_path)
    if err:
        report.warn(err)
        return []

    bots = data.get("bots", data) if isinstance(data, dict) else data
    if not isinstance(bots, list):
        report.err(f"Unexpected assistants.json format at {ass_path}")
        return []

    report.ok(f"Loaded {len(bots)} bots from {ass_path}")
    for bot in bots:
        name = bot.get("name", bot.get("id", "unknown"))
        cfg = bot.get("agentConfig") or {}
        prov = cfg.get("provider", "?")
        model = cfg.get("model", "?")
        thinking = cfg.get("thinkingOptionId") or cfg.get("thinking") or "default"
        agent_id = bot.get("agentId")

        if str(thinking).lower() in {"high", "max", "xhigh"}:
            report.warn(
                f"Bot '{name}' uses thinking={thinking} ({prov}/{model}); "
                "consider 'medium' for daily cost control."
            )

        if not agent_id:
            report.warn(f"Bot '{name}' has no bound agentId yet.")
            continue

        if not has_cli:
            report.ok(f"Bot '{name}' -> {prov}/{model} (thinking={thinking}, agent={agent_id[:8]})")
            continue

        live = agents_by_id.get(agent_id)
        if not live:
            report.err(f"Bot '{name}' points to missing agentId {agent_id}")
            continue

        status = live.get("status", "?")
        archived = live.get("archivedAt")
        live_prov_full = str(live.get("provider", "?"))
        live_prov_base = live_prov_full.split("/")[0]
        if archived:
            report.err(f"Bot '{name}' points to ARCHIVED agent {agent_id[:8]}")
        elif status == "error":
            report.err(
                f"Bot '{name}' agent {agent_id[:8]} is in status=error "
                f"(run: paseo agent reload {live.get('shortId', agent_id[:8])})"
            )
        elif prov != "?" and live_prov_base != "?" and prov != live_prov_base:
            report.warn(
                f"Bot '{name}' config provider={prov}/{model} differs from live agent={live_prov_full}"
            )
        else:
            report.ok(
                f"Bot '{name}' -> {live_prov_full} (thinking={thinking}, status={status}, id={agent_id[:8]})"
            )
    return bots


def audit_schedules(
    pa_dir: Path,
    bots: list[dict[str, Any]],
    has_cli: bool,
    report: AuditReport,
) -> None:
    print("\n=== 2. Bot-Owned Schedules ===")
    if not has_cli:
        report.warn("Skipped schedule CLI checks (--no-cli).")
        return

    scheds, err = run_json_cli(["paseo", "schedule", "ls", "--json"])
    if err:
        report.warn(f"Could not list schedules: {err}")
        return
    if not isinstance(scheds, list):
        report.warn("Unexpected schedule list response.")
        return

    expected_bots_cwd = str((pa_dir / "bots").resolve())
    bot_sched_map: dict[str, str] = {}
    for bot in bots:
        for sid in bot.get("scheduleIds") or []:
            bot_sched_map[sid] = bot.get("name", bot.get("id", "unknown"))

    sched_by_id = {s.get("id"): s for s in scheds if isinstance(s, dict) and s.get("id")}
    for sid, bot_name in bot_sched_map.items():
        if sid not in sched_by_id:
            report.err(f"Bot '{bot_name}' references missing scheduleId {sid}")

    if not scheds:
        report.ok("No schedules configured.")
        return

    for s in scheds:
        sid = s.get("id", "")
        sname = s.get("name", sid[:8])
        detail, derr = run_json_cli(["paseo", "schedule", "inspect", sid, "--json"])
        if derr or not isinstance(detail, dict):
            report.warn(f"Could not inspect schedule '{sname}' ({sid[:8]}): {derr}")
            continue
        cfg = (detail.get("target") or {}).get("config") or {}
        raw_cwd = cfg.get("cwd", "")
        norm_cwd = str(expand(raw_cwd)) if raw_cwd else ""
        thinking = cfg.get("thinkingOptionId", "default")
        owner = bot_sched_map.get(sid)

        if owner:
            if norm_cwd != expected_bots_cwd:
                report.err(
                    f"Bot schedule '{sname}' ({sid[:8]}, owner='{owner}') has cwd='{raw_cwd}', "
                    f"expected '{expected_bots_cwd}' so personal-assistants displays it under the Bot."
                )
            else:
                report.ok(
                    f"Bot schedule '{sname}' ({sid[:8]}, owner='{owner}') -> "
                    f"{cfg.get('provider')}/{cfg.get('model')} (thinking={thinking}, cwd OK)"
                )
        else:
            if norm_cwd.startswith(expected_bots_cwd + os.sep):
                report.warn(
                    f"Schedule '{sname}' ({sid[:8]}) points inside bots/ subdir ('{raw_cwd}') "
                    "but is not registered in any bot's scheduleIds."
                )
            else:
                report.ok(
                    f"Workspace schedule '{sname}' ({sid[:8]}) -> "
                    f"{cfg.get('provider')}/{cfg.get('model')} (status={detail.get('status')})"
                )

        if str(thinking).lower() in {"high", "max", "xhigh"}:
            report.warn(
                f"Schedule '{sname}' ({sid[:8]}) uses thinking={thinking}; "
                "scheduled jobs should normally run at 'medium' or 'low'."
            )


def audit_config_and_profiles(paseo_home: Path, report: AuditReport) -> None:
    print("\n=== 3. Agent Profiles & Plugin Security ===")
    cfg_path = paseo_home / "config.json"
    cfg, err = load_json(cfg_path)
    if err or not isinstance(cfg, dict):
        report.warn(err or f"Invalid config.json at {cfg_path}")
        return

    profiles = (cfg.get("daemon") or {}).get("agentProfiles") or []
    report.ok(f"Found {len(profiles)} daemon.agentProfiles")
    for p in profiles:
        pname = p.get("name", p.get("id", "unnamed"))
        prov = p.get("provider", "?")
        model = p.get("model", "?")
        thinking = p.get("thinkingOptionId", "default")
        mode = p.get("modeId", "default")
        print(f"         - {pname}: {prov}/{model} | mode={mode} | thinking={thinking}")

    # Check follow-up plugin config for enable_trust_bypass
    plugins_cfg = cfg.get("plugins") or {}
    fu_cfg = plugins_cfg.get("follow-up") if isinstance(plugins_cfg, dict) else None
    if isinstance(fu_cfg, dict):
        settings = fu_cfg.get("settings") or fu_cfg.get("config") or fu_cfg
        if isinstance(settings, dict) and settings.get("enable_trust_bypass") is True:
            report.warn(
                "follow-up plugin has enable_trust_bypass=true; recommend false for approval safety."
            )
        else:
            report.ok("follow-up enable_trust_bypass is not enabled in config.json.")


def audit_skills(skills_json: Path, pa_dir: Path, report: AuditReport) -> None:
    print("\n=== 4. Global Cross-Provider Skills & Symlink Traps ===")
    if not skills_json.exists():
        report.warn(f"Global skills config not found at {skills_json}")
    else:
        data, err = load_json(skills_json)
        if err or not isinstance(data, dict):
            report.err(err or f"Invalid skills.json at {skills_json}")
        else:
            entries = data.get("entries") or []
            total_checked = 0
            missing = 0
            for entry in entries:
                raw_path = entry.get("path", "")
                root = expand(raw_path)
                if not root.exists():
                    report.err(f"skills.json entry path does not exist: {raw_path}")
                    missing += 1
                    continue
                inc = entry.get("include_only")
                if isinstance(inc, list):
                    for skill_name in inc:
                        total_checked += 1
                        skill_md = root / skill_name / "SKILL.md"
                        if not skill_md.exists():
                            report.err(f"Missing SKILL.md for '{skill_name}' under {raw_path}")
                            missing += 1
            if missing == 0:
                report.ok(
                    f"skills.json verified: {len(entries)} source root(s), "
                    f"{total_checked} include_only skill(s) intact."
                )

    # Check Bot private .agents/skills for symlinks (rejected by personal-assistants)
    bots_dir = pa_dir / "bots"
    symlink_hits = 0
    if bots_dir.is_dir():
        for bot_dir in sorted(bots_dir.iterdir()):
            skill_dir = bot_dir / "workspace" / ".agents" / "skills"
            if skill_dir.is_dir():
                for child in skill_dir.iterdir():
                    if child.is_symlink():
                        symlink_hits += 1
                        report.err(
                            f"Symlink in Bot private skills dir ({child}) — "
                            "personal-assistants rejects symlinks (INVALID_SKILL_SOURCE)."
                        )
    if symlink_hits == 0:
        report.ok("No symlinks found inside Bot private .agents/skills directories.")


def audit_tasks_md(
    pa_dir: Path,
    agents_by_id: dict[str, dict[str, Any]],
    has_cli: bool,
    report: AuditReport,
) -> None:
    print("\n=== 5. Shared Blackboard (TASKS.md) Agent Handles ===")
    tasks_files = sorted((pa_dir / "bots").glob("*/workspace/TASKS.md"))
    if not tasks_files:
        report.warn("No TASKS.md found under bots/*/workspace/.")
        return

    for tf in tasks_files:
        lines = tf.read_text(encoding="utf-8", errors="replace").splitlines()
        in_archive = False
        checked = 0
        problems = 0
        for lineno, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith("#"):
                in_archive = bool(
                    re.search(r"(archive|historical|历史|归档)", stripped, re.IGNORECASE)
                )
                continue
            if in_archive:
                continue
            for uid in UUID_RE.findall(line):
                # Skip bot IDs (11111111-400x-...) or workspace IDs if not in agents
                if uid.startswith("11111111-400"):
                    continue
                if not has_cli:
                    continue
                live = agents_by_id.get(uid)
                if live is None:
                    # Could be a workspaceId or scheduleId; only flag if line explicitly says agent
                    continue
                checked += 1
                if live.get("archivedAt"):
                    problems += 1
                    report.err(
                        f"{tf.name}:{lineno} references ARCHIVED agent {uid[:8]} ({live.get('name')})"
                    )
                elif live.get("status") == "error":
                    problems += 1
                    report.warn(
                        f"{tf.name}:{lineno} references agent {uid[:8]} in status=error"
                    )
        if has_cli and problems == 0:
            report.ok(f"{tf.relative_to(pa_dir)}: {checked} active agent UUID(s) verified live.")


def audit_error_agents(
    agents_by_id: dict[str, dict[str, Any]],
    has_cli: bool,
    report: AuditReport,
) -> None:
    print("\n=== 6. Active Error / Stuck Agents ===")
    if not has_cli:
        report.warn("Skipped live agent status scan (--no-cli).")
        return

    err_agents = [
        a for a in agents_by_id.values() if not a.get("archivedAt") and a.get("status") == "error"
    ]
    if not err_agents:
        report.ok("0 non-archived agents in status=error.")
        return

    for a in err_agents:
        sid = a.get("shortId") or str(a.get("id", ""))[:8]
        report.err(
            f"Active agent '{a.get('name')}' ({sid}, {a.get('provider')}) is in status=error "
            f"-> fix with: paseo agent reload {sid}"
        )


def audit_rule_drift(pa_dir: Path, report: AuditReport) -> None:
    print("\n=== 7. Cross-File Rule Drift Scan ===")
    targets: list[Path] = []
    ass_path = pa_dir / "assistants.json"
    if ass_path.exists():
        targets.append(ass_path)
    bots_dir = pa_dir / "bots"
    if bots_dir.is_dir():
        for bot_dir in sorted(bots_dir.iterdir()):
            if not bot_dir.is_dir():
                continue
            for rel in [
                "memories.json",
                "workspace/USER.md",
                "workspace/TASKS.md",
                "workspace/HEARTBEAT.md",
            ]:
                p = bot_dir / rel
                if p.exists():
                    targets.append(p)

    drift_hits = 0
    for path in targets:
        text = path.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), start=1):
            if "bot_delegate" in line and not NEGATION_RE.search(line):
                drift_hits += 1
                report.warn(
                    f"Possible positive 'bot_delegate' mention in {path.relative_to(pa_dir)}:{lineno}"
                )
            if re.search(r"notifyOnFinish\s*[:=]\s*true", line, re.IGNORECASE) and not NEGATION_RE.search(line):
                drift_hits += 1
                report.warn(
                    f"Possible 'notifyOnFinish=true' rule in {path.relative_to(pa_dir)}:{lineno}"
                )

    if drift_hits == 0:
        report.ok(f"Scanned {len(targets)} config/doc/memory file(s): 0 rule-drift flags.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only configuration & consistency auditor for Paseo multi-agent teams."
    )
    parser.add_argument(
        "--paseo-home",
        default="~/.paseo",
        help="Path to Paseo home directory (default: ~/.paseo)",
    )
    parser.add_argument(
        "--skills-json",
        default="~/.gemini/config/skills.json",
        help="Path to global Antigravity skills.json (default: ~/.gemini/config/skills.json)",
    )
    parser.add_argument(
        "--no-cli",
        action="store_true",
        help="Skip paseo CLI calls and run file-only checks",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Return exit code 1 if any [WARN] or [ERR] findings exist",
    )
    args = parser.parse_args()

    paseo_home = expand(args.paseo_home)
    pa_dir = paseo_home / "plugin-data" / "personal-assistants"
    skills_json = expand(args.skills_json)

    print(f"Paseo Agent Team Audit (read-only)\n  paseo_home : {paseo_home}\n  skills_json: {skills_json}")

    report = AuditReport()
    agents_by_id: dict[str, dict[str, Any]] = {}
    has_cli = not args.no_cli

    if has_cli:
        agents, err = run_json_cli(["paseo", "agent", "ls", "--all", "--json"])
        if err or not isinstance(agents, list):
            report.warn(f"paseo CLI unavailable ({err}); falling back to file-only checks.")
            has_cli = False
        else:
            agents_by_id = {a["id"]: a for a in agents if isinstance(a, dict) and "id" in a}

    bots = audit_bots(pa_dir, agents_by_id, has_cli, report)
    audit_schedules(pa_dir, bots, has_cli, report)
    audit_config_and_profiles(paseo_home, report)
    audit_skills(skills_json, pa_dir, report)
    audit_tasks_md(pa_dir, agents_by_id, has_cli, report)
    audit_error_agents(agents_by_id, has_cli, report)
    audit_rule_drift(pa_dir, report)

    print(
        f"\n=== Summary ===\n"
        f"  OK: {len(report.oks)} | WARN: {len(report.warns)} | ERR: {len(report.errors)}"
    )
    if report.errors:
        return 1
    if args.strict and report.warns:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
