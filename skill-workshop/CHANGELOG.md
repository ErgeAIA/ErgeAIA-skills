# 更新日志

skill-workshop 所有值得注意的变更都记录在此文件中。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
并且本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

> 早期（v1.21.0 之前）的详细变更历史见 `git` 提交记录；本文件仅保留近期若干版本的精简记录。

## [2.9.1] - 2026-12-13 · 校验器固化五项高信噪比卫生巡检

### 新增

- `scripts/_impl/quick_validate.py` 新增 5 项项目级非阻塞 warning 巡检（从 `ErgeAIA-skills` 12 技能全量第一性审查共性债务中沉淀，不破坏官方 spec 退出码）：
  1. **本机绝对路径检测**：扫描 `SKILL.md`、`README*.md`、`references/**/*.md` 中的个人盘符/家目录路径（如 `D:\Workspace`、`C:\Users\xxx`、`/Users/xxx`），豁免通用系统路径（如 `C:\Windows\Fonts`）与占位路径；
  2. **已退役 v1 `@` 标记检测**：扫描 `SKILL.md` 正文（跳过代码块）中的 `@工作流:`、`@步骤`、`@动作:` 及旧版 HTML 注释元标签；
  3. **`references/` 独立 `version:` 检测**：提示保持 `SKILL.md` + `CHANGELOG.md` 为单一版本真源，豁免 `references/toolset/` 上游版本快照锚；
  4. **POSIX 行内环境变量前缀检测**：扫描文档代码块中在 Windows PowerShell 会报错的 `PYTHONIOENCODING=... python` 类前缀；
  5. **跨文件相对资产死链检测**：扫描 `references/**/*.md` 正文中引用的 `references/`、`scripts/`、`templates/`、`examples/`、`assets/` 相对路径是否存在。

### 测试

- `scripts/tests/test_validator.py` 新增 `HygieneProjectWarningsContract`（5 项正反例回归测试，总计 33 项全绿）。

## [2.9.0] - 2026-12-12 · 第一性原理瘦身、文档收敛与校验器加固

### 变更

- **文档体系收敛（4 份正交 references + 精简主文档）**：将高度重叠的 `references/core-method.md` 与 `references/review.md` 合并去重为单一 `references/audit.md`（9.7 KB，较原两份合计 18.9 KB 缩减 49%）；压缩 `SKILL.md` 至 88 行 / 6.8 KB（较 v2.8.0 146 行 / 11.5 KB 缩减 41%），全套同步 `README.md` 与 `references/optimization.md` 引用。

### 修复

- `scripts/_impl/spec_check.py`：`FM_KEY_RE` 由 `^(\w+):` 修正为 `^([A-Za-z0-9_-]+):`，消除带连字符顶层字段（如非法键 `foo-bar` 或合法键 `allowed-tools` / `disable-model-invocation`）的检测盲区，并在 `NEXT_KEY_CANDIDATES` 补齐 `disable-model-invocation`。
- `scripts/_impl/utils.py`：`parse_simple_yaml` 新增基础 YAML 标量类型（`bool` / `int` / `float` / `null`）识别，使无 PyYAML 环境下 `metadata` string→string 官方 HARD 判据依然生效。
- `scripts/_impl/quick_validate.py`：移除每次运行必输出的 `Semantic markup classification` 噪音警告与过时的无 PyYAML 类型失效警告。
- `scripts/_impl/package_skill.py`：移除过时的 `@动作` 语义标记 preflight 提示。
- `SKILL.md` / `references/validation.md` / `references/optimization.md`：统一版本对齐口径为「四处」（消除主文档与验证规范内「三处 vs 四处」自相矛盾），并清理开源技能中对私仓、闭源技能与特定宿主内部插件的硬编码引用。

### 测试

- `scripts/tests/test_validator.py`：扩充并精简至 28 项——新增无 PyYAML 下 `metadata` 裸 `bool`/`int`/`null` 阻断、`spec` 非法/合法连字符顶层键检查及合规技能零噪音警告断言；移除已退役归档规则的 4 条旧 advisory 用例。

### 移除

- 删除 `skill-workshop/docs/archive/` 目录（75 文件 / ~523 KB，原占技能包分发体积 69.2%），历史资产改由 git 历史保留；如需恢复可执行 `git checkout e84ae15 -- skill-workshop/docs/archive`。同步清理 `SKILL.md`、`README.md`、`references/{core-method,review,validation}.md`、`scripts/skill_cli.py` 中 12 处对 `docs/archive/` 的引用。
- `scripts/_impl/quick_validate.py`：移除 4 组已退役 v1 归档规则与伪配置函数（`is_builder_class_skill` / `validate_semantic_markup`、`validate_example_input_templates` + `validate_project_doc_frontmatter`、`validate_workflow_identification_pattern` + `count_workflow_headers`、`_load_profiles`），脚本由 1,504 行压减至 1,149 行，消除 `vibe-buddy` 等技能上的归档体系误报。

## [2.8.0] - 2026-10-23 · description 模型定为 What+When 两段式，Boundary 移出 frontmatter

