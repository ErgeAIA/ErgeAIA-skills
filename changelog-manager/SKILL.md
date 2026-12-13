---
name: changelog-manager
description: "按 Keep a Changelog 规范生成并维护项目 CHANGELOG（单语默认、双语自适应），支持从 git 提交提取、版本归档与规范检查。Use when 用户说更新日志、变更记录、发版记录、版本历史，或直呼 +init、+add、+release、+generate、+check。"
metadata:
  author: ErgeAIA
  version: "2.3.0"
---

# changelog-manager

## 定位

按 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/) 与 [SemVer](https://semver.org/lang/zh-CN/) 维护项目更新日志：把零散开发变动或 git 历史转写为面向使用者的清晰记录。

**单语默认、双语自适应**：
- 默认单语维护 `CHANGELOG.md`（不强迫私有或单语项目建英文文件与隐藏配置）。
- 检测到已有 `CHANGELOG.en.md`、用户显式要求双语、或 `.changelog-manager.json` 开启 `bilingual: true` 时，自动双语同步并保证两文件结构同构。

## 快捷命令与路由

| 命令 | 动作 | 必停确认（CHECKPOINT） |
| --- | --- | --- |
| `+init` | 初始化只含 `[Unreleased]` 的标准骨架 | 覆盖已有 `CHANGELOG.md` 或存在 `VERSION.md` 时 |
| `+add` | 分类并追加变更条目到 `[Unreleased]` | 分类有明显歧义时 |
| `+release` | 将 `[Unreleased]` 归档至新版本并更新链接 | 展示摘要与 SemVer 建议，确认版本号后写入 |
| `+generate` | 只读分析 `git log`，过滤噪音并幂等生成预览 | 展示待写入/已跳过预览，确认写入目标后落盘 |
| `+check` | 只读检查格式、分类头语言、链接与双语同构 | 无（只读） |
| `+lang` | 切换主语言（`zh`/`en`）或模式（`single`/`bilingual`），写入 `.changelog-manager.json` | 无 |

自然语言请求（如「帮我写更新日志」「从 git 生成发版记录」）按意图映射到上述对应命令执行。

## 核心硬约束

1. **面向人读，不贴流水**：只记影响外部行为的变更；去掉 `feat:` 等前缀与 commit hash，跳过 merge / style / 内部重构 / CI 噪音；`perf` 默认保留归 `Changed`。
2. **标准六分类与语言分离**：仅用 `Added / Changed / Deprecated / Removed / Fixed / Security`。**中文 `CHANGELOG.md` 必须用中文分类头（`### 新增/变更/弃用/移除/修复/安全`），英文 `CHANGELOG.en.md` 必须用英文分类头**，禁止混用。
3. **日期与破坏性标注**：日期强制 ISO 8601（`YYYY-MM-DD`）；破坏性变更归 `Changed` 并统一以 `BREAKING: ` 开头；撤回版本标 `[YANKED]`；`[Unreleased]` 始终保留。
4. **Git 严格只读与幂等**：仅允许只读 `git log` / `git describe` / `git remote`，**绝不执行 `commit` / `add` / `push` / `tag` / 发布命令**；`+generate` 必须归一化去重，同一 range 二次执行应为 0 条待写入；无 git 时支持纯手动模式。
5. **非破坏与零隐式污染**：修改/删除已发布版本前必须先说明原因并等确认；默认单语 `+init` 不静默创建 `.changelog-manager.json`；所有产物只落调用方项目目录。

## 按需参考文档

| 文件 | 何时加载 |
| --- | --- |
| `references/workflows.md` | 执行任一快捷命令（`+init` / `+add` / `+release` / `+generate` / `+check` / `+lang`）时 |
| `references/rules.md` | 判定分类边界、执行 `+generate` 过滤/去重，或核对双语分类头与翻译约定时 |
| `references/templates.md` | 生成 CHANGELOG 骨架、`+generate` 预览、`+release` 确认或 `+check` 报告时 |
| `references/trigger-test-set.md` | 修改 `description` 后做触发回归验证时 |

## 非目标

- 不替代 `git-manager` 维护 commit message、分支或执行 `git tag` / `push` / GitHub Release
- 不维护 3+ 语种国际化更新日志（仅支持中文与英文）
- 不承接过程流水日志（项目进度/决策记录归 `vibe-buddy`）

## 验证闭环

交付前自检：格式符合 Keep a Changelog（含 `[Unreleased]` 与 ISO 日期）→ 分类头语言与文件语言一致 → `+generate` 预览含待写入/已跳过计数且未越权执行写 git 命令 → 双语模式下两文件版本/日期/分类/条目数/link key 结构同构。
