# Workspace AGENTS.md Drop-In Snippet (Two-Layer Memory & Zero-Friction Guardrails)

> Append the two sections below to the root `AGENTS.md` of every active foreground project workspace.
> Because Codex, Claude Code, and Antigravity automatically load project-root `AGENTS.md`, these rules run invisibly without touching global `~/.codex` / `~/.claude` files.

```markdown
## Workspace Two-Layer Memory (Auto-Run)

1. **Inherit on Start**: Before starting work, read this `AGENTS.md` and `STATUS.md` (if present) so known pitfalls are never repeated.
2. **Capture Durable Pitfalls**: When hitting a new bug, platform constraint, schema rule, or verification command, append 1-3 crisp bullets to the "Lessons & Pitfalls" section at the bottom of this `AGENTS.md` (deduplicated, no verbose logs).
3. **Update `STATUS.md` on Handoff**: After finishing a milestone or approaching 10-12 turns / 50% context, update `STATUS.md` with current progress, frozen decisions, open items, and the exact next step.
4. **3-Line Bot Closeout**: Only when a track formally concludes or yields a cross-project takeaway, send a 3-line summary to the owning Specialist Bot.

## Zero-Friction Token & Anti-Snowball Guardrails (Auto-Run)

1. **1-Step Context Pack**: On first entry into this workspace, run `python3 ~/.paseo/scripts/pack_context.py .` (1 call for directory tree, `STATUS.md`, and recent edits) instead of 10+ sequential `ls` / `Read` calls.
2. **Script-First + 8-Step Stop-Loss**: If a task needs reading or comparing >3 files or batch-editing, write 1 short Python/shell script to run it in one shot and print a compact summary. If iterative retries exceed 6-8 steps without progress, stop immediately and report blockers + A/B options instead of burning 40-100 tool calls.
3. **Proactive Handoff Prompt**: After a milestone or near 50% context (10-12 turns), update `STATUS.md` and end the reply with:
   `[Handoff Ready] Progress saved to STATUS.md — archive this thread and open a fresh session for the next step.`
```
