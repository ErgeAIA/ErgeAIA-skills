---
name: workflow-protocol
description: vibe-buddy 全部工作流的公共协议：触发与前置顺序、事实源优先级、变更集三要素、写入落点唯一性、高风险四类、终止回复格式、完成判据两栏、失败处理、原因码枚举、档案增长阈值。
trigger-when: 执行任一触发词前，或需要判定“该读什么、该写哪里、算不算完成”时
role: spec
consumed-by: references/init-agents-md.md、references/sync-progress.md、references/handoff-context.md、references/distill-experience.md、references/audit-project.md、references/command-policy.md
known-limits: 只定义顺序与形态，不写具体动作；分级与阈值是启发式，允许用户一句话改档
---

# 公共协议

各工作流只写专有段，公共段一律引本文件。**本文件不写具体动作**——只写顺序与形态，避免与专有段重复。

## P1 触发与前置顺序

固定四步，不得跳序：① **判目标类型**（仅需要时）——Skill 项目 → 转交 skill-workshop，开发类 → 继续，判不出 → 停下问；② **判前置文件**——缺 `AGENTS.md` 或 `docs/agents/` 时按读写性质分流：写类（`vibe-sync` / `vibe-handoff` / `vibe-distill` / `vibe-wrap`）停顿一次确认是否先跑窄版 `vibe-init` 并同轮续跑（细则见 `init-agents-md.md`「续跑契约」），`vibe-audit` 另提供「不落盘直接对话审查」选项，`vibe-check` / `vibe-find` 硬 STOP 引导先 `vibe-init`，**绝不静默代建**；③ **自审**——按分级（见 P11）输出产物清单、依据、风险、跳过原因码；④ **执行**——无高风险连续执行到完，有高风险只针对那一件事停一次。

「停」= 只输出文字、不碰任何文件。

## P2 事实源优先级

从高到低，**不得只凭会话记忆落笔**：git 客观源（白名单只读命令）> `docs/handoff/` 最新一份 > `docs/agents/` 各过程文档 > 本次会话上下文。非 Git 仓库跳过第一项；上下文与前三项冲突时**以客观源为准**并记备注。**取材范围 ≠ 写入范围**：可取材整个仓库，可写的只有 P3 落点。

## P3 写入落点唯一性

一个产物只有一个写者；其余角色只报告缺口，不代写。`AGENTS.md` 契约区归 `vibe-init`、事实区归 `vibe-sync`；`project-progress.md` / `decision-log.md` / `debug-log.md` 归 `vibe-sync`；`agents-changelog.md` / `init-report.md` 归 `vibe-init`；`experience/`（含双台账）归 `vibe-distill`；`docs/handoff/` 归 `vibe-handoff`、`docs/agents/audit/` 归 `vibe-audit`；`CHANGELOG.md` 由 `changelog-manager` 建与归档、`vibe-sync` 只按既有格式追加；`README.md` 归 `shuxu`、`.gitignore` 归 `git-manager`。

## P4 高风险四类

只有这四类必须拿到用户点头，其余动作不按触发词逐个确认：

1. 覆盖既有文件；2. 删除源文件；3. `CLAUDE.md` 迁移；4. 白名单外写入。

## P5 变更集三要素

凡说“本次改动”，必须三要素齐全，否则范围由用户指定：

| 要素 | 取值 |
|---|---|
| 基线 | 工作区未提交 / `<base>..HEAD` 区间 / 用户指定的文件清单 |
| 范围 | 全部路径，或指定目录/文件 |
| 上限 | ≤30 个文件 · 单文件 diff ≤400 行 · 总量 ≤80KB；超限只取增删最多的前 N 个，并在产物里写“未覆盖哪些” |

## P6 终止回复与完成判据

终止回复 ≤3 行 + 待确认项，**不复述产物正文**：① 落盘路径（或未写入原因）；② 统计（写了几个文件 / 各几条 / 跳过几个及原因码）；③ 待确认项（无则写「无」）。

判定分两栏，不得混写。可判定项（逐项报，漏一项写 `skipped:<原因码>`）：

