---
name: init-agents-md
description: vibe-init 的执行契约：窄职责核心 7 步（只读探测、状态机 A–E、决策保全、CLAUDE 受控迁移、AGENTS 唯一源校验、过程文档、初始化报告）、可选外围（仓库三件委托 / Git / Codegraph）与前置缺失续跑契约。
trigger-when: 用户说「初始化项目」「生成 AGENTS.md」「vibe-init」，或项目需要建立协作契约、补齐缺失过程文档时
role: workflow
reads-from:
  - references/agents-md-generator.md
  - references/init-env-checks.md
  - <project>/AGENTS.md（若已存在，用于决策保全与迁移主源）
  - <project>/CLAUDE.md（若已存在，作为迁移输入源，迁移完成后删除）
  - <project>/.gitignore（存在性检测，存在即跳过）
  - <project>/CHANGELOG.md（存在性检测，存在即跳过）
  - <project>/README.md（存在性检测，存在即跳过）
writes-to:
  - <project>/AGENTS.md
  - <project>/CLAUDE.md（仅受控迁移：安全闸全过后删除源文件；本技能从不创建）
  - <project>/docs/agents/project-progress.md
  - <project>/docs/agents/decision-log.md
  - <project>/docs/agents/debug-log.md
  - <project>/docs/agents/agents-changelog.md（层 C）
  - <project>/docs/agents/init-report.md
  - <project>/docs/agents/project-overview.md（可选）
  - <project>/docs/agents/experience/.gitkeep
  - <project>/docs/handoff/.gitkeep
  - <project>/CHANGELOG.md（仅用户显式要求时委托 changelog-manager 建立；或 relocate 迁出时由本技能追加）
  - <project>/README.md（仅用户显式要求时委托 shuxu 生成或优化；或 relocate 迁出时由本技能追加）
  - <project>/.gitignore（仅用户显式要求时委托 git-manager；本技能不直接写）
  - <project>/.git/（仅用户显式要求时 `git init`）
  - <project>/.codegraph/（仅用户显式要求时 `codegraph init`）
known-limits: 不建 CLAUDE.md；不做代码迁移；不跑构建与测试；不改运行态配置
---

# init · 建立协作契约与过程文档

公共段（触发顺序 / 事实源 / 写入唯一性 / 高风险四类 / 终止回复 / 完成判据 / 委托契约 / 原因码）见 `references/workflow-protocol.md`，本文件只写专有段。

## 目标

让一个从未见过本项目的 agent，读完 `AGENTS.md` 就知道：能做什么、用什么命令、遵守什么约定、去哪看进度与决策，以及**每完成一次任务必须同步哪些文档**。

一次初始化的**核心必产集合**（单技能闭环，不依赖外部技能与写命令）：

````text
<project>/
├── AGENTS.md                        # 唯一项目级协作契约源
└── docs/
    ├── agents/
    │   ├── project-progress.md      # 进度，每次会话更新
    │   ├── decision-log.md          # 开发决策，优先级高于 PRD
    │   ├── debug-log.md             # bug 记录
    │   ├── agents-changelog.md      # 层 C：AGENTS.md 变更记录
    │   ├── init-report.md           # 本次初始化执行报告
    │   ├── project-overview.md      # 可选，层 B；建则须含分层/依赖方向/禁跨层/例外四段
    │   ├── archive/                 # 超阈值归档落点（首次归档时建）
    │   └── experience/              # 可复用经验库（仅建空目录，内容由 vibe-distill 首次蒸馏时建）
    └── handoff/                     # 交接文档
````

**可选外围（默认只读探测、记入报告「可选跟进」，仅用户显式要求时执行）**：`<project>/.git/`（`git init`）、`<project>/.codegraph/`（`codegraph init`）、`<project>/.gitignore`（委托 `git-manager`）、`<project>/CHANGELOG.md`（委托 `changelog-manager`）、`<project>/README.md`（委托 `shuxu`）。

## 执行顺序（核心 7 步）

按此顺序执行；某步失败记入报告后继续，不中断。**步骤可合并、可跳过，但核心产物清单不可缺**——跳过某步必须在终止回复写明跳过的步骤与依据（例：状态 A 无旧契约 → 跳过决策保全）。

