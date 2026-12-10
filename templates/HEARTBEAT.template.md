# HEARTBEAT.md — Token-Efficient Morning Brief Checklist (Template)

> Copy to `~/.paseo/plugin-data/personal-assistants/bots/primary/workspace/HEARTBEAT.md`.
> Designed to run in **<= 5 tool calls total** so scheduled runs stay fast and economical.

## Execution Budget (Strict)

- **Tool Call Cap**: Complete the entire check in **at most 5 tool calls** (ideally 2-3):
  1. **Step 1 (Single Combined Inspection)**: Run **one** `python3` one-liner or script that reads `TASKS.md`, queries `paseo agent ls --json` (non-archived agents, status/errors), and checks Follow-up pending counts in a single command.
  2. **Step 2 (Optional Targeted Read)**: Only inspect a specific workspace file if Step 1 reveals a newly completed milestone, blocked gate, or agent `error` state.
  3. **Step 3 (Emit Follow-up Cards — Only If Decisions Exist)**: Call `follow_needs_you` for each genuine decision/sign-off item.
  4. **Step 4 (Deliver Brief or Stay Silent)**: If nothing needs attention, reply strictly `HEARTBEAT_OK`.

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
