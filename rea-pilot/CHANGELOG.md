# rea-pilot 版本记录

> 只记录版本号、核心变更与修改文件。设计取舍见 README，生成规范见 references。

## v1.3.0 (2027-01-01)

### 变更

- **工具面同步 REA 7.2.0**：新增 `references/toolset/rea-7.2.0.md`（288 个 MCP 工具 / 19 族 / 6 个官方 prompt / 231 条 CLI，目录摘要 `a50c4c86…`），删除滑窗外的 `references/toolset/rea-6.10.1.md`，保留 `rea-7.1.0.md` 作为上一版。raw 目录 diff 为新增 3 / 删除 0 / 改名 0；`description` 49、`inputSchema` 37、`outputSchema` 1 处变化（生成的快照对描述截断，`check_rea_drift.py` 可见 7 条描述变更，以审计输出为准）。
- **新增工具全部登记为 `ROUTE_AND_CALL`**：`intent-routing.md` 登记 `cluster_artifacts`（多份带标签 artifact 清单按根字节与共享内容聚类）、`inspect_file_strings`（任意格式本地文件离线提字符串）、`inspect_python_wheel`（本地 `.whl` 离线清点并按 RECORD 对账）；`hardening-advice.md` 与 `route-target.md` 补对应入口。
- **引擎/外部工具口径按 7.2.0 实测更新**：原生工具链识别加入 Fortran（gfortran / Intel / LLVM Flang）；Ghidra 要求 64 位 JDK 25+；Kuna 在原生 Windows 报 `unsupported_host`（改 Linux/macOS 或 WSL2）；TShark 支持 4.x/5.x；YARA 在 `REA_YARA_COMMAND`、PATH `yara` 之后可回退 PATH 上的 YARA-X `yr`；sqlite 限制改引 7.2.0 `shared_limitations`。同步 `README.md`、`route-target.md`、`engines-and-providers.md`、`toolset-generation.md` 的版本示例（7.2.0：288 工具 / 231 CLI）。
- 正式发布 v1.3.0：`SKILL.md`、`CHANGELOG.md`、根 `README.md` / `README.en.md`、技能 `README.md`、`test-prompts.json` 与 `assets/banner.svg` 版本标识同步对齐。

**修改文件**：`CHANGELOG.md`、`references/toolset/rea-7.2.0.md`（新）、`references/toolset/rea-6.10.1.md`（删）、`references/config/intent-routing.md`、`references/config/engines-and-providers.md`、`references/specs/toolset-generation.md`、`references/workflows/route-target.md`、`references/workflows/hardening-advice.md`、`README.md`；`SKILL.md` 未改。

## v1.2.1 (2026-12-13)

### 变更

- **工具面快照改为最新 2 版滑动窗口**：删除 `references/toolset/rea-6.7.0.md` 与 `rea-6.8.0.md`（减重 116.6 KB），仅保留当前与上一版快照（`rea-7.1.0.md` + `rea-6.10.1.md`，供 `audit_skill_refs.py` 自动 diff 新增工具），更早版本由 git 历史回溯；同步更新 `version-sync.md`、`toolset-generation.md` 与 `README.md`。
- 移除 10 份非 toolset `references/**/*.md` 头部参差过期的独立 `version:` 字段（保留 `toolset/rea-*.md` 的上游 REA 版本锚）。

### 修复

- 修复 `references/workflows/version-sync.md` 步骤 6 表格中「根 `CHANGELOG.md`」与四处对齐口径的内部矛盾（统一为本技能 `CHANGELOG.md`，并补齐 `test-prompts.json` 版本同步说明）。
- 同步 `README.md` 中 W-ROUTE 必须产出表述为调用优先口径（与 `SKILL.md` 一致）。
- 清理 `scripts/test_check_rea_drift.py` 注释中的本机绝对路径示例。

## v1.2.0 (2026-12-12)

### 新增