| 序 | 步骤 | 说明 |
| -- | ---- | ---- |
| 1 | 前置与环境只读探测 | 可写性、monorepo、点目录规则文件、`.git/`、仓库三件存在性、`.codegraph/`（纯只读，零写副作用、零外部技能调用） |
| 2 | 状态识别与路由 | 按初始化状态机 A–E 判定 |
| 3 | 决策保全与杂音清扫 | 状态 B / C / D / E 必做（判定依据见下）；含存量杂音扫描与 `relocate` 迁出 |
| 4 | 状态迁移 / 生成 AGENTS.md | 全新 / 增量走生成规范；迁移先写目标、验证目标、后删源 |
| 5 | 建立过程文档 | 复制模板，补齐 `docs/agents/` 与 `docs/handoff/` 缺口 |
| 6 | AGENTS 唯一源校验 | 实读复核 + 迁移留痕核对（见「AGENTS 唯一源校验」节） |
| 7 | 初始化报告与终止回复 | 汇总操作 + 列出可选外围缺口（若用户显式要求补齐外围，则在步骤 5 后按「可选外围」节执行并写入同一份报告） |

## 前置与环境只读探测（步骤 1）

优先单命令只读探测，一次拿到目标类型、初始化状态机（A–E）、`AGENTS.md` schema 版本、点目录规则文件、过程档案缺口与外围状态（零写入，允许在未初始化项目运行）：

```bash
python <技能目录>/scripts/vibe_find.py --context --root <项目根>
```

**脚本不可用时的降级契约**：首次调用失败不重试，直接向用户说明「探针脚本未运行，改为手工只读检查」，按下方逐项检查继续，不阻断初始化。

| 检查项 | 处置 |
|---|---|
| 项目根是否已有 `AGENTS.md` / `CLAUDE.md`（含点目录逐查，不得只看列目录工具的默认输出） | 按下方「初始化状态机 A–E」路由；判入迁移态时先保全再处置 |
| agent 目录内是否已有规则文件（`.claude/`、`.codex/`、`.zcode/`、`.cursor/rules/` 等） | 有 → 纳入决策保全，按既有约定处置；**含点目录必须查，不能只看列目录工具的默认输出** |
| `docs/agents/` 与 `docs/handoff/` 是否已存在 | 存在 → 只补缺失的文件，已存在的一字不动 |
| 项目根 `.git/`、`.codegraph/`、`.gitignore` / `CHANGELOG.md` / `README.md` 是否存在 | **默认只读记录存在性**，缺失项汇总进 `init-report.md` 的「可选跟进」；仅用户显式要求补齐时才进入下方「可选外围」节执行 |
| 项目根与 `docs/` 是否可写 | 不可写 → 停下报告，不写任何部分文件 |
| 目标项目是否为 monorepo | 是 → 各子包独立 `AGENTS.md`，根文件只留全局标准 |

## 可选外围（默认只检不代跑，仅用户显式要求时执行）

当用户明确说「顺便初始化 Git / 建 codegraph 索引 / 补齐仓库三件」时，才执行对应子项；**外围项未执行或未完成不阻塞核心初始化完成**。

### Git 与 Codegraph

判定逻辑与失败处理见 `references/init-env-checks.md`：

- **默认（只读）**：运行 `git rev-parse --is-inside-work-tree` 与 `codegraph --version` 并检查项目根 `.codegraph/`，仅记录状态；缺失项记入报告「可选跟进」。
- **显式要求时**：非仓库才执行 `git init`（分支名读 `.git/HEAD`，不凭经验填 `main`/`master`，不 `add`/`commit`/`push`）；已安装且有代码无索引才执行 `codegraph init`（不执行 `codegraph install`/`uninstall`）。

### 仓库卫生补齐（委托相邻技能）

三件仓库根产物各有唯一写者，本技能不代写：

| 产物 | 缺失时（仅显式要求时委托） | 已存在时 | 验收判据 |
| ---- | ------ | -------- | -------- |
| `.gitignore` | 交 `git-manager` 按技术栈生成 | 只记录，不改 | `git ls-files -ci --exclude-standard` 为空 |
| `CHANGELOG.md` | 交 `changelog-manager +init` 建骨架 | 只记录，不改 | 含 `[Unreleased]`，无版本号节 |
| `README.md` | 产证据包交 `shuxu` | 只记录，不改 | `shuxu` 收尾清单四段完整 |

委托协议：

1. 写前声明：操作类型、目标路径、交给谁、是否可能覆盖。
2. 委托附证据包，不让下游技能重新调研：

