---
name: paseo-agent-team-kit
description: Architect, configure, and audit a high-efficiency multi-agent team on Paseo using Paseo Bots (personal-assistants), Better Paseo (Tasks board), and Follow-up (decision inbox). Use when setting up a Chief-of-Staff + specialist Bots + foreground project workspaces, configuring Explore-Verify-Implement multi-model Agent Profiles, fixing parallel callback interruptions or Bot memory loss, mounting cross-provider skills without duplication, or auditing token burn and config drift.
---

# Paseo Agent Team Kit

Build and maintain a **non-blocking, parallel, multi-model AI team** on [Paseo](https://paseo.sh) without hitting the six most common runtime traps (single-thread callback interruptions, `bot_delegate` memory skipping, 2 KB MCP tool truncation, hidden background Bot workspaces, cross-provider skill breakage, and runaway token snowballs).

## Prerequisites & Discovery (Always Run First)

1. Verify Paseo CLI and installed plugins:
   ```bash
   paseo plugin ls
   paseo provider ls
   ```
   Expected plugins: `personal-assistants` (Paseo Bots), `better-paseo` (Tasks board), `follow-up` (Inbox).
2. Inspect the exact available models on the user's host before selecting concrete model IDs:
   ```bash
   paseo provider models codex
   paseo provider models antigravity
   paseo provider models claude
   ```
   > **Never assume a provider name equals a vendor.** Check `~/.claude/settings.json` (without printing secrets) or provider config to confirm whether `claude` routes to Anthropic or a third-party endpoint (e.g., a 1M-context coding model).
3. Ask the user for their **3–5 top-level domains** (e.g., `work`, `research`, `delivery`, `personal`) and map each domain 1-to-1 to a specialist Bot plus its foreground project workspaces.

---

## Step 1: Configure Multi-Model Agent Profiles (Explore -> Verify -> Implement)

Apply a **7-tier profile layout** in `daemon.agentProfiles` (see `templates/profiles.example.json`):

| Role | Concrete Example | Mode / Default Thinking | Purpose |
| :--- | :--- | :--- | :--- |
| **1. Explore (Diverge)** | `antigravity/gemini-4-neon` | `full-access` / `medium` | Bold 0-to-1 ideation, visual/multimodal drafts (treat outputs as hypotheses to verify) |
| **1-. Fast Ops** | `antigravity/gemini-4-carbon` | `full-access` / `medium` | High-frequency admin, inbox triage, scheduled checks |
| **2. Verify (Critical)** | `antigravity/claude-sonnet-5-5` | `full-access` / `medium` | Harsh logic/writing/review scrutiny via `/paseo-advisor`; must inspect raw code/data/logs directly |
| **2+. Final Gate (Locked)** | `antigravity/claude-opus-5-5` | `full-access` / `high` | **Protected lock** — never auto-selected; only on explicit user request for high-stakes final reviews |
| **3. Fast Build / Hub** | `codex/gpt-6.2-sol` | `full-access` / `medium` | Everyday coding, scripting, and Chief-of-Staff orchestration (full MCP toolset, no 2 KB cap) |
| **3+. Heavy Build / Hard Verify** | `codex/gpt-6.2-astra` | `full-access` / `high` | Complex multi-file refactors, edge-case hardening, deterministic code/data verification |
| **0. 1M Long-Context Scout** | `claude/k3.1-pro[1M]` | `bypassPermissions` / `medium` | Bulk directory scans, large PDF/log ingestion, shielding core model quotas from heavy I/O |

### Key Model-Routing Rules
- **80/20 rule**: 80% of daily tasks run single-agent on `medium` thinking; only the 20% high-stakes/0-to-1 tasks run the full 3-stage Explore -> Verify -> Implement triad.
- **Keep daily thinking at `medium`**: `medium` saves ~40–50% of reasoning tokens and avoids 5-hour rate-limit hits; switch a turn to `high` manually when tackling hard refactors or final reviews.
- **Keep heavy file I/O off scarce verification models**: Route bulk directory/document parsing to `k3.1-pro[1M]` or `gemini-4-carbon`, reserving `claude-sonnet-5-5` / `claude-opus-5-5` for judgment and writing.

---

## Step 2: Set Up 1 Chief of Staff + N Specialist Bots (Non-Blocking Parallel Dispatch)

Create or configure Bots in `~/.paseo/plugin-data/personal-assistants/assistants.json`:
- **Chief of Staff (`primary`)**: Bind to `codex/gpt-6.2-sol` (`full-access`, `medium`) — or any provider verified to load all Paseo orchestration MCP tools without 2 KB schema truncation.
- **Specialist Bots**: Bind 1-to-1 to the user's domains (matching each domain's dominant role in the triad).
- Copy and adapt `templates/USER.template.md`, `templates/TASKS.template.md`, and `templates/HEARTBEAT.template.md` into `~/.paseo/plugin-data/personal-assistants/bots/primary/workspace/`.

