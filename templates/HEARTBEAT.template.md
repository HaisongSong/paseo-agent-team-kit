# HEARTBEAT.md — Token-Efficient Morning Brief Checklist (Template)

> Copy to `~/.paseo/plugin-data/personal-assistants/bots/primary/workspace/HEARTBEAT.md`.
> Designed to run in **<= 5 tool calls total** so scheduled runs stay fast and economical.

## Execution Budget (Strict)

- **Tool Call Cap**: Complete the entire check in **at most 3–5 tool calls** (ideally 1–2):
  1. **Step 1 (Single 0-Token Preflight Script)**: Run `python3 ~/.paseo/scripts/morning_brief_preflight.py --watch-dir <PROJECT_A> --watch-dir <PROJECT_B>` to inspect `TASKS.md`, schedules, recent P0 changes, and the **Anti-Bloat Guard** (`>=12` turns / `>=50%` ctx / `status=error` / Bot drift / `memories.json > 15 KB`) in 1 call.
  2. **Step 2 (Optional Targeted Read)**: Only inspect a specific workspace `STATUS.md` if Step 1 reveals a newly completed milestone, blocked gate, or agent `error` state.
  3. **Step 3 (Deliver Brief or Stay Silent)**: If nothing needs attention, reply strictly `HEARTBEAT_OK`. If decisions exist, either emit structured `follow_needs_you` cards (if `follow-up` is enabled) or list numbered `1 / 2 / 3` A/B choices directly in Chief chat so the user replies `1A 2B`.

## Decision Card Contract (`follow_needs_you`)

Ensure the brief body and Follow-up Inbox share the **exact same pending decision list**:

- Use `kind: "decision"` for choices and `kind: "action"` for manual actions.
- Include:
  - `question`: single-sentence decision prompt
  - `options`: array of 2-3 objects (`{ "label": "...", "consequence": "..." }`)
  - `recommend`: 0-based integer index of the recommended option
  - `links`: `{ "path": "<EVIDENCE_FILE_PATH>" }`
- **Failure Fallback**: If `follow_needs_you` throws an error or fails to deliver, **do not** output "Nothing needed". Keep every pending decision in the morning brief text and explicitly mark `[Follow-up delivery failed]`.

## Brief Structure (When Actionable Items Exist)

1. **Needs Your Decision (0-3 items)** — exact mirror of the Follow-up decision cards
2. **Completed Since Last Brief** — concise bullet list with file paths
3. **Blocked / Error Agents** — flag any active agent in `status: error` or stalled >24h with suggested recovery command (`paseo agent reload <id>`)
4. **Today's Top 3 Priorities** — pulled from P1 rows in `TASKS.md`

## Forbidden Actions During Heartbeat

- Never call `bot_delegate`.
- Never auto-dispatch heavy `high`-thinking agents or `claude-opus-5-5`.
- Never run `git push`, delete files, or modify production/submission artifacts.
- Never open 10+ files sequentially just to "double check" quiet workspaces.
