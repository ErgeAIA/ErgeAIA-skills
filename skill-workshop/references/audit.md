---
trigger-when: 评审或审计一个 Skill、执行 Deep Review，或需要 Core Task、规则生命周期、删除优先、T/E/C、P0/P1/P2 与报告结构时
name: audit
description: skill-workshop 统一审计与判断框架：Core Task 锚点、Fast/Deep/Eval 分级、T/E/C 三轴、Evidence-First、规则生命周期、删除优先与 HARD 防火墙、P0/P1/P2 风险表与报告结构。
---

# 审计与判断框架（audit）

## 第一性问题与 Core Task Definition

用**最低审计成本**可靠发现会导致触发错误、执行错误、维护失控或上下文浪费的缺陷——不是每次先跑完整检查清单再组装文书。

任何深度判断前，先用一句话锚定 Core Task（Deep 时写入报告）：

```text
当用户 ______ 时，Skill 负责 ______。
```

同步固定五问与五项：

| 项 | 对应核心问题 |
| --- | --- |
| **Input** | 真正需要什么输入？ |
| **Output** | 应该产出什么？ |
| **Non-Goals** | 明确不负责什么？ |
| **Dependencies** | 真正依靠哪些能力/文件？ |
| **Success condition** | 什么才算任务完成？ |

无法证明服务 Core Task 的规则 → 优先 `CONDITIONALIZE` / `MOVE` / `DELETE`。无法写清 Core Task 本身即**结构性风险**。

## 三级评审（风险驱动 + 证据预算）

| 级别 | 何时进入 | 读取预算 | 产出 |
| --- | --- | --- | --- |
| **Fast Review（L0）** | 默认「帮我看看」 | 目录清单 + `SKILL.md` + 1–3 份相关 reference；必要脚本入口 | **六段短报告** |
| **Deep Review（L1）** | Fast 发现结构问题；用户显式深度/第一性；明显膨胀或职责混杂 | Inventory → 假设 → **定向读**；证据指示再扩展 | 短报告 + 证据化 findings |
| **Eval Review（L2）** | 高频/高风险；触发或质量争议；benchmark；重大重构后 | 按需配合目标技能自测或外部评测链 | 实测结论（须写明方法与样本） |

**Optimize 不是第四个深度**：审计（Fast/Deep）禁止默认全量预读目标技能全部 `references/` 与 `scripts/`；**OPTIMIZE 相反**，必须全量读完、建运行模型、真改文件并做能力回归（见 `optimization.md`）。

**Fast → Deep 升级信号（任一）**：Core Task 说不清或与 description/流程错位；职责漂移/多任务混杂；多重权威或跨文件规则冲突；references/规则明显膨胀；触发或输出质量有争议；用户显式要求深度审查。

## 六类核心问题与结构性膨胀

| 六类问题 | 含义 |
| --- | --- |
| **职责漂移** | 核心任务以外能力增多，description/流程失控 |
| **规则膨胀** | 一条原则被拆成多条表层规则 |
| **规则重复/冲突** | 多处权威、表述打架 |
| **模板化/机械化** | 固定句式/节拍/品牌语录替代判断 |
| **多重权威/引用漂移** | 同一事实多文件维护、死链 |
| **无证据规则** | 无真实失败依据的硬约束 |

**结构性膨胀五类（Deep 必看）**：职责膨胀、规则膨胀、文件膨胀、模板膨胀、治理膨胀（workshop 自身不得被治理体系拖垮）。

**职责内聚与拆分**：围绕同一连贯用户任务的多步骤闭环允许「复杂但无需拆分」；仅当出现**独立用户意图 + 独立触发逻辑 + 独立 Input/Output + 独立生命周期**时才形成 split candidate，否则明确写 `Split: Not recommended`。

## 三轴质量模型（T / E / C）

| 轴 | 核心问题 | 主要看什么 |
| --- | --- | --- |
| **T — Trigger** | 触发正确吗？ | description What+When 两段式语义、误触发风险、正文 Not for 是否到位 |
| **E — Execution** | 执行正确吗？ | 步骤可执行、IO 契约、失败路径、HARD 护栏、脚本纪律（若有） |
| **C — Context** | 上下文成本合理吗？ | 主文档体量、是否堆砌、references 按需加载、无死链 |

高风险 Skill（写盘/发布/覆盖）另加 **Safety/Contract**。

### E 轴内容判据（条件：内容创作类 Skill，如写作/口播/解读/改稿链）

1. **追问克制**：只在「不同答案会明显改变成稿方向」时问；能从上下文推断就写，不为字段完整连环追问。
2. **压缩还是注水**：产物比用户输入更长时，长出来的部分是否有真实信息增量（扩写器化 = 失败）。
3. **断言归属**：事实/推断/外部评价是否可区分且可溯源——观点不写成客观事实、无证据数字不当事实。
4. **人格耦合**：声纹/口头禅/固定语气是否默认植入（应 persona 参数化，用户指定才加载）。

## Fast Review 清单（默认 9 项）

