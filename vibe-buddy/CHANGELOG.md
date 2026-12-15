# vibe-buddy 版本记录

> 只记录版本号、核心变更与修改文件。设计取舍见 README，生成规范见 references。

---

## v1.16.0 (2026-12-15)

### 变更

- **升级 `vibe-req` 为纯编码需求前置编译器并按需保留 EARS（`references/ears-clarify.md`、`SKILL.md`、`README.md`、`README.en.md`、`references/trigger-test-set.md`）**：
  - 将「升维四问」（高手隐性边界 / 最原始事实源 / 具体测量与取证手段 / 外部客观验真）收敛为内部静默执行，**严禁在回复中输出大段前置分析**，直接交付最小充分、可直接交给 Coding Agent 执行的编码指令（`Goal` / `Current Context` / `Expected Result` / `Important Constraints` / `Acceptance` 全字段按需可选，高影响歧义收口为 `≤3` 条「待确认」）。
  - 确立执行者自由度（`Executor Freedom`）边界：第 3 问仅约束取证、基线测量与验收门禁，不越界替下游决定具体代码拆分、状态管理或实现路径；EARS 五类句式保留为显式点名时的按需输出模式。
  - 同步收敛与外部技能的分界表述，移除已归档外部技能名耦合与通用 Prompt 诊断瘦身越界职责。

## v1.15.0 (2026-12-12)

### 新增

- `scripts/vibe_find.py --context [--json] [--no-git]`：只读项目协作状态探针（零写入、允许在未初始化项目运行），一次输出目标类型、初始化状态机（A–E）、`AGENTS.md` schema 版本、P10 阈值命中、索引状态、外围缺口与 1–3 条路由建议；已接入 `vibe-init` 步骤 1（附不可用降级契约）、`SKILL.md` 模糊意图路由、`command-policy.md`、`find-archive.md` 与 `check-artifacts.md`，配套 6 项 `ContextProbeTest` 单元测试。
- `references/check-artifacts.md` 新增基于 `AGENTS.md` schema 2 锚点的**三类漂移分流（`[真相漂移]` / `[阈值漂移]` / `[格式漂移]`）**：区分项目事实脱节、体量/索引超限与模板格式失配，守住 `vibe-check` 只读红线并按「真相 > 阈值 > 格式」排序路由。

### 修复

- **修正 `agents-md-generator.md` 句式契约自相矛盾与窄职责残留漂移**：§0 句式 3 放宽为「规则句（`IMPORTANT:` / `YOU MUST` / `禁止` 或动词开头祈使句，可带编号，≤55 字）」，与 §5/§9 模板对齐；清理 §4b 旧「步骤 3 委托」引用与 `assets/docs/init-report.md` 旧条目类型表；修正 `assets/docs/decision-log.md` 中指代悬空的「本技能不代改」为「AI 不代改」。

### 变更

- **优化目标项目 `AGENTS.md` 与过程模板文件头**（`references/agents-md-generator.md`、`references/init-agents-md.md`、`assets/docs/*.md`）：
  - `AGENTS.md` 文件头由 `<!-- mode: ... -->` 改为 Schema 版本锚 `<!-- vibe-buddy:agents-schema 2 -->`（`mode` 仅记入 `agents-changelog.md` 与 `init-report.md`）。
  - `Conventions` 补齐 P10 的 200KB 字节闸与 `agents-changelog`/`init-report` 阈值，并将「仓库文档归属」改为弱耦合表述；`References` 新增可选归档索引条件指针（`docs/agents/archive/INDEX.md`）；`Self-Maintenance` 由 5 条精简为 3 条无 PR 强绑定的通用纪律。
  - 5 份 `assets/docs/*.md` 模板消除 YAML `description` 与正文 `>` 引用块的双头重复，并补齐 200KB 字节闸与归档重建索引指引。
