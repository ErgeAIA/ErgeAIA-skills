"""
Quick validation script for skills - minimal version
"""

from pathlib import Path
import functools
import re
import sys

from .utils import YAML_AVAILABLE, ensure_skill_path, load_markdown_document, load_skill_document


ALLOWED_SPEC_PROPERTIES = {
    "name",
    "description",
    "license",
    "allowed-tools",
    "metadata",
    "compatibility",
}

PROJECT_PROPERTIES = {
    "version",
    # Claude Code 字段（非 Agent Skills 通用 spec）：顶层声明「禁用模型自动调用，仅用户可发起」。
    # 社区技能与部分 Agent 宿主均在顶层支持该字段，故显式豁免，避免被误判为 Unexpected key。
    "disable-model-invocation",
}

ALL_ALLOWED_PROPERTIES = ALLOWED_SPEC_PROPERTIES | PROJECT_PROPERTIES
# description 原始行（YAML 结构检查用：是否双引号包裹、是否含转义符）。
DESC_RAW_RE = re.compile(r"^description:(.*)$", re.M)

PROFILES: dict[str, set[str]] = {
    "strict": {"official-hard", "incident-backed"},
    "standard": {"official-hard", "incident-backed"},
    "advisory": set(),
}


def append_error(bucket: list[dict], scope: str, message: str, rule_class: str = "official-hard") -> None:
    """追加一条 blocker finding（默认 rule_class: official-hard）。"""
    bucket.append({"rule_class": rule_class, "message": message})


def append_warning(bucket: list[dict], scope: str, message: str, rule_class: str = "style-regex") -> None:
    """追加一条 warning finding（默认 rule_class: style-regex）。"""
    bucket.append({"rule_class": rule_class, "message": message})


