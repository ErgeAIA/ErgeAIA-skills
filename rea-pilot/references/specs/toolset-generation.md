---
name: "工具表生成规范"
description: "按版本生成 references/toolset/rea-<版本>.md 的采集命令、列口径、分组规则、版本锚与自检判据。"
trigger-when: REA 升级后重新生成工具面快照时
reads-from: SKILL.md, references/workflows/version-sync.md
writes-to: references/toolset/rea-<版本>.md
---
# 工具表生成规范

## 输入（四样）

| 输入 | 提供什么 |
| --- | --- |
| `rea-agents` 包内 `dist/mcp-catalog.json` 的 `tools` / `prompts` / `toolFamilies` | 工具名、description、inputSchema/outputSchema、官方 19 个 `toolFamilies` 分区；官方随包数据，直接读最稳 |
| `rea --llms` | CLI 命令清单（**命令条数以当前版本快照为准，如 7.1.0 为 228 条**；判漂移看命令条数、工具数与目录摘要，不看字符数） |
| `rea capabilities --format json` | 副作用（effects）、可用性、`server_identity.catalog`（计数与摘要） |
| `rea --version` + `rea mcp doctor --json` | 版本锚与自检计数 |

## 采集与生成命令（已脚本化）

MCP 侧：**直接读 `rea-agents` 包内 `dist/mcp-catalog.json`**，不要自起 stdio server。7.0.0 起上游引入 `compactOutputSchemas` 与 `$ref` → `$defs` 传输压缩，生成与比对前必须先解析 `$ref`（由脚本内置处理）。

```bash
# 生成新版本工具面快照（默认写入 references/toolset/rea-<版本>.md）
python scripts/generate_toolset_snapshot.py

# 只校验不写入（忽略 generated-at 时间戳比对哈希）
python scripts/generate_toolset_snapshot.py --check
```

CLI 行解析正则（以当前版本 `rea --llms` 表格行为准）：

```text
^\|\s*`rea\s+([^`]+)`\s*\|\s*(.*?)\s*\|\s*$
```

行形如 `| `rea address-to-file-offset <path> <address>` | Resolve an analysis address to its original file byte offset |`。末尾三行是「Run `rea --llms-full` …」的说明，不是命令。

## 列口径

| 列 | 取值 |
| --- | --- |
| 工具 | 裸名，**不带** `mcp__rea__` 前缀 |
| 用途 | description 的第一句，去末尾句号；超长截断（约 140 字符）并保留可辨识前缀 |
| 副作用 / 可用性 | 见下方判定顺序；都没有写 `—` |

副作用判定顺序：

1. 查 `rea capabilities --format json`：`provider.groups[]` 里 `operations` 含该工具 → 打该组的 effects 中文标签。
2. 否则按 description 关键字命中：写文件/创建目录/落盘 → 可能写盘；启动进程/执行外部命令 → 启动进程；界面/窗口 → 可能弹窗；网络/下载/请求 → 可能联网。
3. 都没有 → `—`。

effects 中文标签：`launches_process`=启动进程 / `may_show_ui`=可能弹窗 / `may_access_network`=可能联网 / `may_write_filesystem`=可能写盘。可用性异常（`available=false`）要标注原因码（如 `not_configured` / `unsupported_host` / `unsupported_version`）。

## 分组规则（官方 `toolFamilies` 直驱）

自 7.1.0 起废弃手工 12 组关键字归类，**直接读取 `dist/mcp-catalog.json` 的官方 `toolFamilies` 字段**（当前 19 族），按族内工具数降序、同数按族名字母序排列；组内按工具名字母序排列。

**规则维护要求**：

- **严格分区闭合**：`generate_toolset_snapshot.py` 强制校验每个工具恰属 1 个 family（`missing_family == []` 且 `extra_family == []`），不允许留「其他」组；分区不闭合直接报错中止。
- 用户侧自然语言意图导航由 `references/config/intent-routing.md` 承担，快照仅负责无漂移、可机检的完整工具面。
- 计数与总数判据由脚本自动校验：当前版本工具总数 = 各 `toolFamilies` 之和（7.1.0 为 285 = 19 族之和）；不成立就停止发布。

## 版本锚与自检

- frontmatter `version` = `rea --version` 输出（如 `7.1.0`）；`generated-at` 带时区偏移（本仓统一 `+08:00`）。
- 写入三处摘要，便于下次发现漂移：`catalog.digests.tools_sha256` / `prompts_sha256` / `combined_sha256`（来源 `rea capabilities --format json` → `server_identity.catalog.digests`）。
- 自检等式（三者必须一致，否则脚本报错中止）：`rea mcp doctor --json` 的 `inventory.tools.expected == observed` = `catalog.counts.mcp_tools` = `toolFamilies` 分组总数；另有 `cli_commands`（当前版本实测，7.1.0 为 228）与 `mcp_prompts`（6）。
- 生成后用 `python scripts/check_rea_drift.py --base references/toolset/rea-<新版本>.md` 验证返回 `exit 0`（NO DRIFT）。

## 输出与维护

- 路径：`references/toolset/rea-<版本>.md`；采用**最新 2 版滑动窗口**（仅保留当前版 + 上一版供漂移与新增工具 diff），更早历史由 git 记录回溯。
- frontmatter `description` 必须双引号单行（YAML 可解析、无反斜杠、无尖括号）。
- 生成物**不手改**：要改口径就改本规范再重新生成。
- 生成新版本后，`SKILL.md` 资源表与 `references/workflows/*.md` 里指向 `rea-<版本>.md` 的路径要一起更新（见 `references/workflows/version-sync.md`）。