J1 产物存在 · J2 `updated` = 当日 · J3 `DEC/BUG` 编号连续且唯一（含 `archive/`）· J4 蒸馏双台账 `range` 一致 · J5 产物未超 P10 阈值 · J6 `References` 每行含 `→ 见` 与用途短语 · J7 未覆盖既有文件（写入前实读、写入后比对未变）。

> 编号分工：**J1–J7 是「本轮写完后的自检项」**（每个工作流收尾时用）；`check-artifacts.md` 的 **C1–C10 是「档案整体体检项」**（`vibe-check` 专用，覆盖跨轮次的结构问题如编号断号、`updated` 滞后、指针断链）。两者不重复编号、不互相引用判据——体检项包含自检项，反之不成立。

### 人工项

语义质量、冲突是否真冲突、证据是否足够、方向是否合理。人工项**不由 AI 自判通过**，交用户验证。

## P7 委托契约

`vibe-init` 默认只读探测仓库三件，**仅在用户显式要求补齐时**才按本契约交相邻技能，且外围委托不阻塞核心契约初始化完成。交相邻技能时给证据包，不让下游重新调研：① 写前声明（操作类型 / 目标路径 / 交给谁 / 是否可能覆盖）；② 证据包字段按产物固定（见 `init-agents-md.md` 可选外围表）；③ 对方未完成 → 标「待补」并写明卡在哪一步，记入报告但不推翻核心初始化结果；④ 完成后实读复验。

## P8 失败处理

- 单步失败**不中断**后续步骤；记「失败 + 原因」后继续。
- 先判是否属正常状态（零提交仓库 `git log` 返回 128、`git diff --stat` 为空均属正常）。
- 无法降级 → 明说「未完成」并列出未过项，**禁止宣称完成**。

## P9 原因码枚举

取值必须来自本表，禁止临时造词；`<条目>` 填编号不填描述。`no-change` · `no-decision` · `no-root-cause` · `no-rule` · `single-occurrence` · `no-fact-source` · `project-param` · `covered-by:<条目>` · `same-session` · `release-only` · `no-surface-change` · `no-threshold-hit` · `evidence-insufficient` · `out-of-scope`

## P10 档案增长阈值

活跃产物超阈值时**先归档再写新条目**；归档只追加、不改写；归档前后**总条目数守恒**。

**过程文档根目录不写死**：以目标项目 `AGENTS.md` 的约定为准——`docs/agents/`（本技能初始化新建的项目）或 `docs/.ai/`（早期项目沿用的历史目录），两者都按本表分片。下表 `docs/agents/` 只是示例根，实际根替换为项目约定的那个；归档落在**同一根下的 `archive/`**。

| 产物 | 活跃上限 | 归档落点（相对过程文档根） | 粒度 |
|---|---|---|---|
| `project-progress.md` | ≤300 行 | `archive/progress-YYYY-MM.md` | 月 |
| `decision-log.md` | ≤200 条 | `archive/decision-YYYY.md` | 年 |
| `debug-log.md` | ≤100 条 | `archive/debug-YYYY.md` | 年 |
| `agents-changelog.md` | ≤200 行 | `archive/agents-changelog-YYYY.md` | 年 |
| `init-report.md` | 最近 3 节 | `archive/init-report-YYYY.md` | 年 |
| `experience/changelog.md` | ≤300 行 | `archive/experience-changelog-YYYY.md` | 年 |
| `docs/handoff/` | ≤30 份 | `archive/handoff-YYYY-QN/` | 季 |
| `docs/agents/audit/` | ≤20 份 | `archive/audit-YYYY/` | 年 |

**行数不是唯一闸门**——行数达标但体积失控的产物同样不可读（单次 `Read` 上限约 256KB）。每份归档文件另设**字节上限 200KB**：切分粒度先按上表对齐自然期（progress 按月、其余按年），若单个自然期切分后仍超 200KB，**再按条目边界二次切分**，文件名加后缀 `-02`、`-03`。切分只由字节闸触发——同一周期**未超限**时只追加到该周期**编号最大的那一份**（没有分片就是 `-YYYY-MM.md`，已切分就是 `-02`、`-03`），不得为「新一天」另开文件。每个归档文件的 `coverage`（覆盖日期区间）与 `id_range`（编号区间）随二次切分同步更新，索引由脚本重新生成，不手工填。