def is_nonempty_string(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def parse_version_token(text: str) -> str | None:
    match = re.search(r"v?([0-9]+(?:\.[0-9]+)+)", text)
    if not match:
        return None
    return match.group(1)


def get_metadata_map(frontmatter: dict) -> dict | None:
    metadata = frontmatter.get("metadata")
    if isinstance(metadata, dict):
        return metadata
    return None


def get_project_version_sources(frontmatter: dict) -> tuple[str | None, str | None]:
    top_level_version = frontmatter.get("version")
    top_level_text = str(top_level_version).strip() if top_level_version is not None else None
    if top_level_text == "":
        top_level_text = None

    metadata_version = None
    metadata = get_metadata_map(frontmatter)
    if metadata is not None and metadata.get("version") is not None:
        metadata_version = str(metadata.get("version")).strip()
        if metadata_version == "":
            metadata_version = None

    return top_level_text, metadata_version


def get_resolved_project_version(frontmatter: dict) -> str | None:
    top_level_text, metadata_text = get_project_version_sources(frontmatter)
    return top_level_text or metadata_text


def _external_version_record(skill_path: Path) -> Path | None:
    """返回存在的外部变更记录文件（CHANGELOG.md 优先，其次 VERSION.md），无则 None。"""
    for name in ("CHANGELOG.md", "VERSION.md"):
        p = skill_path / name
        if p.is_file():
            return p
    return None


def validate_version_history_length(content, max_entries=5, *, skill_path: Path | None = None):
    # If no version history in content, check external version record fallback
    has_history = bool(
        re.search(r"^##\s+(?:版本历史|Version History)\s*$", content, re.MULTILINE)
    )
    if not has_history and skill_path is not None:
        version_md = _external_version_record(skill_path)
        if version_md is not None:
            content = version_md.read_text(encoding="utf-8")

    sections = re.split(r"^##\s+", content, flags=re.MULTILINE)
    version_history_block = None
    for section in sections:
        if section.startswith("版本历史"):
            version_history_block = section
            break
        if section.startswith("Version History"):
            version_history_block = section
            break
    if version_history_block is None:
        return True, "Version history section exists"

    lines = version_history_block.splitlines()
    entries = []
    for line in lines[1:]:
        if line.startswith("### ") or line.startswith("## "):
            break
        if re.match(r"^- \*\*v[0-9]+(?:\.[0-9]+)+\*\*", line.strip()):
            entries.append(line.strip())

    if len(entries) > max_entries:
        return (
            False,
            f"Version history must keep at most {max_entries} entries, got {len(entries)}",
        )

    return True, "Version history length is valid"


def extract_header_version(content: str) -> str | None:
    match = re.search(
        r"^>\s+\*\*(?:版本|Version)\*\*:\s*(.+?)\s*$", content, re.MULTILINE
    )
    if not match:
        return None
    return parse_version_token(match.group(1).strip())


def validate_description_symbols(raw_frontmatter: str) -> tuple[list[str], list[str]]:
    """description 原始行检查，返回 (硬问题, 风格建议)。

    只有会造成 YAML 真实解析失败的两条留在硬判据：未双引号包裹、含反斜杠（双引号标量里
    反斜杠是转义符，实测会让外部技能管理软件与 YAML 头解析出错）。斜杠与半角冒号在双引号内
    完全合法，把它们判硬错会逼作者把自然语言改拧，2026-09-22 反向审计后降为风格建议。
    """
    problems: list[str] = []
    advisories: list[str] = []
    m = DESC_RAW_RE.search(raw_frontmatter or "")
    if not m:
        return problems, advisories
    raw = m.group(1).strip()
    quoted = len(raw) >= 2 and raw.startswith('"') and raw.endswith('"')
    if not quoted:
        problems.append('description 未用双引号包裹（须为单行 string，形如 description: "…"）')
    if chr(92) in raw:
        problems.append("description 含反斜杠（双引号 YAML 里是转义符，硬禁止）")
    if problems:
        # 结构本身不合法时先修结构：此时对未加引号的原文挑风格符号只会叠加噪音。
        return problems, advisories
    body = raw[1:-1] if quoted else raw
    if "/" in body:
        advisories.append("description 含斜杠（本仓风格：并列词改顿号，字面路径改写为「某目录」）")
    if re.search(r"(?<!Not for):", body):
        advisories.append("description 含半角冒号（本仓风格：改全角；规格标记 Not for: 除外）")
    return problems, advisories


PLACEHOLDER_RE = re.compile(r"\{\{.*?\}\}|TODO|FIXME", re.S)


def validate_description_format(frontmatter: dict) -> tuple[bool, str, str]:
    """description 的结构校验：存在、非空、单行 string、长度、未完成占位符。

    语义质量（触发是否自然、是否堆词、是否说清用户任务）不是机器判据，由
    `references/optimization.md` §Description 语义评审与评审模式承担。
    v2.2.0 及更早的意图词表计数、引号词计数与 Pushy 句式正则已于 v2.3.0 删除：
    实测它们把裸词表判成合规高分、把自然中文描述判成硬错误，属于反向激励。

    Returns (ok, message, severity)；severity 为 "error"（硬 FAIL）或 "info"（不再刷屏）。
    """
    desc = frontmatter.get("description")
    if not desc:
        return False, "description 字段缺失", "error"
    if not isinstance(desc, str):
        return False, f"description 必须是字符串，实为 {type(desc).__name__}", "error"

    # YAML 的块标量（| 或 >）会被解析成带换行的字符串；官方与本仓均要求单行 string。
    if "\n" in desc.strip():
        return False, (
            "description 含换行（疑似 YAML 块标量 | 或 >），违反单行 string 约束；"
            '改为 description: "<单行文本>"'
        ), "error"

    if len(desc) > 1024:
        return False, f"description 超过 1024 字符（当前 {len(desc)}）", "error"

    hit = PLACEHOLDER_RE.search(desc)
    if hit:
        return False, f"description 含未完成占位符：{hit.group(0)[:30]!r}", "error"

    return True, f"description 结构合规（{len(desc)} 字符）", "info"


def extract_latest_version_history_entry(content: str) -> str | None:
    # Format 1: "## 版本历史" section with "- **vX.Y.Z** ..." entries
    history_match = re.search(
        r"^##\s+(?:版本历史|Version History)\s*$([\s\S]*)",
        content,
        re.MULTILINE,
    )
    if history_match:
        for line in history_match.group(1).splitlines():
            stripped = line.strip()
            if not stripped or stripped == "---":
                continue
            match = re.match(r"^-\s+\*\*v([0-9]+(?:\.[0-9]+)+)\*\*", stripped)
            if match:
                return match.group(1)
            if stripped.startswith("## "):
                break

    # Format 2: VERSION.md style "## vX.Y.Z (date)" headings
    for line in content.splitlines():
        match = re.match(r"^##\s+v([0-9]+(?:\.[0-9]+)+)\s*\(", line.strip())
        if match:
            return match.group(1)

    # Format 3: CHANGELOG.md style "## [1.25.0] - date" or "## 1.25.0"
    m = re.search(r"^##\s+\[?v?(\d+\.\d+\.\d+)\]?", content, re.MULTILINE)
    if m:
        return m.group(1)

    return None


def validate_version_consistency(frontmatter: dict, content: str, *, skill_path: Path | None = None):
    top_level_version, metadata_version = get_project_version_sources(frontmatter)
    resolved_version = top_level_version or metadata_version
    header_version = extract_header_version(content)
    history_version = extract_latest_version_history_entry(content)

    # Fallback: read version history from external record (CHANGELOG.md/VERSION.md) if not in SKILL.md
    if history_version is None and skill_path is not None:
        version_md = _external_version_record(skill_path)
        if version_md is not None:
            version_md_content = version_md.read_text(encoding="utf-8")
            history_version = extract_latest_version_history_entry(version_md_content)

    if top_level_version and metadata_version and top_level_version != metadata_version:
        return (
            False,
            (
                "Project version mismatch between top-level version and metadata.version: "
                f"version={top_level_version}, metadata.version={metadata_version}"
            ),
        )

    if not resolved_version:
        return (
            False,
            "Missing project version metadata (add top-level 'version' or 'metadata.version')",
        )

    if not header_version:
        # v2 SSOT：正文头部版本块可省略；机器事实 = metadata.version + CHANGELOG/VERSION 顶部。
        if skill_path is not None and _external_version_record(skill_path) is not None:
            if history_version and resolved_version != history_version:
                return (
                    False,
                    (
                        "Project version mismatch between metadata.version and external record top: "
                        f"resolved={resolved_version}, record={history_version}"
                    ),
                )
            if history_version:
                return (
                    True,
                    (
                        f"Version SSOT in sync: metadata.version={resolved_version} "
                        f"matches external record top {history_version}"
                    ),
                )
            return (
                True,
                (
                    f"External version record present but no parseable top entry; "
                    f"metadata.version={resolved_version} accepted as SSOT"
                ),
            )
        return (
            False,
            (
                "Missing version info in document header (add '> **版本**: vX.Y.Z' after the main"
                " title) or provide CHANGELOG.md / VERSION.md"
            ),
        )

    if resolved_version != header_version:
        return (
            False,
            (
                "Project version mismatch between frontmatter/metadata and header: "
                f"resolved_version={resolved_version}, header={header_version}"
            ),
        )

    if not history_version:
        # history_version 缺失：frontmatter 与头部一致即可，VERSION.md fallback 已在
        # _load_version_history_content 兜底
        if skill_path is not None and _external_version_record(skill_path) is not None:
            return (
                True,
                "Version fields are in sync (skipped history check; external version record present)",
            )
        return (
            False,
            "Version history must contain a latest entry in the format '- **vX.Y.Z** (...) - ...'",
        )

    if resolved_version != history_version:
        return (
            False,
            (
                "Project version mismatch between frontmatter/metadata and latest version history"
                f" entry: resolved_version={resolved_version}, latest_history={history_version}"
            ),
        )

    return True, "Version fields are in sync"


PLACEHOLDER_PATTERNS = [
    re.compile(r"\[TODO(?::|\])"),
    re.compile(r"<!--\s*TODO[:\s]"),
    re.compile(r"\(YYYY-MM-DD\)"),
    re.compile(r"^##\s+\s*主工作流名称\s*$"),
    re.compile(r"^###\s+\s*第一步标题\s*$"),
    re.compile(r"^###\s+\s*第二步标题\s*$"),
]

def validate_template_placeholders(content: str):
    matches = []
    for line_number, line in enumerate(content.splitlines(), start=1):
        for pattern in PLACEHOLDER_PATTERNS:
            if pattern.search(line):
                matches.append(f"line {line_number}: {line.strip()}")
                break

    if matches:
        preview = "\n  - ".join(matches[:10])
        more = ""
        if len(matches) > 10:
            more = f"\n  - ... and {len(matches) - 10} more"
        return (
            False,
            "Unfinished template placeholders found in SKILL.md:\n  - " + preview + more,
        )

    return True, "No unfinished template placeholders found"


def find_frontmatter_end_line(content: str) -> int | None:
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return None

    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return index

    return None


def get_body_line_count(content: str) -> int:
    end_line = find_frontmatter_end_line(content)
    lines = content.splitlines()
    if end_line is None:
        return len(lines)
    return len(lines[end_line + 1 :])


def _load_version_history_content(skill_path: Path, content: str) -> str:
    """Return version history content from SKILL.md or external record fallback.

    If SKILL.md contains a '## 版本历史' section, use it.
    Otherwise, read CHANGELOG.md/VERSION.md from the same directory.
    """
    if re.search(r"^##\s+(?:版本历史|Version History)\s*$", content, re.MULTILINE):
        return content
    version_md = _external_version_record(skill_path)
    if version_md is not None:
        return version_md.read_text(encoding="utf-8")
    return content


def validate_version_history_position(content: str, doc_label: str = "SKILL.md", *, skill_path: Path | None = None):
    # If SKILL.md has no version history, check external record fallback
    has_history_in_content = bool(
        re.search(r"^##\s+(?:版本历史|Version History)\s*$", content, re.MULTILINE)
    )
    if not has_history_in_content and skill_path is not None:
        version_md = _external_version_record(skill_path)
        if version_md is not None:
            # Version history lives in CHANGELOG.md/VERSION.md — valid arrangement
            return True, "Version history is in CHANGELOG.md/VERSION.md"

    lines = content.splitlines()
    history_index = None

    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped in {"## 版本历史", "## Version History"}:
            history_index = index

    if history_index is None:
        return (
            False,
            f"Missing version history section (add '## 版本历史' at the end of {doc_label})",
        )

    trailing_lines = lines[history_index + 1 :]
    saw_entry = False
    for line in trailing_lines:
        stripped = line.strip()
        if not stripped or stripped == "---":
            continue
        if re.match(r"^- \*\*v[0-9]+(?:\.[0-9]+)+\*\*", stripped):
            saw_entry = True
            continue
        return (
            False,
            (
                f"Version history must stay at the end of {doc_label} (only entries, blank lines,"
                " or a final --- are allowed after '## 版本历史')"
            ),
        )

    if not saw_entry:
        return False, "Version history section must contain at least one version entry"

    return True, "Version history position is valid"


def validate_version_history_entry_count(content: str, max_entries: int = 5, *, skill_path: Path | None = None):
    # If no version history in content, check external record fallback
    has_history = bool(
        re.search(r"^##\s+(?:版本历史|Version History)\s*$", content, re.MULTILINE)
    )
    if not has_history and skill_path is not None:
        record = _external_version_record(skill_path)
        if record is not None:
            # 版本历史维护在外部变更记录（CHANGELOG.md/VERSION.md），不强制内联 ## 版本历史，
            # 也不对其施加 5 条上限（Keep a Changelog 保留完整历史）。
            return True, "Version history is maintained in external CHANGELOG.md/VERSION.md"
        # record 为 None：无外部记录，保持原 content 继续内联历史校验

    history_match = re.search(
        r"^##\s+(?:版本历史|Version History)\s*$([\s\S]*)",
        content,
        re.MULTILINE,
    )
    if not history_match:
        return False, "Missing version history section"

    entries = re.findall(r"^- \*\*v[0-9]+(?:\.[0-9]+)+\*\*", history_match.group(1), re.MULTILINE)
    if len(entries) > max_entries:
        return (
            False,
            f"Version history must keep at most {max_entries} entries; found {len(entries)}",
        )
    return True, "Version history entry count is valid"


def should_skip_markdown_file(markdown_path: Path) -> bool:
    if any(part in {"dist", "__pycache__"} for part in markdown_path.parts):
        return True
    if markdown_path.name.startswith("."):
        return True
    return False


def slugify_markdown_heading(heading_text: str) -> str:
    heading_text = re.sub(r"`([^`]*)`", r"\1", heading_text.strip())
    heading_text = re.sub(r"[!-/:-@\[-`{-~]", "", heading_text)
    heading_text = re.sub(r"\s+", "-", heading_text)
    heading_text = re.sub(r"-+", "-", heading_text)
    return heading_text.strip("-").lower()


@functools.lru_cache(maxsize=128)
def extract_markdown_anchors(markdown_path: Path) -> set[str]:
    anchors: set[str] = set()
    explicit_anchor_pattern = re.compile(r"\{#([^}]+)\}\s*$")
    heading_pattern = re.compile(r"^(#{1,6})\s+(.+?)\s*$")

    in_fence = False
    for line in markdown_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        heading_match = heading_pattern.match(stripped)
        if not heading_match:
            continue

        heading_text = heading_match.group(2).strip()
        explicit_match = explicit_anchor_pattern.search(heading_text)
        if explicit_match:
            anchors.add(explicit_match.group(1).strip().lower())
            heading_text = explicit_anchor_pattern.sub("", heading_text).strip()

        slug = slugify_markdown_heading(heading_text)
        if slug:
            anchors.add(slug)

    return anchors


def validate_markdown_links(skill_path: Path):
    markdown_files = [
        markdown_path
        for markdown_path in skill_path.rglob("*.md")
        if markdown_path.is_file()
        and not should_skip_markdown_file(markdown_path.relative_to(skill_path))
    ]
    broken_links = []
    link_pattern = re.compile(r"!?\[[^\]]+\]\(([^)]+)\)")
    external_scheme_pattern = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
    resolve_cache: dict[Path, Path] = {}
    content_cache: dict[Path, str] = {}

    def cached_resolve(p: Path) -> Path:
        if p not in resolve_cache:
            resolve_cache[p] = p.resolve()
        return resolve_cache[p]

    def cached_read(p: Path) -> str:
        if p not in content_cache:
            content_cache[p] = p.read_text(encoding="utf-8")
        return content_cache[p]

    def format_available_anchors(anchors: set[str]) -> str:
        if not anchors:
            return "no anchors found"
        preview = sorted(anchors)[:5]
        suffix = "" if len(anchors) <= len(preview) else ", ..."
        return ", ".join(f"#{anchor}" for anchor in preview) + suffix

    def format_anchor_suggestions(anchor_part: str, anchors: set[str]) -> str:
        if not anchors:
            return ""
        try:
            from difflib import get_close_matches
        except Exception:
            return ""
        matches = get_close_matches(anchor_part, sorted(anchors), n=3, cutoff=0.6)
        if not matches:
            return ""
        return "; maybe: " + ", ".join(f"#{match}" for match in matches)

    for markdown_path in markdown_files:
        content = cached_read(markdown_path)
        in_fence = False
        for line_number, line in enumerate(content.splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue

            for match in link_pattern.finditer(line):
                raw_target = match.group(1).strip()
                if not raw_target:
                    continue
                if raw_target.startswith("<") and raw_target.endswith(">"):
                    raw_target = raw_target[1:-1].strip()
                if not raw_target:
                    continue
                if external_scheme_pattern.match(raw_target):
                    continue

                target_without_query = raw_target.split("?", 1)[0].strip()
                if not target_without_query:
                    continue

                target_path_part, anchor_part = (
                    target_without_query.split("#", 1)
                    if "#" in target_without_query
                    else (target_without_query, "")
                )
                target_path_part = target_path_part.strip()
                anchor_part = anchor_part.strip().lower()

                if not target_path_part:
                    target_markdown = markdown_path
                    display_target = markdown_path.relative_to(skill_path)
                else:
                    target_markdown = cached_resolve(markdown_path.parent / target_path_part)
                    display_target = target_path_part
                    if not target_markdown.exists():
                        broken_links.append(
                            f"{markdown_path.relative_to(skill_path)}:{line_number} ->"
                            f" {raw_target} (missing file: {target_path_part})"
                        )
                        continue

                if anchor_part and target_markdown.suffix.lower() == ".md":
                    anchors = extract_markdown_anchors(target_markdown)
                    if anchor_part not in anchors:
                        suggestions = format_anchor_suggestions(anchor_part, anchors)
                        broken_links.append(
                            f"{markdown_path.relative_to(skill_path)}:{line_number} ->"
                            f" {raw_target} (missing anchor #{anchor_part} in {display_target};"
                            f" available: {format_available_anchors(anchors)}{suggestions})"
                        )

    if broken_links:
        preview = broken_links[:10]
        message = "Broken local Markdown links found:\n  - " + "\n  - ".join(preview)
        if len(broken_links) > len(preview):
            message += f"\n  - ... and {len(broken_links) - len(preview)} more"
        return False, message

    return True, "Markdown links are valid"


def _extract_frontmatter(text: str) -> str | None:
    """Return the YAML frontmatter block (between the first pair of ---) or None."""
    if not text.startswith("---"):
        return None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    return parts[1]


def validate_referenced_asset_paths(skill_path: Path):
    """Check that references/, scripts/, examples/, assets/ paths mentioned in any
    .md file (Markdown links, fenced code blocks, and bare prose mentions) actually
    exist. Closes the gap where validate_markdown_links only checks [text](link)
    syntax outside code fences. Paths are resolved relative to the skill root,
    matching the skill-workshop root-relative reference convention."""
    asset_pattern = re.compile(
        r"(?:(?:references|scripts|examples|assets)/[A-Za-z0-9_.\-/]+?\."
        r"(?:md|py|json|html|css|ts|js|yaml|yml|png|svg))"
    )
    skill_md = skill_path / "SKILL.md"
    if not skill_md.is_file():
        return True, "Referenced asset paths are valid (no SKILL.md)"
    missing = []
    seen = set()
    try:
        content = skill_md.read_text(encoding="utf-8")
    except Exception:
        return True, "Referenced asset paths are valid (unreadable)"
    for line_number, line in enumerate(content.splitlines(), start=1):
        for m in asset_pattern.finditer(line):
            token = m.group(0)
            if token in seen:
                continue
            seen.add(token)
            if not (skill_path / token).resolve().exists():
                missing.append(f"SKILL.md:{line_number} -> {token} (missing file)")
    if missing:
        preview = missing[:10]
        message = "Broken referenced asset paths found:\n  - " + "\n  - ".join(preview)
        if len(missing) > len(preview):
            message += f"\n  - ... and {len(missing) - len(preview)} more"
        return False, message
    return True, "Referenced asset paths are valid"


def validate_reference_trigger_when(skill_path: Path):
    """Every references/**/*.md should declare a trigger-when frontmatter key, so
    sunk content has an explicit load condition and is not an orphan. Emitted as a
    warning (not a hard error) to avoid breaking skills that predate the convention."""
    missing = []
    for ref_path in sorted(skill_path.glob("references/**/*.md")):
        if not ref_path.is_file():
            continue
        rel = ref_path.relative_to(skill_path).as_posix()
        if "examples/" in rel or "templates/" in rel:
            continue
        try:
            text = ref_path.read_text(encoding="utf-8")
        except Exception:
            continue
        fm = _extract_frontmatter(text)
        if fm is None or "trigger-when" not in fm:
            missing.append(rel)
    if missing:
        preview = missing[:10]
        message = (
            "references files missing 'trigger-when' frontmatter (warning):\n  - "
            + "\n  - ".join(preview)
        )
        if len(missing) > len(preview):
            message += f"\n  - ... and {len(missing) - len(preview)} more"
        return False, message
    return True, "All references declare a trigger-when"


_LOCAL_PATH_RE = re.compile(
    r"(?:[D-Zd-z]:\\[^\s`\"'<>）)\]]+|"
    r"[Cc]:\\(?:Users|Workspace|Work|Projects|Code|Desktop|Documents|Downloads)\\[^\s`\"'<>）)\]]+|"
    r"/(?:Users|home)/[A-Za-z0-9._-]+/[^\s`\"'<>）)\]]+)"
)
_LOCAL_PATH_PLACEHOLDER_RE = re.compile(
    r"(?:<[^>]+>|\{[^}]+\}|/Users/(?:you|your|user|username|alice|bob|name)/|"
    r"/home/(?:you|your|user|username|alice|bob|name)/|"
    r"C:\\Users\\(?:you|your|user|username|alice|bob|name)\\)",
    re.IGNORECASE,
)
_LEGACY_V1_MARKUP_RE = re.compile(
    r"(?:^#{1,6}\s+@工作流:|^\s*#{1,6}\s+@步骤\d*:|^\s*-\s+@动作:|"
    r"<!--\s*@(?:类型|目的|场景|前置条件|后置验证|验证点|触发条件|ID):)"
)
_REF_VERSION_RE = re.compile(r"^\s*version\s*:", re.MULTILINE)
_POSIX_ENV_PREFIX_RE = re.compile(
    r"^\s*(?:PYTHONIOENCODING=\S+|[A-Z][A-Z0-9_]{2,}=\S+)\s+"
    r"(?:python3?|uv|node|npx|npm|pwsh|powershell)\b"
)
_CROSS_ASSET_RE = re.compile(
    r"(?<![A-Za-z0-9_.\-/])"
    r"(?:(?:references|scripts|templates|examples|assets)/[A-Za-z0-9_.\-/]+?\."
    r"(?:md|py|json|html|css|ts|js|yaml|yml|png|svg))"
)


def _iter_hygiene_markdown_files(skill_path: Path) -> list[Path]:
    """返回参与卫生巡检的 Markdown 文件（SKILL.md、README*.md、references/**/*.md，
    跳过 CHANGELOG*.md 与 references/toolset/ 快照目录）。"""
    out: list[Path] = []
    for name in ("SKILL.md", "README.md", "README.en.md"):
        p = skill_path / name
        if p.is_file():
            out.append(p)
    refs_dir = skill_path / "references"
    if refs_dir.is_dir():
        for p in sorted(refs_dir.rglob("*.md")):
            if not p.is_file():
                continue
            rel = p.relative_to(skill_path).as_posix()
            if should_skip_markdown_file(p.relative_to(skill_path)):
                continue
            if "/toolset/" in f"/{rel}/":
                continue
            out.append(p)
    return out


def validate_machine_local_paths(skill_path: Path) -> tuple[bool, str]:
    """检测文档中硬编码的本机绝对路径（如 D:\\Workspace、C:\\Users\\xxx、/Users/xxx）。"""
    hits: list[str] = []
    for md in _iter_hygiene_markdown_files(skill_path):
        rel = md.relative_to(skill_path).as_posix()
        try:
            text = md.read_text(encoding="utf-8")
        except Exception:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for m in _LOCAL_PATH_RE.finditer(line):
                val = m.group(0)
                if _LOCAL_PATH_PLACEHOLDER_RE.search(val):
                    continue
                hits.append(f"{rel}:{lineno} -> {val}")
    if hits:
        preview = hits[:8]
        msg = "Hardcoded machine-local path(s) found (use relative path or placeholder):\n  - " + "\n  - ".join(preview)
        if len(hits) > len(preview):
            msg += f"\n  - ... and {len(hits) - len(preview)} more"
        return False, msg
    return True, "No hardcoded machine-local paths"


def validate_legacy_v1_markup(content: str) -> tuple[bool, str]:
    """检测 SKILL.md 正文中已退役的 v1 @工作流/@步骤/@动作/HTML 注释标记（跳过代码块）。"""
    hits: list[str] = []
    in_fence = False
    for lineno, line in enumerate(content.splitlines(), start=1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if _LEGACY_V1_MARKUP_RE.search(line):
            hits.append(f"SKILL.md:{lineno} -> {line.strip()[:60]}")
    if hits:
        preview = hits[:6]
        msg = "Retired v1 '@工作流/@步骤/@动作' markup found in SKILL.md (use clean Markdown):\n  - " + "\n  - ".join(preview)
        if len(hits) > len(preview):
            msg += f"\n  - ... and {len(hits) - len(preview)} more"
        return False, msg
    return True, "No retired v1 markup in SKILL.md"


def validate_reference_stale_version(skill_path: Path) -> tuple[bool, str]:
    """检测 references/**/*.md frontmatter 中的独立 version: 字段（豁免 toolset/ 上游版本锚）。"""
    hits: list[str] = []
    refs_dir = skill_path / "references"
    if refs_dir.is_dir():
        for ref_path in sorted(refs_dir.rglob("*.md")):
            if not ref_path.is_file():
                continue
            rel = ref_path.relative_to(skill_path).as_posix()
            if "/toolset/" in f"/{rel}/" or "examples/" in rel or "templates/" in rel:
                continue
            try:
                text = ref_path.read_text(encoding="utf-8")
            except Exception:
                continue
            fm = _extract_frontmatter(text)
            if fm and _REF_VERSION_RE.search(fm):
                hits.append(rel)
    if hits:
        preview = hits[:10]
        msg = (
            "references files declare standalone 'version:' frontmatter "
            "(keep version SSOT in SKILL.md + CHANGELOG.md):\n  - "
            + "\n  - ".join(preview)
        )
        if len(hits) > len(preview):
            msg += f"\n  - ... and {len(hits) - len(preview)} more"
        return False, msg
    return True, "No standalone version field in references"


def validate_posix_env_prefix(skill_path: Path) -> tuple[bool, str]:
    """检测文档代码块中在 Windows PowerShell 会报错的 POSIX 行内环境变量前缀（如 PYTHONIOENCODING=utf-8 python ...）。"""
    hits: list[str] = []
    for md in _iter_hygiene_markdown_files(skill_path):
        rel = md.relative_to(skill_path).as_posix()
        try:
            text = md.read_text(encoding="utf-8")
        except Exception:
            continue
        in_fence = False
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith("```"):
                in_fence = not in_fence
                continue
            if not in_fence:
                continue
            if _POSIX_ENV_PREFIX_RE.search(line):
                hits.append(f"{rel}:{lineno} -> {stripped[:70]}")
    if hits:
        preview = hits[:8]
        msg = (
            "POSIX inline env-var command prefix found in code block "
            "(fails in Windows PowerShell):\n  - "
            + "\n  - ".join(preview)
        )
        if len(hits) > len(preview):
            msg += f"\n  - ... and {len(hits) - len(preview)} more"
        return False, msg
    return True, "No POSIX inline env-var prefix"


def validate_cross_file_asset_paths(skill_path: Path) -> tuple[bool, str]:
    """检测 references/**/*.md 中引用的相对资产路径（references/scripts/templates/examples/assets）是否存在。"""
    missing: list[str] = []
    seen: set[tuple[str, str]] = set()
    refs_dir = skill_path / "references"
    if not refs_dir.is_dir():
        return True, "No references directory"
    for md in sorted(refs_dir.rglob("*.md")):
        if not md.is_file():
            continue
        rel = md.relative_to(skill_path).as_posix()
        if "/toolset/" in f"/{rel}/" or "examples/" in rel or "templates/" in rel:
            continue
        try:
            text = md.read_text(encoding="utf-8")
        except Exception:
            continue
        in_fence = False
        for lineno, line in enumerate(text.splitlines(), start=1):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for m in _CROSS_ASSET_RE.finditer(line):
                token = m.group(0)
                if (rel, token) in seen:
                    continue
                seen.add((rel, token))
                if not (skill_path / token).resolve().exists():
                    missing.append(f"{rel}:{lineno} -> {token} (missing file)")
    if missing:
        preview = missing[:10]
        msg = "Broken cross-file referenced asset path(s) in references/:\n  - " + "\n  - ".join(preview)
        if len(missing) > len(preview):
            msg += f"\n  - ... and {len(missing) - len(preview)} more"
        return False, msg
    return True, "Cross-file referenced asset paths are valid"


def collect_local_markdown_targets(content: str) -> list[tuple[str, str]]:
    targets: list[tuple[str, str]] = []
    link_pattern = re.compile(r"!?\[[^\]]+\]\(([^)]+)\)")
    external_scheme_pattern = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")

    in_fence = False
    for raw_line in content.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        for match in link_pattern.finditer(raw_line):
            raw_target = match.group(1).strip()
            if not raw_target:
                continue
            if raw_target.startswith("<") and raw_target.endswith(">"):
                raw_target = raw_target[1:-1].strip()
            if not raw_target or external_scheme_pattern.match(raw_target):
                continue

            target_without_query = raw_target.split("?", 1)[0].strip()
            target_without_anchor = target_without_query.split("#", 1)[0].strip()
            if not target_without_anchor or target_without_anchor.startswith("/"):
                continue

            targets.append((raw_target, target_without_anchor))

    return targets


def validate_main_skill_reference_navigation(content: str) -> list[str]:
    warnings: list[str] = []
    local_targets = collect_local_markdown_targets(content)

    excessive_depth_targets: list[str] = []
    for raw_target, target_path in local_targets:
        parts = [part for part in Path(target_path).parts if part not in {".", ""}]
        if not parts:
            continue

        root = parts[0]
        if root == "references":
            # Allow one semantic bucket under references, e.g. references/authoring/foo.md.
            if len(parts) >= 4:
                excessive_depth_targets.append(raw_target)
        elif root in {"scripts", "assets", "agents"}:
            # These directories are usually navigated directly; nesting past one subdir is noisy.
            if len(parts) >= 3:
                excessive_depth_targets.append(raw_target)

    if excessive_depth_targets:
        preview = ", ".join(f"`{target}`" for target in excessive_depth_targets[:4])
        suffix = ""
        if len(excessive_depth_targets) > 4:
            suffix = f" and {len(excessive_depth_targets) - 4} more"
        warnings.append(
            "Main SKILL.md contains direct links that jump deeper than the preferred semantic"
            f" bucket depth: {preview}{suffix}. Meaningful multi-level directories are allowed,"
            " but prefer avoiding direct jumps beyond paths like references/<category>/<file>.md"
            " unless the extra nesting materially improves navigation."
        )

    return warnings


def format_validation_report(
    spec_errors: list[str],
    project_errors: list[str],
    spec_warnings: list[str],
    project_warnings: list[str],
) -> str:
    lines: list[str] = []
    is_valid = not spec_errors and not project_errors
    lines.append("Skill is valid!" if is_valid else "Skill validation failed!")

    if spec_errors:
        lines.append("Spec errors:")
        lines.extend(f"  - {entry['message']}" for entry in spec_errors)
    elif spec_warnings:
        lines.append("Spec checks: passed with warnings")
    else:
        lines.append("Spec checks: passed")

    if project_errors:
        lines.append("Project errors:")
        lines.extend(f"  - {entry['message']}" for entry in project_errors)
    elif project_warnings:
        lines.append("Project checks: passed with warnings")
    else:
        lines.append("Project checks: passed")

    if spec_warnings:
        lines.append("Spec warnings:")
        lines.extend(f"  - {entry['message']}" for entry in spec_warnings)

    if project_warnings:
        lines.append("Project warnings:")
        lines.extend(f"  - {entry['message']}" for entry in project_warnings)

    return "\n".join(lines)


def validate_skill(skill_path):
    """Basic validation of a skill（向后兼容包装，findings 版见 validate_skill_detailed）"""
    valid, message, _findings = validate_skill_detailed(skill_path)
    return valid, message


def validate_skill_detailed(skill_path, profile: str = "standard"):
    """校验并返回 (valid, message, findings)。

    profile 说明：
    - strict / standard：官方硬约束 + 事故背书约束判 blocker；风格类（style-regex）降为 warn。
    - advisory：只报不判——findings 照常输出，但 valid 恒为 True（AI 探索阶段用）。
    """
    skill_path = Path(skill_path)

    skill_ok, skill_message = ensure_skill_path(skill_path)
    if not skill_ok:
        # 三个返回元素必须齐全：main() 以 (valid, message, findings) 解包，
        # 少一个元素会让坏路径变成 ValueError 崩溃而不是报告。
        return False, skill_message, []

    try:
        frontmatter, content = load_skill_document(skill_path)
    except Exception as e:
        # 未加引号的 description 含 `: ` 时 YAML 直接解析失败——这是要报给作者的缺陷，
        # 不是运行环境错误，因此按 FAIL 返回并给可执行的修复建议。
        # 建议同时进 message：main() 的非 --json 路径只渲染 message，findings 不会被打印。
        hint = ('修复建议：description 用双引号包裹成单行 string（description: "…"），'
                "并确认 YAML 键值缩进一致")
        return False, f"frontmatter 解析失败：{e}\n  - {hint}", [{
            "rule_class": "official-hard",
            "message": hint,
            "severity": "blocker",
        }]

    spec_errors: list[dict] = []
    spec_warnings: list[dict] = []
    project_errors: list[dict] = []
    project_warnings: list[dict] = []

    unexpected_keys = set(frontmatter.keys()) - ALL_ALLOWED_PROPERTIES
    if unexpected_keys:
        append_warning(
            project_warnings,
            "project",
            (
                "Unexpected top-level frontmatter key(s): "
                f"{', '.join(sorted(unexpected_keys))}. Prefer moving custom fields into metadata"
            ),
        )

    name = frontmatter.get("name")
    if name is None:
        append_error(spec_errors, "spec", "Missing 'name' in frontmatter")
    elif not isinstance(name, str):
        append_error(spec_errors, "spec", f"Name must be a string, got {type(name).__name__}")
    else:
        normalized_name = name.strip()
        if not normalized_name:
            append_error(spec_errors, "spec", "Name must be a non-empty string")
        elif not re.match(r"^[a-z0-9-]+$", normalized_name):
            append_error(
                spec_errors,
                "spec",
                (
                    f"Name '{normalized_name}' should be kebab-case (lowercase letters, digits,"
                    " and hyphens only)"
                ),
            )
        else:
            if normalized_name.startswith("-") or normalized_name.endswith("-") or "--" in normalized_name:
                append_error(
                    spec_errors,
                    "spec",
                    (
                        f"Name '{normalized_name}' cannot start/end with hyphen or contain"
                        " consecutive hyphens"
                    ),
                )
            if len(normalized_name) > 64:
                append_error(
                    spec_errors,
                    "spec",
                    f"Name is too long ({len(normalized_name)} characters). Maximum is 64 characters.",
                )
            if normalized_name != skill_path.resolve().name:
                append_error(
                    spec_errors,
                    "spec",
                    (
                        "Name must match the parent directory name: "
                        f"frontmatter={normalized_name}, directory={skill_path.resolve().name}"
                    ),
                )

    description = frontmatter.get("description")
    if description is None:
        append_error(spec_errors, "spec", "Missing 'description' in frontmatter")
    elif not isinstance(description, str):
        append_error(
            spec_errors,
            "spec",
            f"Description must be a string, got {type(description).__name__}",
        )
    else:
        normalized_description = description.strip()
        if not normalized_description:
            append_error(spec_errors, "spec", "Description must be a non-empty string")
        else:
            if "<" in normalized_description or ">" in normalized_description:
                append_error(
                    spec_errors, "spec", "Description cannot contain angle brackets (< or >)"
                )
            if len(normalized_description) > 1024:
                append_error(
                    spec_errors,
                    "spec",
                    (
                        "Description is too long "
                        f"({len(normalized_description)} characters). Maximum is 1024 characters."
                    ),
                )
            # 结构检查与长度互不遮蔽：超长描述仍要报出引号/转义/占位符问题
            try:
                raw_skill_text = (Path(skill_path) / "SKILL.md").read_text(encoding="utf-8")
            except OSError:
                raw_skill_text = ""
            symbol_problems, symbol_advisories = validate_description_symbols(raw_skill_text)
            for problem in symbol_problems:
                append_error(spec_errors, "spec", f"Description symbol: {problem}")
            for advice in symbol_advisories:
                append_warning(project_warnings, "project", f"Description style: {advice}")
            desc_ok, desc_message, desc_severity = validate_description_format(frontmatter)
            if not desc_ok or desc_severity == "error":
                append_error(spec_errors, "spec", f"Description format: {desc_message}")

    license_value = frontmatter.get("license")
    if license_value is not None:
        if not isinstance(license_value, str):
            append_error(
                spec_errors, "spec", f"License must be a string, got {type(license_value).__name__}"
            )
        elif not license_value.strip():
            append_error(spec_errors, "spec", "License cannot be an empty string when provided")

    compatibility = frontmatter.get("compatibility")
    if compatibility is not None:
        if not isinstance(compatibility, str):
            append_error(
                spec_errors,
                "spec",
                f"Compatibility must be a string, got {type(compatibility).__name__}",
            )
        else:
            normalized_compatibility = compatibility.strip()
            if not normalized_compatibility:
                append_error(
                    spec_errors, "spec", "Compatibility cannot be an empty string when provided"
                )
            elif len(normalized_compatibility) > 500:
                append_error(
                    spec_errors,
                    "spec",
                    (
                        "Compatibility is too long "
                        f"({len(normalized_compatibility)} characters). Maximum is 500 characters."
                    ),
                )

    metadata = frontmatter.get("metadata")
    if metadata is not None:
        if not isinstance(metadata, dict):
            append_error(
                spec_errors, "spec", f"Metadata must be a mapping, got {type(metadata).__name__}"
            )
        else:
            for key, value in metadata.items():
                if not isinstance(key, str):
                    append_error(spec_errors, "spec", "Metadata keys must all be strings")
                if not isinstance(value, str):
                    append_error(
                        spec_errors,
                        "spec",
                        f"Metadata value for '{key}' must be a string, got {type(value).__name__}",
                    )

    allowed_tools = frontmatter.get("allowed-tools")
    if allowed_tools is not None:
        if not isinstance(allowed_tools, str):
            append_error(
                spec_errors,
                "spec",
                f"allowed-tools must be a string, got {type(allowed_tools).__name__}",
            )
        elif not allowed_tools.strip():
            append_error(
                spec_errors, "spec", "allowed-tools cannot be an empty string when provided"
            )

    history_position_valid, history_position_message = validate_version_history_position(content, skill_path=skill_path)
    if not history_position_valid:
        append_error(project_errors, "project", history_position_message, rule_class="incident-backed")

    history_valid, history_message = validate_version_history_length(content, skill_path=skill_path)
    if not history_valid:
        append_error(project_errors, "project", history_message, rule_class="incident-backed")

    version_sync_valid, version_sync_message = validate_version_consistency(frontmatter, content, skill_path=skill_path)
    if not version_sync_valid:
        append_error(project_errors, "project", version_sync_message, rule_class="incident-backed")

    placeholders_valid, placeholders_message = validate_template_placeholders(content)
    if not placeholders_valid:
        append_error(project_errors, "project", placeholders_message, rule_class="incident-backed")

    body_line_count = get_body_line_count(content)
    if body_line_count > 500:
        append_warning(
            project_warnings,
            "project",
            (
                f"SKILL.md body is {body_line_count} lines after frontmatter; keep it at or below"
                " 500 lines when possible by moving details into references/"
            ),
        )
    for warning in validate_main_skill_reference_navigation(content):
        append_warning(project_warnings, "project", warning)

    links_valid, links_message = validate_markdown_links(skill_path)
    if not links_valid:
        append_error(project_errors, "project", links_message, rule_class="incident-backed")

    asset_paths_valid, asset_paths_message = validate_referenced_asset_paths(skill_path)
    if not asset_paths_valid:
        append_error(project_errors, "project", asset_paths_message, rule_class="incident-backed")

    ref_trigger_valid, ref_trigger_message = validate_reference_trigger_when(skill_path)
    if not ref_trigger_valid:
        append_warning(project_warnings, "project", ref_trigger_message)

    for check_fn, arg in (
        (validate_machine_local_paths, skill_path),
        (validate_legacy_v1_markup, content),
        (validate_reference_stale_version, skill_path),
        (validate_posix_env_prefix, skill_path),
        (validate_cross_file_asset_paths, skill_path),
    ):
        ok, msg = check_fn(arg)
        if not ok:
            append_warning(project_warnings, "project", msg)

    fail_on = PROFILES.get(profile, PROFILES["standard"])

    def _severity(rule_class: str, is_error: bool) -> str:
        if is_error:
            return "blocker"
        return "blocker" if rule_class in fail_on else "warn"

    findings = (
        [
            {
                "rule_class": f["rule_class"],
                "severity": _severity(f["rule_class"], True),
                "message": f["message"],
            }
            for f in spec_errors + project_errors
        ]
        + [
            {
                "rule_class": f["rule_class"],
                "severity": _severity(f["rule_class"], False),
                "message": f["message"],
            }
            for f in spec_warnings + project_warnings
        ]
    )
    message = format_validation_report(
        spec_errors=spec_errors,
        project_errors=project_errors,
        spec_warnings=spec_warnings,
        project_warnings=project_warnings,
    )
    valid = not spec_errors and not project_errors
    if profile == "advisory":
        valid = True
    return valid, message, findings


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        prog="skill_cli.py validate", description="Run static SKILL.md validation"
    )
    parser.add_argument("skill_path", help="Skill directory")
    parser.add_argument(
        "--profile",
        choices=["strict", "standard", "advisory"],
        default="standard",
        help=(
            "strict/standard: hard boundaries FAIL (Phase 1 identical); "
            "advisory: findings only, never a verdict"
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Structured findings output (goal-driven script protocol)",
    )
    args = parser.parse_args(argv)

    valid, message, findings = validate_skill_detailed(args.skill_path, profile=args.profile)

    if args.json:
        import json

        print(
            json.dumps(
                {
                    "command": "validate",
                    "status": "PASS" if valid else "FAIL",
                    "profile": args.profile,
                    "decision_required": None,
                    "findings": findings,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        for line in message.split("\n"):
            print(line, file=sys.stderr)
        return 0 if valid else 1

    lines = message.split("\n")
    # First line is status → stdout; errors/warnings → stderr
    if lines:
        print(lines[0])
    if args.profile == "advisory":
        print("[advisory profile] findings only — not a PASS/FAIL verdict")
    for line in lines[1:]:
        print(line, file=sys.stderr)
    return 0 if valid else 1
