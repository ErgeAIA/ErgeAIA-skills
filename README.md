[Switch to English](README.en.md)

# ErgeAIA-skills

遵循 [Agent Skills 官方规范](https://agentskills.io/) 的生产级 Agent Skill 合集——覆盖 AI 编程协作、Skill 工程评测、界面视觉与矢量图形等高频工作流，每个技能均在真实项目中打磨验证，可直接安装使用。

## 技能导航（按使用场景排列）

> **调用说明**：日常高频协作类技能（`vibe-buddy`、`git-manager`、`changelog-manager`）支持意图或快捷指令自动触发；重型评测与单次视觉/工具类技能已启用 `disable-model-invocation: true`，平时不占模型上下文，可通过 `/技能名` 显式调用。

### 1. AI 编程与项目协作

用于日常编码协作、项目上下文沉淀、Git 安全护栏与文档维护的核心工具链。

| 技能 | 一句话 | 使用示例 | 版本 |
|------|--------|----------|------|
| [vibe-buddy](vibe-buddy/) | AI 编程全过程的项目侧协作管理：AGENTS.md 契约、进度 / 交接 / 经验、开发类项目只读审查（全项目 / 变更集 / 安全）、档案体检与检索、编码需求编译（按需 EARS）、发布契约 | `vibe-init` | v1.16.0 |
| [git-manager](git-manager/) | Git 工作流安全护栏：分支、提交、合并与 `.gitignore` 按规范执行，危险操作强制二次确认 | `帮我把这些修改提交成一个规范的 commit` | v1.3.4 |
| [changelog-manager](changelog-manager/) | 按 Keep a Changelog 规范维护更新日志（单语默认、双语自适应），支持从 git 提交只读提取与版本归档 | `+add 新增了用户登录功能` | v2.3.0 |
| [shuxu](shuxu/) | 书序：为代码项目撰写或优化 README（默认中文主文件、开源可配英文版），只写可溯源到源码与清单的事实，命令逐条标注验证状态 | `帮我给这个项目写个 README / 优化我的项目 README` | v1.2.1 |

### 2. Agent Skill 工程与本地模型评测

面向 Skill 开发者、本地大模型部署者与逆向工程场景的专业工作台。

| 技能 | 一句话 | 使用示例 | 版本 |
|------|--------|----------|------|
| [skill-workshop](skill-workshop/) | Agent Skill 全生命周期工作台：创建、评审、优化、重构、校验与打包，形成规格闭环 | `优化这个 skill：改完给我 Before/After` | v2.9.1 |
| [local-model-eval](local-model-eval/) | 本地模型评测：硬件适配闸门（能不能跑）+ 四维能力评测（数学 / 指令遵循 / 幻觉 / 工具调用），全程离线程序化判分并产出可下钻报告 | `测一下我这个 Qwen2.5-14B Q4_K_M 的四维能力` | v1.0.3 |
| [rea-pilot](rea-pilot/) | REA 接入领航：把 REA 逆向 MCP 工具装入当前编程助手并做三问验通，按目标选路、排障、回滚与安全加固 | `帮我装好 REA 并证明真的连上了` | v1.2.1 |

### 3. 界面视觉、图标与矢量图形

用于 UI 配色可读性审查、徽章图标选型与位图转可编辑矢量图的视觉工具组。

| 技能 | 一句话 | 使用示例 | 版本 |
|------|--------|----------|------|
| [shese](shese/) | 设色：按阅读场景审查并优化既有配色，或由一句话风格意图/名字生成命名主题与可直接预览效果的场景页面 | `帮我看这套深色主题晚上读着累不累；或：做一套安静的低彩度深色编辑器配色` | v1.2.2 |
| [tuyi](tuyi/) | 图意：为徽章与状态位选出可复核的图标（首选、备选与排除理由）、审查整套徽章用法，并生成状态机交互演示页 | `给「本地插件」配个徽章图标，它是来源标记不是状态` | v1.2.1 |
| [raster-to-svg](raster-to-svg/) | 位图描摹成可编辑 SVG：逐轮廓在折线与曲线间择引擎、保留内腔孔洞，并用真渲染器核验保真分 | `把这排字的 PNG 描成 SVG，直角别描圆，并给我顶点坐标` | v0.1.1 |

### 4. 个人学习与趣味工具

轻量级个人反思与评论区娱乐整活小工具（非工程生产主线，按需自取）。

| 技能 | 一句话 | 使用示例 | 版本 |
|------|--------|----------|------|
| [moxian](moxian/) | 默现：照出对话里「以为懂、其实没内化」的默会知识缺口，提炼成可沉淀复查的认知卡 | `默现：照一下我没懂的` | v0.3.1 |
| [zuiti](zuiti/) | 嘴替（趣味整活）：针对杠精/挑刺评论生成不带脏字、戳中逻辑破绽的体面回击（默认六风格各 1 条，指定风格给 3 条） | `嘴替：帮我回这句「你这水平还敢开源？」` | v0.5.0 |

## 快速开始

### 安装技能

```bash
# 安装本仓库中的所有技能
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills

# 查看仓库中可安装的技能列表
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --list

# 按需安装单个技能（以 vibe-buddy 为例）
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill vibe-buddy
```

## 作者信息

<table>
<tr>
<td align="center" valign="middle" width="220">
<img src="https://github.com/ErgeAIA.png" width="100" style="border-radius: 50%"><br>
<b>宝藏二哥AIA / ErgeAIA</b><br>
<sub>生命不息，折腾不止</sub>
</td>
<td valign="middle" style="padding-left: 18px;">

**关于我**：独立开发者 / 全栈工程师 / ComfyUI 爱好者 / Vibe Coding 实践者<br>
**技术栈**：Tauri · Rust · React · Python · Claude · ZCode · Workbuddy<br>
**理念**：三无分享 — 无门槛、无套路、无保留

**链接**：
📺 [B 站](https://space.bilibili.com/67221461) · [知乎](https://www.zhihu.com/people/meli55a/posts) · 微信公众号(ErgeAIA)<br>
🐙 [GitHub](https://github.com/ErgeAIA) · [Gitee](https://gitee.com/ErgeAIA)<br>
📦 精选项目：[ErgeMD](https://github.com/ErgeAIA/ErgeMD) · [ErgeHash](https://github.com/ErgeAIA/ErgeHash) · [catapult-cn](https://github.com/ErgeAIA/catapult-cn)

</td>
</tr>
</table>

---

<div align="center">

如果 ErgeAIA-skills 帮到了你，欢迎点个 Star 鼓励一下！

</div>

## 许可证

MIT License — 详见 [LICENSE](LICENSE)。

## 致谢

本项目的技能评审方法论最初受 [base44/skills](https://github.com/base44/skills) 的 `spec.md` 启发，相关规范已整合进 `skill-workshop`。感谢原作者的开源贡献。

## 相关链接

- [Agent Skills 官方规范](https://agentskills.io/)
- [ErgeAIA 组织](https://github.com/ErgeAIA)
