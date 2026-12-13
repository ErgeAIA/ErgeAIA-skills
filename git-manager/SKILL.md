---
name: git-manager
description: "提供规范的 Git 操作流程，并在删除变更、改写历史或强制推送等高风险操作前要求用户明确确认。Use when 用户准备提交代码、创建或切换分支、合并、推送、拉取、rebase、维护 .gitignore 忽略规则，或遇到 Git 错误。"
metadata:
  author: ErgeAIA
  version: "1.3.4"
---

# Git 工作流管理

## 使用场景

- **触发**：提及 commit / branch / merge / rebase / PR / push / pull / `.gitignore`；询问分支命名或提交信息；遇到 Git 错误；准备执行危险操作；完成改动准备提交；新增或修正忽略规则。
- **不适用**：纯代码编写、代码内容编辑或格式化（`.gitignore` 除外）、不涉及版本控制的架构讨论。

## 核心原则

1. **安全第一**：所有危险操作必须获得用户明确确认后才执行。
2. **可追溯**：每个提交必须有清晰的 Conventional Commits 信息，禁止空信息提交。
3. **最小干预**：不修改用户未请求的代码或文件；`.gitignore` 只做被请求或初始化委托的追加，只追加不重写。

## 分支管理

- 禁止直接在 `main` 分支开发；从最新 `main` 创建功能分支。
- 若用户已在 `main` 且有未提交改动，先 `git stash` 或 `git switch -c <分支>` 迁出，勿强制丢弃工作区。
- 分支命名：`<type>/<description>`（`feature` / `fix` / `docs` / `refactor` / `test` / `chore`；扩展：`hotfix` 从 `main` 拉取并直接回 `main`，`release` 用于发布准备）。

## 提交规范（四步生成流程）

处理「帮我提交」类请求，按四步执行（详细命令见 `references/commit-message-flow.md`）：

1. **分析 diff**：`git status --porcelain` 看变更概览；已暂存看 `git diff --staged`，未暂存看 `git diff`。
2. **分组暂存**：一个逻辑单元一个提交；用 `git add <路径>` / `git add -p` 选择；**绝不提交密钥**（`.env` / credentials / 私钥 / 连接串）。
3. **判定三要素**：`Type` → `Scope`（可选）→ `Description`（祈使语气、首字母小写、结尾不加句号、≤50 字符）。
4. **执行提交**：单行 `git commit -m "<type>(<scope>): <description>"`；需 body/footer 时跨平台优先使用多个 `-m` 参数（如 `git commit -m "<标题>" -m "<正文>"`），Bash 环境亦可用 heredoc。

- 破坏性变更两种标注：`<type>!`（如 `feat!`），或 footer `BREAKING CHANGE: <说明>`。
- 类型完整清单与示例见 `references/conventional-commits.md`。

## 忽略规则维护

新增或修正 `.gitignore` 时（详细判定、验收与失败处理见 `references/gitignore.md`）：

1. **只读采集**：栈信号（lockfile / manifest）、`git status --porcelain` 未跟踪文件、`git ls-files -ci --exclude-standard` 已追踪命中、现有 `.gitignore` 全文。
2. **按栈追加**：用 GitHub 官方模板组合，只追加缺失条目，保留用户已有顺序与 `!` 例外，不重写整文件。
3. **碰撞检查（必做）**：写入后跑 `git ls-files -ci --exclude-standard`；命中已追踪文件逐条报告交用户裁决，**禁止自动 untrack**；需保留追踪时注意父目录规则（`dist/` + `!dist/app.js` 无效，须 `dist/*` + `!dist/app.js`）。
4. **密钥**：已被追踪的密钥文件只报告并建议轮换凭据，不改写历史。

## 合并策略

- 优先使用 Squash and merge；合并前确保分支同步到最新 `main`。

## 危险操作（必须二次确认）

以下操作必须先向用户明确说明影响，获得确认后才执行（详细影响与恢复预案见 `references/dangerous-operations.md`）：

- `git push --force`（**禁止向 `main`/`master` 强推**）
- `git branch -D`
- `git reset --hard`
- `git rebase -i` / `git commit --amend`（改写提交历史）
- `git commit --no-verify`（仅用户明确要求时）
- 修改 `git config`（先说明全局 / 仓库级影响范围）
- 删除未提交变更（含 `git stash drop` / `git clean -f` / `git checkout --` 等不可逆丢弃）

## 执行流程

```text
1. 确认当前分支状态（git status / git branch）
2. 确定操作类型并告知用户将做什么
3. 危险操作：等待用户明确确认
4. 执行并输出结果
```

## 示例

**输入**：`帮我提交这些改动`

**输出**：

```text
操作：git commit
分支：feature/user-login
变更文件：3 个

建议提交信息：
feat(auth): add JWT token validation

确认提交吗？
```
