---
name: local-model-eval
description: "评测本地部署模型（llama.cpp、LM Studio、Ollama 等 OpenAI 兼容端点）的四维能力并产出可交互 HTML 报告，也能评估本机硬件能跑的模型规模、量化与上下文档位。Use when 用户要测本地模型能力、对比两个量化或模型、验证量化掉点、跑 benchmark，或问这台机器能跑多大参数或哪个量化、要不要升级显存或内存。"
disable-model-invocation: true
metadata:
  author: ErgeAIA
  version: "1.0.3"
---

# local-model-eval

## 定位

本地模型评测与硬件适配的**执行器**（非方法论读物）。核心立场：**可复现的产物链优先于分数**——每个分数都必须能追溯到原始响应、提示词哈希、模型标识与 seed；硬件结论必须逐项标注数据来源，做不到就不出结论。

两条工作流**互不依赖**，按用户意图单独触发：
- **工作流 A（能力评测）**：模型已跑起来，测数学推理 / 指令遵循 / 事实性与幻觉 / 工具调用四维能力、验证量化掉点或配对比较。
- **工作流 B（硬件适配）**：模型未定或考虑升级，评估显存/内存能跑的模型规模、量化与上下文四态矩阵。

Not for: 训练侧评测（loss/perplexity）、纯吞吐压测（用 `llama-bench`）、需要人工主观打分的开放式创作质量。

## 工作流 A：能力评测

严格按序执行；每步有产物，产物不全不进下一步。标记语义：**🛑 STOP** = 阻断交还用户；**🔴 CHECKPOINT** = 确认/核对后再继续。

1. **探测服务与运行时事实**
   ```bash
   python scripts/eval.py probe --base-url http://127.0.0.1:8080/v1
   ```
   - 必须看到 `ok: true` 且 `models` 非空。
   - 后端为 `llama.cpp` 时，`props.chat_template_present` 必须为 `true`；为 `false` → 🛑 **STOP**，提示给 `llama-server` 加 `--jinja` 重启并重跑 `probe`。
   - 后端为 LM Studio / Ollama 等 `openai-compatible` 端点时，`/props` 不可用不阻断，但须在结论中注明模板与 build 信息缺失。
   - 探测失败 → 🛑 **STOP**，输出启动命令，等服务就绪重跑 `probe` 通过。
2. **确认题库**：`python scripts/eval.py tasks`（默认四维各 16 题共 64 题；加题规范见 `references/task-schema.md`）。
3. **跑评测**：
   ```bash
   python scripts/eval.py run --base-url http://127.0.0.1:8080/v1 --out evals/results/q4km
   ```
   默认 `temperature=0`、`seed=20260101`、`max_tokens=768`，中断重跑自动续跑；局部维度加 `--dims math,tools`。产出 `raw.jsonl`、`scores.jsonl`、`summary.json`、`manifest.json`、`report.html`。
4. **看分数前先看边界（🔴 CHECKPOINT）**：报告分数前先读「这些数字不代表什么」与 `references/measurement-contract.md`。
   - 两次运行差异小于置信区间宽度 → 不构成有效差异，不下「A 比 B 强」结论；
   - 任一维度 `errors > 0` → 标「不完整」，总分不作结论；
   - 幻觉率与弃答率联看（弃答率 0 且幻觉率高 = 硬猜）。
5. **负对照（可选但强烈建议，🔴 CHECKPOINT）**：仅改一个变量（Q2_K / 更小模型 / `temperature=2.0` 三选一）跑 `run` + `compare`，确认弱配置显著掉分（p < 0.05），否则先修题库/判分器。
6. **人工复判（可选）**：`export-recheck` → 填 `manual_pass_0or1` → `recheck`；`kappa < 0.85` 的维度降级为「参考」，不一致条目补入 `scripts/selftest.py`。
7. **配对比较（换模型/换量化，🔴 CHECKPOINT）**：下「A 比 B 好」结论前核对 `manifest.json` 除模型/量化外配置一致且 McNemar 精确检验 `p < 0.05`（绝不用均值差替代）：
   ```bash
   python scripts/eval.py compare --a evals/results/q4km --b evals/results/q8 --label-a Q4_K_M --label-b Q8_0
   ```

## 工作流 B：硬件适配（独立，非 A 的前置）

```bash
python scripts/eval.py probe-hw --out evals/hardware.json
python scripts/eval.py hardware --hardware evals/hardware.json --models <模型清单.json> --out evals/hardware-report.html
```

- 模型清单需给 `name` / `params_b` / `layers` / `kv_heads` / `head_dim` / `kv_bytes` 及各量化实际权重（GiB；缺失按参数量估算并标「估算」）。MLA / 滑动窗口等非标准注意力须显式声明 `attention` 字段，不硬套标准 KV 公式。
- 四态：`显存内` / `部分卸载` / `仅 CPU` / `放不下`；数据缺口标「数据不足，暂不判定」（不是第五态）。
- 目标落「放不下」→ 🛑 **STOP**，列出缺口与预计失败阶段，先降量化/上下文再决定是否进工作流 A；落「仅 CPU」→ 🔴 **CHECKPOINT**，确认是否接受慢速。
- 硬件报告固定 ThemeVault #001 夜灯（署名默认可用 `--brand` 自定义或传空隐藏）；能力报告维持双主题无署名。方法论见 `references/hardware-fit.md`。

## 产物契约

| 产物 | 用途 |
| --- | --- |
| `raw.jsonl` | 唯一事实源（prompt、prompt_sha256、原始响应、耗时、usage、seed） |
| `scores.jsonl` / `summary.json` | 每题判分明细（可 `score` 重算）/ 各维均值、CI、幻觉率、ECE |
| `manifest.json` | 端点、模型、seed、温度、时间与 raw 哈希（复现核对） |
| `report.html` / `hardware-report.html` | 单文件离线可开 HTML 报告 |

## 硬约束

- **HARD: 不引入 LLM 裁判**（四维全程序化判分）；**探测失败不降级**；**不虚构分数/Token/s**（取不到标「未验证/暂无法可靠估算」）；**分数必须带 n 与置信区间**。
- **HARD: 改题库或判分器后必跑验证**：`python scripts/selftest.py`、`python scripts/smoke.py`、`python scripts/test_hardware_recheck.py`。
- **禁止**：直接改 `scores.jsonl` 当事实源（应改判分器后 `score` 重算）；把工作流 B 强塞成工作流 A 的前置步骤。

## 按需参考文档

| 文件 | 何时读取 |
| --- | --- |
| `references/measurement-contract.md` | 查每维测量边界、提示模板、判分规则与失效模式 |
| `references/task-schema.md` | 加题、改题或新建维度 |
| `references/scoring.md` | 修改判分逻辑、理解 verdict 或 CI 算法 |
| `references/benchmark-basis.md` | 查公开基准来源与不用原题的原因 |
| `references/hardware-fit.md` | 工作流 B：证据分级、容量四态、KV/速度口径、PolyStrata 第二路径 |

## Gotchas

- `llama-server` 必须加 `--jinja` 与 `--parallel 1`（缺 `--jinja` 会让工具维全线误判失败；并发会破坏同 seed 复现）。
- `temperature=0` 不保证跨引擎逐字节一致；推理模型若把 `max_tokens=768` 烧在思考上会内容为空，先查 `finish_reason == length`。
- Q4 以下量化对格式约束的劣化是真实能力退化，不是判分器 bug。