- `scripts/generate_toolset_snapshot.py`：直读官方 `dist/mcp-catalog.json` 的 19 个 `toolFamilies`、`$ref` 解析、`capabilities`、`mcp doctor` 与 `--llms` 生成版本化快照，内置分区闭合与计数自检，支持 `--check` 复现校验。
- `scripts/audit_skill_refs.py` 与 `scripts/test_rea_pilot_scripts.py`：一键巡检废弃工具/adapter/失效开关、未判定新增工具、旧快照硬编码路径与四处版本对齐，配套离线单元测试。
- `references/toolset/rea-7.1.0.md`：7.1.0 工具面快照（285 MCP / 官方 19 族 / 6 prompt / 228 CLI），保留 `rea-6.10.1.md` 等历史快照；`references/config/intent-routing.md` 完成 22 个新增工具的逐项意图判定（21 项 `ROUTE_AND_CALL` + `inspect_evtx_archive` `REFERENCE_ONLY`；明确 `define_native_data_types` → `annotate_native_function` 前置顺序与 CHECKPOINT、`sample_windows_process` 启动进程 CHECKPOINT）。
- `references/workflows/rollback.md` 新增「第二持久化面：`rea config`（`~/.config/rea/rea.json`）」回滚说明；`references/config/engines-and-providers.md` 补充 `REA_YARA_COMMAND`。
- `references/config/intent-routing.md`：自然语言意图 → MCP 工具路由表；6.10.1 的 34 个新增工具逐个给出接管/不接管判定，用户说人话时 Agent 直接调工具，不把命令清单当交付。
- `scripts/check_rea_drift.py` 与 `scripts/test_check_rea_drift.py`：只读漂移检测（支持 MD 实时模式与 PKG 离线 schema-aware `$ref` 解析差分、退出码 0/1/2、`--emit-sha`/`--check-sha`）。
- `references/toolset/rea-6.10.1.md`：6.10.1 工具面快照（263 MCP / 6 prompt / 204 CLI），旧版本文件保留。

### 变更

- W-SYNC（`references/workflows/version-sync.md`）与 `references/specs/toolset-generation.md` 升级为高频更新自动化闭环：`check_rea_drift.py` → 逐工具意图判定 → `generate_toolset_snapshot.py`（官方 19 族直驱，废弃手工 12 组关键字）→ `audit_skill_refs.py` 一键巡检。
- `rea doctor` 默认体检分流判据由 `scope_checks[].classification` 切换为 `checks[].classification`（`scope_checks[]` 仅保留作 `--client <id>` 场景的未对齐子集说明）；`install-and-verify.md` 补 `cleanup_incomplete` / `capacity` / `configuration_invalid` 失败分流与超时归属说明；`test-prompts.json` 增至 6 条回归用例。
- W-ROUTE 与 SKILL.md 改为调用优先：默认交付「工具 + 原始输出要点 + 结论」，CLI 命令只在用户明确要或 MCP 不可用时给。
- `scripts/` 性能优化：`check_rea_drift.py` 与 `generate_toolset_snapshot.py` 接入 `shutil.which` 包根快径、去壳直调 `node + rea.mjs` 与 `ThreadPoolExecutor` 并发采集，消除 $O(N^4)$ 嵌套可用性循环与 `json.dumps` 计数开销；`audit_skill_refs.py` 正则模块级预编译与集合查表（实测提速 2.2×–2.8×）。

### 修复

- 移除 `references/specs/mcp-registration-fields.md` 中已于 7.0.0 废弃的 `vscode` 客户端路径行并补弃用注记（改用 `copilot_cli` / `github-copilot`）。
- 修正 `SKILL.md` Gotchas 中失效的 `REA_MCP_INPUT_SCHEMA_PROFILE` 说明（仅接受 `compact`，`full` 已在 6.10.1 移除，设非 `compact` 会 fail-closed）。
- 修正 W-SYNC 中「输入只有三样」与生成规范四样输入的旧冲突；CHANGELOG 标题新旧两种格式都纳入识别。

## v1.1.0 (2026-11-16)

### 变更

- description 收为两段式（Job + Use when）：删去第三段边界清单（边界事实归正文 Non-Goals），并按技能自带触发自测集校正触发词与任务句。

## v1.0.4 (2026-11-11)

### REA 6.8.0 工具面同步与判据式去硬编码