| 产物 | 证据包字段 |
| ---- | ---------- |
| `.gitignore` | 技术栈信号（lockfile / manifest 路径）；`git status --porcelain` 的未跟踪文件；`git ls-files -ci --exclude-standard` 的已追踪命中；是否 monorepo / 嵌套仓库 |
| `CHANGELOG.md` | 项目名；可见性（私有 / 开源）；是否已有 `CHANGELOG.md`；是否已有 tag；`.changelog-manager.json` 是否存在 |
| `README.md` | 清单文件键值与 scripts；入口与主要命令（带 `文件:行`）；可见性；主语言 |

3. 对方未执行或未完成 → 标「待补」并写明卡在哪一步，写入报告，**不推翻核心初始化完成态**。
4. 完成后本技能实读复验，结论写入 `init-report.md`。

口径：

- `CHANGELOG.md` 骨架只含 `[Unreleased]`，**不写版本号、不归档**——版本只在切发布时变，归档归 `changelog-manager`。
- `.gitignore` 只追加不重写；新规则命中已追踪文件时逐条报告，**不自动 untrack**（忽略规则不会取消追踪）。
- `README.md` 的可见性或语言无法判定时，`shuxu` 会停在其动笔前 CHECKPOINT；此时只交证据包并标「待补」。
- 项目不是 Git 仓库 → 跳过 `.gitignore` 项记「无仓库」，另外两项照常。
- **幂等**：未发生任何委托动作时，报告只记只读扫描结论（缺项列进「可选跟进」）。

## 前置缺失续跑契约（Resume Gate）

当其他工作流发现项目缺少 `AGENTS.md` 或 `docs/agents/` 时，不静默代建，也不再一刀切死胡同中断，按调用方读写性质分流：

| 调用方 | 缺失时动作 | 续跑规则 |
| --- | --- | --- |
| 写过程档案类：`vibe-sync` / `vibe-handoff` / `vibe-distill` / `vibe-wrap` | 停顿一次询问：「该项目尚未初始化（缺 `AGENTS.md` / `docs/agents/`）。是否先执行窄版 `vibe-init`（仅建契约与 `docs/agents/`，不动仓库三件与 Codegraph），完成后同轮自动续跑 `<原命令>`？」 | 用户同意 → 跑完核心 7 步并通过完成闸（`AGENTS.md` 与 `docs/agents/` 实读就位）→ **同轮直接续跑原命令**，不重跑步骤 1 只读探测，最终合并输出一次终止回复 |
| 代码审查类：`vibe-audit` | 提供二选一：① 先跑窄版 `vibe-init` 再落盘审计报告；② **不初始化、不落盘**，直接在对话内输出只读审查结论 | 选 ① 走续跑；选 ② 零写入直接完成审查 |
| 纯只读档案类：`vibe-check` / `vibe-find` | **保持硬 STOP**（无档案可检/可查，引导先跑 `vibe-init`） | 不续跑 |

约束：

- 续跑触发的 `vibe-init` **强制走窄模式**（不触发仓库三件委托、不跑 `git init` / `codegraph init`），避免偏离用户原任务。
- 若同时检测到 `CLAUDE.md`（状态 C/D，属 P4 高风险），必须在该次确认里**一并说明**迁移与删源风险，仍遵守「全程高风险停顿 ≤1 次」。

## 状态识别与路由（写文件前判定一次）

**判据真源**：`references/agents-md-generator.md` §2。先按项目根实际文件状态对号入座（含点目录逐查），再按其中三个可观测信号（既有契约 / 既有代码 / 既有项目文档）定模式；信号矛盾或无法查证时停下问用户，不自行归类。

### 初始化状态机（A–E）

| 状态 | 条件（以项目根实际文件为准） | 模式 | 动作 |
|---|---|---|---|
| A 全新项目 | 无 `AGENTS.md`，无 `CLAUDE.md` | 全新初始化 | 创建 `AGENTS.md`；**不创建 `CLAUDE.md`**；其余过程文档按原流程建立 |
| B 只有 AGENTS.md | 有 `AGENTS.md`，无 `CLAUDE.md` | 已初始化优化 | 读取并增量维护，只做必要增量优化；**不创建 `CLAUDE.md`** |
| C 只有 CLAUDE.md | 无 `AGENTS.md`，有 `CLAUDE.md` | 半程合成 + 受控迁移 | 按「CLAUDE 受控迁移」把 `CLAUDE.md` 整理为 `AGENTS.md`，验证后删除源 |
| D AGENTS + CLAUDE 并存 | 两者都存在 | 已初始化优化 + 受控迁移 | 以 `AGENTS.md` 为主源，把 `CLAUDE.md` 有效规则合并进去，冲突裁决留痕后删除 `CLAUDE.md` |
| E AGENTS + `.claude/` | 有 `AGENTS.md`，无 `CLAUDE.md`，项目存在 `.claude/` | 已初始化优化 | 继续以 `AGENTS.md` 为项目根协作契约；`.claude/` 内规则文件只作为决策保全输入纳入；**不因 `.claude/` 存在而创建 `CLAUDE.md`** |