> 来源：用户指出"三段式（含 Not for 的 Job+Trigger+Boundary）已经不是社区推荐的"，且 v2.6.0 已改过一次顺序，新技能（miti v1.0.0）仍写出三段式 description，要求找出机制根因并修正。2026-10-23 重新联网核对：① Anthropic 官方 best-practices（页面 2026-09-26 更新）"Writing effective descriptions" 原文仍为 "include both what the Skill does and when to use it"，三个官方正例（PDF / Excel / Git Commit）全部只有两段、无一条 Not for；② 社区总结（agentconn.com，2026-10-07，基于官方文档与 superpowers / mattpocock 等头部仓库）Rule 5 明确：边界写正文 "When NOT to Use" 节，不进 frontmatter。

### 机制根因（为什么 v2.6.0 改过后新技能仍犯）

v2.6.0 只改了顺序与正文口径（"边界默认不加"），但**模型名、章节标题、init 骨架、§10 评审模型、资源表、Fast 清单仍挂着 Boundary**：新技能 init 后第一眼看到的骨架 TODO 示例本身就是三段（还示范了"Not for: 通用文件管理"这种凑数边界）；创建与评审时看到的模型名也是三段。正文说两段、门面说三段，照门面写必然出错。

### 变更

- `scripts/_impl/init_skill.py`：骨架 TODO 示例改为两段式（第三人称动词开头 + `Use when`），删除示范的 Not for；正文「何时使用」节的 Not for 行保留（边界归宿）。
- `references/creation.md`：章节标题改为「description 写法（What + When 两段式）」；统一模型明确只有两段；边界条款改为「边界不进 description（官方与社区共识）+ **极窄例外**三条」（具体相邻技能 + 真实误触发用例 + When 句改写无效，且须在评审/优化报告中附证据）；Grill 维度表「边界」改为正文 Not for 节。
- `references/optimization.md`：§10 模型由 `Job + Trigger + Boundary` 改为 `What + When` 两段式；第 8 问改为检查 Not for 是否违规进入 description（须三条证据，否则 REWRITE）；§11 Trigger Quality 表 Boundary 行改为以正文 Not for 节判分工。
- `references/review.md`：T 轴与 Fast 清单第 2 条去除"边界"常规项，改为两段式检查 + 正文 Not for 是否到位；定级段明确边界归宿与极窄例外。
- `SKILL.md`：资源指引表同步为 What+When 两段式。
- validator **不新增任何语义判据**（v2.3.0 起 CLI 只判结构的契约不变）；`Not for:` 半角冒号豁免保留（极窄例外仍需要）。

### 测试

- `scripts/tests/test_validator.py`：新增 `InitSkeletonTwoPartContract` 三个用例，锁住骨架 frontmatter 无 Not for、含 `Use when`、正文 Not for 行保留；夹具 DESC_A 由旧 Trigger 在前端式改为 What 在前两段式。全量 28 项通过。

### 边界

- 本次只改规范文本与骨架，**不追溯重写存量技能**；存量技能在后续 OPTIMIZE 时按新模型处理（miti v1.0.0 已锁定，待用户另行安排）。

## [2.7.0] - 2026-10-10 · 顶层字段白名单豁免 disable-model-invocation（Claude Code 字段）

> 来源：用户参照 mattpocock/skills 的 `user-invoked / model-invoked` 两分法，要求技能调用方式「按参考仓库的」写法（顶层 `disable-model-invocation: true`），并明确要求**核实社区规范**、不以本仓现状为准。
>
> 核实结论：该字段**不在 Agent Skills 通用规范内**（agentskills 规范的 frontmatter 字段只有 `name` / `description` / `license` / `compatibility` / `metadata` / `allowed-tools`），它是 **Claude Code 的字段**：顶层布尔，`true` = 仅用户可触发；注意 `user-invocable: false` 是**反方向**的限制（仅模型可触发），不是 manual-only。mattpocock/skills 等社区技能即用此写法；WorkBuddy 亦支持（内置 `ardot/design-router`、`tencent-docx/tdoc-orchestrator` 在顶层使用）。本仓白名单此前只认 6 个官方字段，会把它报成 Unexpected key。

### 变更

- `_impl/quick_validate.py`：`PROJECT_PROPERTIES` 增加 `disable-model-invocation`（与既有的项目级扩展字段 `version` 同列），顶层不再报 Unexpected key。
- `_impl/spec_check.py`：`ALLOWED_ROOT_KEYS` 纳入该字段；`EXPECTED_KEY_ORDER` 把它置于 `description` 之后（对齐社区示例），避免字段顺序 advisory。
- `references/validation.md` §5：白名单补入 `disable-model-invocation`，并写明它是 **Claude Code 字段**（非 Agent Skills 通用规范）、社区通行，且**不得写进 `metadata`**——`metadata` 是 string→string 映射，且 WorkBuddy 不解析其中特定 key，写在那里不生效；原「本仓 `disable-model-invocation` 须写作 `"true"`」一句随字段迁移删除。

### 测试

- 新增 `TopLevelInvocationFlag` 两个用例：① 顶层该字段须被接受（validate rc=0 且无 Unexpected key）；② 真正未知的顶层字段（`foo`）仍须报 warning——锁住「放宽不得过头」。全量 25 项通过。

### 说明（严重度如实标注）

