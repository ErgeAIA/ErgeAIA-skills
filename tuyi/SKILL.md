---
name: tuyi
description: "为徽章与状态位选出可复核的图标（含首选、备选与排除理由），审查整套徽章用法，把设计规范抽成可执行规则，并判断该不该加动效。Use when 需要徽章选型、徽章审查或规范落地。"
disable-model-invocation: true
metadata:
  author: ErgeAIA
  version: "1.2.1"
---

# 图意 · Tuyi

> 图意者，辨图之所指，定其位而择其形。徽章之选，先明其意，而后取象。

## 定位与铁律

把「这个徽章该用什么图标」从审美偏好变成可复核判定：**槽位决定形态，图标库决定候选，度量决定排除，证据决定结论**。本技能选图标不画图标、做审查不改产品代码。

1. **先判槽位，再谈图标**：同一图形在不同槽位含义不同（如 `link-2` 在来源/状态与动作位语义相反），槽位判错后面全错。
2. **既有映射优先，不重挑**：profile 里 `status: locked` 的映射直接沿用，不制造第二套语言。
3. **证据不足就停下**：候选必须来自真实图标库 tags；结论须落到三类证据之一（规范原句 `file:line` / 图标库事实 id+tags+许可+版本 / 16px 视觉度量 IoU 与行上下文），给不出标「未验证」，不编造。

Not for：新画定制图标；纯排版/间距/字体/配色；icon font 打包构建；脱离规范的一次性审美比稿。

## 模式路由

| 模式 | 触发信号 | 主场文件 |
| --- | --- | --- |
| **A 选型** | 要一个具体徽章图标，或在几个候选间犹豫 | `references/selection.md` |
| **B 审查** | 已有徽章系统/一批图标用法要挑错、要优化意见 | `references/review.md` |
| **C 建 profile** | 要把设计规范抽成可执行规则（审查无 profile 时先走轻量抽取） | `references/profile.md` |

动效不是第四模式，而是 A/B 的条件分支：通用动效判据见 `references/motion.md`；「点了要等结果」的过程相位编排（idle→burst→sync→done/error→回落）见 `references/motion-statemachine.md`。

## 底座：六个槽位与判定梯子

| 槽位 | 回答的问题 | 默认形态 | 允许文字 | 可点 |
| --- | --- | --- | --- | --- |
| **状态** | 结论是什么（对/错/待定/缺失） | 纯图标 + Tooltip | 否 | 否 |
| **来源** | 它从哪来（本地/仓库/外部） | 纯图标 + Tooltip | 否 | 否 |
| **计数** | 有几个 | 图标 + 外侧数字 | 仅数字 | 视场景 |
| **筛选** | 是否按条件过滤 | 纯图标，开合只改色 | 否 | 是 |
| **动作** | 点一下会发生什么 | 纯图标按钮 + Tooltip | 否 | 是 |
| **导航** | 会去哪 | 图标（+可选标签） | 可选 | 是 |

判槽两问：**这是事实还是结论？**（来源 vs 状态）**点它会不会发生事？**（动作 vs 状态）。细则与反例见 `references/slot-model.md`。

**判定梯子（何时根本不该用图标）**：① 纯图标 + Tooltip（默认）→ ② 图标 + 短词 → ③ 纯文字胶囊（连续量/需比较）→ ④ 换表述。命中任一退出条件即别硬套图标：无法单名词概括、数值需精确比较、需常显才能决策（Tooltip 不承载常显决策信息）、同排已有 ≥3 个同重图标。

## 模式 A：选型五步（+ 条件动效第 6 步）

1. **判槽位**：定性形态、尺寸、色令牌与 Tooltip。
2. **查既有映射**：profile 中 `locked` 映射直接返回。
3. **检索候选**：`python scripts/iconlab.py search --query "..."` 从真实 tags 检出 ≥3 候选。
4. **排除与度量**：按四类排除（错语义 / 动作状态错位 / 同族轮廓混淆 / 风格许可不合），并用 `iconlab.py measure` 测 16px IoU 与墨量。
5. **给结论 + 渲染页**：输出首选 + 1 备选 + 不建议者与排除理由，必配离线单页 HTML：
   ```bash
   python scripts/iconlab.py render --case case.yaml --out badge.html
   ```
