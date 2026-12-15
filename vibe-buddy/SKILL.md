---
name: vibe-buddy
description: "固化项目协作契约、进度与跨会话交接，产出开发项目只读审查、档案体检、档案检索与编码需求编译（按需 EARS）。Use when 用户说初始化项目、生成 AGENTS.md、同步进度、把踩的坑记下来、写交接文档、经验蒸馏、审查项目、审这次改动、只看安全、发版前检查、体检档案、查档案、找决策、哪条决策还有效、需求澄清、优化需求、写成需求、EARS 或收尾，或直呼 vibe- 命令。"
metadata:
  author: ErgeAIA
  version: "1.16.0"
---

# vibe-buddy

## 定位

单项目 AI 编程协作伙伴：把会话结束即蒸发的协作状态固化为 `<project>/` 内可审计文件（`AGENTS.md`、`docs/agents/`、`docs/handoff/`），并提供开发类项目只读审查。**不是 Agent 记忆管理技能**，不读写运行时记忆或跨项目个人知识库。

## 核心原则

1. **不覆盖**：已有过程文档只追加；新文件先扫目录再取名。唯一例外是 `CLAUDE.md → AGENTS.md` 受控迁移（全量读取 → 五态处置留痕 → 先写并验证目标 → 最后删源）。
2. **不猜测**：读不到的事实写占位符，绝不编造版本号、路径、命令或结论。
3. **不越界**：只写下方「产物布局」落点及已存在的项目根 `CHANGELOG.md`（仅 `vibe-sync` 按既有格式追加）；唯一删除动作是受控迁移全闸通过后删源 `CLAUDE.md`；不改项目其他文件、不发布。
4. **不静默**：任何改写或删除必须留下「旧值 → 处置 → 新值」可见记录。
5. **只读层（`vibe-audit` / `vibe-check` / `vibe-find`）**：`vibe-audit` 只写报告这一个落点且只给「问题 + 证据 + 方向」，不产待办；`vibe-check` 与 `vibe-find` **一个文件都不写**。

## 路由与硬规则

### 1. 路由决策

| 场景 | 命中信号 | 跳转到 |
|---|---|---|
| 项目接入协作管理、补齐过程文档或迁移 `CLAUDE.md` | 初始化项目 / 生成 AGENTS.md / `vibe-init` | `references/init-agents-md.md` |
| 沉淀进度、决策、调试、回填事实区、超阈值分片归档 | 同步进度 / 把踩的坑记下来 / 归档 / 分片 / `vibe-sync` | `references/sync-progress.md` |
| 换会话、换 agent、上下文将满，生成交接文档 | 交接上下文 / 写交接文档 / `vibe-handoff` | `references/handoff-context.md` |
| 从已沉淀事实提炼跨项目可复用规则 | 经验蒸馏 / 提炼可复用经验 / `vibe-distill` | `references/distill-experience.md` |
| 开发类项目代码/架构/技术栈只读审查（含变更集 / 安全模式） | 审查项目 / 审这次改动 / 只看安全 / `vibe-audit` | `references/audit-project.md` + `references/audit-checklist.md` |
| 发版前六步闸、定版本依据、记发布与回滚点 | 准备发版 / 发版前检查 / 记发布 / `vibe-release` | `references/release-checklist.md`（只持契约，仅只读 Git 核对） |
| 把口语编码需求静默升维为最小充分指令（按需 EARS） | 需求澄清 / 优化需求 / 写成需求 / EARS / `vibe-req` | `references/ears-clarify.md`（直出指令、不落盘、最多 3 问） |
| 只读体检协作档案健康度（过期 / 断号 / 台账 / 阈值） | 体检 / 检查项目档案 / `vibe-check` | `references/check-artifacts.md`（只读） |
| 只读检索归档与活跃条目（ID / 主题 / 状态 / 领域） | 查档案 / 找决策 / 哪条还有效 / `vibe-find` | `references/find-archive.md`（只读） |
| 一轮开发收尾（同步 + 蒸馏 + 交接） | 收尾 / 会话收尾 / `vibe-wrap` | 自审后按 triage 串行执行 `vibe-sync` → `vibe-distill` → `vibe-handoff` |

- **对象分流与只读探针**：`vibe-check` 查档案健康，`vibe-find` 查档案内容，`vibe-audit` 查代码，`vibe-req` 直出编码指令或按需 EARS（无休止追问归 `grilling`）。遇裸调或「检查一下这个项目」等模糊意图，优先跑 `scripts/vibe_find.py --context` 给 1–3 条信号建议（不自动执行）；查会话状态地图用 `vibe_find.py --map`（只读、不建索引）。
- **`vibe-wrap` 验收**：自审四行全、应写落盘且 `updated` 为当日、跳过项带原因码、停顿 ≤1 次且仅限高风险。