- 该字段在本仓此前是 **warning 而非 FAIL**（实测负例 `foo: bar` 亦 rc=0），故本次属「消除噪音 + 让文档与实现一致」，**非阻塞性修复**，不得表述为「修复了会导致失败的缺陷」。

## [2.6.0] - 2026-10-08 · description 规则更新（Job→Trigger 顺序 + 创建/优化流程默认必检）

> 来源：用户指出"每次创建新技能和优化技能时，description 总是漏掉，要我显式指令"，并明确"三段式（Trigger+Job+Boundary）过时了，应该目标驱动，skill-workshop 的规范可能没更新"。联网核对 Anthropic 官方 best-practices 原文后确认两点：① 官方三个示例（PDF / Excel / Git Commit）一律「**动词产出在前 + `Use when` 触发在后**」（Job→Trigger），本仓 §137 的 `Trigger + Job + Boundary` **顺序相反**，属规范漂移；② 官方硬要求**第三人称**，本仓未写。

### 变更

- `creation.md` §9「创建时只定义三件事」：第 1 条改为「**职责 + description**」，并新增「description 默认必写」——职责定完不写 description 视为任务未完成。此前只写"必填 frontmatter"、未点名 description，是**创建时漏项的直接原因**。
- `creation.md` §137：模型由 `Trigger + Job + Boundary` 改为 **`Job + Trigger + Boundary`**；附官方 PDF 示例，以及同一例从「当…时，提供…」到「提供… Use when…」的目标驱动改写。要点补「**必须第三人称**」（附官方 Good/Avoid 对照）与「不要用开发者视角的功能罗列」。
- `optimization.md` §2：八步流程的 **Validate 步挂上 §10 Description 语义评审**，并加"默认必检"硬约束。此前 §10 是**流程外**的独立章节、八步里完全没有，是**优化时漏项的原因**。
- `review.md` Fast 清单第 2 条：补「第三人称 + Job 在前 + 默认必检，不等用户提」；Description 定级补「非第三人称 / Trigger 在前 / 开发者视角罗列」三种语义问题。

### 修复

- **规范漂移**：`creation.md` 的 description 模型与官方顺序相反（本仓 Trigger 在前、官方 Job 在前），已按官方原文纠正。
- 漏项机制：创建与优化两条流程均未把 description 设为默认必检（一个没点名、一个不在流程内），已分别在流程内固化。
- **版本同步遗漏**：升 2.6.0 时漏改根 `README.md` 与 `README.en.md` 的技能索引版本（仍为 v2.5.1），致 `sync_skills_browser.py` 报 ALIGNMENT WARNING（`SKILL(2.6.0) != README(2.5.1)`）；已同步为 v2.6.0。**根因**：本技能 §5「升版：`metadata.version`、`CHANGELOG.md`、根 README」自己列了这一步，但流程里没有强制检查点——与本次修的两个漏项（创建没点名 description、优化没把 description 放进八步）**同型**：规范写了、流程没强制。
  - **2026-10-09 复查补充**：全库 README 一致性扫描发现**同一问题的第二处遗漏**——本技能自身 `README.md` 头部版本仍是 **v2.4.0**（根索引改对了、技能 README 没改），已同步为 v2.6.0。**说明「三处对齐」实际是四处**（SKILL / CHANGELOG / 根 README / 技能自身 README），§5 只列了三处——**§5 与 README 第 71 行已同步改为「四处」**。

## [2.5.1] - 2026-10-02 · 窄幅吸收技能审查方法论 5 缺口（内容判据/依赖面/修复阶梯/对抗用例/裸奔验收）

> 来源：用户从 6 份真实大手术 plan 提炼的技能审查优化方法论（Skills-Depot 本层 `skill-review-optimization-methodology.md`）对 workshop 现有流程做第一性对比，识别 5 个实战缺口（其中依赖面缺口由 weitou v2.0 手术实证：下游 weitoutiao 正按阶段编号调用、原流程砍流水线即 P0 回归）。按「方法论全文留本层、workshop 只吸收最小判据」裁决窄幅整合，不新增流程层。

- `references/review.md`：E 轴追加**内容创作类条件判据**（追问克制/压缩还是注水/断言归属/人格耦合四问）——沿用 Safety/Contract 的条件轴先例，不扩轴系。
- `references/optimization.md`：§1 补**修复响应阶梯**（正例/反例 > 核心原则 > 软性建议 > Hard Rule）；新增 §2b **依赖面扫描**（Inventory 后、Decide 前全仓搜下游对阶段编号/指标名/meta 槽位的引用，禁止静默砍断）；§9 回归补**对抗性用例**与**裸奔验收**两个条件项（结构性重构后触发）。
- `SKILL.md`：核心约束 14 补修复阶梯指针、新增 15 依赖面先于删除；Gotchas 补结构性重构回归两项。
- 方法论 9 维度/12 动作/22 反模式等全量内容不入库（守宪法 ⑤ 单一审计主流程与 13 反治理膨胀）。

## [2.5.0] - 2026-09-26 · 创建路径补 Grill 闸（意图不清先对齐需求）

- `references/creation.md` 新增「创建前 Grill 闸」：条件触发、不强制；内化决策树/前沿/逐轮问/事实与决定分工；不设配额；产物可选。
- 方法自持，不依赖外部技能。
- `SKILL.md` 构建路径步骤 2、资源指引表同步。

