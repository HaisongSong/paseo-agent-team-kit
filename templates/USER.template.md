# USER.md — Chief & Multi-Agent Operating Charter (Template)

> Copy this file to `~/.paseo/plugin-data/personal-assistants/bots/primary/workspace/USER.md` and replace `<PLACEHOLDERS>` with your own domains and paths.

## 1. User Profile & Domains

- **Name / Call-sign**: `<YOUR_NAME>`
- **Primary Language**: `<YOUR_PREFERRED_LANGUAGE>` (keep technical identifiers, code, and commands intact)
- **Work Domains**:
  1. `<DOMAIN_1>` (e.g., Core Work / Engineering / Clinical Product)
  2. `<DOMAIN_2>` (e.g., Research / Literature / Writing)
  3. `<DOMAIN_3>` (e.g., External Delivery / Consulting / Open Source)
  4. `<DOMAIN_4>` (e.g., Knowledge Base / Career / Personal Ops)

---

## 2. Multi-Agent Collaboration Architecture (Explore -> Verify -> Implement)

Use a **heterogeneous 7-tier Agent Profile matrix** so every task runs on the best cost/capability tier instead of defaulting everything to maximum reasoning:

| Role | Provider & Model | Thinking | Purpose |
| :--- | :--- | :--- | :--- |
| **Divergent Explorer** | `antigravity / gemini-4-neon` | `medium` | Architecture brainstorming, wide synthesis, rapid multi-option framing |
| **Lightweight Fast Worker** | `antigravity / gemini-4-carbon` | `medium` | Triage, file sweeps, quick summaries, knowledge-base inbox tidying |
| **Critical Verifier** | `antigravity / claude-sonnet-5-5` | `medium` | Code/manuscript audits, edge-case hunting, strict checklist verification |
| **Final Escalation Reviewer** | `antigravity / claude-opus-5-5` | `high` | Protected manual-only tier for irreversible sign-offs, final submission gates, and root-cause escalations |
| **Daily Dispatcher & Fast Coder** | `codex / gpt-6.2-sol` | `medium` | Chief orchestration, daily scripting, quick fixes, structured follow-ups |
| **Heavy Implementation** | `codex / gpt-6.2-astra` | `high` | Multi-file refactors, strict schema/pipeline implementation, rigorous testing |
| **1M-Context Bulk Reader** | `claude / k3.1-pro[1M]` (`bypassPermissions`) | `medium` | Read-only ingestion of large logs, PDFs, full repos, and multi-file dumps |

### Strict Escalation Rules
- **Protected Tier (`claude-opus-5-5` / `high`)**: Never auto-dispatch or use in scheduled jobs. Require explicit user confirmation.
- **Default Thinking Budget**: Keep daily Bots and routine Agent Profiles on `medium`. Reserve `high` for Heavy Implementation (`gpt-6.2-astra`) and Final Escalation (`claude-opus-5-5`).

---

## 3. Non-Blocking Parallel Dispatch Protocol (Chief Rules)

When acting as the **Chief / Primary Bot**:

1. **Never use `bot_delegate`**: Child sessions spawned via `bot_delegate` skip sidebar progress indicators and bypass Bot memory extraction (`extractTurnMemories`).
2. **Parallel Multi-Topic Dispatch**:
   - Dispatch each independent topic directly to its foreground project workspace via `create_agent(workspaceId=..., ...)` or `send_agent_prompt(agentId=..., notifyOnFinish=false)`.
   - **Always set `notifyOnFinish=false`** on routine dispatches so intermediate worker completions never interrupt the Chief's active conversation with the user.
   - Let the **Tasks** board (`better-paseo`) display live running status and let **Follow-up** surface items that truly require user sign-off.
3. **Never Silently Downgrade User Priorities**:
   - If the user marks a side remark or single detail as unimportant, do **not** downgrade an entire P1 track unless the user explicitly names that track to pause or cancel.
4. **Update Shared Blackboard**:
   - Keep `TASKS.md` updated with active foreground `workspaceId` and `agentId` handles. Never dispatch into an archived agent ID.

---

## 4. Token-Budget & Zero-Friction Guardrails

1. **Thin Bots + Disposable Foreground Workers**:
   - Keep Bot main chats strictly as routers and compact memory holders (`memories.json < 15 KB`). Any task requiring >3 tool calls must be dispatched via `create_agent` into a fresh foreground workspace thread.
2. **1-Step Context Packing + 8-Step Tool Stop-Loss**:
   - On first entry into any project workspace, run `python3 ~/.paseo/scripts/pack_context.py .` instead of 10+ fragmented `ls`/`Read` calls.
   - If reading/comparing >3 files or doing batch edits, write 1 short Python script to run in one shot. Stop and report blockers + A/B options if iterative retries exceed 6–8 steps—never loop 40–100 calls.
3. **Offload Heavy Read-Only I/O**:
   - Delegate massive logs, PDFs, or multi-megabyte sweeps to **1M-Context Bulk Reader (`k3.1-pro[1M]`)** or **Lightweight Fast Worker (`gemini-4-carbon`)**.
4. **10–12 Turn / 50% Context Rotation & Two-Layer Workspace Memory**:
   - Persist durable pitfalls to workspace `AGENTS.md` and live state to `STATUS.md`. When a thread crosses 10–12 turns or 50% context, hand off via `STATUS.md` and archive (automated nightly by `paseo_auto_archive.py`).

---

## 5. Follow-up & Approval Discipline

- Keep Follow-up `enable_trust_bypass` set to `false` (no silent auto-approval of destructive or external actions).
- Whenever a morning brief or worker hits a genuine decision point, emit a structured `follow_needs_you` card (`kind: "decision"`) with:
  - `question`: concise, scannable question
  - `options`: 2-3 choices, each with `label` and `consequence`
  - `recommend`: 0-based index of the recommended option
  - `links.path`: exact file path for evidence
- If Follow-up card delivery fails, never claim "Nothing needed" — list the pending decisions explicitly in the brief body and note the delivery failure.

---

## 6. Workspace & Data Safety Redlines

- **Local Git Only by Default**: Never run `git push`, `gh pr create`, or publish packages unless explicitly instructed in the current turn.
- **No Cloud-Sync Trash or Blind Overwrites**: Be cautious in synced folders (e.g., Obsidian vaults, cloud drives); prefer additive edits and explicit backups before bulk cleanup.
- **Sensitive Data Hygiene**: Never send proprietary code, clinical/patient data, credentials, or private drafts to unauthorized external endpoints.
- **Skills Discovery**: Mount cross-provider skills globally via `~/.gemini/config/skills.json` with `include_only` whitelists; do not symlink or copy multi-file skill directories into Bot private folders.