- 状态机先于模式：先对号入座，再确定模式（仅填 §2 三值之一：C 落 `半程合成`、D 落 `已初始化优化`），模式与迁移性质记入 `init-report.md` 与 `agents-changelog.md`（**不新增第四个 mode 值**）；`AGENTS.md` 文件头只写 Schema 版本锚 `<!-- vibe-buddy:agents-schema 2 -->`。
- 状态 B / E 不得因为「运行时已支持 `AGENTS.md`」就新建 `CLAUDE.md`。
- 判为开源项目（存在 `LICENSE` / `CONTRIBUTING`）→ 层 B 追加许可限制与贡献约定。

## 决策保全（状态 B / C / D / E 必做）

1. 摘录既有契约文件全部条目；**无契约文件时**，摘录代码、提交、配置中可识别的现存约定，形成既有约定清单。
2. 逐条五态处置：`keep` 原样继承 / `update` 以代码现状为准改写 / `drop` 删除 / `merge` 合并去重 / `relocate` 迁出。**五态定义、去处表与冲突裁决阶梯的唯一真源是 `references/agents-md-generator.md` §2b**，本文件不复述。
3. 每一条 `update`、`drop` 与 `relocate` 写入 `docs/agents/agents-changelog.md`，一行一条 `<旧值> → 处置 → <新值/去处/原因>`，**禁止静默丢失**。
4. 旧位置残留（如项目根 `references/` 下的旧决策或变更日志）：内容合并进 `docs/agents/` 的新落点，旧文件按 `drop` 处理并留痕，**禁止新旧两处并存**。
5. **`relocate` 不等于 `drop`**：段落本身有效、只是不属于 `AGENTS.md` 的，按 §6b 迁往该类归宿（原文进新落点、原处留指针、留痕写 `agents-changelog.md`）；只有确认无执行价值才 drop；判断不了归属的按第 6 条列为待确认，**不得留在 `AGENTS.md` 里等以后再说**。
6. 处置不下的条目标记为待确认交给用户裁决，不自行删除。
7. **源文件未被 git 跟踪时必须先留档**：`git status` 显示为未跟踪（`??`）的既有契约，一旦处置就无法从版本历史回溯。此时先把原文完整存一份到 `docs/agents/` 下（推荐并入 `agents-changelog.md` 的存档小节），再执行 `drop` / `update` / `relocate`；**禁止在无留档的情况下丢弃未跟踪文件的内容**。
8. **既有档案不是六节结构时，允许按 `merge` 重组**：「已初始化优化」的「禁止整体重写」指的是**不得在没有处置记录的情况下换掉契约**，不是不能调整章节。既有档案若为项目自建的多节结构，逐条处置后重组为六节是**允许的**，前提是每条处置都在 `agents-changelog.md` 留痕。

**全新初始化**跳过五态处置，但仍建 `docs/agents/agents-changelog.md` 并写一行兜底：`<无旧约定> → 全新初始化 → 直建当前 AGENTS.md`。

### 存量杂音扫描（增量维护路径必做）

`AGENTS.md` 每会话自动注入，杂音会持续稀释约束的信噪比，且**不会自己消失**——生成期的自检门只对当次草稿生效，存量段落没有任何机制被复查。状态 B / C / D / E 必须扫一遍：

1. **实读全文**（不 grep 片段），逐段过 `references/agents-md-generator.md` §6b 的 N1–N6 六类判定。
2. 命中项按 `relocate` / `drop` 处置，原有规则本体**一律保留**，只搬走位置与日期化出处。
3. 归宿文件不存在时按 §6b 兜底列回落（变更日志 → `decision-log.md`；人读说明 → 不写并列待确认项）；**兜底也不写的不留在本文件**。
4. 重复项（N6）只留权威那处：权威位置的判定按「谁被写进 `Permissions` 义务、谁只是散落在 `Conventions`」判，义务侧为准。
5. 全部命中项进 `agents-changelog.md`，终止回复报告「扫描 N 段、迁出 M 段、删除 K 段」。
6. 产出必须自带 §6b 的反杂音义务行（`Permissions` 一行禁止 + `Conventions` 一行归宿表）——**没有这条义务，扫完的契约会在下一轮重新积灰**。

