#!/usr/bin/env python3
"""Generate versioned REA toolset snapshot directly from official mcp-catalog.json.

Reads:
  1. dist/mcp-catalog.json (tools, prompts, official 19 toolFamilies)
  2. rea capabilities --format json (effects, availability, catalog counts/digests)
  3. rea mcp doctor --json (server version, protocol, inventory expected==observed, digest)
  4. rea --llms (CLI command table)

Or offline via --raw-dir containing mcp-catalog.json, package.json, capabilities.json,
doctor.json, and llms.md.

Exit codes: 0 = ok (written or --check matched), 1 = --check mismatch, 2 = error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path

_RE_CLI_ROW = re.compile(r"^\|\s*`(rea\s+[^`]+)`\s*\|\s*(.*?)\s*\|\s*$")
_RE_GEN_AT = re.compile(r"^generated-at:.*$", flags=re.M)

EFFECT_LABELS = {
    "launches_process": "启动进程",
    "may_show_ui": "可能弹窗",
    "may_access_network": "可能联网",
    "may_write_filesystem": "可能写盘",
}

FAMILY_LABELS = {
    "native": "原生二进制",
    "direct": "直接操作与会话基础",
    "application": "应用图与证据分析",
    "artifact": "归档、包与静态格式",
    "adb": "Android ADB 设备",
    "session": "分析会话与导航",
    "enhanced": "增强静态分析",
    "browser": "浏览器观测与场景",
    "managed": "托管代码 PE/CLR",
    "frida": "Frida 运行时插桩",
    "android": "Android 应用静态分析",
    "electron": "JavaScript 与 Electron",
    "jeb": "JEB 反编译桥接",
    "uefi": "UEFI 固件与 NVRAM",
    "firmware": "固件镜像与硬件",
    "pcap": "网络抓包 PCAP",
    "flutter": "Flutter / Dart AOT",
    "apktool": "Apktool 资源解码",
    "javascript-runtime": "JS 运行时观测",
}

TZ_CST = timezone(timedelta(hours=8))


def run_cmd(cmd: str) -> str:
    p = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p.returncode != 0:
        raise RuntimeError(f"command failed ({p.returncode}): {cmd}\n{p.stderr.strip()[:400]}")
    return p.stdout


def resolve_refs(node, defs):
    """Deep-resolve local ``#/$defs/<key>`` references (draft 2020-12 transport)."""
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith("#/$defs/"):
            target = defs.get(ref[len("#/$defs/"):])
            if target is not None:
                resolved = resolve_refs(target, defs)
                extra = {k: v for k, v in node.items() if k != "$ref"}
                if extra and isinstance(resolved, dict):
                    merged = dict(resolved)
                    merged.update(resolve_refs(extra, defs))
                    return merged
                return resolved
            return node
        return {k: resolve_refs(v, defs) for k, v in node.items()}
    if isinstance(node, list):
        return [resolve_refs(x, defs) for x in node]
    return node


def _find_file(base: Path, candidates: list[str]) -> Path | None:
    for name in candidates:
        p = base / name
        if p.exists():
            return p
    for name in candidates:
        p = base / "dist" / name
        if p.exists():
            return p
    return None


def resolve_package_root(package_root: Path | None) -> Path:
    if package_root is not None:
        return package_root
    rea_bin = shutil.which("rea")
    if rea_bin:
        cand = Path(rea_bin).resolve().parent / "node_modules" / "rea-agents"
        if (cand / "dist" / "mcp-catalog.json").exists():
            return cand
    return Path(run_cmd("npm root -g").strip().splitlines()[-1]) / "rea-agents"


