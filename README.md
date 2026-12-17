# Paseo Agent Team Kit

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Agent Skill](https://img.shields.io/badge/Format-Agent%20Skill%20%2B%20Templates-7c3aed)](./SKILL.md)
[![Python 3.10+](https://img.shields.io/badge/Audit%20Scripts-Python%203.10%2B%20(Zero%20Deps)-16a34a)](./scripts/audit_paseo.py)
[![Docs: EN / 中文](https://img.shields.io/badge/Docs-EN%20%7C%20%E4%B8%AD%E6%96%87-0ea5e9)](./README-zh.md)

> **Turn Paseo into a non-blocking, parallel, multi-model AI team — with 40–60% lower token burn and zero-dependency health & token audit scripts.**  
> [中文文档 (README-zh.md)](./README-zh.md)

A battle-tested **Agent Skill + Templates + Audit Scripts** kit for building a **non-blocking, parallel, multi-model AI team** on [Paseo](https://paseo.sh) using **Paseo Bots (`personal-assistants`)**, **Better Paseo (`Tasks` board)**, and **Follow-up (`Inbox`)**.

Every rule and script in this repository comes from real production debugging against plugin source code—solving the exact pain points that usually break multi-agent setups after Day 1:

| Day-1 Multi-Agent Pain Point | Root Cause in Practice | How This Kit Fixes It |
| :--- | :--- | :--- |
| **Chief chat keeps getting interrupted** | `notifyOnFinish=true` callbacks hijack the single-threaded Chief window | Fire-and-forget dispatch (`notifyOnFinish=false`) + foreground `create_agent` threads |
| **Bots forget delegated work & Tasks board is empty** | `bot_delegate` skips sidebar lights & `extractTurnMemories()`; background workspaces are hidden | Ban `bot_delegate`; message Bot main sessions (`send_agent_prompt`) & run real work in foreground workspaces |
| **Token quota burns out in hours** | Default `high` thinking + 20-turn snowball sessions re-sending cached prefixes | 7-tier heterogeneous model matrix (`medium` default) + 12–15 turn handoff + `token_audit.py` |
| **Cross-provider skills break or disappear** | Symlinks rejected in Bot private dirs; copying breaks sibling script imports | Global `~/.gemini/config/skills.json` with `include_only` whitelists + `audit_paseo.py` |

---

## Core Interface Previews (Anonymized)

### 1. Non-Blocking Parallel Dispatch & Better Paseo Tasks Board
Fire-and-forget multi-track dispatch from the Chief Bot (`notifyOnFinish=false`) straight into foreground project workspaces, with live progress tracked automatically on the **Tasks** board:

![Non-Blocking Parallel Dispatch and Tasks Board](./assets/preview-parallel-dispatch.png)

### 2. Follow-up Decision Inbox (Structured A/B Sign-Off)
Every genuine architectural choice or human gate surfaces as a structured `follow_needs_you` decision card with consequences, recommended option, and evidence links (`enable_trust_bypass: false`):

![Follow-up Decision Inbox](./assets/preview-followup-decision.png)

### 3. Zero-Dependency Read-Only Health & Token Audit CLI
Verify all 5 Bots, Bot-owned schedules, 7 Agent Profiles, global skills, rule drifts, and 48-hour token burn / snowball sessions in one command:

![Read-Only Audit and Token Diagnostics CLI](./assets/preview-audit-cli.png)

---

## Architecture at a Glance

```mermaid
flowchart TD
    User["User (Boss)"] -->|"Fire tasks rapidly"| Chief["Chief of Staff (Codex GPT-6.2-Sol · Medium)<br/>Full MCP toolset · Fire-and-forget dispatcher"]

    Chief -->|"Parallel topic / busy Bot:<br/>create_agent (notifyOnFinish=false)"| FW["Foreground Project Workspaces<br/>1 Thread per Topic · Full History & Diffs"]
    Chief -->|"Domain memory / review needed:<br/>send_agent_prompt (notifyOnFinish=false)<br/>NEVER bot_delegate"| Bots["Specialist Bots (1-to-1 per Domain)<br/>Explore (Neon) · Verify (Sonnet 5.5)<br/>Build (Astra 6.2) · Ops (Carbon)"]

    Bots -->|"Delegate real execution + verify & remember"| FW
    FW -->|"Automatically listed"| Tasks["Better Paseo Tasks Board<br/>Running / Needs Input / Review / Done"]
    FW & Bots -->|"Structured A/B decision cards<br/>(Never 'Nothing needed' when open)"| FollowUp["Follow-up Inbox<br/>1-Click Human Decisions"]

    Sched["Bot-Owned Schedules (Carbon · Medium)<br/>Morning Brief & Nightly Inbox (<=5 steps)"] -->|"Reports back into Bot chat"| Chief & Bots
```

---

## 10 Hard-Won Lessons Encoded in This Kit

1. **Decouple Dispatch from Callbacks (`notifyOnFinish=false`)**  
   A single chat window is strictly single-threaded. If your Chief of Staff attaches `notifyOnFinish=true` to parallel tasks, every interim handoff or completion callback hijacks the Chief's window and interrupts whatever new task you are typing. Use **Fire-and-Forget dispatch** to spin up isolated foreground threads (`create_agent`), track live progress on the **Tasks** board, and collect human decisions in **Follow-up**.

2. **Avoid `bot_delegate` When You Need Memory & Visibility**  
   In `personal-assistants`, child agents spawned via `bot_delegate` carry a delegation marker that intentionally bypasses sidebar running indicators and `extractTurnMemories()`. Address top-level Bot main sessions via `send_agent_prompt` instead, and push heavy project execution into foreground workspaces.

3. **Respect the 2 KB MCP Schema Ceiling When Picking Your Orchestrator**  
   Some CLI providers truncate MCP tool definitions larger than 2048 bytes (dropping orchestration tools like `create_agent`, `bot_delegate`, and `bot_tasks`, while keeping smaller tools like `send_agent_prompt`). Pin your orchestrator (Chief of Staff) to a provider that loads the full toolset (e.g., `codex/gpt-6.2-sol`, with `claude/k3.1-pro[1M]` as fallback during rate-limit windows).

4. **Explore -> Verify -> Implement Triad, Controlled by `Medium` Default Thinking**  
   Running every agent on `high` thinking burns 1.8–2.5x more quota and triggers 5-hour rate limits with <5% quality gain on routine tasks. Keep daily profiles on `medium` and reserve `high` for heavy refactors (`gpt-6.2-astra`) and explicit final reviews (`claude-opus-5-5`). Keep heavy directory/document scanning off scarce verification models (`claude-sonnet-5-5`)—route heavy I/O to `k3.1-pro[1M]` or `gemini-4-carbon`.

5. **Share Cross-Provider Skills Without Copying or Breaking Sibling Scripts**  
   Paseo Bots rejects symlinks inside Bot private skill directories, and copying individual skills out of a multi-skill suite breaks relative sibling imports. Instead, mount original skill parent directories in `~/.gemini/config/skills.json` with `include_only` whitelists—zero copies, zero symlinks, intact sibling trees.

6. **Guard Against Pinned-Memory Drift & Stale Targets**  
   Pinned Bot memories (`memories.json`) are injected on every turn and will silently override newly edited rule files if left stale. Scheduled tasks bound to Bots also require `--cwd ~/.paseo/plugin-data/personal-assistants/bots` (not `bots/<id>/workspace`) plus `scheduleIds` in `assistants.json`. Run `scripts/audit_paseo.py` and `scripts/token_audit.py` periodically to catch drift early.

7. **Kill Single-Turn 40–100 Tool-Call Snowballs with 0-Token Scripts (`v1.1`)**  
   In real 7-day production telemetry, **23 single-turn tool-loop monsters** (each issuing 15–100 sequential `ls`/`Read`/retry calls at 150K–400K context, burning 2M–16M tokens in a *single* user turn) accounted for **>60% of total weekly token burn**. Fix it structurally, not with soft reminders: hardwire `scripts/pack_context.py` (1-step tree + `STATUS.md` + recent edits) and an **8-step stop-loss** directly into every project workspace's `AGENTS.md` (see `templates/WORKSPACE_AGENTS.template.md`), and run 0-Token Python preflights (`scripts/morning_brief_preflight.py`) before waking scheduled LLMs.

8. **Keep Bots Thin + Automate Nightly 0-Token Archiving (`v1.1`)**  
   Bot main chats that balloon to 30–48 turns (80–95% context) burn >50% of all quota and suffer severe Context Rot, while oversized `memories.json` (>50 KB) inflate every turn's baseline. Treat Bots as thin dispatchers/memory cards (<15 KB `memories.json`), push all multi-step work into disposable foreground workspaces with **two-layer workspace memory** (`AGENTS.md` for durable pitfalls + `STATUS.md` for live progress), and run `scripts/paseo_auto_archive.py --apply` nightly via macOS `launchd` (`0` LLM tokens) to auto-rotate bloated Bots, clean superseded/stale closed threads, and scrub dead UUIDs from `TASKS.md`.

9. **Zero-Conflict Dual-Pool API Failover via `extends: "codex"` (`v1.1`)**  
   When your primary subscription hits 5-hour rate limits—or when you want to route heavy execution to a high-quota OpenAI-compatible API endpoint—define an isolated second provider in `~/.paseo/config.json` (`"extends": "codex"` with a dedicated `CODEX_HOME`). Zero logouts, full 107 MCP tools, and 1-click failover.

10. **Optional Minimalist UX: `Tasks` + Chief Chat Only (`v1.1`)**  
    `follow-up` shines for GitHub PR-heavy engineering teams, but if you do not review PRs in Paseo, its three-pane UI, multiple reply boxes, and accumulated archived items can add friction. Disabling `follow-up` (and cleaning its injected hooks in `~/.claude/settings.json` / `~/.codex/hooks.json`) yields a razor-clean two-surface workflow: **Better Paseo `Tasks`** for live parallel status, and **Chief chat** with numbered `1A / 2B` replies for decisions.

---

## Concrete 7-Tier Model Matrix (Example)

> Model IDs vary by account and provider. Run `paseo provider models <provider>` to verify exact IDs on your host and substitute accordingly.

| # | Profile Name | Provider / Model | Mode | Thinking | Role |
| :-: | :--- | :--- | :--- | :---: | :--- |
| 1 | `Explore · Neon` | `antigravity/gemini-4-neon` | `full-access` | `medium` | 0-to-1 ideation, multimodal & visual drafts |
| 2 | `Fast Ops · Carbon` | `antigravity/gemini-4-carbon` | `full-access` | `medium` | Light admin, inbox triage, <=5-step schedules |
| 3 | `Verify · Sonnet 5.5` | `antigravity/claude-sonnet-5-5` | `full-access` | `medium` | Critical logic/writing review (`/paseo-advisor`) |
| 4 | `Final Gate · Opus 5.5` | `antigravity/claude-opus-5-5` | `full-access` | `high` | **Protected lock**: explicit opt-in final review only |
| 5 | `Fast Build · Sol 6.2` | `codex/gpt-6.2-sol` | `full-access` | `medium` | Everyday coding, scripting, Chief-of-Staff dispatch |
| 6 | `Heavy Build · Astra 6.2` | `codex/gpt-6.2-astra` | `full-access` | `high` | Multi-file refactors, edge-case hardening, code verification |
| 7 | `1M Scout · K3.1 1M` | `claude/k3.1-pro[1M]` | `bypassPermissions` | `medium` | Bulk file/PDF/log scanning (heavy I/O shield) |

---

## Quick Start

### Option A: Use as an Agent Skill
Point your coding agent (Antigravity, Codex, or Claude Code) to `SKILL.md` in this repo and ask:
> *"Read `SKILL.md` in `paseo-agent-team-kit` and help me set up my Paseo multi-agent team for my domains: `<domain1>`, `<domain2>`, `<domain3>`, `<domain4>`."*

### Option B: Apply Templates & Run Audits Manually
1. Review and adapt the templates in [`templates/`](./templates/):
   - `USER.template.md`, `TASKS.template.md`, `HEARTBEAT.template.md` -> `~/.paseo/plugin-data/personal-assistants/bots/primary/workspace/`
   - `profiles.example.json` -> apply via `paseo daemon config set daemon.agentProfiles '<json>'`
   - `skills.example.json` -> `~/.gemini/config/skills.json`
2. Run the read-only health, token, context-packing, and auto-archive scripts anytime:
   ```bash
   python3 scripts/audit_paseo.py
   python3 scripts/token_audit.py --hours 168 --top 15
   python3 scripts/pack_context.py <PROJECT_DIR>
   python3 scripts/morning_brief_preflight.py --watch-dir <PROJECT_DIR>
   python3 scripts/paseo_auto_archive.py            # dry-run preview (pass --apply to archive)
   ```

---

## Repository Layout

```text
paseo-agent-team-kit/
├── README.md                                    # English overview & 10 production lessons
├── README-zh.md                                 # Chinese overview & 10 production lessons
├── SKILL.md                                     # Executable Agent Skill for automated setup & tuning
├── LICENSE                                      # MIT
├── assets/                                      # Anonymized 2x UI & CLI preview PNGs
├── templates/
│   ├── USER.template.md                         # Shared constitution, triad rules, token-budget guardrails
│   ├── TASKS.template.md                        # Master task ledger (shared blackboard)
│   ├── HEARTBEAT.template.md                    # 0-Token preflight morning brief + Anti-Bloat Guard
│   ├── WORKSPACE_AGENTS.template.md             # Drop-in workspace two-layer memory & 8-step stop-loss
│   ├── com.paseo.auto-archive.plist.template    # macOS launchd 04:00 AM 0-Token auto-archive daemon
│   ├── profiles.example.json                    # 7-tier concrete Agent Profiles
│   └── skills.example.json                      # Global cross-provider skill whitelist
└── scripts/
    ├── audit_paseo.py                           # Read-only config, target, schedule & drift auditor
    ├── token_audit.py                           # Read-only 48h/7d token-burn & snowball analyzer
    ├── pack_context.py                          # 1-second workspace context packer (replaces 20+ Reads)
    ├── morning_brief_preflight.py               # 0-Token morning brief + Anti-Bloat Guard preflight
    └── paseo_auto_archive.py                    # 0-Token nightly Bot rotator & stale-thread archiver
```

## Security & Privacy Notes
- This kit contains **zero** personal credentials, local paths, or proprietary project data.
- Before putting sensitive internal data into Bot chats, check which provider your `personal-assistants` background `Memory extractor` routes to (it uses the daemon's default provider, which may differ from a Bot's chat model).
- Keep `"enable_trust_bypass": false` in `~/.paseo/plugin-settings/follow-up/display.json` if you want explicit human confirmation on unexpected host permission prompts.