## 过程文档

目录结构、各文档的建立条件、`<工程标识>` 取法的单一真源是 `references/agents-md-generator.md` §4b。各文档从 `assets/docs/` 直接复制，替换 `<工程标识>` 并把 `updated` 改为当日；已有同名文件跳过，不覆盖。

| 文件 | 用途 | 维护者 |
|---|---|---|
| `docs/agents/project-progress.md` | 进度，每次会话更新；任务开始时先读它 | `vibe-sync` |
| `docs/agents/decision-log.md` | 开发决策（`DEC-NNN`，优先级高于 PRD），随开发持续更新 | `vibe-sync` |
| `docs/agents/debug-log.md` | bug 记录，编号 `BUG-NNN` 递增 | `vibe-sync` |
| `docs/agents/agents-changelog.md` | AGENTS.md 变更记录，**只在 AGENTS.md 改动时更新** | `vibe-init` 独占 |
| `docs/agents/init-report.md` | 初始化执行记录，只追加；活跃有节数上限 | `vibe-init` 独占 |
| `docs/agents/archive/` | 超阈值产物的归档落点，首次归档时由 `vibe-sync` 建（含 `.gitkeep`）；阈值见 `Conventions` 的「档案超阈值须归档」一行 | `vibe-sync` |
| `docs/agents/experience/` | 可复用经验库，按领域分目录；初始化只建空目录，内容由首次蒸馏时按 `assets/experience/` 模板建立 | `vibe-distill` |
| `docs/handoff/` | 交接文档，命名 `handoff-YYYY-MM-DD-*.md`；活跃有份数上限 | `vibe-handoff` |

**只追加**（下表各文件的「当前状态」可变块除外）：`decision-log` / `debug-log` / `init-report` / `agents-changelog` 的历史条目永不删除或改写，决策冲突时把旧条目标「已被取代」（索引层映射为 `superseded`）；`project-progress.md` 的「当前状态」块按可变区覆盖、进展条目只追加；`experience/` 是**可移植产物**——正文可改写（错的规则留着会持续误导），历史靠其 `changelog.md` 追溯。

## AGENTS.md 的文档义务（必做）

生成的 `AGENTS.md` 必须让 AI 时刻知道各文档做什么、每次任务完成要同步哪些。按三处落实：

**句子原文的唯一真源是 `references/agents-md-generator.md` §5**：本表只登记「必须有哪几类义务」，不复制句子、不记条数——两处各记一份必然漂移。

| 位置 | 写什么 |
|---|---|
| `Permissions` | **接管义务**：先读 `docs/agents/` 三件套与 `docs/handoff/` 最新一份，核对现状与待确认项再行动。**文档义务**：改码前核对项目文档、`decision-log` 与对应 `experience/<领域>/`；会话收尾更新 `project-progress.md`；改 `AGENTS.md` 前后读并追加 `agents-changelog.md`。**常驻纪律**：分阶段交付、经实测或用户验证才宣称完成、既有文件仅做最小必要改动。**反杂音义务**：一行禁止（变更日志 / 人读说明 / 决策叙事不得进本文件）。另含 `IMPORTANT` 定位一句与范围红线 `禁止` 一行 |
| `Conventions` | `docs/agents/` 写入纪律（只追加 vs 经验库可改写 + 同步 `updated`）、交接命名与同日多份取新判据、档案超阈值归档、**AGENTS.md 杂音归宿**、仓库文档归属 |
| `References` | 项目自带文档 + `docs/agents/` 各过程文档（含 `docs/agents/experience/`）+ `docs/handoff/`，逐条**条件式指针** `- <何时读> → 见 <path>`；触发条件按使用场景登记，不按目录罗列 |

**接管为什么写在 `Permissions` 而不是做成触发词**：触发词要求用户先想起它，A 层义务每会话自动生效。写进去之后，「新会话先弄清现状」不再依赖任何人记得敲命令——这是本技能对「AI 未调用技能」这个前提的唯一覆盖手段。

`Conventions` 的「交接文档同日多份」一行必须写清取新判据，**不得依赖目录列出的顺序**；该行句子原文见 `references/agents-md-generator.md` §5（唯一真源，此处不复制）。

原因：**字典序不等于时间序**。`handoff-2026-08-22-evening.md` 排在 `handoff-2026-08-22.md` **之前**（`-` 0x2D < `.` 0x2E）；旧写法的 `handoff-20260802.md` 更会排在所有 `handoff-2026-*` **之后**（`-` < `0`）——取「目录里最后一条」会取到一个多月前的文件。

