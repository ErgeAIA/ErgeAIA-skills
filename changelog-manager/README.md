# changelog-manager

<p align="center">
  <img src="assets/banner.svg" alt="changelog-manager" width="100%">
</p>

**v2.3.0** · 项目更新日志（Changelog）维护助手——按 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/) 与 [SemVer](https://semver.org/lang/zh-CN/) 规范记录每个版本的显著变动，**单语默认、双语自适应**。

## 核心功能

- **单语默认，双语自适应**：普通/私有项目只维护 `CHANGELOG.md`，不强建英文文件与隐藏配置；检测到已有 `CHANGELOG.en.md`、显式要求双语或通过 `+lang bilingual` 开启时，自动同步中英文并校验结构同构
- **Git 只读提取与幂等生成**：从 `git log` 过滤噪音、转写为人读条目并做归一化去重，绝不代执行 `commit` / `tag` / `push`
- **日常追加与发版归档**：`+add` 追加至 `[Unreleased]`，`+release` 给出 SemVer 建议并归档
- **规范化检查**：`+check` 只读核查格式、ISO 日期、分类头语言（中文文件中文头 / 英文文件英文头）、版本链接与双语同构

## 怎么用

下表按实际**使用时间线**排列（初始化与语言配置 → 日常录入与提取 → 规范检查 → 发版归档），每行都是你可以直接对它说的话：

| 能力 / 场景 | 一句话方法 | 示例用法提示词 |
| --- | --- | --- |
| 初始化 CHANGELOG | `+init` 默认建单语 `CHANGELOG.md`（可指定双语） | `+init 我的项目` 或 `+init 我的项目（双语）` |
| 切换语言/模式 | `+lang` 切换 `zh`/`en` 或 `single`/`bilingual` | `+lang bilingual` 或 `+lang en` |
| 追加变更到 Unreleased | `+add` 自动分类写入（双语项目自动同步） | `+add 新增了用户登录功能` |
| 从 git 提交生成变更 | `+generate` 只读提取、去重、预览确认后写入 | `+generate v1.0.0..v1.1.0` |
| 检查规范性 | `+check` 查格式、日期、分类头语言与双语同构 | `+check` |
| 发布版本、归档 Unreleased | `+release` 给 SemVer 建议并更新链接 | `+release 1.2.0` |
| 边界：过程流水或 git 操作 | 不归本技能 | `帮我打个 git tag 并推上去`（交 `git-manager`） |

## 快捷命令

| 命令 | 说明 |
| --- | --- |
| `+init` | 初始化只含 `[Unreleased]` 的标准骨架（默认单语，可指定双语） |
| `+lang` | 切换主语言（`zh`/`en`）或模式（`single`/`bilingual`） |
| `+add` | 分类并追加变更到 `[Unreleased]` |
| `+generate` | 只读分析 `git log`，预览待写入与已跳过项，确认后写入 |
| `+check` | 只读规范检查（双语模式下追加结构同构检查） |
| `+release` | 确认版本号后归档 `[Unreleased]` 并更新底部链接 |

## 可选项目配置（`.changelog-manager.json`）

默认单语初始化不创建该文件；启用双语或自定义规则时按需生成：

```json
{ "bilingual": true, "primaryLang": "zh", "keepIssueLinks": false, "tagPrefix": "v", "keepMarkers": false }
```

## 项目结构

```text
changelog-manager/
├── SKILL.md                      # AI 运行时主文档（路由 + 硬约束）
├── CHANGELOG.md                  # 技能版本演进
├── README.md                     # 中文说明
├── README.en.md                  # 英文说明
├── assets/
│   ├── banner.json
│   └── banner.svg
└── references/
    ├── workflows.md              # 6 命令执行步骤、单/双语自适应与失败处理
    ├── rules.md                  # 分类边界、Git 提取幂等与双语分类头 SSOT
    ├── templates.md              # 中英最小标准骨架与关键输出契约
    └── trigger-test-set.md       # 触发回归测试集
```

## 相关规范

- [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)
- [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
- [Conventional Commits](https://www.conventionalcommits.org/)

## License

MIT