## [2.4.0] - 2026-09-22 · 判据反向审计：悬空 HARD 降级，官方契约转交被检技能修复

> 承接 v2.3.0 记下的残余（DEC-016）：`validate` 还有两族判据疑似「启发式冒充 HARD」。本轮只做一件事——给每条 HARD 找来源，找不到来源的降级，来源是官方契约的留着并去修真正的缺陷。
> **审查留痕【SFA】** 本质 = 让闸门严重度与证据强度对齐；**杠杆** = ① 判据来源分级（官方 / 有后果的仓约定 / 纯风格 / 归档作者体系）② 严重度只按来源给 ③ 环境降级必须说出来；**目标** = 技能作者不必为「运行时文档从未要求过的格式」改文件，而真正的加载风险（YAML 类型、版本 SSOT、断链）仍被拦。

### 变更（校验机制）

- **R1 路由矩阵联锁 → advisory**（`validate_workflow_identification_pattern()`）。证据：判据 key 在 `### @步骤N: …强规则摘要` 这种写法上，而本技能 `references/creation.md:130` 明令「不在新建流程中注入 `@工作流` / `@步骤N` / `@动作` 等步骤级标记」——按自家规范写的技能一旦使用决策矩阵就永远 FAIL；判据出处 `docs/archive/references/authoring/versioning-and-validation.md:96`、`business-to-workflow-mapping.md:89` 原文是「**若**采用矩阵+强规则，则二者须成套」的条件建议，且 `docs/archive/` 已不属 v2 运行时；全仓 `SKILL.md` + `references/` 对「决策矩阵 / 强规则」零提及，却挂着 `incident-backed` 标签且无事故登记。处置：降为建议，函数返回改为纯建议列表，「强规则」判定放宽为标题含该词（不再要求 `@` 写法）。
- **R2 示例模板族 → advisory，版本纪律仍 HARD**（`validate_example_input_templates()`）。命名 `input-template-<slug>.md`、固定三章节、「不负责工作流路由」声明、`examples/index.md` 速查表出自 `docs/archive/references/authoring/progressive-disclosure-patterns.md:98`，原文措辞即「结构建议至少包含」——建议被实现成 blocker，降级。但同一函数里的 frontmatter 完整性、版本 SSOT、版本历史位置/条数是本仓有真实后果的约定（AIVault/GitHub 读 frontmatter），**不做无差别降级**：拆成 `blocking` / `notes` 两桶，`notes` 走 `append_warning`。
- **R3 `metadata` 值必须为 string 保留 HARD**：判据来自官方规范（`docs/archive/references/specs/spec.md:153` *"A map from string keys to string values"*、`validate.md:68`），属官方契约而非本仓品味。缺陷在被检技能侧：`erge-private` 的 memory-restore / tech-stack-advisor / vault-keeper 三处 `disable-model-invocation: true` 写成裸布尔，已改为 `"true"`（vault-keeper `CHANGELOG.md` v2.5.1 早已把此项列为「待确认」，本轮收口）；memory-restore 另删去 description 末尾「disable-model-invocation，需用户主动发起」——description 面向检索，不复述实现开关。
- **新发现：解释器无 PyYAML 时类型判据静默失效**。`utils.py` 在 `import yaml` 失败时退到 `parse_simple_yaml`，该解析器把所有标量当字符串，于是裸 `true` 在 `uv run --no-project python`（实测该环境无 PyYAML）下被判 PASS，而系统 Python（PyYAML 6.0.3）判 FAIL。现 `validate` 在降级路径显式输出「PyYAML 不可用…值类型判据本轮未生效」，并写进 `validation.md`——**假 PASS 比 FAIL 危险**。
- `validation.md` 新增「判据来源与严重度」四级表与降级说明；HARD 第 5 条补 `metadata` string→string 约束；`SKILL.md` Gotchas 增一条「说不出来源的 blocker 一律降级」。

### 双向钢人（议题：R1/R2 降级 vs 直接删除判据）

- **FOR 降级保留**：`ErgeAIA-skills/AGENTS.md:56`「架构偏好」仍推荐矩阵 + 强规则写法与 `@` 标记，删函数会让主动采用该写法的技能失去唯一反馈；advisory 不改退出码，成本仅是几行提示。
- **AGAINST（最强形态）**：归档体系本应整体退役，留 advisory 仍是维护负担；且 v2.3.0 刚证明「只要计数可见，作者就会为消掉它而改文本」——该机理对 `RECOMMENDED` 提示同样成立，留着提示就会长出为消提示而写的空章节，这正是本轮反对的「无来源判据」的温和版。更彻底的做法是删判据、把写法留在归档文档里。
- **取舍**：先降级并解除耦合（不再要求 `@` 标记、措辞显式写「v2 不强制」、退出码不受影响，且有测试锁住「降级不得变成 FAIL」）；若下一轮出现「为消提示而补空章节」的实证，即按 AGAINST 删除。**成立条件** = advisory 永远不进 `PROFILES` 的 FAIL 集合；一旦 strict 档收编它们，本取舍作废需重审。

### 对抗式审查（发现并修复）