## 保证层级（写文档时按此判断）

规则的效力取决于该文件**是否必然被读到**，分三层：

| 层 | 前提 | 效力 |
|---|---|---|
| A | `AGENTS.md` 被运行时自动注入 | 每会话必读，**唯一能覆盖「AI 未调用本技能」这个前提的层**。义务只写在这里才算硬约束 |
| B | 本技能被调用 | 只在走 `vibe-init` 时生效：§7 自检门、终止回复报告条数 |
| C | 文件被打开才读到 | 过程文档模板内的说明（如 `agents-changelog.md` 头部那句「每改动一次必须追加一行」）**不构成保证**，只是文件自述 |

结论：**过程文档之间不要互相充当强制机制**。要保证某件事，就把它写进 `AGENTS.md`（A 层）；A 层要覆盖「AI 会去读某个文件」，必须用 `前先读` 这类措辞把读取动作写进义务本身。`References` 负责**发现 + 调度**——`- <触发条件> → 见 <path>` 写清何时读哪个文件，只列文件不写「何时读」等于把指引链断在中间；把读取变成强制义务仍归 `Permissions`，两者不互相替代。

具体文本见 `references/agents-md-generator.md` §5。

## CLAUDE 受控迁移（状态 C / D）

`AGENTS.md` 是唯一项目级协作契约源；`CLAUDE.md` 在迁移中只是**输入源**，不是长期运行时源。迁移完成后项目根不得再以 `CLAUDE.md` 作为协作契约存在——**唯一例外**：用户在明确要求下要保留该文件时，可按其意图保留，但必须在 `agents-changelog.md` 登记「保留为非契约档案 + 理由」，且该文件此后不得被任何文档或义务当作契约引用（见 `references/trigger-test-set.md` 的负面集口径）。

迁移不是机械重命名，也不是保留指针。每条旧规则按「keep / update / merge / drop / relocate」五态处置（处置与留痕规则同决策保全节），并逐条检查是否存在 Claude 专属语法、Claude 专属工具说明或已过时规则——此类条目按 `drop` 处置并留痕；**有效但属于变更日志、人读说明、决策叙事的条目按 `relocate` 迁出**。

### 执行顺序（状态 C：只有 CLAUDE.md）

1. 完整读取 `CLAUDE.md`
2. 提取全部有效项目规则
3. 按 `references/agents-md-generator.md` 的生成规范结构化整理
4. 形成新的 `AGENTS.md`（六节结构）
5. 对照旧 `CLAUDE.md` 做完整内容保全
6. 把无法明确处置的内容标记为待确认
7. 写入 `AGENTS.md`
8. 实读验证 `AGENTS.md` 已成功落盘且内容完整
9. 在 `docs/agents/agents-changelog.md` 记录迁移
10. 删除 `CLAUDE.md`
11. 在 `init-report.md` 记录迁移与删除

**严禁先删 `CLAUDE.md` 再建 `AGENTS.md`**——必须先保证 AGENTS 成功落盘，再删除源文件。

### 阶段门（迁移属 T3，必须逐阶段落产物）

迁移触高风险（删除源文件），按 `workflow-protocol.md` P11 属 T3，切三段执行，**每段产物落盘后才进下一段**：

| 段 | 覆盖上面第几步 | 阶段产物 | 缺失时 |
|---|---|---|---|
| ① 保全 | 1–6 | 处置清单（每条 `旧值 → 处置 → 新值/去处`）已写入 `agents-changelog.md` | 不进下一段，报「卡在保全段」 |
| ② 落盘验证 | 7–8 | `AGENTS.md` 实读回显（六节齐全 + 规则条数 ≥ 处置清单里进 AGENTS 的条数） | 不进下一段，报「卡在落盘验证段」，源文件保留 |
| ③ 删源留痕 | 9–11 | `init-report.md` 已记录迁移与删除；安全删除闸四条逐条通过 | 不删源，报「卡在删源段」 |

阶段产物是**前置证明**，不替代 `agents-changelog.md` 的留痕本身；阶段门不增加停顿次数（高风险仍只在删源那一步停一次）。

### 执行顺序（状态 D：AGENTS + CLAUDE 并存）