### Critical Runtime Rules (Hard-Won from Plugin Source Inspection)
1. **Do NOT use `bot_delegate` for stateful Bot work**: `personal-assistants` skips sidebar running lights and `extractTurnMemories()` for `bot_delegate` child sessions. Instead, address top-level Bot main sessions via `send_agent_prompt(agentId=...)`.
2. **Chief dispatches Fire-and-Forget (`notifyOnFinish=false`)**: A single chat window is strictly single-threaded. Passing `notifyOnFinish=true` on the Chief floods its chat with interim/completion callbacks that interrupt the user's next task.
3. **One Thread per Parallel Topic in Foreground Workspaces**: When launching a parallel topic or when a specialist Bot is busy, the Chief calls `create_agent(workspaceId=...)` directly inside the **real foreground project workspace**. Foreground threads:
   - Run concurrently with physical context isolation;
   - Leave full conversation/diff history inside the project workspace;
   - Automatically appear on the Better Paseo **Tasks** board (whereas Bot workspaces are `background: true` and hidden by default).
4. **Use Follow-up for Decisions, Not `Nothing needed`**: Instruct all agents and schedules to call `follow_needs_you(kind="decision")` (with structured A/B `options`, `consequence`, `recommend`, and local `links.path`) whenever human input is needed—never swallow open decisions with `kind="done", ask="Nothing needed"`.
5. **Disable `enable_trust_bypass` in Follow-up**: Set `"enable_trust_bypass": false` in `~/.paseo/plugin-settings/follow-up/display.json` so Follow-up never silently auto-approves high-risk permission prompts.

---

## Step 3: Bind Schedules Natively to Owning Bots (Token-Efficient)

To make a Paseo Schedule appear under **Bot Settings -> Tasks** and post its report back into the owning Bot's chat:
1. Set the schedule's `--cwd` to **`~/.paseo/plugin-data/personal-assistants/bots`** (the parent `bots/` directory, **not** `bots/<id>/workspace`).
2. Add the schedule ID to that Bot's `"scheduleIds": ["<id>"]` array in `assistants.json`.
3. Enforce a **<=5-step bundled script** constraint in scheduled prompts (e.g., one `python3` inspection call instead of 30+ fragmented reads) and keep `modeId: "full-access"` on unattended schedules so they do not stall waiting for approval.
4. Reload the plugin: `paseo plugin reload personal-assistants`.

---

## Step 4: Share Local Skills Across Providers Without Duplication

- **Do NOT symlink into Bot `.agents/skills/`**: `personal-assistants` rejects symlinks (`INVALID_SKILL_SOURCE` / `INVALID_SKILL_RESOURCE`), and copying individual skills out of a multi-skill suite breaks relative sibling-script imports.
- **Mount original skill trees via global `~/.gemini/config/skills.json`** (see `templates/skills.example.json`): point `entries[].path` at the original parent folder and curate specific skills with `include_only`. This preserves sibling scripts, avoids duplicating files into synced cloud/Git workspaces, and works across both foreground project sessions and Bots.

---

## Step 5: Verify & Prevent Drift (Run the Bundled Audits)

After setup—and during weekly closeouts—run both read-only audit scripts from this skill's directory:

```bash
python3 scripts/audit_paseo.py
python3 scripts/token_audit.py --hours 48
```

Fix any flagged issues before finishing:
- Archived/dead Agent IDs still listed in `TASKS.md`;
- Non-archived agents stuck in `status: "error"` (recover via `paseo agent reload <id>` and `paseo plugin reload follow-up`);
- Stale pinned entries in `bots/primary/memories.json` that contradict updated rules (clear `memory-cache.json` and reload `personal-assistants` after editing);
- Long-running sessions exceeding 12–15 turns (persist summary to `STATUS.md`, archive, and open a clean session to break $O(N^2)$ context retransmission).

---

## Step 6: Zero-Friction Automation (`v1.1` Anti-Snowball & Self-Healing)

To make all token-budget and hygiene rules run automatically without relying on user memory:
1. **Install the 3 deterministic 0-Token scripts** into `~/.paseo/scripts/`:
   - `scripts/pack_context.py`: 1-second workspace tree + `STATUS.md` + recent edits packer (replaces 20+ sequential `ls`/`Read` calls).
   - `scripts/morning_brief_preflight.py`: 1-shot morning brief + Anti-Bloat Guard (flags sessions `>=12` turns / `>=50%` ctx, `status=error` agents, Bot provider drift, and `memories.json > 15 KB`).
   - `scripts/paseo_auto_archive.py`: nightly 0-Token Bot rotator & superseded/stale closed-thread archiver with automatic `TASKS.md` UUID scrubbing (protects `running` and `<48h` `idle` threads).
2. **Hardwire workspace rules without global CLI files**: append the snippet from `templates/WORKSPACE_AGENTS.template.md` to each active foreground project's root `AGENTS.md` (two-layer workspace memory `AGENTS.md` + `STATUS.md`, 1-step `pack_context.py`, 8-step tool-loop stop-loss, and proactive handoff prompts).
3. **Optional nightly macOS `launchd` guard**: adapt `templates/com.paseo.auto-archive.plist.template` to run `paseo_auto_archive.py --apply` daily at 04:00 AM with 0 LLM tokens.
4. **Optional dual-pool API failover**: add an isolated backup provider (`"extends": "codex"` + dedicated `CODEX_HOME`) in `~/.paseo/config.json` so high-quota API keys coexist cleanly beside a primary subscription.
5. **Optional minimalist UX (no Follow-up)**: if the user does not review GitHub PRs in Paseo, disable `follow-up`, clean any injected hooks from `~/.claude/settings.json` and `~/.codex/hooks.json`, and route decisions directly into numbered `1A / 2B` replies in the Chief chat while tracking progress on the Better Paseo **Tasks** board.