6. **条件动效判定**：仅当涉及真实状态变化/过程反馈时启用，否则明确写「静态，不建议添加」；需动效时按 `references/motion.md` 填 7 字段（或按 `references/motion-statemachine.md` 走过程编排）。

**🔴 CHECKPOINT · 🛑 STOP（歧义停点）**：前两名候选意图匹配分差 < 20% 且存在 16px 轮廓 IoU > 0.75 近邻 → 不自选，用固定三问对齐：① 是**结论**还是**事实**？② 需**扫视即见**还是悬浮/点开即可？③ 同排还有哪几个图标可能被读成它？仍落不下来则并列两案与代价交用户拍板。

## 模式 B：审查四步

1. **取规则**：读 profile（条款含 `file:line`、槽位、locked 映射、pending 冲突）；缺失先走轻量抽取。
2. **跑机器检查**：`python scripts/badge_lint.py --profile ... --target ...`，拿 `file:line` 级 findings（注意 `unchecked` 项不计入 `passed`）。
3. **补人判**：机器查形态，人判语义（槽位错配、错借语义、同排混淆），按 `references/review.md` 控误报。
4. **动效审查**：按 `references/motion.md` 9 项人判（过程编排加查 `references/motion-statemachine.md` 10 项）；源码不足标 `N/A`，无法运行时验证标 `needs-review`。

## 输出契约与交付闸

- **选型卡（模式 A，8 项）**：槽位判定 / 首选与理由 / 备选与代价 / 不建议者与排除原因 / 三段证据 / 歧义处理 / 渲染页路径 / 动效结论（模板：`templates/selection-card.md`）。
- **审查报告（模式 B，6 节）**：审查范围与依据 / 结论摘要 / Findings（含形态与动效，每条带 `file:line`+条款+最小改法）/ 已合规清单 / N/A、needs-review 与待裁决 / 优化建议排序（模板：`templates/review-report.md`）。
- **交付前硬闸**：① 已锁定映射未被重挑，候选附 id/命中词与 16px IoU；② 渲染页 1440×950 无横向溢出、双主题、离线 0 外链、颜色全走变量；③ `unchecked` / `N/A` / `pending` 冲突均如实单列，绝不冒充 PASS；④ 动效先判静态，有动效须写触发、停止、令牌来源与 reduce 降级，未实测运行时标 `needs-review`。

## 失败模式与兜底

| 失败 | 兜底 |
| --- | --- |
| `badge_lint` 含 `unchecked` 或 exit 2 | `unchecked` 必人判复核并单列不计通过；exit 2 先修路径/参数，不当检出问题 |
| 候选 < 3 或 16px IoU 不可算 / `render` 失败 | 扩词仍不足标「未验证」不作首选；渲染失败降级文字规格并标「渲染未验证」 |
| profile 缺失或存在 `pending` 冲突 | 走轻量抽取；冲突按 `interim` 执行并在报告点名，不静默选边 |
| 动效无法运行时验证 / 图标库版本不一致 | 标 `needs-review` 附手工验证清单（不凭 `prefers-reduced-motion` 文本判通过）；跨版本路径标「未验证」 |

## 资源

| 需要时 | 读 |
| --- | --- |
| 槽位细则与反例 / 选型五步与话术 | `references/slot-model.md`、`references/selection.md` |
| 审查四步与误报控制 / 建 profile 与 12 种 check | `references/review.md`、`references/profile.md` |
| 视觉度量与盲测 / 渲染页规格与验收 | `references/evidence.md`、`references/render.md` |
| 通用动效判定与审查 / 过程状态机编排 | `references/motion.md`、`references/motion-statemachine.md` |
| 骨架与输出模板 | `templates/profile.example.yaml`、`templates/case.example.yaml`、`templates/selection-card.md`、`templates/review-report.md` |
| 离线工具链与自测 | `scripts/iconlab.py`、`scripts/badge_lint.py`、`tests/run_selfcheck.py` |

## Gotchas

- **字面义 ≠ 使用义**：`unlink` 用来说「本地插件」会被读成「连接断开」。
- **中英断裂**：中文意图直译易漏 `hard-drive`/`disk`，必须走 `iconlab.py search` 内置意图词表。
- **16px 是考场**：24px 清晰的图标在 16px 可能糊成一团，一切判定以目标槽位尺寸的剪影为准。
- **Tooltip 不是垃圾桶**：需要常显才能做决策的信息不能藏进 Tooltip。