1. Frontmatter：`name`/`description`/版本 SSOT、字段是否越权。
2. Description：**What + When 两段式**——做什么（**第三人称**、在前）+ `Use when` 何时触发（在后）；边界归正文而非 description（极窄例外见 `creation.md`）。**默认必检，不等用户提。**
3. Core Task 能否一句话说清（说不清 → 升 Deep 候选）。
4. 主职责是否一个连贯用户任务单元。
5. 主文档体量与是否只做路由/硬边界。
6. references：存在性、是否声明加载时机、明显死链。
7. 已打开文件之间有无明显冲突。
8. 输出契约是否写清。
9. 明显职责漂移 / 模板化污染信号。

## 证据纪律（Evidence-First）

扫描顺序：列目录与体量 → 读 `SKILL.md` 与版本声明 → 记录疑点并定向打开相关文件 → 每条 finding 落到具体 `file:line`。

```text
Claim → Evidence（文件:位置）→ Impact → Recommendation → Confidence
```

- `Confidence` 取 `CONFIRMED`（指得到文件与行为）/ `INFERRED`（机制推断）/ `UNKNOWN`；无证据猜测只能记 Hypothesis，不得写成确定缺陷。
- 禁止「感觉冗余所以删除」类无证据结论。

## 规则生命周期与删除优先

| 级别 | 含义 | 报告行为 |
| --- | --- | --- |
| **HARD** | 违反即失效或破坏契约；有重复真实失败证据、无更小替代 | P0/P1；阻塞「通过」 |
| **CONDITIONAL** | 仅某类 Skill/输入/结构适用（如 scripts/Eval/编排共享字段/已知 gotcha） | 条件成立按影响定级；不成立 → **N/A**，不凑缺陷 |
| **HEURISTIC** | 经验建议 | 有证据才报，放建议区，不与 HARD 混排 |
| **EXPERIMENTAL** | 验证中 | 不进默认硬门槛 |
| **ARCHIVED** | 历史规则 | 不参与运行时；保留在 git 历史中 |

### 删除优先与 HARD 防火墙

整改顺序：**删除 > 合并 > 条件化 > 迁移 > 重写 > 最后才新增**。

**处置标记唯一真源**（review / optimization 共用）：
`KEEP` / `MERGE` / `MOVE` / `CONDITIONALIZE` / `REWRITE` / `ARCHIVE` / `DELETE` / `ADD`（`ADD` 须写明解决哪个实际失败）。

新增 HARD 前必须答五问：① 删除后会产生什么真实失败？② 是否重复发生？③ 是否影响核心任务？④ 是否存在更小替代方案？⑤ 能否用脚本或测试替代 runtime 条文？任一答不出 → 不得升级为 HARD。

### Runtime vs Governance

- **Runtime（被审计 Skill 自身）**：任务定义、必要流程、必要硬规则、条件 references。
- **Governance（仅 workshop 审计时）**：rubric、lifecycle、证据模型、架构模型、历史分析。
- **禁止**把治理规则注入被审计 Skill 的运行时文档。

## 风险分级与 Description 定级

| 级 | 含义 | 示例 |
| --- | --- | --- |
| **P0 Core Failure** | 核心任务失效：用户拿不到结果或结果错误 | 完全无法触发、核心输出错误、关键引用断裂、核心安全契约失效、职责严重冲突 |
| **P1 Structural Risk** | 明显影响质量、可维护性或上下文成本 | 职责漂移、多重权威、重复规则、无证据硬规则、上下文膨胀、过度模板化 |
| **P2 Maintenance** | 文档级与小型维护问题（默认不阻塞结论） | README 小幅不同步、历史残留、命名、文档重复 |

**Description 定级**：结构不合规（缺字段、非单行、超 1024、YAML 转义、占位符）由 CLI 硬 FAIL；语义问题（看不出干什么、裸词表、非第三人称、Trigger 在前、开发者视角罗列、堆触发词冗余、真实误触发风险、写内部机制）由评审判，一般 P1，**完全无法被真实用户话术触发**才算 P0。禁止把「触发词数量少」或「description 未写 Not for」当缺陷。

## 报告结构与评审者边界

**明确废除**：强制 3–5 条优点（改为 0–N 条有证据的可保留设计，无则省略）、强制拆分候选、固定收尾套话、默认 W1–W7 流水线与默认全量预读。

### Fast（六段短报告）

1. **一句话结论**
2. **第一性判断**（Deep 或方向存疑时）
3. **值得保留的设计**（0–N，无则省略整节）
4. **问题清单**（P0/P1/P2 + 证据位置 + 生命周期级别）
5. **最值得做的动作**（≤3）
6. **是否值得继续重构**（是/否 + 一句理由）

### Deep 扩展字段（复杂重构或用户需要处置表时按需附）

`Core Task Definition` / `Current Architecture & Runtime Flow` / `Major Findings (Evidence-First)` / `Rule & File Disposition` / `Target Architecture` / `Optimization Plan` / `Validation & Regression` / `Remaining Risks` / `Final Verdict`。方向性架构争议才用双向钢人；格式/触发问题不升级仪式。

**评审者边界（裁判不下场）**：评审默认只出报告与整改方向，不直接改用户文件；构建/重构须用户授权并走 `spec`/`validate` 闭环；未跑命令不得写「已验证」。