- ① 调用点仍按二元组解包新返回值 → `main()` 改三元组、`notes` 走 `append_warning`；② 无 `examples/` 目录的早期返回路径漏第三值（会让整个 `validate` 崩）→ 补齐；③ 注释初稿写「运行时文档从未声明过它们」是未核对的归因，实际 `AGENTS.md:56` 仍列为架构偏好 → 改为引行号的准确表述；④ 测试与文案耦合（断言 `"缺示例章节"`）→ 改稳定子串，并新增「降级后建议仍须可见」断言，防止判据被悄悄删成无反馈。

### 实测

- `python scripts/tests/test_validator.py` → **Ran 23 tests, OK**，两个解释器各跑一遍（`uv run --no-project` 无 PyYAML 走降级分支；系统 Python 有 PyYAML 走 HARD 分支）。
- 全仓 41 技能：`spec` **41/41 PASS**；`validate` PASS 由 31/41 → **36/41**。隔离实测（同一批技能文件、同一解释器，只换判据版本）：旧判据 7 FAIL / 新判据 5 FAIL，转绿的正是 fuzheng、paizi（都栽在 R1 矩阵↔强规则 interlock 上）；另 3 项（memory-restore、tech-stack-advisor、vault-keeper）由 metadata 修复转绿。余 5 项是既有真缺陷——changelog-manager、market-researcher 版本漂移，weitou、zhen、zhile 断链。
- 三处 `disable-model-invocation` 修复后各自 `validate` rc=0；另用 PyYAML 直解全仓 `SKILL.md` frontmatter 复核：非 string 的 metadata 值 **0 处**。

## [2.3.0] - 2026-09-22 · Optimize 独立工作模式 + description 语义化（废除词法评分）

> 审查留痕 —— **【SFA】** 本质 = 把「会审计」升级为「会优化」；**杠杆** = ① Optimize 与 Audit 深度分离（前者必须全量读运行时资产并真正改文件）② validator 只判结构、语义交评审 ③ 自身回归测试锁住这条边界；**目标** = 简单技能更快结束、复杂技能被真正理解、有问题的技能被真正改掉，且 workshop 自身不长成更复杂的治理系统。
> **双向钢人（FOR/AGAINST）** —— 议题「是否删除 description 词法判据（意图词表 / 触发词计数 / 引号词阈值 / Pushy 句式正则）」：**FOR** = 实测反向：`%TEMP%/sw-audit` 三夹具中，规范推荐句式 A 被判「核心意图关键词偏少（建议 ≥2）」、裸词表 B 拿到「11 个触发词、5 个核心意图关键词」的合规高分、自然中文 C（讲 Markdown 转公众号 HTML）被判 **硬 FAIL**「找到 0 个，需 ≥1」——判据与目标（路由准确）背离，且直接激励作者往 description 里塞词；**AGAINST（最强形态）** = 删掉后 `npx skills add` 分发场景再无自动把关，「Helps with PDFs.」式描述将无人拦，且 v2.2.0 正是为解决词表化才加的引号阈值，删除等于承认上一版方向错误并让那轮全仓 description 改写运动失去依据。**取舍** = 反方第一点成立但兜底方式选错：能拦「空/超长/多行/占位符」的结构检查保留，「差到无人会用」属语义判断，改由 AUDIT/OPTIMIZE 的 Description 语义评审 + Trigger Quality 用例（正/负/相邻误触发）承担；反方第二点成立，v2.2.0 的引号阈值确属错方向，本轮一并删除并记录，不做沉默覆盖。**关键变量** = 「validator 输出是否含可被优化的计数」；只要计数可见，模型就会为把数字变大而改写文本，因此选择彻底删除而非降级为 INFO。**成立条件** = 若未来出现「无人评审即可分发」的自动化通道，需重估是否补回结构化的最低信息要求（例如强制含一句场景描述）。
> **对抗式审查（发现并修复）** = ① `spec_check` 把「字段顺序」当 FAIL，而官方缓存 spec 通篇无顺序条款、本仓文档只写「建议顺序」→ 伪官方 HARD，降为 advisory；② 斜杠与半角冒号在双引号内无解析风险，却与真实风险项（未引号、反斜杠）同为硬错，会逼作者把「GitHub Actions: 部署」这类正常文本改拧 → 降 advisory，并规定「结构不合法时不再叠加风格建议」以免噪音；③ `validate` 与 `spec` 各有一份 description 解析路径，降级只做一处会出现两命令结论打架 → 两文件同步改并加断言；④ 「禁止默认全量预读」与 Optimize 的「必须全量读」直接冲突 → 在 `core-method.md`、`review.md` 两处同时限定该禁令只约束审计；⑤ 反向激励风险（本技能最容易犯）：为证明升级有效而膨胀新文档 → `optimization.md` 限 169 行、只引用 `core-method.md` 判据不复制、CLI 不新增子命令。
> **三轮 Review 发现并修复（第 2 轮由独立审查代理给出，每条先复现再修）** = ⑥ **P0** `SKILL.md` 核心约束 1 仍无条件禁止全量预加载，而 OPTIMIZE 要求全量读——主文档优先级最高，等于让 agent 继续重复 2.2.0 的失效（复现于 SKILL.md:57）→ 改为「审计路径禁止、优化路径必须」。⑦ **P1** 未加引号且含 `: ` 的 description（正是文档宣称的 HARD 用例）触发 YAML 解析失败时，`main()` 以三元组解包二元组 → `ValueError` 崩溃（quick_validate.py:1159/1164）→ 补全返回值，并把修复建议写进 `message`（非 `--json` 路径只渲染 message，只塞 findings 等于没报）。⑧ **P1** 超 1024 字符时其余结构检查被 `else` 短路跳过 → 改并列检查。⑨ **P1** 同一条 description 在 `spec` 与 `validate` 结论不同（PASS vs FAIL）——判明是分工而非缺陷：`spec` 只对官方契约负责，项目级 YAML 稳健性归 `validate`；已在 `validation.md` 写清并规定交付以 `validate` 为准。⑩ **P1** `creation.md` 模板用尖括号占位符，而尖括号本身是硬约束，自家模板自检即失败 → 改方括号。⑪ **P1** 测试在 cp936 控制台下与乱码比较，`assertNotIn` 类断言「因为读不到而通过」→ 子进程固定 `PYTHONIOENCODING=utf-8`，并补「反斜杠必须读得到」的正向对照与崩溃回归。⑫ **P1 多重权威**：新文档把 `core-method.md` 已有判据另写一份且漂移（Core Task 五项 vs 六项、四元组 vs 五元组、`CONDITIONALIZE` vs `CONDITIONAL`、把 OPTIMIZE 列成第四级深度）→ 处置标记与证据格式统一收归 `core-method.md`（五元组补 `Confidence`、枚举补 `REWRITE`），另两处改为引用；OPTIMIZE 移出深度表并说明它不是深度层级。⑬ **P2 反身膨胀**：SKILL.md 137→155 行且与 `review.md` 的 Fast 清单逐条重复 → 删重复段回压；`optimization.md` 一度写死「10 节不多不少」与用例配额（≥3/≥3/≥2），正是本轮刚删掉的「计数即质量」激励 → 改为默认骨架 + 按复杂度定，不设配额。

