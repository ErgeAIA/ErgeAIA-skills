# AGENTS.md — ErgeAIA-skills

> 本文件是 Agent 协作协议，将被并入 system prompt 并可公开共享。只写入可强制执行的规则，解释性内容见 [`references/project-overview.md`](references/project-overview.md)。**绝不在此写入密钥、凭据、连接串。**

## Permissions（最高优先级）

**IMPORTANT: 本仓库是个人归档 + 技能分发仓库，非开源协作项目。**

- **YOU MUST**: 遵守 [Agent Skills 官方规范](https://agentskills.io/)；新增/修改技能必须满足合规要求（见「反直觉约定」）。
- **YOU MUST**: commit message 遵循 Conventional Commits（见「工具链」链路规则，详见仓库 `.trae/rules/git-commit-message.md`）。
- **YOU MUST**: 涉及版本变更时遵循三段式 `X.Y.Z`，并同步 `frontmatter.metadata.version` 与 `CHANGELOG.md`。

**需确认（先停下说明影响，等待明确授权再执行）**：
- 删除文件/目录、修改凭据、数据库/数据变更、高风险 git 操作（`push --force` / `rebase` / `reset --hard`）、全局安装、对外发布、引入新框架/重大依赖、切换包管理器。

**常态工作流（已授权免二次确认）**：
- 任务完成且评审（review）通过、或用户已发起该任务后，普通 `git commit` + `git push`（非 `--force`）自动执行，不再等待单独的「确认推送」信号。
- **技能提交 → 推送链**：本地 `commit` 后对 diff 与版本三处做快速 review，通过则**立即 `push`**（`main` 或当前功能分支），无需逐次询问用户。高风险 git 操作（`push --force` / `rebase` / `reset --hard`）仍须显式确认。

**禁止（不询问，直接不做）**：
- 触碰运行态软链（`~/.workbuddy/skills` / `~/.agents/skills`）——由用户工具链管理。
- 在任何配置文件 / 文档中写入密钥、token、账号凭据、连接串。
- 新建技能目录时覆盖或改写既有技能无授权的文件。

## 工具链与精确版本

- **运行时**: Python `>=3.10`。
  - `skill-workshop/scripts/skill_cli.py`：PEP 723 内联脚本（`requires-python = ">=3.10"`，`dependencies = []`，零第三方依赖）。
  - `skill-workshop` 校验脚本：`PyYAML` 为可选依赖（非必需）。
- **测试**: Python 内置 `unittest`。
- **包/环境**: `uv`（用于运行测试）。
- **分发/安装**: `npx skills`（Agent Skills CLI，直读本仓库安装）。
- **无**: `package.json`、Node 前端框架、后端、数据库、CI/发布流程（原 `release.yml` 发布流程已于 2026-09-12 退役，见决策日志）。
- **版本合规约束**: 版本号强制三段式 `X.Y.Z`；`frontmatter.metadata.version` 为唯一必填版本点，技能含 `CHANGELOG.md` 时头部版本块与版本历史 section 可选。

## 命令表

| 场景 | 原文命令 | 来源 |
|------|----------|------|
| 安装全部技能 | `npx skills add https://github.com/ErgeAIA/ErgeAIA-skills` | `README.md` |
| 安装指定技能 | `npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill changelog-manager` | `README.md` |
| 列出可安装技能 | `npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --list` | `README.md` |
| 查看 skill-workshop CLI | `cd skill-workshop; python scripts/skill_cli.py --help` | `scripts/skill_cli.py` |
| 运行 CLI 子命令 | `cd skill-workshop; python scripts/skill_cli.py <subcommand> --help` | `scripts/skill_cli.py` |

**PowerShell 注意**: 本仓库在 Windows / PowerShell 环境执行，`&&` 需替换为 `;`。

## 反直觉约定

- **脚本纪律**（所有技能通用）: 无交互式输入（不得出现 `input()`）；CLI 支持 `--help`；结构化退出码 `0=PASS, 1=FAIL, 2=ERROR`；错误写 `stderr`、数据写 `stdout`；多数子命令支持 `--offset` / `--output` 截断。
- **Agent Skills 合规**（所有技能必须满足）: frontmatter 含 `name` + `description`；渐进式披露（`SKILL.md` 原则上 `<500` 行）；脚本无交互提示；CLI 支持 `--help`；结构化退出码；单元测试覆盖（新增规则须对应用例）。
- **内容三层分层**（强约束）: `README.md`=人类可读；`SKILL.md`=AI 执行规则（禁放人类可读内容）；`references/`=按需加载（文件须带 `trigger-when`，引用路径必须真实存在）。
- **README「怎么用」与示例提示词（2026-09-29）**：技能 `README.md` 面向人类读者，必须含「怎么用」节——写清如何触发 / 怎么下指令，并给覆盖主要场景的可复制示例提示词（路由型技能按「能力 | 一句话方法 | 示例提示词」列表，单任务技能按「场景 | 一句话要点 | 示例提示词」列表；先例：`dongjian-writing/README.md`，闭源库）。新增技能必带；存量技能 README 修订时补齐。
- **README 触发词/命令按使用时间线排列（2026-12-16）**：技能 `README.md` / `README.en.md` 中的触发词、子命令表与「怎么用」示例不得按版本演进的历史新增顺序随机堆放，必须按用户实际使用的时间线 / 工作流阶段排序（先冷启动与前置需求编译，再日常同步与检索，后审查/体检/发版，最后收尾与交接）。
- **技能一图流禁止带编号前缀（2026-12-16）**：技能一图流（`assets/banner.svg` 等）顶部徽标（`.eyebrow`）仅展示技能名与版本胶囊，严禁在技能名前拼接 `01 ·`、`08 ·` 等仓库序号前缀。
- **description YAML（2026-09-20）**：`description` 必须双引号包裹；禁止未引号 ASCII 冒号空格，防止 YAML/安装器解析失败。
- **`CHANGELOG.md` 外置原则**: 版本演进记录放 `CHANGELOG.md`，按需读取，不污染 `SKILL.md` 上下文。
- **命名**: 机器约束强制——Skill 名 hyphen-case，长度 `<=64`，`frontmatter.name` = 目录名。语义分层与命名公式（内容创作链：1–2 音节拼音 + 功能即名 + 无后缀 + 门面仿古定义；编排/工具层：英文连字符功能名；4 音节全拼仅工作流）**唯一全文见 `Skills-Depot/references/skill-naming-pref.md`**（渐进式披露，统一层 AGENTS 只留指针）。既有技能目录名不改。
- **架构偏好**: `references/` 按 `workflows/` / `rubrics/` / `specs/` / `config/` / `templates/` 分层；工作流文件用语义化标记（`@工作流:` / `@步骤N:` / `@验证点`）与 frontmatter（`name` / `description` / `version` / `reads-from` / `writes-to` / `trigger-when`）；多工作流用「决策矩阵」表路由；关键决策/失败回退加 `🔴 CHECKPOINT` / `🛑 STOP` 标记。
- **.gitignore 要点**: `.trae/`、`.backups/`、`__pycache__/`、`reviews/`、`evals/results/`、`.vscode/`、`.idea/` 不入库；`reviews/`、`evals/results/` 是本地产物。

## 质量与文档指针

- **测试**: 采用 Python 内置 `unittest`（零第三方依赖）：
  - `skill-workshop/scripts/tests/test_validator.py`（28 项，覆盖校验器结构契约、连字符顶层键与无 PyYAML 标量类型识别）；
  - `vibe-buddy/scripts/tests/`（`test_vibe_find.py` + `test_properties.py`，共 58 项，覆盖归档索引、`--context` 探针与历史缺陷属性测试）；
  - 仓库级纯版本号一致性检查脚本：`scripts/check_skill_versions.py`（支持 `--root .` / `--staged` / `--skills`，已接入本地 `.git/hooks/pre-commit`）。
- **CI**: 无。原 `.github/workflows/release.yml` 发布流程已于 2026-09-12 退役（仓库定位纯技能集合，分发走 `npx skills add` 直读仓库）；`CHANGELOG.md` / `CHANGELOG.en.md` 降级为纯人类文档，不触发任何自动化。
- **文档指针**: 技能入口 `SKILL.md` / `README.md` / `CHANGELOG.md`；背景、决策历史、质量现状、风险 → [`references/project-overview.md`](references/project-overview.md)；顶层 README 仅作对外介绍，不复述规则。

## 自维护协议

1. 视 `AGENTS.md` 为代码：任何改动规则的变更，须在同一提交/任务中同步更新，否则视为规则漂移。
2. 就近更新：规则写入错误发生处最近的作用域；`references/` 内分层补充，不堆根文件。
3. 提交前自检清单（每次提交前逐项核对）：
   - 命令更名、重构、规范变更后核对本文件准确性，有过期示例立即更新。
   - 版本同步：任一技能 `frontmatter.metadata.version` 升版时，同步根 `README.md` / `README.en.md` 技能列表版本号（易滞后，2026-09-12 教训）。
   - **推送前版本对齐检查**（2026-09-13，2026-12-12 脚本化）：`git push` 前跑 `python scripts/check_skill_versions.py --root .`（或由本地 `pre-commit` 钩子按 `--staged` 自动执行），核对 `metadata.version` = `CHANGELOG.md` 顶部 = 根 README 双语索引 = 技能自身 README 头部声明（若有）；不一致禁止推送，先修再推。
   - README 双语文档：章节平行、顶部互链存在、外部链接连通、不引用已删除路径（如 `skill-reviewer/`）。
4. 周期维护：随版本发布或定期审查，清除失效引用、已关闭事项、废弃约定。
5. 变更留痕：对 `AGENTS.md` 的每次规则改动，在 [`references/agents-decision-log.md`](references/agents-decision-log.md) 追加「旧值 → 处置 → 新值」记录，禁止静默覆盖既有决策。