### 2. 全局硬红线

- 🔴 **自审闸、分级与高风险四类**：触发后先自审再动手（产物清单 / 依据 / 风险 / 跳过原因码），写前声明并入自审不逐文件重复。分级（T1/T2/T3）与高风险四类（覆盖既有文件 / 删除源文件 / `CLAUDE.md` 迁移 / 白名单外写入）见 `references/workflow-protocol.md` P1/P4/P11；无高风险连续执行到完，有高风险只停一次。🛑「停」= 只输出文字、不碰任何文件。
- 🛑 **STOP · 目标类型前置判定**：`vibe-audit` / `vibe-check` 命中含 `SKILL.md` 且 frontmatter 有 `name` 的项目时，停止自审，只输出转交说明指向 `skill-workshop`；无法判定则停下问，不猜。
- 🛑 **前置缺失分流**：遇 `AGENTS.md` / `docs/agents/` 缺失时，**写类**（`vibe-sync` / `vibe-handoff` / `vibe-distill` / `vibe-wrap`）停顿一次问用户是否先跑窄版 `vibe-init` 并同轮续跑；`vibe-audit` 另给「不落盘纯对话审查」选项；**纯只读档案类**（`vibe-check` / `vibe-find`）硬 STOP 引导先 `vibe-init`。绝不静默代建。
- **分片先于写入，索引是生成物**：过程产物超 P10 阈值（行数或 200KB 字节闸，支持 `docs/agents/` 与 `docs/.ai/`）须先归档再写新条目，总条目守恒，编号取「活跃+归档」最大值。`archive/index.jsonl` 与 `INDEX.md` 仅由 `scripts/vibe_find.py --build` 生成禁手改；状态补录只写 `archive/status.jsonl`，不改历史正文、不按日期新旧自动判取代（口径见 P10）。
- **终端命令白名单**：默认不跑命令，仅允许当前触发词对应的白名单子集（单一真源见 `references/command-policy.md`）；禁止构建、测试、安装依赖与 `git add/commit/push`。
- **产物必须脱敏（单一真源）**：密钥、token、凭据、连接串、个人隐私一律不写入任何产物；发现即替换为占位符，无法安全脱敏则拒绝写入并说明原因。命令输出截断与脱敏细则见 `references/command-policy.md`，各工作流只引用本条，不复述。
- **契约与职责唯一源**：`AGENTS.md` 是唯一契约源（不创建、不维护、不镜像 `CLAUDE.md`），只收「不这样就会做错」的约束，存量杂音按 `agents-md-generator.md` §6b `relocate` 迁出并留痕；契约区归 `vibe-init`、事实区可由 `vibe-sync` 回填。仓库三件只委托不自写（`README.md` → `shuxu`、`CHANGELOG.md` 建立与归档 → `changelog-manager`、`.gitignore` → `git-manager`）。`vibe-sync` 只记录不提炼、`vibe-distill` 只提炼且遇真冲突停下问用户；新会话接管由目标项目 `AGENTS.md` 的 `Permissions` 自动生效，不触发本技能。
- **失败处理与完成判据**：统一以 `references/workflow-protocol.md` P6（J1–J7 + 人工项）/ P8 与各工作流 reference 的「失败处理 / 终止回复」节为单一真源，本文件不重复展开。

### 3. 按需触发（triage）

自审时按下表判定，跳过的必须填 P9 原因码；优先级：目标项目 `AGENTS.md` 收尾义务 > 本表 > 各 reference 默认动作。

| 产物 | 写 | 跳过（原因码） |
|---|---|---|
| `project-progress.md` | 有可核实改动 | `no-change` |
| `decision-log.md` / `debug-log.md` | 有口径变更、取舍或已定位根因 | `no-decision` / `no-root-cause` |
| `experience/` | 同一做法有第二条事实源支撑 | `single-occurrence` / `covered-by:<条目>` |
| `docs/handoff/` | 换窗口、换 agent、上下文将满 | `same-session` |
| `README.md` / `CHANGELOG.md` | 入口/能力结构变化；发版由 `changelog-manager` 归档 | `no-surface-change`（默认） / `release-only`（收尾不写） |
| `archive/` | 任一产物超 P10 阈值 | `no-threshold-hit` |

## 产物布局

