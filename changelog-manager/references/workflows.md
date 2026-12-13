---
description: 六个快捷命令（+init/+add/+release/+generate/+check/+lang）的执行步骤、单/双语自适应规则、失败处理与 sidecar 字段。
trigger-when: 执行 +init / +add / +release / +generate / +check / +lang 任一快捷命令时
---

# 工作流步骤与失败处理（workflows）

## 语言模式解析（所有命令前置）

每次执行前按以下优先级自动判定当前项目的语言模式（**单语默认，双语自适应**）：

1. 若项目根存在 `.changelog-manager.json` 且含 `bilingual` 字段，按配置执行；
2. 否则，若目录中同时存在 `CHANGELOG.md` 与 `CHANGELOG.en.md`，自动进入**双语模式**；
3. 否则，若仅存在 `CHANGELOG.md`（或空目录执行 `+init` 未指定双语），默认进入**单语模式**（仅维护 `CHANGELOG.md`，不强建 `CHANGELOG.en.md`）；
4. 用户在指令中显式要求「双语 / 中英文 / 开源双语」或使用 `+lang` 时，按要求切换并可落盘配置。

## 1. `+init`（初始化）

1. 检查当前目录是否已有 `CHANGELOG.md` / `CHANGELOG.en.md` 或其他变更记录约定（如 `VERSION.md`）：
   - 已有 `CHANGELOG.md` → **STOP 确认**：覆盖 / 合并 / 取消。
   - 仅有 `VERSION.md` 等其他约定 → 先询问是否迁移或保持现状。
2. 确定语言模式：默认单语（仅创建 `CHANGELOG.md`）；若用户显式要求双语或上游（如 `vibe-buddy`）声明为开源双语项目，同时创建 `CHANGELOG.md` 与 `CHANGELOG.en.md`。
3. 按 `references/templates.md` 写入只含 `[Unreleased]` 的标准骨架（不预写版本号节）；若能通过只读 `git remote get-url origin` 发现仓库地址则填入底部链接。
4. **不静默污染根目录**：默认单语初始化不创建 `.changelog-manager.json`；仅当启用双语或自定义 `tagPrefix` / `keepIssueLinks` / `keepMarkers` 时创建并告知路径。

失败处理：非 git 仓库照常创建（省略底部 compare 链接）；磁盘/权限报错则说明路径并停止。

## 2. `+add`（追加变更到 `[Unreleased]`）

1. 按语言模式读取 `CHANGELOG.md`（双语模式同时读取 `CHANGELOG.en.md`）；目标文件缺失则提示先执行 `+init`。
2. 若缺 `[Unreleased]` 区块，在头部下方自动补齐。
3. 参照 `references/rules.md` 判定分类；分类明显歧义时 **STOP 询问**，不猜测。
4. 单语模式写入 `CHANGELOG.md`（中文分类头）；双语模式先写主语言，再按同构规则翻译写入从语言（英文文件用英文分类头）。

## 3. `+release`（发布归档）

1. 读取 `[Unreleased]` 内容；若为空，提示并询问是否先跑 `+generate` 或取消。
2. 根据变更类型给出 SemVer 建议（含 `BREAKING:` → major；含新增 → minor；仅修复/安全 → patch）与当日 ISO 8601 日期。
3. **STOP 确认**：展示变更摘要与版本号，等用户确认后再写盘。
4. 将 `[Unreleased]` 归档至 `## [VERSION] - YYYY-MM-DD`，重建空 `[Unreleased]`，更新底部链接（双语模式同步处理两文件）。
5. 输出完成清单；可附可选的 `git tag` / Release 参考命令，但绝不代执行。

## 4. `+generate`（从 Git 生成，Plan-Validate-Handoff）

1. **Plan**：读取 `.changelog-manager.json`（若存在），按 `references/rules.md` §3 执行只读 `git describe` / `git log` 提取提交，处理无 tag / 非法 range / 浅克隆 / 非 git 边界，过滤噪音、转写并做归一化幂等去重。
2. **Validate（STOP 确认）**：按 `references/templates.md` §2 输出预览（范围、待写入/已跳过计数、分类预览），等待用户选择「写入 `[Unreleased]` / 指定版本 / 取消」。
3. **Handoff**：确认后写入目标文件（单语写 1 份，双语写 2 份）并输出回执。

## 5. `+check`（规范检查，只读）

1. 读取目标 CHANGELOG 文件（不修改任何文件）。
2. 检查 Keep a Changelog 格式、`[Unreleased]` 存在性、ISO 8601 日期、6 分类合法性、分类标题语言（`[Unreleased]` 与新版本混用判 FAIL，历史已发布区块判 WARN）与底部链接。
3. 若为双语模式，追加检查两文件结构同构（版本集合、各版本日期、分类集合、条目数、底部 link key 一致）。
4. 按 `references/templates.md` §2 输出检查报告与改进项。

## 6. `+lang`（语言与双语模式配置）

- `+lang zh` / `+lang en`：切换主语言（事实源方向）；`+lang single` / `+lang bilingual`：显式切换单语或双语模式。
- 将结果写入项目根 `.changelog-manager.json`（不存在则创建）并回报文件路径。

### 项目配置 `.changelog-manager.json`（按需创建）

```json
{
  "bilingual": true,
  "primaryLang": "zh",
  "keepIssueLinks": false,
  "tagPrefix": "v",
  "keepMarkers": false
}
```

| 字段 | 默认 | 含义 |
| --- | --- | --- |
| `bilingual` | 自动检测（新项目 `false`） | 是否同时维护 `CHANGELOG.en.md` |
| `primaryLang` | `zh` | 双语模式下的事实源语言（`zh` 或 `en`） |
| `keepIssueLinks` | `false` | `+generate` 是否保留 `(#123)` |
| `tagPrefix` | `v` | 底部链接与 compare URL 的 tag 前缀 |
| `keepMarkers` | `false` | 是否在条目尾附 `<!-- cm:hash -->` 辅助幂等 |