### 新增

- **`references/optimization.md`（169 行，唯一新增文档）**：Optimize 模式权威方法论——与 Audit 的职责分界表、核心原则（「优化是用更小的规则系统让原任务完成得更好」）、八步流程（Understand→Inventory→Model→Diagnose→Decide→Rewrite→Validate→Regression）、运行机制建模、只报影响结果的证据（Claim/Evidence/Impact/Action/Confidence + CONFIRMED/INFERRED/UNKNOWN）、规则膨胀与 HARD 七问、目标架构 + 逐项处置（KEEP/MERGE/MOVE/CONDITIONAL/ARCHIVE/DELETE/REWRITE/ADD，各写 why+evidence+user impact）、拆分四独立判据、钢人适用与禁用清单、重写纪律、能力回归、**Description 语义评审 10 问**、**Trigger Quality 四维**、Before/After 八项、10 节最终报告、本模式七种失效模式。
- **`scripts/tests/test_validator.py`（18 用例，`unittest`，零第三方依赖）**：本仓库首个自身测试。锁住结构契约（存在/非空/单行/≤1024/占位符/反斜杠/未引号）与「不判语义」契约（A/B/C 三种风格结构判定一致、输出不得再出现触发词与意图词计数、`INTENT_KEYWORDS` 必须已删除、顺序不阻塞、缺 scripts/eval/Gotchas 不得记缺陷），覆盖 9 类技能原型（简单、单职责、多职责、script-heavy、reference-heavy、仅 SKILL.md、极短描述、长而高质量、关键词堆砌）。

### 删除（校验机制）

- `INTENT_KEYWORDS` 40 词意图动词表、`core_intent_count`（≥1 硬错 / ≥2 软建议）、`trigger_count`、`quoted_tokens`/`quoted_unique`（>4 软建议、≥8 硬 FAIL）、`pushy_patterns` 11 条句式正则，以及 PASS 文案里的「N 个触发词、N 个核心意图关键词」计数展示。`validate_description_format()` 收敛为纯结构校验（severity 由 `warning` 改 `info`，合规时不再刷屏）。

### 变更

- **四模式分离**：`CREATE / AUDIT / OPTIMIZE / VALIDATE` 职责划清，SKILL.md 路由表把「优化 / 重构 / 改好 / 审查后帮我改 / 为什么不好用」显式送入 Optimization Review（Deep 判断纪律 + 全量读取 + 实际改文件 + 回归），**不再沿用审计的默认深度**；VALIDATE 明确「只判结构，不得冒充语义质量评估」。
- `validate_description_symbols()` 返回 `(硬问题, 风格建议)`：双引号与反斜杠留 HARD（YAML 真实解析风险），斜杠与半角冒号降为 advisory；结构不合法时不叠加风格建议。
- `spec_check.py`：字段顺序由 FAIL 降 advisory（输出以 `~ ` 开头，`--json` 增 `advisories` 字段）；尖括号判据标注为本仓约定，不再冒充官方规范。
- 文档同步：`core-method.md` 路由与深度表加 OPTIMIZE 行、把「禁止默认全量预读」限定为只约束审计；`review.md` 加「Optimize 不是第四深度」的指界说明、P0/P1/P2 按「核心任务失效 / 明显影响质量成本 / 文档小问题」重定义并禁止风格问题挤占报告位、新增 description 与触发质量定级口径；`creation.md` description 写法改为 `Trigger + Job + Boundary` 模型（不再要求同义动词全列、命令名全列、引号关键词，不再设 3-4 个配额）；`validation.md` 更新 CLI 判据范围与「改 validator 必带用例」；README 修 **v2.1.0 → v2.3.0 版本漂移**（README 与 SKILL/CHANGELOG 此前不一致）并改写为四模式说明。
- 自身 description 与门面按用户定稿改为「Agent Skill 全生命周期工作台：用于创建、评审、优化、重构、校验和打包 Skill，从明确任务与边界，到调整结构、规则与实现，再到验证结果，形成完整闭环…」——补回此前遗漏的**打包**环节与生命周期闭环叙事，`Not for` 收敛为「通用代码或应用项目开发与审查」；同步 `SKILL.md` 定位行、技能 README 与根 `README.md` / `README.en.md` 索引行的同名表述。AUDIT/OPTIMIZE 的深度差别仍由 `SKILL.md` 路由表承担（主文档每次加载，不必挤进 description）。