体积闸判据：`bytes > 200KB` 即算超限，**只看行数不算通过**。`vibe_find.py --build` / `--check` 对 `archive/` 下的每份归档实测字节数，超限直接 FAIL 并指名文件与实测值；C8 报超限时必须同时给出实测字节数。**体积口径按 LF 规范化后计算**（不含 CRLF 差异），同一份内容在不同检出方式下必须得到同一个数，否则同一提交会在两个工作区互判索引漂移。

三条纪律：

1. **先写归档、验证成功、再移出活跃**；中途失败不删原文。
2. **编号全局唯一**：`DEC-NNN` / `BUG-NNN` 取「活跃 + 归档」的最大值加一，不能只看活跃文件。
3. **归档不改判据**：`docs/handoff/` 归档后仍按文件名日期取最新一份，`archive/` 不参与候选。

### 分片索引（强制，缺索引视为分片未完成）

分片不是把旧内容搬走就算完——**搬走的条目必须能被找回**。每次分片按顺序做三件事：① 写归档段（`archive/` 对应文件，只追加）并核对条数增加；② 从活跃文件移出该段、在说明区加一行「历史条目见 `archive/INDEX.md`」；③ **跑索引脚本重建索引**（`python <技能目录>/scripts/vibe_find.py --build --root <项目根>`，写 `archive/index.jsonl` 与 `archive/INDEX.md`）并用真实 `DEC-NNN` 试查。**索引必须在移出活跃之后重建**——归档段还在活跃文件时重建会把同一条目索引两遍，触发重复校验。

**索引是生成物，不是手写台账**：`archive/index.jsonl`（机读）与 `archive/INDEX.md`（人读）由 `<技能目录>/scripts/vibe_find.py` 生成，**禁止手改**——手改必被 `--check` 判为漂移。回查判定：`python <技能目录>/scripts/vibe_find.py DEC-NNN --root <项目根>` 能给出该条目的状态、领域与 `anchor`（`路径#L行号`），才叫「没丢」。

索引层字段口径：

| 字段 | 含义 | 取值来源 |
|---|---|---|
| `id` | 稳定标识（`DEC-NNN` / `BUG-NNN` / `PRG-…` / `ACL-…` / `HO-…`） | 记录层标题 |
| `kind` | 条目类型（`decision` / `bug` / `progress` / `agents-changelog` / `handoff` / `shard`） | 由文件归属推导 |
| `date` | 条目日期 | 记录层日期字段；缺失即体检报错 |
| `title` | 人类可读摘要 | 记录层标题行 |
| `area` | 技能 / 领域归属 | 正文抽取的技能名 |
| `status` | 状态（见下表） | 记录层字段 + 状态层补录 |
| `supersedes` / `superseded_by` | 取代关系 | **只认显式证据**，见下节 |
| `aliases` | 术语别名（旧名 / 旧术语） | 术语对照表 |
| `evidence` | 证据位置（`路径:行`） | 状态层补录时必填 |
| `file` / `line` / `anchor` | 定位：`file#Lline` | 记录层物理位置 |

分片层（`kind=shard`）另带 `coverage`（覆盖日期区间）、`id_range`（DEC/BUG 编号区间）、`n_entries`（条目数）、`bytes`（文件字节数）。

回查取代关系：`--superseded` 列出所有带 `superseded_by` 的条目（**含局部取代**），`--supersedes` 列出声明取代他人的条目；`--status superseded` 只命中**整条判废**的条目——局部取代按状态口径第 3 条保持 `needs-review`。文件级分片用 `--kind shard` 回查，输出 `coverage` / `id_range` / `n_entries` / `bytes`。

### 状态口径（`status`）

| 状态 | 含义 | 判定来源 |
|---|---|---|
| `active` | 现行有效 | 正文显式写生效，或**未写状态字段且未被撤销**（只追加日志的默认语义） |
| `superseded` | 已被取代 | **只认显式取代指针**；被取代者**不删除** |
| `fixed` | 缺陷已修复 | 记录层「状态 / 修复」字段写明已修复 |
| `open` | 缺陷未修复 | 记录层字段写明「未修复 / 不修 / 待修」等否定措辞 |
| `logged` | 流水记录，无现行语义 | progress / changelog / handoff |
| `needs-review` | 正文显式写了待裁决 / 待定 / 未决；或状态为「局部取代」待确认范围 | 标题 /「决策」段措辞，或状态字段 |