1. 完整读取 `AGENTS.md`
2. 完整读取 `CLAUDE.md`
3. 分别建立规则清单
4. 对两份规则做去重、冲突与来源分析
5. 以 `AGENTS.md` 作为主源
6. `CLAUDE.md` 中 AGENTS 没有的有效规则 → 合并进 `AGENTS.md`
7. `CLAUDE.md` 中与 AGENTS 冲突的规则 → 按项目真实代码 / 配置 / 文档裁决
8. 可验证的过时规则 → `drop`
9. 无法裁决的冲突 → 标记待确认，不自行取舍
10. 将全部 update / drop / merge / relocate / migration 留痕到 `agents-changelog.md`
11. 写入最终 `AGENTS.md`
12. 实读验证 `AGENTS.md` 完整且可读
13. 删除 `CLAUDE.md`
14. 在 `init-report.md` 记录此次迁移

### 迁移保全规则

- 旧 `CLAUDE.md` 中每条有效规则必须落入**五种处置之一**，**不得出现「既不进 `AGENTS.md`、也无 `relocate` / `drop` 记录」的规则**。五态定义与去处表见 `references/agents-md-generator.md` §2b，本文件不另立分类。
- 待确认条目写入终止回复交用户裁决；未裁决前源文件保留。
- 源文件未被 git 跟踪时，先按决策保全的留档规则把原文存入 `agents-changelog.md` 存档小节，再执行处置。
- 迁移记录若早于「建立过程文档」步骤落盘：先按 §4b 模板建立 `docs/agents/agents-changelog.md`，再写迁移条目——**处置留痕必须先于源文件删除**。

### 冲突裁决（状态 D）

裁决依据是**事实，不是文件名**——`AGENTS.md` 并不天然比 `CLAUDE.md` 正确，不能把「文件名优先」误写成「事实优先」。完整裁决阶梯见 `references/agents-md-generator.md` §2b，要点：

1. 两份文件都作为历史来源读取
2. 代码 / 配置 / 实际项目状态作为事实证据
3. 当前真实事实明确 → update `AGENTS.md`
4. 只是文本版本不同但意图一致 → merge
5. 一条明显过时 → drop 并留痕
6. 两条都合理且适用条件不同 → 并存，各自标注适用条件
7. 相同适用条件且无法裁决 → 停下问用户，不猜测

### 安全删除闸

删除旧 `CLAUDE.md` 前必须**全部满足**，任何一项不满足即禁止删除：

- `AGENTS.md` 已创建 / 更新成功
- `AGENTS.md` 重新实读通过（内容完整、可读）
- 迁移内容校验通过（每条有效规则已落入 `keep / update / merge / relocate / drop` 五态之一，且 `update / relocate / drop` 均有留痕）
- `docs/agents/agents-changelog.md` 已成功写入迁移记录

闸门不过时，终止回复必须写明：**迁移未完成，原 CLAUDE.md 保留**。后续步骤照常继续，但不得宣称迁移完成。

## AGENTS 唯一源校验（执行顺序步骤 6）

校验靠实读与核对，不是纯字符串匹配：

1. 列出项目根实际文件，确认不存在本次执行新建的 `CLAUDE.md`（`.claude/` 目录不是 `CLAUDE.md`，不在此列）
2. `AGENTS.md` 存在——重新打开并实读内容，非仅做存在性检测
3. `AGENTS.md` 可读：六节结构完整，迁移并入的内容确实就位
4. `AGENTS.md` 是当前唯一项目级协作契约：本技能未创建、未保留任何 `CLAUDE.md` 契约文件；项目其他既有第三方规则文件（`.cursorrules` / `GEMINI.md` 等）不属于本闸处置范围，其内容已在决策保全中读取与处置
5. 若原存在 `CLAUDE.md`：迁移记录已在 `agents-changelog.md`，处置计数与本次初始化报告一致，源文件已按安全闸删除（或明确保留并写明原因）

校验失败 → 按失败模式处理：能修复的当场修复并复验；不能修复的列明未过项，不宣称完成。

## Codegraph 检测（归属「可选外围」）

判定顺序：先 `codegraph --version` 查安装，再看**项目根下 `.codegraph/` 是否存在**判定本项目索引（`codegraph status` 只用于展示统计，其退出码不参与判定；祖先目录的索引属于父项目，不算本项目已有索引）。

- **默认（只读）**：记录已安装/未安装、已有/无索引，缺失项记入报告「可选跟进」，**不自动跑 `codegraph init`**。
- **用户显式要求建索引时**：已安装且无索引、项目有代码 → 执行 `codegraph init`；未安装 → 在报告「可选跟进」写清用途、安装命令与初始化命令。
- 始终不执行 `codegraph install` / `uninstall`（会改写各 agent 配置）。