| 产物 | 路径 | 唯一写入者与纪律 |
|---|---|---|
| 项目协作契约 | `<project>/AGENTS.md` | `vibe-init` 写契约区并留痕；`vibe-sync` 回填 Toolchain/Commands 事实区 |
| 进度 / 决策 / 调试 | `docs/agents/project-progress.md` · `decision-log.md` · `debug-log.md` | `vibe-init` 建模板，`vibe-sync` 维护；只追加，决策冲突旧条改标「已被取代」（索引层映射 `superseded`） |
| 契约变更 / 初始化报告 | `docs/agents/agents-changelog.md` · `init-report.md` | `vibe-init` 独占，只追加 |
| 项目概览（可选） | `docs/agents/project-overview.md` | `vibe-init`；建则须含分层 / 依赖方向 / 禁跨层 / 例外四段 |
| 归档与生成式索引 | `docs/agents/archive/`（含 `index.jsonl` / `INDEX.md`） | `vibe-sync` 归档并跑 `vibe_find.py --build`；`vibe-check`/`vibe-find` 只读 |
| 可复用经验库 | `docs/agents/experience/`（含 `changelog.md` / `.distill-index.json`） | `vibe-distill`；正文可改写、历史靠 `changelog.md`，五要素缺一不可，按领域名分目录 |
| 交接 / 审计报告 | `docs/handoff/handoff-YYYY-MM-DD[-slug].md` · `docs/agents/audit/audit-YYYY-MM-DD[-slug].md` | `vibe-handoff` · `vibe-audit`；永不覆盖，写完同步 frontmatter `updated` |
| 仓库三件 | `<project>/CHANGELOG.md` · `.gitignore` · `README.md` | `changelog-manager` / `git-manager` / `shuxu`；`vibe-init` 默认只检不代跑（显式要求才委托），`vibe-sync` 仅追加已有 `CHANGELOG.md` |

## 何时读 references

- 公共协议（触发顺序 / 事实源 / 变更集 / P6 判据 / P8 失败 / P9 原因码 / P10 阈值 / P11 分级）→ `references/workflow-protocol.md`
- 终端命令白名单与 diff 取证上限 → `references/command-policy.md`
- 初始化状态机 A–E、CLAUDE 迁移、仓库卫生委托 → `references/init-agents-md.md`；生成规范与 §6b 杂音表 → `references/agents-md-generator.md`；Git / Codegraph 检查 → `references/init-env-checks.md`
- 过程文档与经验库模板（原样复制，只换占位与 `updated`）→ `assets/docs/`、`assets/experience/`
- 各工作流执行契约 → `sync-progress.md` / `handoff-context.md` / `distill-experience.md` / `audit-project.md` + `audit-checklist.md` / `release-checklist.md` / `check-artifacts.md` / `find-archive.md` / `ears-clarify.md`
- 修改 `description` 后回归触发 → `references/trigger-test-set.md`

## 本文件写入闸

入口每次调用全量进上下文，新增内容须同时过三闸：① **约束行为**（删掉它 AI 下次会做错吗？不会 → 下沉）；② **不复述 reference**（操作明细、失败表、验收表归对应 reference 单一真源）；③ **双上限：行数 ≤120 且体积 ≤12 KB**（要加先删同等篇幅）。

## 反例黑名单

| 不许做 | 为什么 | 正确做法 |
|---|---|---|
| 按目录顺序取「最新」交接文档 | 字典序 ≠ 时间序（`-` < `.`，`YYYYMMDD` 会排在 `YYYY-MM-DD` 之后） | 解析文件名日期比较；同日多份再比 frontmatter `updated` |
| 从 PRD / 计划 / 设计稿填 `Toolchain` 与 `Commands` | 意图不是事实 | 只取锁定文件、依赖清单、配置原文与实跑输出 |
| 用文件大小判断是否有内容 | 规则文件可能是符号链接，大小报 0 | 实际读取内容再判 |
| 把可能含 `##` 的模板放进无围栏代码块 | 模板标题会污染文档章节结构 | 模板一律用 4 个以上反引号围栏 |

## 非目标

- 不拆任务、不排期、不写 PRD、不写代码/重构、不跑构建与测试；发布只持契约与记录，不执行 commit/tag/push。
- 不代写 `README.md` / `CHANGELOG.md` / `.gitignore`；不评审 Skill 项目（转 `skill-workshop`）；不做无休止追问（`grilling`）或通用 Prompt 诊断瘦身。
- 不读写 Agent 运行时记忆、跨项目个人知识库或外部仓库；不提供「接管汇报」触发词（由目标项目 `AGENTS.md` 自动承担）。