**背景**：上游 REA 升到 6.8.0（2026-10-25）：MCP 工具 207 → 229、CLI 153 → 175、官方 prompt 仍 6 个；并有三处会改变调用方式的行为变化（analyze_function 默认只回 retained summary、MCP 输入 schema 默认 compact、Node engines 收紧）。本技能此前在 SKILL / README / references 里写死 6.7.0 的条数与客户端名单，会随上游升级逐轮过期。

**变更**

- **新增 `references/toolset/rea-6.8.0.md`**：229 个 MCP 工具（按 12 个域分组，新增「模型与字节码」组 5 个：模型、GPU 代码、IL2CPP 元数据、Python pyc、Erlang BEAM）+ 6 个官方 prompt + 175 条 CLI 命令，每条给用途与副作用/可用性。6.7.0 快照保留不删，用于回溯「当时这个工具叫什么」。
- **去硬编码、改判据**（`SKILL.md`、`README.md`、`references/workflows/install-and-verify.md`）：Node 前置、宿主适配器名单、工具面计数不再写死 6.7.0 / 207 / 153 / 20 个，改为以本机 `rea --version`、`rea doctor --format json` 的 `identity.registrations[]`、`rea capabilities` 实测为准。
- **`references/specs/toolset-generation.md` 计数同步**：分组 11 → 12、总数 207 → 229、CLI 153 → 175；采集素材改为直接读 `rea-agents` 包内 `dist/mcp-catalog.json`，不再自起 stdio server。
- **`references/config/engines-and-providers.md` 复核**：快照改 2026-11-11 / REA 6.8.0 / Node 24.22.1 / win32 x64；sqlite 的 Node 下限改判据式（以 `shared_limitations` 当前文本为准，本机实测可用）。
- **传输字段口径**（`references/specs/mcp-registration-fields.md`、`references/workflows/host-registration.md`）：默认 stdio；6.8 上游另有 opt-in Streamable HTTP，但当前版本 `rea setup` / `rea mcp add` 未见独立开关，实际入口以当前版本 `--help` 与官方文档为准。

**修复**

- **Gotchas 补 6.8 行为变化**（`SKILL.md`）：`analyze_function` 默认只回 retained summary，需要完整 dossier 须 `detail:"complete"`；MCP 输入 schema 默认 compact，需要完整嵌套约束须设 `REA_MCP_INPUT_SCHEMA_PROFILE=full`。
- **banner 文案去计数**（`assets/banner.svg`）：去掉「207 个工具」的易过期数字。

**版本**：`SKILL.md` 1.0.3 → 1.0.4；四处对齐（`SKILL.md` metadata、本文件顶部 v1.0.4、`../README.md` / `../README.en.md` 索引行、本技能 `README.md` 末尾）+ `test-prompts.json` version。

**修改文件**：`references/toolset/rea-6.8.0.md`（新增）、`SKILL.md`、`README.md`、`test-prompts.json`、`assets/banner.svg`、`references/specs/toolset-generation.md`、`references/config/engines-and-providers.md`、`references/workflows/install-and-verify.md`、`references/specs/mcp-registration-fields.md`、`references/workflows/host-registration.md`、`CHANGELOG.md`、`../README.md`、`../README.en.md`

---

## v1.0.3 (2026-10-20)

### 加固建议的验收命令前置可判：不再交付本机跑不了的验收

**背景**：v1.0.2 回归（DEC-046）实测出 `W-HARDEN` 的一个真实缺口 —— 「每条给 REA 复跑验收命令」在 @步骤3 表格里存在本机跑不了的组合：`inspect_signature` / `inspect_macho` 属 `native-macos` 族（Windows `unsupported_host`）、`inspect_pcap_capture` 需 tshark/capinfos、`inspect_sqlite_database` 需 Node ≥24.15、固件族需 Linux、`procedure_pseudo_code` / `analyze_function` 需原生引擎已装。这些前置只写在 `engines-and-providers.md`，而 `hardening-advice.md` 既不引用它、也没要求交付前先判可用性 —— 事实与用它的地方分离。

**变更**