三条硬纪律：

1. **禁止按「日期更新」自动判取代**——日期新不等于取代旧（改默认主题的新决策可能只废掉旧决策的某个子条款，旧决策主体仍然有效）。
2. **取代关系只写在索引层**（`archive/status.jsonl`），**不改写历史正文**。补录格式：`{"id": "DEC-NNN", "title": "…", "supersedes": ["DEC-XXX"], "superseded_by": [], "note": "取代范围说明", "evidence": "docs/agents/decision-log.md:行号"}`。
3. **部分取代必须写明范围**——只废子条款时，`status` 仍保持 `needs-review`，只登记 `supersedes` / `superseded_by` 与 `note`；把整条标成 `superseded` 会误杀仍然有效的部分。

### 待裁决语义（`--needs-review`）

`needs-review` 只认正文里写明的待定，**不是「缺状态字段」的同义词**：

- **默认现行**：`decision-log.md` 只追加，没写「状态」字段的旧决策默认「未被撤销即现行」；要判失效，写 `status.jsonl` 覆盖，不把历史条目批量算成欠账。
- **显式待定**：标题或「决策」段出现「待裁决 / 待定 / 未决 / 留待」等措辞，才算待裁决。
- **局部取代**：状态字段写「局部取代」时，只废子条款，其余仍有效；`needs-review` 只表示「取代范围待确认」，不是整条失效。

`--needs-review` 只列上述条目，并给「是什么 / 多少 / 从哪开始 / 怎么落地」。裁决落地一律写 `archive/status.jsonl`（`{"id", "status", "note", "evidence"}`），不改历史正文，写完跑 `--build` 重建索引。已移除 `--triage` 分档参数。

**编号重号豁免**：历史正文里的重号（如两条 `DEC-022`）**不改写正文**——按「`id` + 标题」双键消歧，索引层两条都保留；状态层补录必须带 `title` 指明是哪一条，缺 `title` 而命中多条即判补录非法。

### 存量兼容（旧文件从未分片）

归档闸原本只在**写入时**触发，存量超阈值文件（578KB progress）永远无人处理。补两条：`vibe-check` 的 C8 超限给「分片」入口而非只报；用户说「把旧档案分片 / 归档一下」时 `vibe-sync` **无需新进展也能分片**，按 P10 三纪律 + 索引要求执行，报「归档 N 条 / 活跃剩 M 条」并跑 `--build` 重建索引。

## P11 任务分级

| 档 | 判定（任一命中即升档） | 自审 | 停顿 | 阶段产物 |
|---|---|---|---|---|
| T1 | 单产物；只读或纯追加；不触高风险；不委托 | ≤2 行 | 0 | 不需要 |
| T2 | 2–3 产物串行；或 1 次委托；不触高风险 | ≤4 行 | 0 | 可选 |
| T3 | 触高风险四类；或跨契约；或 ≥4 产物；或需并行/多技能 | ≤6 行 | 高风险那件事 1 次 | 必须每阶段一个可验证产物 |

判定只认四项输入：产物数、是否触高风险、是否需外部技能、是否跨会话。**不引入 token 估算或文件数启发式。**

### T3 的阶段门

T3 必须切成阶段，每阶段结束**落一个可复核产物**再进下一阶段；不允许「只在对话里说做完了」。阶段产物形态：写契约 → 草稿或目标文件实读回显；迁移 → 处置清单已写入 `agents-changelog.md`；删除/覆盖 → 原文已留档 + 目标文件实读通过。

三条纪律：阶段产物**不替代** `agents-changelog.md` 的留痕（它是额外前置证明）；不额外增加停顿（高风险仍只停那一次，阶段产物写完即继续）；某阶段产物缺失 → 不进下一阶段，终止回复写「卡在第 N 阶段」并列出缺什么。