- **重构 `vibe-init` 为窄职责核心 7 步并解耦外围动作**（`SKILL.md`、`references/init-agents-md.md`、`references/init-env-checks.md`、`references/workflow-protocol.md`、`references/command-policy.md`）：默认仅建立 `AGENTS.md` 与 `docs/agents/`、`docs/handoff/` 核心集；仓库三件（`.gitignore` / `CHANGELOG.md` / `README.md`）委托以及 `git init` / `codegraph init` 改为默认只读探测并记入报告「可选跟进」，仅用户显式要求时执行，且不再阻塞核心初始化完成态。
- **新增前置缺失续跑机制（Resume Gate）**：遇 `AGENTS.md` / `docs/agents/` 缺失时不再一刀切硬停——写类工作流（`vibe-sync` / `vibe-handoff` / `vibe-distill` / `vibe-wrap`）停顿一次确认后自动跑窄版 `vibe-init` 并同轮续跑原命令；`vibe-audit` 另提供「不落盘纯对话审查」选项；纯只读档案类（`vibe-check` / `vibe-find`）保持硬 STOP。

## v1.14.1 (2026-12-11)

### 修复

- 修复 11 处跨文件契约漂移：`command-policy.md` 补齐 `vibe_find.py --map` / `--limit` 与 `vibe-release` 只读 Git 白名单；`release-checklist.md` / `audit-project.md` 对齐只读命令口径；`SKILL.md` / `init-agents-md.md` / `sync-progress.md` 统一「已被取代（索引层映射为 `superseded`）」口径；`agents-changelog.md` / `init-report.md` / `init-agents-md.md` 补全 `relocate` 五态；修正 `distill-experience.md` / `sync-progress.md` / `check-artifacts.md` 步骤编号与 `debug-log.md` 标点错误。

### 变更

- 精简 `SKILL.md`：移除已由 `references/*.md` 承接的冗余摘要表，体积由 `187` 行 / `27.2 KB` 压至 `107` 行 / `11.68 KB`，设立 `≤120` 行且 `≤12 KB` 双重门禁；所有 10 条触发路由与核心硬规则保持不变。
- 收敛目标项目 `AGENTS.md` 生成模板（`references/agents-md-generator.md` §5，同步 `init-agents-md.md`）：`Permissions` 由 `13` 行精简至 `7` 行、`Conventions` 由 `10` 行合并为 `5` 行，消除 N6 重复并转向目标导向的最小不变量。

## v1.14.0 (2026-12-11)

### 新增

- `vibe_find.py --map` 复用现有分片索引，提供只读、有界的会话级文档地图：当前状态头部、分片摘要、`open` / `needs-review` 关注项、索引漂移与检索入口；不新增索引，不改变归档阈值、200KB 分片或活跃文件裁剪。

## v1.13.1 (2026-12-02)

### 修复

- `vibe_find.py --kind shard` 此前被 argparse 拒绝（choices 只含条目类型），分片层无法按类型回查；现可列分片并输出 `coverage` / `id_range` / `n_entries` / `bytes`。
- `--status superseded` 在局部取代场景命中 0 条，会让用户误以为没有取代关系；新增 `--superseded`（有被取代指针，含局部）与 `--supersedes`（声明取代他人），检索结果与 JSON 均输出双向关系。
- 索引里的分片体积原按磁盘原始字节记录，同一份内容在不同工作区被检出成 LF 或 CRLF（git `autocrlf`）时字节数不同，同一提交在两个工作区互判「索引漂移」。体积口径改为 **LF 规范化后的大小**，跨检出方式可复现；新增回归测试锁住该行为。
- `--needs-review` 曾把「没写状态字段」的旧决策一律当成待裁决，凭空造出 77 条欠账。现按只追加日志的默认语义判 **未被撤销即现行（`active`）**，只有标题 /「决策」段显式写「待裁决 / 待定 / 未决 / 留待」或状态为「局部取代」才进待裁决；同时移除 `--triage` 分档参数。

### 变更

- 检索输出补取代关系行与 JSON 字段，查 `DEC-032` 不再只靠 `note` 文字反推谁取代了它；`find-archive` / `workflow-protocol` / `command-policy` / `trigger-test-set` 的口径已同步到「待裁决只算显式待定」。

## v1.13.0 (2026-12-02)

### 新增

