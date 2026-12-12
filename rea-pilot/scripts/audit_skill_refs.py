#!/usr/bin/env python3
"""Audit rea-pilot references, deprecated terms, intent-routing coverage, and 4-way version alignment.

Read-only. Exit codes: 0 = all checks pass, 1 = audit findings detected, 2 = error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from check_rea_drift import parse_snapshot

_RE_SEMVER_DIGITS = re.compile(r"\d+")
_RE_SNAP_NAME = re.compile(r"^rea-(\d+(?:\.\d+)*)\.md$")
_RE_SNAP_REF = re.compile(r"references/toolset/rea-(\d+(?:\.\d+)*)\.md")
_RE_BACKTICK_TOKEN = re.compile(r"`([a-z][a-z0-9_]+)`")
_RE_SKILL_VER = re.compile(r'^\s*version:\s*"?([0-9]+\.[0-9]+\.[0-9]+)"?\s*$', re.M)
_RE_CL_VER = re.compile(r"^##\s+v?([0-9]+\.[0-9]+\.[0-9]+)\b", re.M)
_RE_README_VER = re.compile(r"当前版本：\*\*v([0-9]+\.[0-9]+\.[0-9]+)\*\*")
_RE_REPO_README_VER = re.compile(r"\|\s*\[rea-pilot\]\(rea-pilot/\)\s*\|.*?\|\s*v([0-9]+\.[0-9]+\.[0-9]+)\s*\|")
_DEPRECATED_PATTERNS = (
    (
        "deprecated_input_schema_full",
        re.compile(r"REA_MCP_INPUT_SCHEMA_PROFILE\s*=\s*full"),
        "REA_MCP_INPUT_SCHEMA_PROFILE=full 已移除（仅支持 compact，设 full 会 fail-closed）",
    ),
    (
        "deprecated_scope_checks_default",
        re.compile(r"scope_checks\[\]\.classification"),
        "7.0.0+ 不带 --client 时不再返回 scope_checks，默认判据应改用 checks[].classification",
    ),
    (
        "deprecated_vscode_adapter_row",
        re.compile(r"^\|\s*`?vscode`?\s*\|"),
        "vscode 适配器已在 7.0.0 移除，不应留在客户端路径表中（仅可在表下加弃用注记）",
    ),
)


def _semver_key(version: str) -> tuple[int, ...]:
    parts = _RE_SEMVER_DIGITS.findall(version)
    return tuple(int(x) for x in parts) if parts else (0,)


def find_snapshots(toolset_dir: Path) -> list[tuple[str, Path]]:
    snaps: list[tuple[str, Path]] = []
    if not toolset_dir.is_dir():
        return snaps
    for p in toolset_dir.glob("rea-*.md"):
        mm = _RE_SNAP_NAME.match(p.name)
        if mm:
            snaps.append((mm.group(1), p))
    snaps.sort(key=lambda x: _semver_key(x[0]))
    return snaps


def _iter_active_docs(skill_root: Path) -> list[Path]:
    """Return active docs to audit (excluding historical toolset snapshots and CHANGELOG)."""
    files: list[Path] = []
    for name in ("SKILL.md", "README.md", "test-prompts.json"):
        p = skill_root / name
        if p.exists():
            files.append(p)
    refs = skill_root / "references"
    if refs.is_dir():
        for p in sorted(refs.rglob("*.md")):
            if "toolset" in p.relative_to(refs).parts:
                continue
            files.append(p)
    return files


def check_deprecated_refs(skill_root: Path) -> list[dict]:
    findings: list[dict] = []
    for path in _iter_active_docs(skill_root):
        rel = path.relative_to(skill_root).as_posix()
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for code, rx, msg in _DEPRECATED_PATTERNS:
                if rx.search(line):
                    findings.append(
                        {"check": code, "file": rel, "line": lineno, "message": msg, "snippet": line.strip()[:140]}
                    )
    return findings


def check_old_snapshot_paths(skill_root: Path, latest_version: str | None) -> list[dict]:
    findings: list[dict] = []
    for path in _iter_active_docs(skill_root):
        rel = path.relative_to(skill_root).as_posix()
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for mm in _RE_SNAP_REF.finditer(line):
                ver = mm.group(1)
                if latest_version and ver != latest_version:
                    findings.append(
                        {
                            "check": "stale_snapshot_path",
                            "file": rel,
                            "line": lineno,
                            "message": f"引用了旧快照 rea-{ver}.md（最新为 rea-{latest_version}.md，正文应使用 rea-<版本>.md 占位符）",
                            "snippet": line.strip()[:140],
                        }
                    )
    return findings


def check_intent_routing(
    skill_root: Path,
    latest_snap: Path | None,
    prev_snap: Path | None,
) -> list[dict]:
    findings: list[dict] = []
    routing_path = skill_root / "references" / "config" / "intent-routing.md"
    if not routing_path.exists():
        findings.append(
            {
                "check": "missing_intent_routing",
                "file": "references/config/intent-routing.md",
                "line": 0,
                "message": "缺少 references/config/intent-routing.md",
                "snippet": "",
            }
        )
        return findings
    if latest_snap is None:
        return findings

    latest = parse_snapshot(latest_snap)
    latest_tools = set(latest["tools"].keys())
    routing_text = routing_path.read_text(encoding="utf-8")

    # 1. Every newly added tool (latest - prev) must be explicitly recorded in intent-routing.md
    if prev_snap is not None and prev_snap != latest_snap:
        prev = parse_snapshot(prev_snap)
        added = sorted(latest_tools - set(prev["tools"].keys()))
        recorded_tokens = set(_RE_BACKTICK_TOKEN.findall(routing_text))
        for tool in added:
            if tool not in recorded_tokens:
                findings.append(
                    {
                        "check": "unclassified_new_tool",
                        "file": "references/config/intent-routing.md",
                        "line": 0,
                        "message": f"新增工具 `{tool}`（相对 {prev_snap.name}）尚未在 intent-routing.md 登记判定（ROUTE_AND_CALL / REFERENCE_ONLY / OUT_OF_SCOPE）",
                        "snippet": tool,
                    }
                )

    # 2. Any snake_case tool token inside intent-routing tables must exist in latest snapshot
    # (Skip known non-tool tokens like save_path, package_reference, openWorldHint, etc.)
    non_tool_tokens = {
        "save_path",
        "package_reference",
        "ROUTE_AND_CALL",
        "REFERENCE_ONLY",
        "OUT_OF_SCOPE",
        "REA_JADX_MCP_JAR",
        "REA_YARA_COMMAND",
    }
    in_table_section = False
    for lineno, line in enumerate(routing_text.splitlines(), 1):
        if line.startswith("## 当前接管") or line.startswith("## 已评估但不接管"):
            in_table_section = True
            continue
        if line.startswith("## "):
            in_table_section = False
            continue
        if not in_table_section or not line.startswith("|"):
            continue
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cols) < 2:
            continue
        # Tool column is col 1 in 4-col table (当前接管) and col 0 in 3-col table (已评估但不接管)
        tool_col = cols[1] if len(cols) >= 4 else cols[0]
        for tok in _RE_BACKTICK_TOKEN.findall(tool_col):
            if tok in non_tool_tokens or tok.startswith("rea_"):
                continue
            if tok not in latest_tools:
                findings.append(
                    {
                        "check": "unknown_tool_in_routing",
                        "file": "references/config/intent-routing.md",
                        "line": lineno,
                        "message": f"intent-routing.md 登记了当前快照（{latest_snap.name}）中不存在的工具 `{tok}`",
                        "snippet": line.strip()[:140],
                    }
                )
    return findings


def check_version_alignment(skill_root: Path, repo_root: Path | None) -> tuple[dict, list[dict]]:
    findings: list[dict] = []
    versions: dict[str, str | None] = {}

    skill_md = (skill_root / "SKILL.md").read_text(encoding="utf-8")
    mm = _RE_SKILL_VER.search(skill_md)
    versions["SKILL.md"] = mm.group(1) if mm else None

    changelog = (skill_root / "CHANGELOG.md").read_text(encoding="utf-8")
    mm = _RE_CL_VER.search(changelog)
    versions["CHANGELOG.md"] = mm.group(1) if mm else None

    readme = (skill_root / "README.md").read_text(encoding="utf-8")
    mm = _RE_README_VER.search(readme)
    versions["README.md"] = mm.group(1) if mm else None

    tp_path = skill_root / "test-prompts.json"
    if tp_path.exists():
        tp = json.loads(tp_path.read_text(encoding="utf-8"))
        versions["test-prompts.json"] = tp.get("version")

    if repo_root is not None:
        for fname in ("README.md", "README.en.md"):
            rp = repo_root / fname
            if rp.exists():
                text = rp.read_text(encoding="utf-8")
                rm = _RE_REPO_README_VER.search(text)
                versions[f"../{fname}"] = rm.group(1) if rm else None

    non_null = {v for v in versions.values() if v is not None}
    missing = [k for k, v in versions.items() if v is None]
    if missing:
        findings.append(
            {
                "check": "version_missing",
                "file": ", ".join(missing),
                "line": 0,
                "message": f"未能解析版本号：{', '.join(missing)}",
                "snippet": "",
            }
        )
    if len(non_null) > 1:
        findings.append(
            {
                "check": "version_mismatch",
                "file": "SKILL.md / CHANGELOG.md / README.md",
                "line": 0,
                "message": f"四处版本未对齐：{versions}",
                "snippet": "",
            }
        )
    return versions, findings


def run_audit(
    skill_root: Path,
    repo_root: Path | None = None,
    snapshot: Path | None = None,
    prev_snapshot: Path | None = None,
) -> dict:
    snaps = find_snapshots(skill_root / "references" / "toolset")
    latest_ver: str | None = None
    latest_path = snapshot
    prev_path = prev_snapshot

    if latest_path is None and snaps:
        latest_ver, latest_path = snaps[-1]
    elif latest_path is not None:
        mm = re.match(r"^rea-(\d+(?:\.\d+)*)\.md$", latest_path.name)
        latest_ver = mm.group(1) if mm else None

    if prev_path is None and len(snaps) >= 2:
        prev_path = snaps[-2][1]

    findings: list[dict] = []
    findings.extend(check_deprecated_refs(skill_root))
    findings.extend(check_old_snapshot_paths(skill_root, latest_ver))
    findings.extend(check_intent_routing(skill_root, latest_path, prev_path))
    versions, ver_findings = check_version_alignment(skill_root, repo_root)
    findings.extend(ver_findings)

    return {
        "ok": len(findings) == 0,
        "skill_root": str(skill_root),
        "latest_snapshot": str(latest_path) if latest_path else None,
        "prev_snapshot": str(prev_path) if prev_path else None,
        "versions": versions,
        "finding_count": len(findings),
        "findings": findings,
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Audit rea-pilot for deprecated refs, unclassified new tools, stale snapshot paths, and 4-way version alignment."
    )
    ap.add_argument("--skill-root", help="rea-pilot root directory; default parent of scripts/")
    ap.add_argument("--repo-root", help="ErgeAIA-skills root directory; default parent of skill-root")
    ap.add_argument("--snapshot", help="override latest toolset snapshot path")
    ap.add_argument("--prev-snapshot", help="override previous toolset snapshot path for new-tool coverage check")
    ap.add_argument("--format", choices=["md", "json"], default="md", help="output format (default: md)")
    args = ap.parse_args()

    try:
        skill_root = Path(args.skill_root).resolve() if args.skill_root else Path(__file__).resolve().parents[1]
        repo_root = Path(args.repo_root).resolve() if args.repo_root else skill_root.parent
        result = run_audit(
            skill_root=skill_root,
            repo_root=repo_root if (repo_root / "README.md").exists() else None,
            snapshot=Path(args.snapshot) if args.snapshot else None,
            prev_snapshot=Path(args.prev_snapshot) if args.prev_snapshot else None,
        )

        if args.format == "json":
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            status = "PASS" if result["ok"] else "FAIL"
            print(
                f"rea-pilot audit: {status} | findings={result['finding_count']} | "
                f"latest={Path(result['latest_snapshot']).name if result['latest_snapshot'] else 'none'} | "
                f"prev={Path(result['prev_snapshot']).name if result['prev_snapshot'] else 'none'}"
            )
            print("versions:", ", ".join(f"{k}={v}" for k, v in result["versions"].items()))
            for f in result["findings"]:
                loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
                print(f"- [{f['check']}] {loc} :: {f['message']}")
        return 0 if result["ok"] else 1
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
