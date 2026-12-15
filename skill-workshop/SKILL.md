---
name: skill-workshop
description: "创建、评审、优化、重构、校验并打包 Agent Skill——用更小的规则系统让一个技能完成它的任务。Use when 用户要新建、完善或审查一个 Skill。"
disable-model-invocation: true
metadata:
  author: ErgeAIA
  version: "2.9.1"
---

# skill-workshop

## 定位

**Agent Skill 全生命周期工作台**（轻量，不是治理系统）。

```text
Core Task 锚点 → 风险驱动分级 → 证据化 findings → 用更小的规则系统解决问题
```

**审计与优化是两件事**：AUDIT 回答「有没有问题」，默认低成本、只出报告；OPTIMIZE 回答「怎么让它真的变好」，必须先全量读懂运行时资产，再真正改文件并验证核心能力未丢。把优化做成「列问题 + 改几句措辞 + 加几条规则」即为失职。

**不可违背**：① 不破坏用户已有 skill 产物；② 遵守 Agent Skills 官方 frontmatter 约束；③ 机械问题交给 CLI，**语义质量不由正则判定**；④ 问题必须落到文件证据；⑤ 单一审计主流程，不建第二套并行流程；⑥ 任何新增规则必须写明解决哪个**实际失败**，答不出就不新增。

## 路由

| 用户意图 | 模式 | 进入 | 产出 |
| --- | --- | --- | --- |
| 创建 / 做一个 / 封装 skill | CREATE | `references/creation.md`（意图不清先过 Grill 闸）+ CLI `init` | SKILL.md + 最小目录 |
| 帮我看看 / 评审 / 审计 / 好不好 | AUDIT | **Fast（L0）**默认；疑点或显式深度 → **Deep（L1）**；读 `references/audit.md` | 六段短报告（Deep 附证据化 findings），**不改文件** |
| 优化 / 重构 / 改好 / 它为什么不好用 | **OPTIMIZE** | 读 `references/optimization.md`：**全量读运行时资产** → 八步流程 → 真改文件 | 改进后的技能 + Target Architecture + Before/After + 回归结论 |
| 校验 / 合规 / validate | VALIDATE | CLI `spec` + `validate`（`references/validation.md`） | PASS/FAIL（只判结构，不判语义质量） |
| 评测 / benchmark / 触发率 | Eval（条件） | **Eval（L2）**按需配合目标技能自测或外部评测链 | 实测结论 |
| 意图模糊 | — | 只澄清进哪个模式；进 CREATE 后设计不清才走 Grill 闸 | 路由决策 |

命中清晰信号即进入，不问工作流编号。**OPTIMIZE 不再沿用 AUDIT 的默认深度**。

## 核心约束

1. **按需加载与读取边界**：主文档只做路由与硬边界。**审计路径**禁止全量预读目标技能的全部 `references/` 与 `scripts/`；**优化路径相反**，必须先全量读完再动手（`references/optimization.md` §2）。
2. **规则生命周期与删除优先**：HARD / CONDITIONAL / HEURISTIC / EXPERIMENTAL / ARCHIVED（条件不成立 = N/A）；整改顺序为 **删除 > 合并 > 条件化 > 迁移 > 重写 > 新增**。
3. **废除硬凑与资产摊派**：无优点则省略；无职责耦合则「无需拆分」；不写固定收尾套话；checklist / scripts / eval / Gotchas 只有在解决真实失败时才存在，缺它们不是缺陷。
4. **纯净 Markdown 与分层分离**：不注入步骤级 `@` 标记、不建第二套 DSL；治理规则不注入被审计 Skill 运行时。
5. **证据与验证闭环**：结论落到 `file:line`，不确定标 `INFERRED / UNKNOWN`；写盘走 `plan-gate`（`init`/`package --write` 默认 dry-run）；交付前跑 `spec` + `validate`，FAIL 不得宣称通过。
6. **优化判据与依赖面**：不以行数增减衡量优化，发现错误优先按「正反例 > 核心原则 > 软建议 > Hard Rule」响应；删除前必扫下游依赖面，禁止静默砍断被引用接口（`references/optimization.md` §1、§2b）。

## CLI（运行时仅此四项）

```bash
python scripts/skill_cli.py validate <skill-dir>
python scripts/skill_cli.py spec <skill-dir>
python scripts/skill_cli.py init <skill-name> --path <parent> [--write]
python scripts/skill_cli.py package <skill-dir> [out-dir] [--write]
```

退出码：`0=PASS`，`1=FAIL`，`2=ERROR`；诊断写 stderr；PowerShell 用 `;` 串联。

## 构建路径（创建 / 优化）

1. 路由确认意图；评审路径止步于只读报告，除非用户明确授权写文件。
2. 创建读 `references/creation.md`（意图不清先走 Grill 闸）；优化读 `references/optimization.md` 按八步走。
3. 落盘前：`init` 先 dry-run；优化先出 Target Architecture 与逐项处置表，只动权威源、不碰运行态目录。
4. 落盘后：`spec` + `validate`；**再做能力回归**（至少一条正例 + 一条负例；结构性重构加对抗用例与裸奔验收）；需要时 `package --write`。
5. 升版：`metadata.version`、`CHANGELOG.md`、根 README 索引、**技能自身 README 头部版本声明**（四处对齐），按需同步宿主仓库索引；输出 Before/After 报告。

## 资源指引（按需读取）

| 文件 | 何时读 |
| --- | --- |
| `references/audit.md` | 统一审计与判断框架：Core Task、Fast/Deep/Eval、T/E/C、Evidence-First、生命周期、删除优先、P0/P1/P2、报告结构 |
| `references/creation.md` | 创建/脚手架、创建前 Grill 闸、纯净模板、description What+When 两段式写法（第三人称产出在前 + Use when 在后；边界归正文） |
| `references/optimization.md` | 优化模式：全量读取、运行机制建模、目标架构、资产处置、重写、回归、Description 语义评审、Before/After |
| `references/validation.md` | 格式 HARD、版本 SSOT、CLI/plan-gate、N/A 与安全 |

## Gotchas

- **validator 只判结构**：不统计触发词/引号词、不用正则判句式；`description` 斜杠与半角冒号为 advisory，未双引号、反斜杠与尖括号才是 HARD。不要为了过检查把自然语言改拧。
- **说不出来源的 blocker 一律降级**：只有「官方 spec」与「有解析/加载后果的约定」可 FAIL；`validate` 建议传显式路径。
- **优化 ≠ 加规则**：一次优化没删掉或合并掉任何东西时，先怀疑没读懂问题；不要把旧 W1–W7 流水线或巨型 checklist 套到新报告上。
- **评审 ≠ 重构指令**：执行重构须用户授权；用户已提供完整重构指令时按指令 + 本技能闸门执行。

## 非目标

- 通用代码/应用项目审查、Agent 框架开发、修改运行态目录（`~/.agents/skills` 等）
- 评审路径未授权写文件、引入 `@` DSL、用词法计数替代语义判断、为通过校验改拧自然描述

## 验证闭环

- 交付前：`spec` + `validate` PASS；优化模式加跑 `python scripts/tests/test_validator.py` 全绿 + 真实正负例回归。
- 本技能自身：版本四处对齐 + 用户验证后方可宣称完成。
