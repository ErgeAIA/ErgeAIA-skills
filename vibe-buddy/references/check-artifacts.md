---
name: check-artifacts
description: vibe-check 的执行契约：只读体检项目协作档案（AGENTS.md 与 docs/agents/ 各产物），按「格式漂移 / 真相漂移 / 阈值漂移」三级分流报「问题 + 证据 + 修复入口」，不写任何文件、不产待办、不代跑修复。
trigger-when: 用户说「体检」「检查项目档案」「文档是不是过期了」「编号有没有断」，或 vibe-wrap 前想先看档案健康度时
role: workflow
reads-from:
  - <project>/AGENTS.md
  - <project>/docs/agents/ 全部产物（含 archive/）
  - <project>/docs/handoff/
  - references/workflow-protocol.md（P10 阈值、P6 完成判据）
writes-to: []
known-limits: 只读，不写任何文件；不产待办；不代跑修复；不检查代码质量
---

# check · 项目档案体检（只读）

公共段见 `references/workflow-protocol.md`。本文件只写体检项与修复入口。

## 目标

7 个产物落点、3 类编号、2 份台账——用户无法自查「档案还健康吗」。本工作流把这些结构约定变成一次可复核的检查，**只报不修**。

**与 `vibe-audit` 的分工**：check 看**档案**（`docs/agents/`、`AGENTS.md` 的结构与一致性），audit 看**代码**（质量 / 架构 / 技术栈）。两者对象互斥，用户说「检查一下这个项目」这种模糊话时可先跑只读探针 `python <技能目录>/scripts/vibe_find.py --context --root <项目根>` 给信号建议，并问一句「查档案还是查代码」，不自行归类。

## 硬约束

- **只读**：不写任何文件（`writes-to` 为空），连 `updated` 都不改。
- **不产待办、不排期、不整改清单**（沿用 `SKILL.md` 非目标）。
- **不代跑修复**：每个问题只给「漂移类别 + 该跑哪个触发词」，不给具体命令序列。
- 读不到就写「证据不足」，不猜。

## 体检项（C1–C10）

可先跑 `python <技能目录>/scripts/vibe_find.py --context --root <项目根>` 一次取得 `AGENTS.md` schema 锚点、P10 阈值命中与索引状态（只读、零写入），再逐项核对 C1–C10；每项只给三态：**通过** / **问题**（带漂移类别 + `路径:行` + 修复入口）/ **证据不足**。

| # | 检查什么 | 判据 | 修复入口 |
|---|---|---|---|
| C1 | `AGENTS.md` 存在、可读与 Schema 锚点 | 文件存在、六节结构完整，且文件头含 `<!-- vibe-buddy:agents-schema 2 -->`（缺失该锚点或仍残留旧 `<!-- mode: ... -->` 均记为格式漂移） | 不存在 → `vibe-init`；缺节或旧 schema 锚 → `vibe-init` 增量维护 |
| C2 | `AGENTS.md` 体量 | ≤500 行硬上限（目标 ≤250）；超限即报 | `vibe-init` 做杂音清扫与下沉 |
| C3 | `References` 指针形态 | 每条为 `- <何时读> → 见 <path>：<用途>`；出现裸 `见 path` 或无触发条件即报 | `vibe-init` 改写指针 |
| C4 | `References` / `Permissions` 里的路径真实存在 | 逐条核文件是否存在；不存在即报（这是最硬的一类，指针断链） | `vibe-init` 修正或删项 |
| C5 | 各产物 frontmatter `updated` | 与文件内容的最新日期一致；明显滞后（如内容有 2026-11 的条目而 `updated` 是 2026-09）即报 | `vibe-sync` 改 `updated` |
| C6 | 编号连续性 | `DEC-NNN` / `BUG-NNN` 在「活跃 + archive/」全域无跳号、无重号。**已知重号豁免**：历史正文里已存在的重号（如两条 `DEC-022`）按「不改写历史正文」处理，索引层以「`id` + 标题」双键消歧即视为合规，**不报问题**；只有**新增**重号才报 | 跳号 → `vibe-sync` 补条目或说明；新增重号 → `vibe-sync` 修编号 |
| C7 | 蒸馏双台账一致 | `experience/changelog.md` 与 `.distill-index.json` 的区间集合一致 | `vibe-distill` 修台账（先修台账再蒸） |
| C8 | 产物是否超阈值 / 索引能否回查 | **双判据**：① 按 `workflow-protocol.md` P10 的 8 项阈值逐个核（**行数与字节数都核**，只报行数等于漏判）；② 索引可回查——跑 `python <技能目录>/scripts/vibe_find.py --check --root <项目根>` 退出码为 0，且至少用一条真实 `DEC-NNN` 试查能拿到状态与 `anchor`。归档字节闸已由该脚本机检，C8 只需转述它的 FAIL 并给分片入口 | 超限 → 说「分片」并指明产物与实测字节数（`vibe-sync` 无需新进展也能分片）；索引漂移或查不到 → 说「重建索引」并指向 `vibe-find` |
| C9 | 交接文档可取最新 | `docs/handoff/` 有文件时，按文件名日期能唯一定出最新一份；`archive/` 未混入候选 | `vibe-handoff` 规范命名 |
| C10 | 过程文档的写者边界 | 不该被改的文件是否被改（如 `agents-changelog.md` 出现非契约变更记录） | 只报，交用户判断 |