完整判定表、建议文案与失败处理见 `references/init-env-checks.md`。

## 初始化报告

在 `docs/agents/init-report.md` 追加一节，记录本次执行的**全部**操作。模板与条目类型见 `assets/docs/init-report.md`。

本次无任何实际动作（三件仓库产物均已存在、过程文档与契约均无需变更）时，不追加空小节，只在终止回复写「无变更」。

追加格式：

````markdown
## YYYY-MM-DD 初始化报告 — <模式>

| 步骤 | 动作 | 目标 | 结果 | 备注 |
| ---- | ---- | ---- | ---- | ---- |
| 前置探测 | 可写性、monorepo 与外围只读检查 | <项目根> | 完成 | — |
| 状态识别 | 三信号查表 | — | 完成 | 判定为 <模式> |
| 决策保全 | 既有约定五态处置 | `docs/agents/agents-changelog.md` | 完成 / 跳过 | N 条 |
| 契约生成 | 生成或增量维护 | `AGENTS.md` | 完成 | N 行；杂音扫描命中 M 段（迁出 / 删除） |
| 过程文档 | 复制模板、补齐缺口 | `docs/agents/*` | 完成 | 新建 X / 跳过 Y |
| 契约迁移 | `CLAUDE.md` → `AGENTS.md`（状态 C / D） | 源 `<project>/CLAUDE.md` → `AGENTS.md` | 完成 / 跳过 / 失败（保留源） | keep N / update N / merge N / drop N / relocate N；冲突待确认 N |
| 可选外围 | Git / 仓库三件 / Codegraph（仅显式要求时执行） | — | 只读记录 / 完成 / 待补 | 缺项见下方可选跟进 |

### 可选跟进

- <缺失的仓库三件（可按需交 `git-manager` / `changelog-manager` / `shuxu`）>
- <非 Git 仓库或未建 `.codegraph/` 时的说明与命令>
- <其他需用户决策的事项>
````

规则：

- **只列本次实际涉及的步骤行**；上表是格式示意，不是必须全列，不相关的类型不占行
- 每行必须反映**实际结果**；流程内该做但没做的写「未执行」并注明原因，禁止虚报
- 所有数字（行数、条数、份数）必须**实测读取**，禁止估算；行数口径为含空行的总行数
- 命令输出只留结论，长输出截断，含密钥或敏感路径时脱敏
- 「建议」小节可为空，但不写空泛客套
- 本文件**不列入 `AGENTS.md` 的 `References`**：它是执行留痕，不承担日常上下文职责（依 §6 写入闸「删掉此行 Agent 会犯错吗」判定）

## 失败处理

| 触发条件 | 一线修复 | 仍失败兜底 |
|---|---|---|
| CLAUDE → AGENTS 迁移中断（读取、整理或写入任一步失败） | 停止迁移，按已完成部分留痕 | 保留 `CLAUDE.md` 原样，终止回复「迁移未完成，原 CLAUDE.md 保留」 |
| `AGENTS.md` 迁移写入后实读验证失败 | 修复缺项并复验 | 仍失败 → 禁止删除 `CLAUDE.md`，报告失败原因与已留痕部分 |
| `AGENTS.md` 与 `CLAUDE.md` 规则冲突 | 以代码 / 配置 / 实际项目状态为事实证据裁决 | 相同适用条件且证据不足 → 停下问用户，未裁决前不删 `CLAUDE.md` |
| `CLAUDE.md` 删除前置闸未全过 | 补齐缺项后复闸 | 禁止删除，终止回复「迁移未完成，原 CLAUDE.md 保留」 |
| AGENTS 唯一源校验失败 | 按缺项修复（补迁移记录 / 补契约内容） | 无法修复 → 终止回复列明未过项，不宣称完成 |

## 终止回复

回复**三行 + 待确认项**，明细落 `docs/agents/init-report.md`（不在对话里复述）：

1. 状态（A–E）+ 依据信号；`AGENTS.md` 路径与行数
2. 自检门是否全过；迁移执行结果（状态 C/D 才有：五态计数、`CLAUDE.md` 是否已删、未删卡在哪条闸）
3. 可选外围缺口（缺失的仓库三件 / Git / Codegraph；无则写「无」）+ 报告路径
4. 待确认项（无则写「无」）

杂音扫描的逐段归宿、各过程文档建立情况、Git/Codegraph 结果**只写报告**——这些在对话里展开没人读，也让真正需要你决策的那几行被埋掉。
