# Paseo Agent Team Kit（Paseo 多 Agent 个人工作台实战套件）

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Agent Skill](https://img.shields.io/badge/Format-Agent%20Skill%20%2B%20Templates-7c3aed)](./SKILL.md)
[![Python 3.10+](https://img.shields.io/badge/Audit%20Scripts-Python%203.10%2B%20(Zero%20Deps)-16a34a)](./scripts/audit_paseo.py)
[![Docs: EN / 中文](https://img.shields.io/badge/Docs-EN%20%7C%20%E4%B8%AD%E6%96%87-0ea5e9)](./README.md)

> **把 Paseo 打造成零打断、真并行、多模型协同的个人 AI 团队——直降 40%~60% Token 消耗，附带零依赖一键体检与 Token 审计脚本。**  
> [English README](./README.md)

一套经过真实高强度实战打磨、直接对标插件源码排坑的 **Agent Skill + 脱敏模板 + 一键审计脚本** 套件，用于在 [Paseo](https://paseo.sh) 上基于 **Paseo Bots (`personal-assistants`) + Better Paseo (`Tasks` 看板) + Follow-up (`收件箱`)** 搭建一套**零打断、真并行、多模型协作且控本省 Token** 的个人 AI 团队。

本仓库每一条规范与脚本都源于真实排查插件源码后的工程收敛，直接根治多 Agent 落地第一天就会撞上的核心痛点：

| 多 Agent 落地典型痛点 | 实战源码级根因 | 本套件给出的直接解法 |
| :--- | :--- | :--- |
| **总管聊天框频繁被打断** | `notifyOnFinish=true` 回调不断抢占单线程总管窗口 | 发后即忘派单（`notifyOnFinish=false`）+ 前台工作区 `create_agent` 独立并发 |
| **Bot 失忆、Tasks 看板一片空白** | `bot_delegate` 跳过侧边栏运行灯与记忆提取；后台工作区默认隐藏 | 禁用 `bot_delegate`，改用 `send_agent_prompt` + 前台真实工作区落盘 |
| **Token 额度几小时烧穿** | 全员默认 `high` 思考 + 20 轮长会话反复重传缓存前缀 | 7 档异构模型梯度（日常默认 `medium`）+ 12~15 轮交棒 + `token_audit.py` |
| **跨渠道本地 Skill 找不到或断腿** | Bot 私有目录拒收软链；单拎复制会破坏兄弟脚本相对引用 | 全局 `~/.gemini/config/skills.json` + `include_only` 白名单 + `audit_paseo.py` |

---

## 核心界面预览（脱敏示例）

### 1. 总管非阻塞并行派单 + Better Paseo Tasks 看板
总管发后即忘（`notifyOnFinish=false`）同时在前台真实项目工作区起 3 条并发线程，进度自动上榜 **Tasks 看板**，总管窗口永不被回调打断：

![总管非阻塞并行派单与 Tasks 看板](./assets/preview-parallel-dispatch.png)

### 2. Follow-up 决策收件箱（结构化 A/B 拍板卡）
真正需要人拍板的架构选型与人工门统一汇总为结构化 `follow_needs_you` 决策卡，附带选项后果、推荐项与证据文件路径（全程关闭 `enable_trust_bypass`）：

![Follow-up 决策收件箱](./assets/preview-followup-decision.png)

### 3. 零依赖只读体检 & Token 审计终端
两条命令一键核查 5 位 Bot、Bot 归属定时任务、7 档模型配置、全局 Skill 挂载、跨文件规则漂移与 48 小时 Token / 滚雪球会话分布：

![只读体检与 Token 审计终端](./assets/preview-audit-cli.png)

---

## 总体架构全景

```mermaid
flowchart TD
    User["用户（老板）"] -->|"快速连发并行任务"| Chief["总管 · Chief of Staff（Codex GPT-6.2-Sol · Medium）<br/>完整 MCP 工具 · 发后即忘极速派单"]

    Chief -->|"并发新课题 / 专员正忙：<br/>create_agent (notifyOnFinish=false)"| FW["前台真实项目工作区<br/>一课题一独立线程 · 完整留痕与 Diff"]
    Chief -->|"需领域记忆 / 审校把关：<br/>send_agent_prompt (notifyOnFinish=false)<br/>严禁 bot_delegate"| Bots["专职 Bot（业务域 1 对 1）<br/>探索 (Neon) · 验证 (Sonnet 5.5)<br/>工程 (Astra 6.2) · 轻量 (Carbon)"]

    Bots -->|"派发实操 + 验收沉淀记忆"| FW
    FW -->|"自动实时上榜"| Tasks["Better Paseo Tasks 看板<br/>运行中 / 待输入 / 待查看 / 已完成"]
    FW & Bots -->|"结构化 A/B 决策卡<br/>（有待决项禁发 Nothing needed）"| FollowUp["Follow-up 决策收件箱<br/>一键批示拍板"]

    Sched["Bot 归属定时任务（Carbon · Medium）<br/>晨报 & 夜间整理（<=5 步极速巡检）"] -->|"跑完回传对应 Bot 聊天框"| Chief & Bots
```

---

## 实测踩出来的 10 条硬核避坑经验

1. **总管派单必须「发后即忘（`notifyOnFinish=false`）」，彻底解耦并行任务**  
   单个聊天窗口物理上是严格单线程的。如果总管给多个并行任务都挂了 `notifyOnFinish=true`，任何一个中途转交或完工回调都会强行插队接管总管窗口，直接打断你正在交办的新任务。正确做法：**总管发后即忘、按课题直接在前台工作区 `create_agent` 起独立并发线程**；看进度去 **`Tasks` 看板**，做拍板去 **`Follow-up` 收件箱**。

2. **需要长期记忆与亮灯时，禁用 `bot_delegate`**  
   翻查 `personal-assistants` 插件源码可知：凡是 `bot_delegate` 派出的子代理都会跳过侧边栏运行灯，并在结束时提前 `return`，**直接绕过 `extractTurnMemories()` 自动记忆提取**。改用 `send_agent_prompt` 直发专职 Bot 顶层主会话，实操落到前台真实项目工作区，才能兼顾记忆沉淀与工作区留痕。

3. **中枢总管选型必须避开 CLI 的 2 KB MCP 工具截断**  
   部分 CLI 渠道会对大于 2048 B 的 MCP 工具定义静默裁切（丢弃 `create_agent`、`bot_delegate`、`bot_tasks` 等核心编排工具，仅保留 `send_agent_prompt` 等短工具）。因此中枢总管固定选无 2 KB 截断的渠道（如 `codex/gpt-6.2-sol`，限流冷却期可用同具完整工具集的 `claude/k3.1-pro[1M]` 兜底）。

4. **「探索 → 验证 → 实现」铁三角 + 日常默认 `Medium` 思考控本**  
   实测 80% 日常任务下，`High` 与 `Medium` 质量差距不足 5%，但 `High` 耗时与额度消耗高 1.8~2.5 倍、极易触发 5 小时限流。日常 5 档全部默认 `Medium`，仅保留重型实现（`gpt-6.2-astra`）与受保护终审（`claude-opus-5-5`）为 `High`；大批量翻目录/解包文档等重 IO 苦力统一交给 `k3.1-pro[1M]` 或 `gemini-4-carbon`，绝不拿昂贵的 `claude-sonnet-5-5` 干翻目录苦力。

5. **跨渠道零复制共享本地 Skill，保住兄弟脚本依赖**  
   `personal-assistants` 源码明确拒绝 Bot 私有目录内的软链接（报 `INVALID_SKILL_SOURCE` / `INVALID_SKILL_RESOURCE`）；而把多技能套件里的单个技能单独复制出来，又会导致跨兄弟目录的脚本引用直接断裂。最优解是通过全局 `~/.gemini/config/skills.json` 的 `entries[].path` + `include_only` 白名单直接引用原树——零复制、零软链、兄弟脚本完整可用，且前台工作区与 Bot 同步生效。

6. **用脚本防“置顶旧记忆毒化”与死目标漂移**  
   Bot 的置顶记忆（`memories.json`）每轮都会注入系统提示词，一旦过期就会反向覆盖你刚改好的新规则；此外 Bot 归属定时任务要求 `--cwd` 严格设为 `~/.paseo/plugin-data/personal-assistants/bots`（不是 `bots/<id>/workspace`）并登记进 `scheduleIds`。定期运行内置的 `audit_paseo.py` 与 `token_audit.py`，10 秒扫出所有死目标、报错会话、文案漂移与 Token 滚雪球大户。

7. **用 0-Token 确定性脚本消灭“单轮 40~100 次工具死循环”（`v1.1`）**  
   真实 7 天高强度运行账单显示，仅仅 **23 条“单轮巨无霸消息”**（模型在 150K～400K 高上下文里连调 15～100 次零碎 `ls`/`Read`/报错重试，单句话烧掉 2M～16M Token）就吞掉了 **>60% 的整周消耗**。靠软口号拦不住模型，必须把 `scripts/pack_context.py`（1 步打包目录树 + `STATUS.md` + 近改文件）和 **8 步工具硬停损**直接写进每个前台项目工作区的根目录 `AGENTS.md`（见 `templates/WORKSPACE_AGENTS.template.md`），并在定时任务前先跑 0-Token Python 预检脚本（`scripts/morning_brief_preflight.py`）。

8. **“瘦 Bot + 一次性前台工兵” + 夜间 0-Token 自动归档守护（`v1.1`）**  
   实测 Bot 主会话一旦滚到 30～48 轮（80%～95% 满）会吃掉全系统 >50% 额度并触发严重上下文腐烂（Context Rot），而膨胀到 50 KB+ 的 `memories.json` 会拉高每轮起跑底噪。最佳实践：Bot 只做轻路由与精简记忆卡（`<15 KB`），重活全下沉到前台一次性线程并用 **工作区两层记忆（`AGENTS.md` 存长期踩坑 + `STATUS.md` 存动态进度）** 承接；搭配 `scripts/paseo_auto_archive.py` + macOS `launchd` 每晚 `04:00` **零 Token 自动轮换超标 Bot、归档被替代/超期旧线程并自愈清理 `TASKS.md`**（100% 可逆、绝不误杀 48h 内活跃 `idle` 线程）。

9. **双池 API 无缝容灾：`extends: "codex"` + 独立 `CODEX_HOME`（`v1.1`）**  
   主订阅触发限流或拥有独立高额度 OpenAI 兼容 API Key 时，在 `~/.paseo/config.json` 用 `"extends": "codex"` + 独立 `CODEX_HOME` 挂载第二个隔离槽位——不退出原账号、保留全部 107 个 MCP 工具、1 秒切换或直接把重活执行层路由到高额度池。

10. **可选极简交互模式：不审 GitHub PR 可停用 `follow-up`（`v1.1`）**  
    `follow-up` 非常适合高频合并 PR 的工程团队；但如果你是跨领域个人工作台用户、觉得三栏界面和多个输入框过重，直接停用 `follow-up`（并清理其注入在 `~/.claude/settings.json` / `~/.codex/hooks.json` 中的 Hook）即可回归最清爽的双入口：**`Tasks` 看板**看并发进度，**总管聊天框**编号 `1A / 2B` 统一拍板。

---

## 具体 7 档模型配置矩阵（示例）

> 不同账号与宿主可用模型 ID 可能存在差异，配置前请先运行 `paseo provider models <provider>` 核对本机真实模型名后按需替换。

| # | Profile 名称 | Provider / Model | 权限模式 | 默认思考 | 角色定位 |
| :-: | :--- | :--- | :--- | :---: | :--- |
| 1 | `探索发散 · Neon` | `antigravity/gemini-4-neon` | `full-access` | `medium` | 0→1 方案脑洞、多模态与视觉初版 |
| 2 | `轻量速办 · Carbon` | `antigravity/gemini-4-carbon` | `full-access` | `medium` | 日常整理、收集箱归档、<=5 步定时巡检 |
| 3 | `挑剔验证 · Sonnet 5.5` | `antigravity/claude-sonnet-5-5` | `full-access` | `medium` | 逻辑/文稿/论文挑刺（`/paseo-advisor` 主力） |
| 4 | `终审掀桌 · Opus 5.5` | `antigravity/claude-opus-5-5` | `full-access` | `high` | **受保护锁**：默认禁止自动选用，仅明确点名终审用 |
| 5 | `日常快写 · Sol 6.2` | `codex/gpt-6.2-sol` | `full-access` | `medium` | 日常编码、脚本、总管极速派单（工具全满） |
| 6 | `稳健实现 · Astra 6.2` | `codex/gpt-6.2-astra` | `full-access` | `high` | 多文件复杂重构、边界填坑、代码/数据硬验证 |
| 7 | `超长通读 · K3.1 1M` | `claude/k3.1-pro[1M]` | `bypassPermissions` | `medium` | 百万上下文侦察兵，承接批量文件/PDF 重 IO 苦力 |

---

## 快速上手

### 方式 A：作为 Agent Skill 让 AI 自动帮你搭建
将本仓库提供给你的 Agent（Antigravity / Codex / Claude Code），直接发送：
> *「请阅读 `paseo-agent-team-kit/SKILL.md`，结合我本机的 Paseo 环境，帮我围绕以下业务域搭建多 Agent 团队：`<域1>`、`<域2>`、`<域3>`、`<域4>`。」*

### 方式 B：手动套用模板 + 运行体检脚本
1. 参考 [`templates/`](./templates/) 下的通用模板替换为你自己的业务域：
   - `USER.template.md`、`TASKS.template.md`、`HEARTBEAT.template.md` -> `~/.paseo/plugin-data/personal-assistants/bots/primary/workspace/`
   - `profiles.example.json` -> 通过 `paseo daemon config set daemon.agentProfiles '<json>'` 写入
   - `skills.example.json` -> `~/.gemini/config/skills.json`
2. 随时运行只读体检、Token 审计、1 步打包与 0-Token 自动归档脚本：
   ```bash
   python3 scripts/audit_paseo.py
   python3 scripts/token_audit.py --hours 168 --top 15
   python3 scripts/pack_context.py <PROJECT_DIR>
   python3 scripts/morning_brief_preflight.py --watch-dir <PROJECT_DIR>
   python3 scripts/paseo_auto_archive.py            # 默认只读演练，加 --apply 正式归档
   ```
   *(如需无感全自动维护，将 [`templates/WORKSPACE_AGENTS.template.md`](./templates/WORKSPACE_AGENTS.template.md) 片段追加到各活跃项目 `AGENTS.md`，并按 [`templates/com.paseo.auto-archive.plist.template`](./templates/com.paseo.auto-archive.plist.template) 挂载 macOS 凌晨 `04:00` 自动守护。)*

---

## 安全与隐私提醒
- 本仓库已做 100% 脱敏泛化，不含任何个人路径、邮箱、凭证或私有项目信息。
- 若使用自动记忆提取功能，请先核实本机 `personal-assistants` 后台 `Memory extractor` 实际路由到的 Provider（它读取宿主默认 Provider，可能与 Bot 主聊天模型不同），避免敏感原文经第二模型路径外流。
- 建议将 `~/.paseo/plugin-settings/follow-up/display.json` 中的 `"enable_trust_bypass"` 保持为 `false`，避免插件静默替你批准非预期的高危宿主权限弹窗。