- **补指针不补事实**（`references/workflows/hardening-advice.md`）：@步骤5 第 3 条加「给验收命令前先用 `rea capabilities --format json` 的 `availability` 确认本机跑得起来；跑不起来就换等价手段或明写前置」；@验证点 ④ 加「（本机可跑）」；frontmatter `reads-from` 追加 `references/config/engines-and-providers.md`。不写具体平台与版本阈值，避免二次过期。
- **消歧 `installations.state`**（`references/specs/mcp-registration-fields.md`）：`state: multiple` 只表示同一个包在本机存在多份 shim 或安装记录，不等于多版本并存。
- **版本**：`SKILL.md` 1.0.2 → 1.0.3；两份被改的 reference 各自 1.0.0 → 1.0.1。

**修改文件**：`SKILL.md`、`CHANGELOG.md`、`README.md`、`test-prompts.json`、`references/workflows/hardening-advice.md`、`references/specs/mcp-registration-fields.md`、`../README.md`、`../README.en.md`

---

## v1.0.2 (2026-10-20)

### Fast Review 三条 P2 落地：SKILL.md 去易过期快照 + 补非工作流意图出口 + README 目录树补文件

**背景**：skill-workshop Fast Review（只读）判无 P0/P1、共 4 条 P2。本次只处置影响运行时判断的三条；README 里的本机实测快照（207/153/6、20 个适配器、验证状态标注）按本仓「命令逐个标注是否已运行验证」的惯例保留，不算重复权威。

**变更**

- **去易过期快照**（`SKILL.md` CONDITIONAL）：客户端适配器规则删掉「本机 6.7.0 共 20 个、`dsh` 与 `claude_code` 已 `aligned`」，只留判据（`identity.registrations[]` 里存在该宿主 id 且 `state=aligned`）并注明条数与具体客户端以本机实测为准——同一条规则不再随 REA 升级过期。
- **资源节去计数、路径版本化**（`SKILL.md`）：工具面快照由写死 `references/toolset/rea-6.7.0.md` + 「207 个 MCP 工具 + 153 条 CLI 命令 + 6 个官方 prompt」改为 `references/toolset/rea-<版本>.md`（`<版本>` = 本机 `rea --version`，现有 6.7.0），消除与同文件 HARD「禁止凭记忆报版本、工具数」的表述张力。
- **补非工作流意图出口**（`SKILL.md`「何时使用」表下）：「REA 有哪些工具 / 某个能力能干什么」不是工作流，不进路由表——按资源节工具面快照回答，先比对本机 `rea --version`。此前该意图在路由表里无行，而工具面快照的 `trigger-when` 恰好声明了它。
- **README 目录树补 `test-prompts.json`**：目录结构与实际文件一致。

**修改文件**：`SKILL.md`、`CHANGELOG.md`、`README.md`、`test-prompts.json`、`../README.md`、`../README.en.md`

## v1.0.1 (2026-10-20)

### 路由补丁与工具表字符数口径修正

**背景**：对 v1.0.0 的路由去重跑了一轮回归（`test-prompts.json` 同批 3 条只读 prompt，与去重前 dim8 湿评同题同约束）。三条都自证「工作流文件路径取自「何时使用」表第三列」并引用原文行，无断链、无退化。回归暴露出两个既有问题（都不是去重引入的）。

**变更**

- **复合意图路由**（`SKILL.md` 步骤 1，新增一段）：一条请求同时含两个意图时（例：「装好没 + 能不能做原生反编译」），原文只写「一次只进一条，不并列」，模型只能自行即兴（回归中 p1 取 W-INSTALL 为主 + 引用 W-ROUTE 的引擎前置小节）。现明确：主路由完整跑完，其它意图只在需要前置判定时引用对应工作流的对应小节并写明引用了哪条、为什么——仍不并列展开两条工作流。
- **工具表字符数口径**（`references/specs/toolset-generation.md`、`references/toolset/rea-6.7.0.md`）：`rea --llms` 的行数与字符数随计法摆动（本机一手实测：`@(rea --llms).Count`=161 行、LF 拼接 17,216 字符、CRLF 拼接 17,376 字符、`Out-String` 17,378 字符），三条回归子 agent 都在这处对账上花了工夫、各自判了一次「是否漂移」。口径改为：**判漂移看命令条数（153）、工具数（207/6）与目录摘要，字符数只作参考并给出实测区间**。