- 第 10 个触发词 `vibe-find`：**只读检索**已归档条目。按 ID、主题、状态、领域、时间区间回查，逐条给 ID + 日期 + 状态 + 定位锚点；不改写正文、不代裁决状态、一个文件都不写。
- `scripts/vibe_find.py`：生成式索引 + 检索（`--build` / `--check` / 检索），零第三方依赖，配 25 项单元测试（`scripts/tests/test_vibe_find.py`）。
- 归档索引层：`docs/agents/archive/index.jsonl`（机读）+ `INDEX.md`（人读）由脚本生成，分片层带 `coverage`（日期区间）、`id_range`（编号区间）、`n_entries`、`bytes`。
- 状态层 `docs/agents/archive/status.jsonl`：人工补录取代关系，只认显式证据。
- 决策与缺陷模板加 `状态` 字段（决策另加 `取代`），新条目天生可判现行与否。

### 修复

- 归档协议的路径不再写死 `docs/agents/`：按目标项目 `AGENTS.md` 约定，`docs/agents/` 与 `docs/.ai/` 都适用，归档落在同一根下的 `archive/`。
- 路由表与强规则加入「归档 / 分片」入口与纪律：超阈值先归档再写，终止回复报归档数；此前归档只藏在 sync 契约里，从触发词找不到。
- 分片新增**强制索引**：`archive/INDEX.md` 记录编号区间/日期范围与条数，活跃文件加回指行；DEC/BUG 按区间可回查，缺索引视为分片未完成。索引改为**脚本生成**，禁止手写（手改必被 `--check` 判为漂移）。
- 分片兼容存量旧文件：`vibe-check` C8 超限给「分片」入口，`vibe-sync` 无需新进展也能分片，解决「新功能只管新写入、旧文件没人管」。
- P10 阈值补 **bytes 约束**（单份归档 ≤200KB）：此前只看行数，`progress-2026-10.md` 达 281KB 仍算通过。
- C6 补「已知重号豁免」口径：历史正文里的重号（如两条 `DEC-022`）按「`id` + 标题」双键消歧即合规，**不改写历史正文**，不误报为问题。
- C8 扩为「超阈值 + 索引可回查」双判据。

### 变更

- 取代关系**只写在索引层**，不改写历史正文；**禁止按日期新旧自动判取代**——只废子条款时状态保持 `needs-review` 并注明取代范围，避免把仍然有效的部分误标失效。

## v1.12.0 (2026-11-27)

### 新增

- 第 9 个触发词 `vibe-req`：EARS 需求澄清。内核是「升维四问」——高手会多做什么、最原始材料、具体方法、外部验证——要更深不是更大；EARS 五类句式只是落盘形态，空类不写。
- `vibe-audit` 的变更集与 `mode=security` 两种模式；`vibe-check` 只读档案体检；`vibe-release` 发布治理契约。

### 变更

- 全部工作流共用 `references/workflow-protocol.md`；`SKILL.md` 从 196 行压到 184 行。
- 过程档案加入增长边界（进度 300 行、决策 200 条等），超阈值先归档再写，编号跨归档唯一。
- Git 白名单扩展到逐文件取证，禁止裸 `diff` / `log -p` / `show`，设 30 文件 / 400 行 / 80KB 上限。

### 修复

- 模板不再引用技能内部路径（目标项目没有这些文件）；安全清单补「不评栈」声明。

## v1.11.0 (2026-11-27)

### 新增

- `references/workflow-protocol.md`：公共工作流协议（触发顺序、事实源、写入唯一性、原因码、归档阈值、三档分级），6 份 reference 各加指针。
- `references/audit-checklist.md`（通用危险写法 10 条 + 安全 12 条）、`references/release-checklist.md`（发布六步闸）、`references/check-artifacts.md`（只读档案体检 10 项）。
- 第 7 个触发词 `vibe-check`；第 8 个 `vibe-release`；`vibe-audit` 增加变更集模式与 `mode=security`。
- 过程档案增长边界：进度 300 行、决策 200 条等 8 项阈值，超阈值先归档再写，编号跨归档唯一。
- `vibe-sync` 执行台账（`produced` / `skipped` / `level` 机读行）。

### 变更

- `SKILL.md` 196→185 行；脱敏、五态、原因码收敛为单一真源；`project-overview.md` 升级为架构基线四段。
- Git 白名单扩展逐文件取证，禁止裸 `diff` / `log -p` / `show`。

### 修复

