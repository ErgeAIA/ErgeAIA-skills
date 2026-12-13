---
description: 变更分类边界、Git 提交提取与幂等规则、双语分类头唯一对照表与格式约定。
trigger-when: 执行 +add / +generate / +check，或需要核对分类边界、Git 过滤映射、双语分类头对照时
---

# 变更规则库（rules）

本文件收敛分类边界、Git 提取与双语一致性的唯一真源，不复述 Keep a Changelog 常识定义。

## 1. 分类边界判定

语义分类仅用 6 类：`Added` / `Changed` / `Deprecated` / `Removed` / `Fixed` / `Security`。

- **安全优先**：安全漏洞修复或安全依赖升级归 `Security`，不归 `Fixed`。
- **破坏性变更**：归 `Changed`，条目统一以 `BREAKING: ` 开头（不混用 emoji 前缀）；已移除旧接口归 `Removed`。
- **行为变更 vs 修复**：修 bug 归 `Fixed`；调整默认值、排序逻辑或性能优化（含 `perf`）归 `Changed`。
- **重新实现已移除功能**：对用户而言是新能力，归 `Added`。
- **单条单分类**：混合多类时拆成多条，或按优先级 `Security > Fixed > Changed > Added > Deprecated > Removed` 归入最显著分类。
- **不记录的噪音**：代码格式化、注释、变量重命名、不影响外部行为的内部重构、CI/CD 调整、`.gitignore` 变更。

## 2. 双语分类头唯一对照表（SSOT）

**中文文件 `CHANGELOG.md` 必须使用中文分类头；英文文件 `CHANGELOG.en.md` 必须使用英文分类头，禁止混用。**

| 英文（`CHANGELOG.en.md`） | 中文（`CHANGELOG.md`） |
| --- | --- |
| `### Added` | `### 新增` |
| `### Changed` | `### 变更` |
| `### Deprecated` | `### 弃用` |
| `### Removed` | `### 移除` |
| `### Fixed` | `### 修复` |
| `### Security` | `### 安全` |

双语翻译硬约束：
- 保留技术专有名词原文（API、SDK、CLI、JSON、OAuth、语言/框架名等）、版本号、ISO 日期、URL 与占位符。
- 破坏性变更统一保留 `BREAKING: ` 前缀。
- 主语言（默认 `zh`，可由 `.changelog-manager.json` 的 `primaryLang` 切换）为事实源，从语言据此生成，保证版本集合、日期、分类集合、条目数与底部 link key 结构同构。

## 3. Git 提取、过滤与幂等规则（`+generate`）

所有 git 命令严格**只读**，绝不执行 `commit` / `add` / `push` / `tag`。

### 3.1 只读命令参考

```bash
# 获取最近 tag
git describe --tags --abbrev=0

# 获取上次 tag 至今的提交标题与短 hash（用于内部去重）
git log <start>..HEAD --pretty=format:"%h%x09%s"

# 需要正文（如检测 BREAKING CHANGE footer）时
git log <start>..HEAD --pretty=format:"%h%x09%s%n%b%n---END---"
```

### 3.2 过滤与 Conventional Commit 映射

| 提交类型 / 模式 | 处置 | 映射分类 |
| --- | --- | --- |
| `feat` / `feature` / `add` | 保留 | `Added` |
| `fix` / `bugfix` / `bug` | 保留 | `Fixed` |
| `perf` / `change` / `update` / `improve` | 保留 | `Changed` |
| `breaking` / 含 `!:` 或 `BREAKING CHANGE` footer | 保留 | `Changed`（标注 `BREAKING: `） |
| `deprecate` | 保留 | `Deprecated` |
| `remove` / `delete` | 保留 | `Removed` |
| `security` / `vulnerability` / 安全依赖修复 | 保留 | `Security` |
| `Merge *` / `chore` / `style` / `refactor`（无外部影响）/ `test` / `docs`（非用户文档）/ `ci` / `build` / `wip` / `bump version` | 默认跳过 | — |

无前缀提交按实际外部影响归类；依赖升级涉及安全修复归 `Security`，否则归 `Changed`。

### 3.3 转写纪律

1. 去掉 `feat(scope):` 等技术前缀与原始 commit hash；默认剥离 `(#123)`（仅当 sidecar `keepIssueLinks: true` 时保留）。
2. 转写为面向使用者的自然语言（`[动词] + [对象] + [用户可见影响]`），不直接粘贴原始 commit 标题。
3. 落盘时按目标文件语言写入对应分类头（中文文件写 `### 新增` / `### 变更` / `### 修复`，英文文件写 `### Added` / `### Changed` / `### Fixed`）。

### 3.4 边界与幂等

- **无 tag**：`git describe` 失败时不得抛裸错，询问用户是否改用全部历史（默认 `--max-count=200`，超出要求收窄 range）。
- **非法 / 反向 range**：列出本地 tags 请用户选择，无法解析则取消写入。
- **浅克隆**：存在 `.git/shallow` 时在预览顶部输出 WARN（历史可能不完整）。
- **非 git 目录**：提示失败并建议改用 `+add` 手动模式。
- **幂等去重**：Plan 阶段内部保留 hash 仅用于去重（默认不写入正文，仅 `keepMarkers: true` 时尾注 `<!-- cm:hash -->`）；写入前与目标区块已有条目做空白归一化比对，预览必须分列「待写入 / 已存在跳过 / 合计」，同一 range 二次执行应为 0 条待写入。
