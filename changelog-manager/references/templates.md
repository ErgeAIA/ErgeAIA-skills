---
description: 中英文 CHANGELOG 最小标准骨架（含 YANKED 写法）与 +generate / +check 核心输出字段。
trigger-when: 初始化 CHANGELOG、生成 +generate 预览、+release 确认或 +check 检查报告时
---

# 模板与输出契约（templates）

## 1. 标准 CHANGELOG 骨架

### 中文版（`CHANGELOG.md`）

```markdown
# 更新日志

本项目所有值得注意的变更都记录在此文件中。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
并且本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

## [VERSION] - YYYY-MM-DD

### 新增
- 变更描述

### 变更
- 变更描述

### 修复
- 变更描述

[Unreleased]: https://github.com/USER/REPO/compare/vVERSION...HEAD
[VERSION]: https://github.com/USER/REPO/releases/tag/vVERSION
```

### 英文版（`CHANGELOG.en.md`，仅双语模式需要）

```markdown
# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [VERSION] - YYYY-MM-DD

### Added
- Change description

### Changed
- Change description

### Fixed
- Change description

[Unreleased]: https://github.com/USER/REPO/compare/vVERSION...HEAD
[VERSION]: https://github.com/USER/REPO/releases/tag/vVERSION
```

### 骨架要点

- `[Unreleased]` 区块必须始终存在（初始化时只建 `[Unreleased]`，不预写版本号节）。
- 空分类省略标题；日期强制 ISO 8601（`YYYY-MM-DD`）。
- 撤回版本在标题末尾标注 `[YANKED]`：`## [1.2.0] - 2026-03-28 [YANKED]`，并在下方用引用块说明撤回原因与替代版本。
- 能从 `git remote get-url origin` 推断仓库地址时自动生成底部链接；无 remote 时省略或标占位提示。

## 2. 关键命令输出契约（只固定必含字段，不硬套长模板）

| 命令 | 必含输出字段 |
| --- | --- |
| **`+generate` 预览** | ① 提取范围（起始/结束、原始提交数/过滤后条数、浅克隆 WARN 若适用）；② 统计行（待写入 / 已存在跳过 / 合计）；③ 按目标语言模式展示分类预览（单语展 1 份，双语展中英各 1 份）与已跳过重复项；④ 确认选项（写入 `[Unreleased]` / 指定版本 / 取消） |
| **`+release` 确认** | ① 建议/选定版本号 + SemVer 理由 + ISO 日期；② `[Unreleased]` 各分类条目摘要（确认后归档）；③ 写入完成清单与可选后续手工命令（`git tag` / Release，本技能不代执行） |
| **`+check` 报告** | ① 结构检查表：格式规范、`[Unreleased]`、ISO 日期、分类名称、分类标题语言（新写入 FAIL / 历史遗留 WARN）、版本链接；② 若为双语模式，追加双语结构同构检查（版本集合 / 日期 / 分类集合 / 条目数 / link key）；③ 具体问题定位与可执行改进项 |