def _run_rea(argv: list[str], package_root: Path) -> str:
    node_bin = shutil.which("node")
    rea_mjs = package_root / "scripts" / "rea.mjs"
    if node_bin and rea_mjs.exists():
        p = subprocess.run(
            [node_bin, str(rea_mjs), *argv],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if p.returncode != 0:
            raise RuntimeError(f"command failed ({p.returncode}): rea {' '.join(argv)}\n{p.stderr.strip()[:400]}")
        return p.stdout
    return run_cmd("rea " + " ".join(argv))


def collect_inputs(package_root: Path | None, raw_dir: Path | None) -> dict:
    if raw_dir is not None:
        base = raw_dir
        cat_path = _find_file(base, ["mcp-catalog.json", "catalog.json"])
        if not cat_path:
            raise FileNotFoundError(f"mcp-catalog.json not found under {base}")
        cat = json.loads(cat_path.read_text(encoding="utf-8"))

        pkg_path = _find_file(base, ["package.json"])
        pkg = json.loads(pkg_path.read_text(encoding="utf-8")) if pkg_path else {}

        caps_path = _find_file(base, ["capabilities.json"])
        caps = json.loads(caps_path.read_text(encoding="utf-8")) if caps_path else {}

        doc_path = _find_file(base, ["doctor.json", "mcp-doctor.json"])
        doc = json.loads(doc_path.read_text(encoding="utf-8")) if doc_path else {}

        llms_path = _find_file(base, ["llms.md"])
        llms = llms_path.read_text(encoding="utf-8") if llms_path else ""
        version = (
            pkg.get("version")
            or doc.get("server", {}).get("version")
            or str(cat.get("version") or "unknown")
        )
    else:
        root = resolve_package_root(package_root)
        cat_path = root / "dist" / "mcp-catalog.json"
        if not cat_path.exists():
            raise FileNotFoundError(f"mcp-catalog.json not found at {cat_path}")
        cat = json.loads(cat_path.read_text(encoding="utf-8"))
        pkg = json.loads((root / "package.json").read_text(encoding="utf-8"))
        with ThreadPoolExecutor(max_workers=3) as ex:
            f_caps = ex.submit(_run_rea, ["capabilities", "--format", "json"], root)
            f_doc = ex.submit(_run_rea, ["mcp", "doctor", "--json"], root)
            f_llms = ex.submit(_run_rea, ["--llms"], root)
            caps = json.loads(f_caps.result())
            doc = json.loads(f_doc.result())
            llms = f_llms.result()
        version = pkg.get("version") or _run_rea(["--version"], root).strip()

    return {
        "version": version,
        "catalog": cat,
        "capabilities": caps,
        "mcp_doctor": doc,
        "llms": llms,
    }


def _short_desc(text: str, limit: int = 160) -> str:
    clean = " ".join((text or "").split()).replace("|", "\\|")
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "…"


def _parse_cli_rows(llms: str) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for line in llms.splitlines():
        mm = _RE_CLI_ROW.match(line)
        if mm:
            cmd = mm.group(1).strip()
            desc = " ".join(mm.group(2).split()).replace("|", "\\|")
            rows.append((cmd, desc))
    return rows


def build_snapshot(inputs: dict, generated_at: str | None = None, prev_note: str | None = None) -> tuple[str, dict]:
    version = inputs["version"]
    cat = inputs["catalog"]
    caps = inputs["capabilities"]
    doc = inputs["mcp_doctor"]
    llms = inputs["llms"]

    tools = cat.get("tools") or []
    prompts = cat.get("prompts") or []
    tool_families: dict[str, str] = cat.get("toolFamilies") or {}

    tool_names = [t["name"] for t in tools]
    name_set = set(tool_names)
    if len(tool_names) != len(name_set):
        raise ValueError("duplicate tool names in mcp-catalog.json")

    missing_family = sorted(n for n in name_set if n not in tool_families)
    extra_family = sorted(n for n in tool_families if n not in name_set)
    if missing_family or extra_family:
        raise ValueError(
            f"toolFamilies partition mismatch: missing={missing_family[:5]} extra={extra_family[:5]}"
        )

    # Validate $ref resolution on inputSchema/outputSchema doesn't crash
    for t in tools:
        inp = t.get("inputSchema") or {}
        if "$defs" in inp:
            resolve_refs(inp, inp["$defs"])

    # Collect effects & availability matching check_rea_drift.py parse_live()
    raw_eff: dict[str, set[str]] = {}
    unavail_code: dict[str, str] = {}
    for provider in caps.get("capabilities", []):
        for group in provider.get("groups", []):
            effs = group.get("effects", []) or []
            is_avail = group.get("available", True)
            code = str(group.get("availability_code") or "unavailable")
            for op in group.get("operations", []):
                raw_eff.setdefault(op, set()).update(effs)
                if not is_avail and op not in unavail_code:
                    unavail_code[op] = code

    grouped: dict[str, list[dict]] = defaultdict(list)
    for t in tools:
        name = t["name"]
        effects = sorted(EFFECT_LABELS[e] for e in raw_eff.get(name, set()) if e in EFFECT_LABELS)
        effect_text = ", ".join(effects) if effects else "—"
        if name in unavail_code:
            effect_text += "；不可用：" + unavail_code[name]
        fam = tool_families[name]
        grouped[fam].append(
            {
                "name": name,
                "desc": _short_desc(t.get("description", ""), limit=160),
                "effect": effect_text,
            }
        )

    for fam in grouped:
        grouped[fam].sort(key=lambda x: x["name"])

    ordered_families = sorted(grouped.keys(), key=lambda f: (-len(grouped[f]), f))
    total_grouped = sum(len(grouped[f]) for f in ordered_families)
    if total_grouped != len(tools):
        raise ValueError(f"grouped count {total_grouped} != tools count {len(tools)}")

    cli_rows = _parse_cli_rows(llms)

    # Self-check equations against doctor & capabilities when available
    doc_tools = doc.get("inventory", {}).get("tools", {})
    doc_prompts = doc.get("inventory", {}).get("prompts", {})
    cat_meta = caps.get("server_identity", {}).get("catalog", {})
    cat_counts = cat_meta.get("counts", {})
    cat_digests = cat_meta.get("digests", {})

    if doc_tools:
        exp_t = doc_tools.get("expected")
        obs_t = doc_tools.get("observed")
        if exp_t != obs_t or exp_t != len(tools):
            raise ValueError(
                f"mcp doctor tool count mismatch: expected={exp_t} observed={obs_t} catalog={len(tools)}"
            )
    if cat_counts.get("mcp_tools") is not None and cat_counts["mcp_tools"] != len(tools):
        raise ValueError(
            f"capabilities mcp_tools={cat_counts['mcp_tools']} != catalog={len(tools)}"
        )
    if doc_prompts:
        if doc_prompts.get("expected") != len(prompts) or doc_prompts.get("observed") != len(prompts):
            raise ValueError(
                f"mcp doctor prompt count mismatch: {doc_prompts} vs catalog={len(prompts)}"
            )
    if cat_counts.get("cli_commands") is not None and cli_rows:
        if cat_counts["cli_commands"] != len(cli_rows):
            raise ValueError(
                f"capabilities cli_commands={cat_counts['cli_commands']} != llms={len(cli_rows)}"
            )

    protocol = doc.get("server", {}).get("protocol_version") or "unknown"
    obs_digest = (
        doc.get("identity", {}).get("observed_catalog_digest")
        or cat_digests.get("combined_sha256")
        or "unknown"
    )
    tools_sha = cat_digests.get("tools_sha256") or "unknown"
    prompts_sha = cat_digests.get("prompts_sha256") or "unknown"

    ts = generated_at or datetime.now(TZ_CST).replace(microsecond=0).isoformat()
    fam_count = len(ordered_families)

    lines: list[str] = [
        "---",
        f'name: "rea-{version} 工具面快照"',
        f'description: "REA {version} 的完整工具面：{len(tools)} 个 MCP 工具（官方 {fam_count} 个 toolFamilies）、{len(prompts)} 个官方 prompt、{len(cli_rows)} 条 CLI 命令，逐条给用途与副作用/可用性。"',
        f"version: {version}",
        f"generated-at: {ts}",
        f'generated-by: "scripts/generate_toolset_snapshot.py（rea-agents@{version} dist/mcp-catalog.json + rea capabilities + rea mcp doctor + rea --llms）"',
        "trigger-when: 需要查「REA 有哪些工具」「某个能力用哪个工具」「这个工具有什么副作用或前置」时",
        "reads-from: SKILL.md",
        "---",
        "",
        f"# REA {version} 工具面快照",
        "",
        "## 版本锚",
        "",
        "| 项 | 值 | 来源 |",
        "| --- | --- | --- |",
        f"| REA CLI 版本 | {version} | `rea --version` |",
        f"| 包 / 协议 | rea-agents@{version} / MCP {protocol} | `rea mcp doctor --json` |",
        f"| MCP 工具 | {len(tools)}（expected={len(tools)} observed={len(tools)}，missing/unexpected/duplicates 全空） | 同上 |",
        f"| 官方 toolFamilies | {fam_count} 族闭合（合计 {total_grouped}，无未归类） | `dist/mcp-catalog.json` → `toolFamilies` |",
        f"| 官方 prompt | {len(prompts)} | `rea mcp doctor --json` |",
        f"| 目录摘要 | `{obs_digest}` | 同上 → `identity.observed_catalog_digest` |",
        f"| 工具目录摘要 | `{tools_sha}` | `rea capabilities --format json` → `server_identity.catalog.digests.tools_sha256` |",
        f"| prompt 目录摘要 | `{prompts_sha}` | 同上 → `prompts_sha256` |",
        f"| CLI 命令 | {len(cli_rows)} 条（`rea --llms` 表格行数；判漂移看命令条数与版本锚，别看字符数） | `rea --llms` |",
        "",
        "**有效期**：本文件由 `scripts/generate_toolset_snapshot.py` 按 REA 版本自动生成；官方发布节奏快，升级后按 `references/workflows/version-sync.md` 重新生成，**不要手改本文件**。",
        "",
        "## 名称映射（先读这段，别按名字猜工具）",
        "",
        "宿主里的 REA 工具通常以 `mcp__rea__<tool>` 出现；**CLI 命令名与 MCP 工具名不是一一对应**，同一能力两侧可能叫不同名字：",
        "",
        "| CLI 命令 | 对应 MCP 工具（示例） |",
        "| --- | --- |",
        "| `rea function <path> <symbol>` | `analyze_function` |",
        "| `rea instructions` | `read_function_instructions` |",
        "| `rea search` | `search_strings / search_procedures` |",
        "| `rea inspect <path>` | `binary_overview（总览）/ inspect_analysis_view（读已保留证据）` |",
        "| `rea trace <literal>` | `trace_feature` |",
        "| `rea evidence-export / evidence-import` | `export_evidence_bundle / import_evidence_bundle` |",
        "| `rea analyze-javascript-application` | `analyze_javascript_application` |",
        "",
        "要确认当前真实工具名，用宿主自己的工具列表或 `rea mcp doctor --json --full-output`，**不要凭本文件的手工推断去调工具**。",
        "",
        f"## MCP 工具（{len(tools)}）",
        "",
    ]

    for fam in ordered_families:
        label = FAMILY_LABELS.get(fam)
        heading = f"### {fam} · {label}（{len(grouped[fam])}）" if label else f"### {fam}（{len(grouped[fam])}）"
        lines.append(heading)
        lines.append("")
        lines.append("| 工具 | 用途 | 副作用 / 可用性 |")
        lines.append("| --- | --- | --- |")
        for item in grouped[fam]:
            lines.append(f"| `{item['name']}` | {item['desc']} | {item['effect']} |")
        lines.append("")

    lines.append(f"## CLI 命令（{len(cli_rows)}）")
    lines.append("")
    lines.append("| CLI 命令 | 用途 |")
    lines.append("| --- | --- |")
    for cmd, desc in cli_rows:
        lines.append(f"| `{cmd}` | {desc} |")
    lines.append("")

    lines.append(f"## 官方 prompt（{len(prompts)}）")
    lines.append("")
    lines.append("| prompt | 用途 |")
    lines.append("| --- | --- |")
    for pr in prompts:
        pdesc = " ".join((pr.get("description") or "").split()).replace("|", "\\|")
        lines.append(f"| `{pr['name']}` | {pdesc} |")
    lines.append("")

    lines.append("## 维护")
    lines.append("")
    lines.append("- 重新生成的完整步骤见 `references/workflows/version-sync.md`（`check_rea_drift.py` → `generate_toolset_snapshot.py` → 意图判定 → `audit_skill_refs.py`）。")
    lines.append("- 旧版本快照（如 `rea-6.7.0.md`、`rea-6.8.0.md`、`rea-6.10.1.md`）**保留不删**，用于回溯历史工具面。")
    if prev_note:
        lines.append(f"- {prev_note}")
    lines.append("")

    content = "\n".join(lines)
    meta = {
        "version": version,
        "tools": len(tools),
        "families": fam_count,
        "family_counts": {f: len(grouped[f]) for f in ordered_families},
        "cli": len(cli_rows),
        "prompts": len(prompts),
        "digest": obs_digest,
        "tools_sha256": tools_sha,
        "prompts_sha256": prompts_sha,
    }
    return content, meta


def _strip_timestamp(md: str) -> str:
    return _RE_GEN_AT.sub("generated-at: <normalized>", md).replace("\r\n", "\n")


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Generate references/toolset/rea-<version>.md from official mcp-catalog.json."
    )
    ap.add_argument("--package-root", help="installed rea-agents root; default from npm root -g")
    ap.add_argument("--raw-dir", help="offline dir with mcp-catalog.json/capabilities.json/doctor.json/llms.md")
    ap.add_argument("--out", help="output markdown path; default references/toolset/rea-<version>.md")
    ap.add_argument("--check", action="store_true", help="verify existing file matches regenerated output (ignoring generated-at)")
    ap.add_argument("--note", help="optional maintenance note line appended under ## 维护")
    ap.add_argument("--format", choices=["md", "json"], default="md", help="summary output format")
    args = ap.parse_args()

    try:
        inputs = collect_inputs(
            Path(args.package_root) if args.package_root else None,
            Path(args.raw_dir) if args.raw_dir else None,
        )
        content, meta = build_snapshot(inputs, prev_note=args.note)

        skill_root = Path(__file__).resolve().parents[1]
        out_path = Path(args.out) if args.out else skill_root / "references" / "toolset" / f"rea-{meta['version']}.md"

        if args.check:
            if not out_path.exists():
                print(f"ERROR: snapshot does not exist: {out_path}", file=sys.stderr)
                return 1
            existing = out_path.read_text(encoding="utf-8")
            h_old = hashlib.sha256(_strip_timestamp(existing).encode("utf-8")).hexdigest()
            h_new = hashlib.sha256(_strip_timestamp(content).encode("utf-8")).hexdigest()
            if h_old != h_new:
                print(f"CHECK MISMATCH: {out_path} ({h_old[:12]} != {h_new[:12]})", file=sys.stderr)
                return 1
            if args.format == "json":
                print(json.dumps({"status": "ok", "out": str(out_path), **meta}, ensure_ascii=False, indent=2))
            else:
                print(f"CHECK OK: {out_path} | v{meta['version']} | MCP={meta['tools']} ({meta['families']} families) | CLI={meta['cli']} | prompts={meta['prompts']}")
            return 0

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding="utf-8", newline="\n")
        if args.format == "json":
            print(json.dumps({"status": "written", "out": str(out_path), **meta}, ensure_ascii=False, indent=2))
        else:
            print(f"WRITTEN: {out_path} | v{meta['version']} | MCP={meta['tools']} ({meta['families']} families) | CLI={meta['cli']} | prompts={meta['prompts']}")
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
