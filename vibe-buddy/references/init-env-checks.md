---
name: init-env-checks
description: vibe-init 的环境检查契约：Git 仓库与 codegraph 索引的只读探测（默认），以及用户显式要求时的初始化执行逻辑。
trigger-when: 执行 vibe-init 走到 Git 检查或 Codegraph 集成步骤时
role: workflow
reads-from:
  - <project>/.codegraph/（索引存在性）
  - references/command-policy.md
writes-to:
  - <project>/.git/（仅用户显式要求时 `git init`）
  - <project>/.codegraph/（仅用户显式要求时 `codegraph init`）
known-limits: 只检测与建索引，不代装 codegraph；不判定项目是否该用 codegraph
---

# init 环境检查 · Git 与 Codegraph

命令白名单、执行纪律与失败总则见 `references/command-policy.md`。本文件只定义判定逻辑。

## 一、Git 检查

| 判定 | 默认动作（只读） | 用户显式要求初始化 Git 时 |
| ---- | ---- | ---- |
| 返回假或报错 | 记入报告「可选跟进：非 Git 仓库，可按需运行 `git init`」 | 执行 `git init`，报告写「已初始化仓库，默认分支 <分支名>」；分支名读 `<project>/.git/HEAD` 的 `ref: refs/heads/<名称>`——**`git init` 的输出不含分支名，不得凭经验填 `main` / `master`** |
| 返回真，且 `--show-toplevel` == 项目根 | 跳过，报告写「本项目已是仓库」 | 同左 |
| 返回真，但 `--show-toplevel` 在项目之上 | 跳过，报告写「位于父仓库 `<根路径>` 内，跳过」，**不建嵌套仓库** | 同左 |

- 不做 `git add` / `commit`：是否提交由用户或其他技能决定。
- 不盲跑：默认只读探测；`git init` 仅在用户显式要求且判定为本项目非仓库时执行。
- 若同时显式要求维护 `.gitignore`，按 `init-agents-md.md` 可选外围节交 `git-manager` 处理；本技能只验收（`git ls-files -ci --exclude-standard` 为空），不直接改。

## 二、Codegraph 集成

判定顺序：先查是否安装，再查**本项目**是否已建索引。默认只做只读探测，**不自动跑 `codegraph init`**。

- 安装检测：跑 `codegraph --version`，退出码 0 视为已安装；非 0 视为未安装
- 索引检测：只看**项目根下**是否存在 `.codegraph/`。codegraph 会向上取最近的索引，祖先目录的索引属于父项目，**不算本项目已有索引**
- 「项目有代码」的判据复用生成规范 §2 的「既有代码」信号（源码目录、依赖清单或锁定文件、有提交）
- 幂等：已有索引时不重复建；`codegraph index` 是全量重建，本步骤不调用
- `codegraph status` 只在需要展示索引统计时调用，其退出码不参与判定

| 是否安装 | 本项目是否已有索引 | 默认动作（只读） | 用户显式要求建索引时 |
| -------- | ------------------ | ------------------ | ------------------ |
| 是 | 否，且项目有代码 | 记入报告「可选跟进：已装 codegraph 但无索引，可按需运行 `codegraph init`」 | 执行 `codegraph init`，报告写「已建索引，耗时 <N>」 |
| 是 | 是 | 跳过，报告写「本项目已有索引，跳过」 | 同左 |
| 是 | 否，但项目尚无代码 | 跳过，报告写「无代码可索引，跳过」 | 同左 |
| 否 | — | 记入报告「可选跟进」（含用途、安装与初始化命令、风险提示） | 同左，不代装 |

**未安装时的建议文案**（写入报告，按此要点成文）：

- 用途：本地代码知识图谱，把代码库转成可查询的图，经 MCP 供 AI agent 调用；提供符号级检索、调用链浏览、改动影响面分析
- 安装命令：`npx @colbymchenry/codegraph`
- 初始化命令：`codegraph init`（在项目目录执行，建 `.codegraph/` 索引；每个项目各跑一次）
- 风险提示：`npx` 会下载并执行第三方安装器；安装器会改写各 agent 的 MCP 配置与指令文件（含 `AGENTS.md`、`CLAUDE.md` 的标记区块）、可选修改 `PATH`、为 Claude Code 写入 auto-allow 权限列表。执行前自行确认来源可信
- 留痕提醒：安装器若改动了 `AGENTS.md`，须在 `docs/agents/agents-changelog.md` 补一行
- 忽略建议：`.codegraph/` 应进 `.gitignore`，由 `git-manager` 维护（本技能不代改）

## 失败处理

| 触发条件 | 处理 |
| -------- | ---- |
| 本项目非仓库且 `git init` 失败 | 记「失败 + 原因」，继续后续步骤，不阻塞 |
| `git rev-parse --show-toplevel` 失败 | 按「项目根」处理，不阻塞 |
| `git log` 返回 128 且报 `does not have any commits yet` | **不是失败**：该仓库尚无提交，判「无提交」后继续 |
| `codegraph --version` 非 0 退出 | 视为未安装，走建议分支 |
| `codegraph init` 失败或超时 | 记「失败 + 原因 + 已耗时」，不自动重试，在报告建议里提示手动执行 |
| 命令输出含密钥或敏感路径 | 报告中脱敏或截断，只留结论 |