**修改文件**：`SKILL.md`、`CHANGELOG.md`、`README.md`、`test-prompts.json`、`references/specs/toolset-generation.md`、`references/toolset/rea-6.7.0.md`、`../README.md`、`../README.en.md`

## v1.0.0 (2026-10-19)

### 首次发布：REA 接入、选路与逆向反推防护

**背景**：REA 自带技能 `reverse-engineer-anything` 覆盖「连上之后怎么调查」，但没覆盖「怎么装、怎么接进用户自己的助手、怎么验证真的连上、升级后怎么同步、怎么卸载还原」，也没有官方的加固建议流程。本技能补的正是这一段。

**变更**

- 六条工作流：W-INSTALL 接入与验证 / W-HOST 宿主自接入 / W-ROUTE 目标选路 / W-HARDEN 逆向反推防护 / W-SYNC 版本同步 / W-ROLLBACK 回滚。
- 硬规则：改配置前先出计划、不确认不执行、`--yes` 不写默认、「连上了」必须三问分开答（mcp doctor / registration state / 重启后工具出现）。
- 版本锚定为实测：`rea --version`、`rea doctor`、`rea mcp doctor`、`rea --llms`；工具清单**生成**而非手抄。
- 生成 `references/toolset/rea-6.7.0.md`：207 个 MCP 工具（按 12 个域分组，每条含用途与副作用/可用性）+ 6 个官方 prompt + 153 条 CLI 命令，并写明 CLI 名与 MCP 名不是一一对应。
- 所有 `references/**/*.md` 带 YAML 头（`name` / `description` / `version` / `trigger-when` / `reads-from` / `writes-to`），由 AI 判断「何时读这个文件、读完写去哪」。
- W-HARDEN 定位为「把 REA 的攻击面清单反过来当开发者加固方法论」，并用 REA 复跑验收；三条禁令（不输出真实密钥值 / 不承诺不可破解 / 不提供绕过他人保护的方法）。

### 门面与文档补做（2026-10-20，未升版）

- **门面**：README 顶部挂 tupu 横版技能图谱 `assets/banner.svg`（1920×1200，theme=coding）；源产物留 `Doc-Depot/Inbox/tupu/rea-pilot/`，不写回技能目录。
- **README 扩写**：93 → 215 行——补快速开始（前置要求 / 安装技能 / 装完三问自检）、六条工作流表、目标类型 × 引擎前置表、加固建议摘要与常见卡点，并补「不适用」边界；原「触发词」与「怎么用」两张重复表合并为一张；命令逐条标注验证状态。细项归子库 git log。

### 事实纠错与评测集（2026-10-20，未升版）

- **纠错**：曾把 `rea doctor` 的 `scope_checks` 里 `registration:<client>`（**未对齐子集**，本机 15 项）当成完整客户端清单，据此写坏 `README.md`（宿主行 + 卡点行）并一度改错 `SKILL.md:109`。真值：`identity.registrations[]` 共 **20 个**适配器，`dsh` 与 `claude_code` 均在列且本机 `aligned`。现 `SKILL.md:109` 与 README 两处统一以 `identity.registrations[]` 为判据。
- **新增 `test-prompts.json`**：3 条只读评测 prompt（版本与引擎体检 / Electron asar 选路 / 加固建议），供 darwin-skill dim8 实测与后续回归复用。

### 审查后结构优化（2026-10-20，未升版）

- **路由表去重**：原先「用户说 → 工作流」「工作流 → 文件」「何时读 → 文件 → 用途」三张表各写一遍六条工作流，读者要跨表拼接；现在「何时使用」一张表直接给「用户说 / 工作流 / 读这个文件」，步骤 1 只留三问与指针，资源节只列非工作流参考文件。三张表 → 两张，路由一跳到位。
- **交付格式补示例**：步骤 3 补「命令 + 原始输出要点」的回执格式示例（三问验证示例，值明确标注为示意、以本机实测为准），回应 darwin dim5「格式偏抽象、无示例块」。

**修改文件**：`SKILL.md`、`README.md`、`CHANGELOG.md`、`references/workflows/*.md`（6）、`references/specs/*.md`（2）、`references/config/engines-and-providers.md`、`references/toolset/rea-6.7.0.md`、`assets/banner.svg`、`test-prompts.json`。
