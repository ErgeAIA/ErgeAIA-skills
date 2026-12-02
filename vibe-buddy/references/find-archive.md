---
name: find-archive
description: vibe-find 的执行契约：只读检索项目过程档案（决策 / 缺陷 / 进度 / 交接）的索引，按 ID、主题、状态、领域回查并给出定位锚点；不写任何文件。
trigger-when: 用户说「查档案」「找决策」「哪条决策还有效」「之前为什么这么定」「这条问题修了吗」，或需要回查已归档的历史条目时
role: workflow
reads-from:
  - <project>/docs/agents/ 下各过程产物（含 archive/）
  - <project>/docs/handoff/
  - <project>/docs/agents/archive/index.jsonl（索引层，生成物）
  - references/workflow-protocol.md（P10 状态口径与索引字段）
writes-to: []
known-limits: 只读，不写任何文件；索引缺失或漂移时只报缺口并给出重建入口，不代跑重建
---

# find · 检索过程档案（只读）

公共段见 `references/workflow-protocol.md`。本文件只写检索入口、判据与失败处理。

## 目标

归档产物会持续膨胀，但**「记过」不等于「找得到」**。本工作流把「我知道记过，但不知道是哪条」变成一次可复核检索：给定 ID、主题、状态或领域，输出**状态 + 定位锚点**，让下一步能一步读到原文。

## 硬约束

- **只读**：不写任何文件（`writes-to` 为空）。索引漂移只报「需重建」并给入口，**不代跑 `--build`**（重建是 `vibe-sync` 的写入职责）。
- **不猜**：查不到就说查不到，不给「大概是某条」；`needs-review` 状态照实显示，不代为裁决。
- **不越界**：只读 `docs/agents/` 与 `docs/handoff/` 下的本技能产物，不检索项目其他文件。

## 检索入口

索引脚本：`scripts/vibe_find.py`（在本技能目录），用 `--root` 指向目标项目根。

| 用户意图 | 命令形态 |
|---|---|
| 按编号回查 | `vibe_find.py DEC-070` |
| 按主题回查 | `vibe_find.py "品牌主题"` |
| 按状态回查（整条判废） | `vibe_find.py --status superseded` |
| 查被取代过的条目（含局部取代） | `vibe_find.py --superseded` |
| 查某条取代了谁 | `vibe_find.py --supersedes` |
| 按分片文件回查 | `vibe_find.py --kind shard` |
| 按领域回查 | `vibe_find.py --area tuhua` |
| 列出待人工裁决条目 | `vibe_find.py --needs-review` |
| 按时间区间回查 | `vibe_find.py --since 2026-10-01 --until 2026-10-31` |
| 校验索引是否漂移 | `vibe_find.py --check` |

脚本退出码：`0` = 有结果 / 体检通过；`1` = 无结果或索引漂移；`2` = 输入或环境错误。

## 执行顺序

1. **判索引在不在**：目标项目无 `docs/agents/archive/index.jsonl` → 明说「该项目未建索引」，给入口（`vibe-sync` 归档时自动生成，或手动跑 `--build`），**不代跑**。
2. **跑检索**：`--check` 先确认索引没漂移（漂移则先报漂移，检索结果不可信）；再按意图跑检索。
3. **读原文**：拿到 `anchor`（`路径#L行号`）后，**只读那一段**并确认条目内容与用户问题对得上；对不上就说「索引命中但内容不符」，不硬凑答案。
4. **答**：给条目 ID、日期、状态、标题、锚点；若状态是 `needs-review`，明确说「该条尚未裁决现行与否」。

## 判据

| 用户问法 | 怎么答 |
|---|---|
| 「某条决策还有效吗」 | 查该条 `status`：`active` → 现行；`superseded` → 整条失效并给取代者；`needs-review` → **明确说无法判定**，再查 `superseded_by` 判断是否有局部取代 |
| 「这条被取代了吗」 | `--superseded` 命中只说明**有显式指针**；读 `note` 区分范围：局部 → 说「仅某子条款被取代，本体仍待裁决」；整体 → 状态为 `superseded` |
| 「为什么当初这么定」 | 命中决策条目，读其「背景 / 决策」段作答，引用条目 ID 与锚点 |
| 「那个问题修了吗」 | 查 `bug` 条目：`fixed` / `open` 直接答；`needs-review` 说明正文未写状态字段 |
| 「X 相关的都记过什么」 | 用 `--area` 或主题词检索，列前 N 条（默认 5），每条带 ID 与锚点 |

## 输出

不落盘，直接回话：

```text
档案检索：3 条命中
① DEC-074  2026-11-23  needs-review  tuhua
   tuhua 品牌主题切至 ThemeVault #001/#002，Ember 退出默认
   docs/agents/decision-log.md#L28
```

- 每条必须带 **ID + 锚点**，只给标题等于让用户自己找。
- 命中 0 条 → 回「未命中」并给两条改写建议（换关键词 / 换状态或领域过滤）。
- 命中但状态为 `needs-review` → 附一句「该条尚未裁决现行与否」。

## 失败处理

| 触发条件 | 一线修复 | 仍失败兜底 |
|---|---|---|
| 项目无 `docs/agents/` | 明说未初始化，指向 `vibe-init` | 用户坚持 → 拒绝，无档案可查 |
| 无索引文件 | 报「未建索引」+ 给重建入口（`vibe-sync`） | 用户要求现建 → 转 `vibe-sync`，本工作流只读不建 |
| `--check` 报漂移 | 报「索引与记录层漂移」+ 给重建入口，**不代跑** | 用户坚持 → 转 `vibe-sync` |
| 检索无命中 | 换词重试一次（换同义词 / 去日期词） | 仍无 → 报未命中，不猜 |
| 索引命中但正文内容与问题不符 | 如实说明不符 | 标「索引与内容可能不一致」并报 `--check` 结果 |

## 不做

- 不代写状态、不代裁决 `needs-review`、不改写历史正文。
- 不跑 `--build`（写入职责归 `vibe-sync`）。
- 不做语义质量判断（那是 `vibe-audit`）、不查档案健康度（那是 `vibe-check`）。
