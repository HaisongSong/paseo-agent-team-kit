# TASKS.md — Shared Blackboard & Dispatch Ledger (Template)

> Copy to `~/.paseo/plugin-data/personal-assistants/bots/primary/workspace/TASKS.md`.
> This file is the single source of truth shared by the Chief Bot, Specialist Bots, and Scheduled Briefs.

## Dispatch Rules

1. **Active Handles Only**: Every active track below must point to a non-archived foreground `workspaceId` and `agentId`. Archive completed/stale handles to the Historical Archive section.
2. **Fire-and-Forget Parallelism**: Chief dispatches with `notifyOnFinish=false` to foreground project workspaces. Never use `bot_delegate`.
3. **Domain Ownership**: Each Specialist Bot owns its domain tag (`domain=work`, `domain=research`, `domain=delivery`, `domain=personal`).

---

## Active Tracks

### `domain=chief` (Chief Orchestrator)
| Priority | Track | Workspace Path | Workspace ID | Active Agent ID | Status | Next Milestone |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| P1 | Daily Morning Brief & Cross-Domain Triage | `~/.paseo/plugin-data/personal-assistants/bots` | `<CHIEF_BOT_WS>` | `<CHIEF_AGENT_ID>` | Active | Daily 09:00 summary + Follow-up decision cards |

### `domain=work` (Core Work Specialist)
| Priority | Track | Workspace Path | Workspace ID | Active Agent ID | Status | Next Milestone |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| P1 | `<WORK_PROJECT_A>` | `<WORKSPACE_ROOT>/<WORK_PROJECT_A>` | `<WS_ID_WORK_A>` | `<AGENT_ID_WORK_A>` | In Progress | `<NEXT_DELIVERABLE>` |
| P2 | `<WORK_PROJECT_B>` | `<WORKSPACE_ROOT>/<WORK_PROJECT_B>` | `<WS_ID_WORK_B>` | `<AGENT_ID_WORK_B>` | Queued | `<NEXT_DELIVERABLE>` |

### `domain=research` (Research & Writing Specialist)
| Priority | Track | Workspace Path | Workspace ID | Active Agent ID | Status | Next Milestone |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| P1 | `<RESEARCH_PAPER_A>` | `<WORKSPACE_ROOT>/<RESEARCH_PAPER_A>` | `<WS_ID_RES_A>` | `<AGENT_ID_RES_A>` | In Progress | `<NEXT_MILESTONE>` |
| P2 | `<LITERATURE_PIPELINE>` | `<WORKSPACE_ROOT>/<LITERATURE_PIPELINE>` | `<WS_ID_RES_B>` | `<AGENT_ID_RES_B>` | Waiting Gate | `<GATE_DESCRIPTION>` |

### `domain=delivery` (External Delivery / Engineering Specialist)
| Priority | Track | Workspace Path | Workspace ID | Active Agent ID | Status | Next Milestone |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| P1 | `<DELIVERY_PROJECT_A>` | `<WORKSPACE_ROOT>/<DELIVERY_PROJECT_A>` | `<WS_ID_DEL_A>` | `<AGENT_ID_DEL_A>` | In Progress | `<ACCEPTANCE_CRITERIA>` |

### `domain=personal` (Knowledge & Personal Ops Specialist)
| Priority | Track | Workspace Path | Workspace ID | Active Agent ID | Status | Next Milestone |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| P2 | Knowledge Base Inbox Triage | `<KNOWLEDGE_VAULT_PATH>` | `<WS_ID_VAULT>` | `<AGENT_ID_VAULT>` | Scheduled (22:00) | Nightly inbox classification & note linking |

---

## Historical Archive (Read-Only Reference — Never Dispatch Here)

| Archived Date | Domain | Track | Archived Agent ID | Reason |
| :--- | :--- | :--- | :--- | :--- |
| `<YYYY-MM-DD>` | `research` | `<OLD_TRACK>` | `<ARCHIVED_AGENT_ID>` | Completed and handed off |