### 实测

- `python scripts/tests/test_validator.py` → **Ran 18 tests, OK**（默认控制台编码下同样通过；含崩溃回归与正向对照各 1 条）。
- 自身 `validate` → `Skill is valid!`，`spec` → PASS；`SKILL.md` 143 行（回到自家 120–150 行目标内）。
- Before/After 五技能（`skill-workshop`、`changelog-manager`、`moxian`、`zuiti`、`huiyi`）：五者的 `Description format: …（N 个触发词，M 个核心意图关键词）` 输出（Before 分别 31/6、29/2、22/5、20/1、**54/3**）After 全部消失，真实缺陷（版本 SSOT 漂移）仍被拦下。
- 全仓回归：两子库 **41 个技能**全量跑 `validate` + `spec` → 无崩溃、`spec` 41/41 PASS、`validate` 10 个 FAIL **无一与 description 相关**（版本漂移、`disable-model-invocation` 类型、坏链、缺 `trigger-when`、路由矩阵头），确认既未误放也未误杀。
- 三夹具复现（`%TEMP%/sw-audit/`）：规范推荐句式、裸词表、无意图动词的自然中文——改前三者分别得到「偏少（建议 ≥2）」/「11 个触发词、5 个核心意图关键词」合规 / **硬 FAIL**；改后三者结构判定一致且无任何计数输出。

## [2.2.0] - 2026-09-21 · description 校验修复（反堆砌 + 符号硬检查 + 规范去悬空）

### 修正（校验机制，有行为变化）

- **删掉反向激励**：`validate_description_format()` 原有软建议「触发词偏少（建议 ≥3）」——该建议把"多堆触发词"当优点，是各技能 description 词表化的机制成因（实证：zuiti 24 组、skill-workshop 自身 10 组仍能通过自家 validate）。现删除。
- **补反堆砌判据**（对齐 spec.md §核心触发词 vs 变体清单）：引号内触发词 `>4` → 软建议「疑堆砌或同义变体罗列」；`>=8` → 硬 FAIL「疑似裸词表」。规范口径：核心触发词嵌入句中、3-4 个以内。
- **新增符号硬检查** `validate_description_symbols()`：未双引号包裹 / 含反斜杠 / 含斜杠 / 含半角冒号（规格标记 `Not for:` 除外）→ 硬 FAIL。此前 `validate` 与 `spec` 两条命令**都不查符号**，是本仓长期无人把关的缺口。

### 文档（规范去悬空）

- `references/creation.md §description 写法` 内联三条反模式（同义变体罗列 >3 / 评测查询词逐条塞入 / 裸词表）与符号硬约束；`validate_description_format()` docstring 的真源路径从已不存在的 `references/specs/spec.md` 改为活文档 `references/creation.md`，并标注完整 spec 存档位置。

### 实测

- 正例：skill-workshop（282 字符 / 6 意图词）、zuiti（已补意图词）→ `Spec checks: passed`，且不再出现「触发词偏少」。
- 反例：斜杠 + 半角冒号 + 8 个引号触发词 → 3 条同时命中；未加引号 → 命中；8 个引号触发词 → 裸词表 FAIL；含反斜杠 → YAML 头解析失败即被拦。

## [2.1.0] - 2026-09-19 · 审计方法论整合（判断框架并入，非第二流程）

### 新增（判断框架，并入现有流程）
- **Core Task Definition** 锚点：审计先写「当用户__时，Skill 负责__」+ Input/Output/Non-Goals/Dependencies/Success。
- 五问 + 六类核心问题（职责漂移/规则膨胀/重复冲突/模板化/多重权威/无证据规则）。
- Evidence-First：`Claim → Evidence → Impact → Recommendation`；规则证据测试。
- 规则生命周期补 **EXPERIMENTAL**；删除优先阶梯 + HARD 防火墙（真实失败证据门槛）。
- 结构性膨胀五类（含**治理膨胀**）；Runtime vs Governance 分离。
- 评审分层对外命名 **Fast / Deep / Eval**（≡ L0/L1/L2）；风险表 P0/P1/P2；Deep 扩展字段（Rule/File Disposition 等）。

