[Switch to English](README.en.md)

# ErgeAIA-skills

遵循 [Agent Skills 官方规范](https://agentskills.io/) 的生产级 Agent Skill 合集——每个技能都经过真实工作流打磨，可直接安装使用。

## 技能列表

| 技能 | 一句话 | 使用示例 | 版本 |
|------|------|----------|------|
| [skill-workshop](skill-workshop/) | Agent Skill 全生命周期工作台：创建、评审、优化、重构、校验、打包 | `优化这个 skill：改完给我 Before/After` | v2.9.1 |
| [vibe-buddy](vibe-buddy/) | AI 编程全过程的项目侧协作管理：AGENTS.md 契约、进度 / 交接 / 经验、开发类项目只读审查（全项目 / 变更集 / 安全）、档案体检与检索、编码需求编译（按需 EARS）、发布契约 | `vibe-init` | v1.16.0 |
| [git-manager](git-manager/) | Git 工作流安全护栏：分支、提交、合并按规范走，危险操作强制二次确认 | `帮我把这些修改提交成一个规范的 commit` | v1.3.4 |
| [changelog-manager](changelog-manager/) | 按 Keep a Changelog 规范维护更新日志（单语默认、双语自适应），可从 git 提交提取与版本归档 | `+add 新增了用户登录功能` | v2.3.0 |
| [shuxu](shuxu/) | 书序：为代码项目写 / 优化 README（默认中文、开源可配英文版），只写能溯源到清单文件与源码的事实，命令逐个标注是否已运行验证 | `帮我给这个项目写个 README / 优化我的项目 README` | v1.2.1 |
| [shese](shese/) | 设色：审查并优化既有配色，也能只凭一句风格意图或一个名字/故事生成新配色，给出可读性判定、最小改动方案、命名主题导出与可直接看效果的场景预览页 | `帮我看这套深色主题晚上读着累不累；或：做一套安静的低彩度深色编辑器配色` | v1.2.2 |
| [rea-pilot](rea-pilot/) | REA 接入领航：装好并连到自己的 Agent、装前体检、装前出计划等确认、三问验证真的连上、逆向选路、逆向反推防护 | `帮我装好 REA 并证明真的连上了` | v1.2.1 |
| [tuyi](tuyi/) | 图意：为徽章与状态位选出可复核的图标（首选、备选与排除理由），审查整套徽章用法，把设计规范抽成可执行规则，并判断该不该加动效（含过程型状态机编排） | `给「本地插件」配个徽章图标，它是来源标记不是状态` | v1.2.1 |
| [moxian](moxian/) | 照出「以为懂、其实没内化」的认知缺口，落一份可沉淀的认知卡 | `默现：照一下我没懂的` | v0.3.1 |
| [zuiti](zuiti/) | 嘴替：生成不带脏字、戳中逻辑破绽的体面回击（默认六风格各 1 条，指定风格给 3 条） | `嘴替：帮我回这句「你这水平还敢开源？」` | v0.5.0 |
| [raster-to-svg](raster-to-svg/) | 位图描摹成可编辑 SVG：逐轮廓在折线与曲线间择引擎、保留孔洞、用真渲染器核保真度 | `把这排字的 PNG 描成 SVG，直角别描圆，并给我顶点坐标` | v0.1.1 |
| [local-model-eval](local-model-eval/) | 本地模型评测：硬件适配闸门（能不能跑）+ 四维能力评测（跑得怎么样），程序化判分全程离线，产出可逐题下钻的报告 | `测一下我这个 Qwen2.5-14B Q4_K_M 的四维能力` | v1.0.3 |

## 快速开始

### 安装技能

```bash
# 安装本仓库中的所有技能
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills

# 安装指定技能（使用 --skill 参数）
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill skill-workshop
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill vibe-buddy
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill git-manager
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill changelog-manager
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill shuxu
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill shese
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill rea-pilot
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill tuyi
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill moxian
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill zuiti

# 列出仓库中可安装的技能
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --list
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