## 三类漂移分流（格式 / 真相 / 阈值）

每条命中问题必须归入三类之一，防止把「项目事实演进」误当「机械格式修补」处理：

| 漂移类别 | 对应体检项与信号 | 性质与处置边界（本工作流仍严格只读） |
|---|---|---|
| **真相漂移** `[真相漂移]` | `C4`（`References`/`Permissions` 路径断链）、`C10`（写者边界越界）、`Toolchain`/`Commands` 与清单明显脱节 | 项目事实已超前文档，**严禁静默当格式重写**；明确路由至 `vibe-sync`（回填事实区）或 `vibe-init`（决策保全与契约更新），由人确认后落盘 |
| **阈值漂移** `[阈值漂移]` | `C2`（`AGENTS.md` 超 250/500 行）、`C8`（超 P10 行数/条数/200KB 字节闸，或归档索引缺失/漂移；对应 `--context` 的 `OVER_THRESHOLD` / `INDEX_STALE` / `INDEX_MISSING`） | 体量或索引已影响单次可读性与可回查性；路由至 `vibe-sync`（先分片归档并跑 `vibe_find.py --build`）或 `vibe-init`（杂音清扫与下沉） |
| **格式漂移** `[格式漂移]` | `C1`（缺 `<!-- vibe-buddy:agents-schema 2 -->` 或残留 `<!-- mode: -->`；对应 `LEGACY_AGENTS_SCHEMA`）、`C3`（`References` 裸指针）、`C5`（`updated` 滞后）、`C6`（编号跳号/新增重号）、`C7`（蒸馏双台账不一致）、`C9`（handoff 命名不规范） | 模板结构或元数据层失配，不涉及推翻既有业务决策；按对应写者路由至 `vibe-init` / `vibe-sync` / `vibe-distill` / `vibe-handoff` 机械对齐 |

## 不做

- 不检查代码质量、架构、依赖（那是 `vibe-audit`）。
- 不检查 `CHANGELOG.md` 的格式（那是 `changelog-manager`）。
- 不检查 `.gitignore` 规则是否合理（那是 `git-manager`）。
- 不评价内容写得好不好（语义质量属人工项，见 `workflow-protocol.md` P6）。

## 输出

不落盘，直接回话，≤3 行 + 明细：

```text
档案体检：通过 7 项 · 问题 3 项（真相漂移 1 / 阈值漂移 1 / 格式漂移 1）· 证据不足 0 项
① [真相漂移] AGENTS.md:42 — References 指向不存在的 docs/old-spec.md → 跑 vibe-init 修正或删项
② [阈值漂移] docs/agents/project-progress.md — 实测 358 行（上限 300）且索引漂移 → 跑 vibe-sync 分片并重建索引
③ [格式漂移] AGENTS.md:3 — 缺少 schema 2 锚点（仍含旧 mode 注释）→ 跑 vibe-init 增量维护
```

- 全通过时只回一行「档案体检：10 项全通过」。
- 问题多时按 **真相漂移 > 阈值漂移 > 格式漂移**（细项沿用「断链 > 编号 > 台账 > 体量 > 日期」）排序，先报会让人做错事的。
- **每项必须给修复入口**（哪个触发词），只报问题不给入口等于让人自己找。

## 失败处理

| 触发条件 | 一线修复 | 仍失败兜底 |
|---|---|---|
| `docs/agents/` 不存在 | 明说「未初始化」，指向 `vibe-init` | 用户要求在未初始化项目上体检 → 拒绝，无档案可查 |
| 目标其实是代码项目要审代码 | 停下问一句，或直接转 `vibe-audit` | 用户未答 → 不执行 |
| 目标含 `SKILL.md` 且要审质量 | 转 `skill-workshop` | 用户坚持 → 拒绝，标尺不适用 |
| 某产物读不到（权限/损坏） | 该项标「证据不足」，继续其余项 | 全部读不到 → 中止，只回「档案不可读」 |