### 变更
- `core-method.md` / `review.md` / `SKILL.md` / `validation.md`：吸收通用审计方法论为**唯一主流程的底层判断逻辑**；不新增并行审计流、不恢复默认 W1–W7 门禁、不引入 `@` DSL。
- CLI 仍仅 validate/spec/init/package；reconcile/family-diff/selfheal/eval 保持归档条件诊断。

### 保留
- v2 轻量哲学：短报告默认、优点 0–N、无强制拆分、证据预算、禁止默认全量预读。

### 验证
- 对本技能跑 `spec` + `validate`；Before/After 与整合说明见 `docs/integration-2026-09-19.md`。

## [2.0.1] - 2026-09-18

### 修复（v2 发布前 L0/L1 自审）

- L0 产出口径统一：`core-method.md` 与 `review.md`/`SKILL.md` 默认均为六段短报告
- 创建模板去掉尖括号路径占位，避免链接机检误报
- `_gate.py` checkpoint 说明不再指向已删除的 SKILL 旧 §2
- description 收敛（保留触发词与 Not for 边界）

### 变更（v2 轻量工作站，相对 v1.25.0）

- 设计哲学：从「过度治理系统」回到「轻量技能工作站」——最低成本发现致命缺陷；审查深度 L0 默认 / L1 疑点展开 / L2 条件评测
- 规则分级：HARD / CONDITIONAL / HEURISTIC；脚本、评测集、家族差分等改为条件触发或归档诊断
- 版本契约：SSOT = `metadata.version` + `CHANGELOG.md`；废除「三处版本块一致」默认硬约束
- `references/`：52 份收敛为 4 份（`core-method` / `creation` / `review` / `validation`）
- `SKILL.md`：轻量主文档（约 133 行）；移除步骤级 `@` 与固定 W1–W7 默认流水线
- CLI：运行时仅 `validate` / `package` / `init` / `spec`；`init` 为纯净 Markdown；`validate` 不再硬性要求 `@` 标记
- 归档：旧 workflows/rubrics/脚本/评测 agents 迁入 `docs/archive/`

### 移除（运行时默认）

- 强制 3–5 条优点、中等复杂度强制拆分候选、W6 固定收尾句
- 评审前强制全量预读目标 `references/` 与 `scripts/`
- 默认 checklist/consistency/routing-check/eval/loop 等子命令

## [2.0.0] - 2026-09-18

> 设计基线（未单独推送 main）；对外发布版本为 **2.0.1**。

## [1.25.0] - 2026-09-13

### 新增
- `reconcile` 子命令：抽取版本 / 数值阈值 / references 路径事实锚点，检出多值冲突与幽灵路径（C5 机检辅助，不替代语义裁决）
- `family-diff` 子命令：相对指定 baseline 或同父目录兄弟技能块集共识，检出结构块缺失（新增 F1 检查项）

### 变更
- 报告编号对齐：8 段报告自「一句话结论」至「总评」（`## 1`–`## 8`），消除 `## 9. 总评` 双轨
- description 增加 `another skill hands off a Skill project` 与应用类项目 Not for 边界
- CLI 子命令 18 → 20

### 修复
- checklist V4/V5 假阴性收紧：V4 须有测试集文件或正/负集描述且非否定句；V5 须「可机器判定」类措辞且具体机检信号（退出码 / validate·checklist PASS）

## [1.24.0] - 2026-09-12

### 变更
- 脚本柔性化 Phase 2：`validate` findings 化（标注 `rule_class`）、`script-profiles.yaml` 迁为代码消费、`review_ops` 系接入 `--profile`

## [1.23.1] - 2026-09-12

### 修复
- `routing-check` 通用化：去除 skill-workshop 9 个工作流文件硬编码清单，扁平 `references/` 布局技能不再误报

## [1.23.0] - 2026-09-11

### 新增
- 脚本柔性化 Phase 1：`_gate.py` 的 plan-gate / checkpoint / `--profile` / dry-run 默认
- `plan-gate-template.md` 五节计划模板

### 变更
- `init` / `package` / `generate-templates` 默认 dry-run（仅预览），`--write` 才实际落盘

## [1.22.0] - 2026-09-11

### 变更
- description 口径对齐：消除 6 处自相矛盾，校验器分级调整，官方源收敛（新增 `claude-platform-best-practices.md` 缓存）

[Unreleased]: https://github.com/ErgeAIA/ErgeAIA-skills/compare/v2.0.1...HEAD
[2.0.1]: https://github.com/ErgeAIA/ErgeAIA-skills/releases/tag/v2.0.1
[2.0.0]: https://github.com/ErgeAIA/ErgeAIA-skills/compare/v1.25.0...v2.0.1
[1.25.0]: https://github.com/ErgeAIA/ErgeAIA-skills/releases/tag/v1.25.0
[1.24.0]: https://github.com/ErgeAIA/ErgeAIA-skills/releases/tag/v1.24.0
[1.23.1]: https://github.com/ErgeAIA/ErgeAIA-skills/releases/tag/v1.23.1
[1.23.0]: https://github.com/ErgeAIA/ErgeAIA-skills/releases/tag/v1.23.0
[1.22.0]: https://github.com/ErgeAIA/ErgeAIA-skills/releases/tag/v1.22.0
