#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""全技能通用的纯版本号一致性检查脚本（零外部依赖、只读、支持全仓或 --staged 暂存区模式）。"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SEMVER_RE = re.compile(r"v?([0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?)")
CHANGELOG_HEAD_RE = re.compile(
    r"^##\s+\[?v?([0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?)\]?(?:\s|\(|$)"
)
SKILL_VERSION_RE = re.compile(
    r'^\s*version\s*:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?)["\']?',
    re.MULTILINE,
)
README_VER_LINE_RE = re.compile(r"(当前版本|Current version)", re.IGNORECASE)


def find_repo_root(start: Path) -> Path:
    resolved = start.resolve()
    for cand in (resolved, *resolved.parents):
        if (cand / ".git").exists():
            return cand
    return resolved


def discover_skills(repo_root: Path) -> list[str]:
    names: list[str] = []
    for child in sorted(repo_root.iterdir()):
        if child.is_dir() and not child.name.startswith((".", "_")) and (child / "SKILL.md").is_file():
            names.append(child.name)
    return names


def load_root_readme_versions(repo_root: Path) -> dict[str, dict[str, str]]:
    """从仓库根 README.md / README.en.md 表格中提取各技能登记的纯版本号。"""
    mapping: dict[str, dict[str, str]] = {}
    row_re = re.compile(
        r"^\|\s*\[([^\]]+)\]\([^)]+\)\s*\|.*\|\s*v?([0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?)\s*\|"
    )
    for rm_name in ("README.md", "README.en.md"):
        p = repo_root / rm_name
        if not p.is_file():
            continue
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            m = row_re.match(line.strip())
            if m:
                skill_name = m.group(1).strip()
                ver = m.group(2).strip()
                mapping.setdefault(skill_name, {})[f"root:{rm_name}"] = ver
    return mapping


def extract_skill_version(path: Path) -> str | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.name == "SKILL.md":
        m = SKILL_VERSION_RE.search(text)
        return m.group(1).strip() if m else None
    if path.name.startswith("CHANGELOG"):
        for line in text.splitlines():
            m = CHANGELOG_HEAD_RE.match(line.strip())
            if m:
                return m.group(1).strip()
        return None
    if path.name.startswith("README"):
        for line in text.splitlines():
            if README_VER_LINE_RE.search(line):
                m = SEMVER_RE.search(line)
                if m:
                    return m.group(1).strip()
        return None
    return None


def check_single_skill(repo_root: Path, skill_name: str, root_map: dict[str, dict[str, str]]) -> dict:
    skill_dir = repo_root / skill_name
    sources: dict[str, str] = {}

    v_skill = extract_skill_version(skill_dir / "SKILL.md")
    if v_skill:
        sources[f"{skill_name}/SKILL.md"] = v_skill

    for cl_name in ("CHANGELOG.md", "CHANGELOG.en.md"):
        v_cl = extract_skill_version(skill_dir / cl_name)
        if v_cl:
            sources[f"{skill_name}/{cl_name}"] = v_cl

    for r_name in ("README.md", "README.en.md"):
        v_rm = extract_skill_version(skill_dir / r_name)
        if v_rm:
            sources[f"{skill_name}/{r_name}"] = v_rm

    for k, v in root_map.get(skill_name, {}).items():
        sources[k] = v

    unique_versions = sorted(set(sources.values()))
    drifted = len(unique_versions) > 1
    return {
        "skill": skill_name,
        "ok": not drifted,
        "versions": unique_versions,
        "sources": sources,
    }


def get_staged_files(repo_root: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "git diff --cached 失败")
    return [line.strip().replace("\\", "/") for line in proc.stdout.splitlines() if line.strip()]


def select_skills_from_staged(staged_files: list[str], all_skills: set[str]) -> list[str]:
    selected: set[str] = set()
    root_triggers = {"README.md", "README.en.md", "CHANGELOG.md", "CHANGELOG.en.md"}
    for rel in staged_files:
        parts = rel.split("/")
        if len(parts) >= 2 and parts[0] in all_skills:
            selected.add(parts[0])
        elif len(parts) == 1 and parts[0] in root_triggers:
            selected.update(all_skills)
    return sorted(selected)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="check_skill_versions.py",
        description="检查技能四处版本声明（SKILL.md / CHANGELOG / 技能 README / 根 README）是否一致。",
    )
    parser.add_argument("--root", default=".", help="仓库根目录（默认当前目录向上找 .git）")
    parser.add_argument("--staged", action="store_true", help="仅检查当前 Git 暂存区触及的技能")
    parser.add_argument("--skills", nargs="*", default=[], help="指定检查的一个或多个技能目录名")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式结果")
    args = parser.parse_args(argv)

    repo_root = find_repo_root(Path(args.root))
    all_skills = set(discover_skills(repo_root))
    root_map = load_root_readme_versions(repo_root)

    if args.skills:
        targets = [s for s in args.skills if s in all_skills]
        unknown = [s for s in args.skills if s not in all_skills]
        if unknown:
            print(f"[WARN] 未发现的技能目录：{', '.join(unknown)}", file=sys.stderr)
    elif args.staged:
        staged = get_staged_files(repo_root)
        targets = select_skills_from_staged(staged, all_skills)
    else:
        targets = sorted(all_skills)

    results = [check_single_skill(repo_root, name, root_map) for name in targets]
    failed = [r for r in results if not r["ok"]]

    if args.json:
        print(
            json.dumps(
                {
                    "mode": "staged" if args.staged else ("explicit" if args.skills else "all"),
                    "checked": len(results),
                    "failed_count": len(failed),
                    "results": results,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        if not targets:
            print("版本一致性检查：暂存区未涉及技能，跳过（0 项）")
        elif not failed:
            print(f"版本一致性检查：通过（{len(results)}/{len(results)} 个技能版本一致）")
            for r in results:
                ver_label = r["versions"][0] if r["versions"] else "n/a"
                print(f"  - {r['skill']}: v{ver_label} ({len(r['sources'])} 处来源一致)")
        else:
            print(f"版本一致性检查：发现 {len(failed)}/{len(results)} 个技能版本不一致", file=sys.stderr)
            for r in failed:
                detail = ", ".join(f"{k}={v}" for k, v in r["sources"].items())
                print(f"  - [DRIFT] {r['skill']}: {detail}", file=sys.stderr)

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