- 模板不再引用技能内部路径；`check-artifacts.md` 完成判据节号改正；README 触发词数量统一。

## v1.10.0 (2026-11-16)

### 变更

- description 收为两段式（Job + Use when），按触发自测集校正触发词；边界事实移到正文 Non-Goals。

---

## v1.9.0 (2026-11-15)

### 新增

- `vibe-wrap`（收尾）：一次自审后按 triage 串行执行 sync → distill → handoff，跳过项给原因码。
- 蒸馏去重改用 `experience/.distill-index.json`（按 commit SHA），`changelog.md` 降为一行人读台账。

### 变更

- 语义判据（杂音 N1–N6、行数须实测）降级为审稿提示，不再当过闸条件。
- 环境判定去重：Git 空输出 / 零提交的解释收敛到 `command-policy.md`。

---

## v1.8.0 (2026-10-10)

### 新增

- 初始化新增「仓库卫生检查与补齐」：检测 `.gitignore` / `CHANGELOG.md` / `README.md`，按归属委托 git-manager / changelog-manager / shuxu 并验收。

---

## v1.7.0 (2026-10-06)

### 变更

- 初始化状态机 A–E 细化；半程项目只补缺失文档，不重写既有文件。

---

## v1.6.1 (2026-09-27)

### 修复

- 修复同日多份交接文档「最新一份」判据：按文件名日期取最新，同日再比 frontmatter `updated`。

---

## v1.6.0 (2026-09-27)

### 新增

- 新增 `vibe-init`：建立 `AGENTS.md` 与 `docs/agents/` 全套过程文档，含 CLAUDE → AGENTS 受控迁移与安全删除闸。
- 新增 `vibe-audit`：对开发类项目做只读审查（代码质量 / 架构 / 技术栈），每条结论带 `路径:行`，Skill 项目转交 skill-workshop。
- 新增 `vibe-handoff`：生成自包含交接文档，只展开别处读不到的四类。
- 新增 `vibe-distill`：把反复成立的做法提炼成按领域组织的经验条目（五要素 + 三级）。

### 变更

- 「接管」去触发词化：读项目档案 + 复述现状是目标项目 `AGENTS.md` 的义务，不依赖本技能入口。
- 终端命令改白名单制：默认不跑命令，只放开 Git 检测 / 初始化与 codegraph 检测 / 建索引。

---

## v1.5.1 (2026-09-26)

### 修复

- 修复决策编号与调试编号取法：读最大编号加一，三位补齐。

---

## v1.5.0 (2026-09-25)

### 新增

- 新增 `vibe-sync`：沉淀进度 / 决策 / 调试记录，按需回填 `AGENTS.md` 事实区。
- 过程文档加入客观事实源：Git 只读核对 > 最新交接 > 既有过程文档 > 会话上下文，冲突以客观源为准。

---

## v1.4.1 (2026-09-24)

### 修复

- 修复「契约区与事实区」自相矛盾：`AGENTS.md` 契约区只由 init 写，事实区由 sync 回填。

---

## v1.4.0 (2026-09-24)

### 新增

- 新增 `references/command-policy.md`：终端命令白名单单一真源，按触发词声明允许子集。

---

## v1.3.0 (2026-09-24)

### 新增

- 过程文档统一 YAML frontmatter（`title` / `type` / `project` / `updated` / `description`），每次修改须同步 `updated`。
- 新增 `docs/agents/init-report.md`：初始化执行报告，只追加。

### 变更

- 模板外置到 `assets/docs/`，消除模板与规范两处漂移。

---

## v1.2.0 (2026-09-13)

### 新增

- 新增 `vibe-init` 的 Git 检查（只读检测，无仓库则初始化）与 Codegraph 集成（已装且无索引才建索引）。

---

## v1.1.0 (2026-09-13)

### 新增

- 新增 `vibe-distill` 的经验分层（🔴 红线 / 🟡 倾向 / 🟢 参数）与双台账（`changelog.md` + `.distill-index.json`）。

---

## v1.0.0 (2026-09-10)

### 新增

- 首个版本：`vibe-init` + `vibe-sync`，建立 `AGENTS.md` 唯一契约源与 `docs/agents/` 过程文档区。
