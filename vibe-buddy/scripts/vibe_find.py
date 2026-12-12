# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""vibe_find —— 过程档案的生成式索引与检索入口。

解决的问题：按日期分片只回答「哪段时间的记录在哪个文件」，不回答
「不知道日期时这条记录在哪」「这条决策现在还有效吗」。本脚本把
记录层（append-only）与索引层分开：

  记录层  docs/agents/decision-log.md / debug-log.md / project-progress.md /
          agents-changelog.md / archive/*.md / docs/handoff/*.md   —— 只读
  索引层  docs/agents/archive/index.jsonl（机读）
          docs/agents/archive/INDEX.md（人读）                      —— 生成物
  状态层  docs/agents/archive/status.jsonl（人工补录，只有显式证据才写）

命令：
  vibe_find.py --build                 重建索引（幂等，可重复执行）
  vibe_find.py --check                 校验索引与记录层是否漂移；漂移退 1
  vibe_find.py --map                   只读输出当前状态与分片地图；缺索引/漂移退 1
  vibe_find.py --context               只读探测项目协作状态、外围缺口与路由建议（允许未初始化项目）
  vibe_find.py DEC-070                 按 ID / 主题检索
  vibe_find.py --area tuhua --status superseded
  vibe_find.py --kind decision "品牌主题"
  vibe_find.py --needs-review          列出所有待人工裁决的条目

退出码：0 = 成功（检索有结果）；1 = 检索无结果或索引漂移；2 = 输入或环境错误。
stdout 出数据，stderr 出诊断。无交互输入。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

ENTRY_KINDS = ("decision", "bug", "progress", "agents-changelog", "handoff")
KIND_LABEL = {
    "decision": "决策",
    "bug": "缺陷",
    "progress": "进展",
    "agents-changelog": "契约变更",
    "handoff": "交接",
    "shard": "分片",
}

DEC_HEAD = re.compile(r"^##\s+(DEC-\d{3})\s*[:：]\s*(.+?)\s*$")
BUG_HEAD = re.compile(r"^##\s+(BUG-\d{3})\s*[:：]\s*(.+?)\s*$")
DATE_FIELD = re.compile(r"^-\s*\*\*日期\*\*\s*[:：]\s*(\d{4}-\d{2}-\d{2})")
STATUS_FIELD = re.compile(r"^-\s*\*\*状态\*\*\s*[:：]\s*(.+?)\s*$")
FIX_FIELD = re.compile(r"^-\s*\*\*修复\*\*\s*[:：]\s*(.+?)\s*$")
# 「本轮只记录不修」「暂不修」「未解」等否定措辞都表示缺陷仍未修复。
NOT_FIXED_MARKERS = ("未修复", "不修", "未解决", "未解", "待修", "尚未修")
SUPERSEDES_FIELD = re.compile(r"^-\s*\*\*取代\*\*\s*[:：]\s*(.+?)\s*$")
DEC_STATUS_MEANING = {
    "现行": "active",
    "有效": "active",
    "已被取代": "superseded",
    "已取代": "superseded",
    "局部取代": "needs-review",
}
# 只追加日志的默认语义：没有被后续决策显式撤销，就仍然现行。
# 「没有状态字段」不是「不知道」，更不是「待办」——把它当未知会凭空造出欠账。
# 「待定项」是名词短语（如何处理待定项），不是本条决策自己待定，故排除。
DEC_DEFERRED_PATTERN = re.compile(r"待裁决|待定(?!项)|未决|留待|悬而未决|尚未裁决|推迟决定")
PROGRESS_HEAD = re.compile(r"^-\s*\*\*最后更新\*\*\s*[:：]\s*(\d{4}-\d{2}-\d{2})\s*(.*)$")
ACL_LINE = re.compile(r"^-\s*(\d{4}-\d{2}-\d{2})\s+(.+?)\s*$")
ASCII_WORD = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
CJK_RUN = re.compile(r"[\u3400-\u9fff]+")
HYPHEN_TOKEN = re.compile(r"\b[a-z][a-z0-9]*(?:-[a-z0-9]+)+\b")
NUMBER_TOKEN = re.compile(r"\b(?:19|20)\d{2}(?:-\d{1,2})?(?:-\d{1,2})?\b")

STOPWORDS = frozenset(
    """
    the and for use when not with from that this these those are was were has have had
    into than then also but you your can will would should must only all any one two
    new old per via its user file files docs agents true false none null
    dec bug prg acl ho sh
    """.split()
)

# 高频虚词二元组：几乎每条都含，留着只会稀释真正的主题词
GENERIC_CJK = frozenset(
    """
    现在 目前 一次 条目 哪份 该守 是否 仍是 为何 什么 怎么 哪些 在哪 这份 那份
    这个 那个 我们 你们 他们 可以 需要 已经 还是 就是 不是 没有 一个 两个
    进行 通过 使用 以及 并且 但是 因为 所以 如果 然后 之后 之前 其中
    """.split()
)

BODY_CHARS = 4000

# P10 字节闸：单份归档文件上限 200KB（204800 bytes）。只看行数会漏判——
# 2026-10 的 progress 归档条目数正常，体积却达 281KB。
ARCHIVE_MAX_BYTES = 200 * 1024
MAP_MAX_CHARS = 12000
MAP_STATUS_CHARS = 6000
CONTEXT_MAX_CHARS = 4000
SCHEMA_TAG_RE = re.compile(r"<!--\s*vibe-buddy:agents-schema\s+(\d+)\s*-->")
LEGACY_MODE_RE = re.compile(r"<!--\s*mode\s*:")
SKILL_FM_RE = re.compile(r"\A\ufeff?---\s*\n(.*?)\n---", re.S)
SKILL_NAME_RE = re.compile(r"^\s*name\s*:\s*\S+", re.M)
CORE_DOCS = (
    "project-progress.md",
    "decision-log.md",
    "debug-log.md",
    "agents-changelog.md",
    "init-report.md",
)
OTHER_RULE_CANDIDATES = (".cursorrules", "GEMINI.md", ".claude", ".codex", ".zcode", ".cursor/rules")
CODE_MARKERS = (
    "src",
    "lib",
    "app",
    "packages",
    "package.json",
    "pyproject.toml",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    "build.gradle",
    "Makefile",
)
DOC_MARKERS = ("PRD.md", "CONTEXT.md", "DESIGN.md", "SPEC.md")


class VibeFindError(Exception):
    """输入或环境错误（退出码 2）。"""


def _read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise VibeFindError(f"读不到 {path}（{exc.strerror or exc}）") from exc


def _norm_bytes(path: Path) -> int:
    """按 LF 规范化后的字节数——与检出方式无关。

    同一份内容在不同工作区可能被检出成 LF 或 CRLF（git 的 autocrlf），
    原始字节数随之变化。若把磁盘原始字节写进索引，同一提交在两个工作区
    就会互判漂移。索引里的体积口径统一取「规范化后大小」。
    """
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise VibeFindError(f"读不到 {path}（{exc.strerror or exc}）") from exc
    return len(data.replace(b"\r\n", b"\n"))


def _first_sentence(text: str, limit: int = 120) -> str:
    text = text.strip()
    for sep in ("。", "；", "！", "?", "？"):
        idx = text.find(sep)
        if 0 < idx < limit:
            return text[:idx]
    return text[:limit]


def _clean_title(text: str) -> str:
    text = re.sub(r"`+|\*+", "", text).strip()
    text = re.sub(r"\s+", " ", text)
    return text.strip(" ：:—-")


def _strip_quoted(text: str) -> str:
    """去掉引号内的词：引号里的「待定」是在讨论概念，不是本条决策自己待定。"""
    return re.sub(r"「[^」]*」|“[^”]*”|\"[^\"]*\"", "", text)


def _parse_decision(rel: str, lines: list[str], entries: list[dict]) -> None:
    heads = [i for i, line in enumerate(lines) if DEC_HEAD.match(line)]
    for idx, i in enumerate(heads):
        m = DEC_HEAD.match(lines[i])
        nxt = heads[idx + 1] if idx + 1 < len(heads) else len(lines)
        body_lines = lines[i + 1 : nxt]
        body = "\n".join(body_lines)
        date_m = next((DATE_FIELD.match(l) for l in body_lines if DATE_FIELD.match(l)), None)
        status_m = next((STATUS_FIELD.match(l) for l in body_lines if STATUS_FIELD.match(l)), None)
        supersedes_m = next(
            (SUPERSEDES_FIELD.match(l) for l in body_lines if SUPERSEDES_FIELD.match(l)), None
        )
        status = "active"
        note = ""
        supersedes: list[str] = []
        if status_m:
            raw = status_m.group(1).strip()
            status = DEC_STATUS_MEANING.get(raw, "needs-review")
            if raw not in DEC_STATUS_MEANING:
                note = f"「状态」字段取值未识别（{raw}），按待裁决处理"
            elif status == "needs-review":
                note = "状态为局部取代：仅部分子条款被废止，本条其余部分仍有效"
        else:
            decision_line = next((l for l in body_lines if l.startswith("- **决策**")), "")
            deferred = bool(
                DEC_DEFERRED_PATTERN.search(_strip_quoted(m.group(2)))
                or DEC_DEFERRED_PATTERN.search(_strip_quoted(decision_line))
            )
            if deferred:
                status = "needs-review"
                note = "标题或「决策」段显式写了待裁决 / 待定，尚未落地"
            else:
                note = "未写「状态」字段；只追加日志默认未被撤销即现行，判失效请写 status.jsonl"
        if supersedes_m:
            raw = supersedes_m.group(1).strip()
            if raw not in ("无", "-", "—", "n/a", "N/A"):
                supersedes = re.findall(r"(?:DEC|BUG)-\d{3}", raw)
                if not supersedes:
                    note = (note + "；" if note else "") + "「取代」字段未给出可识别的编号"
        entries.append(
            {
                "id": m.group(1),
                "kind": "decision",
                "date": date_m.group(1) if date_m else "",
                "title": _clean_title(m.group(2)),
                "file": rel,
                "line": i + 1,
                "end_line": nxt,
                "body": body[:BODY_CHARS],
                "status": status,
                "supersedes": supersedes,
                "superseded_by": [],
                "aliases": [],
                "note": note,
            }
        )


def _parse_debug(rel: str, lines: list[str], entries: list[dict]) -> None:
    heads = [i for i, line in enumerate(lines) if BUG_HEAD.match(line)]
    bounds = heads + [len(lines)]
    covered: list[tuple[int, int]] = []
    for idx, i in enumerate(heads):
        m = BUG_HEAD.match(lines[i])
        nxt = bounds[idx + 1]
        covered.append((i, nxt))
        body_lines = lines[i + 1 : nxt]
        body = "\n".join(body_lines)
        date_m = next((DATE_FIELD.match(l) for l in body_lines if DATE_FIELD.match(l)), None)
        status_m = next((STATUS_FIELD.match(l) for l in body_lines if STATUS_FIELD.match(l)), None)
        status = "needs-review"
        if status_m:
            if "未修复" in status_m.group(1):
                status = "open"
            elif "已修复" in status_m.group(1):
                status = "fixed"
        else:
            fix_text = " ".join(
                m.group(1) for m in (FIX_FIELD.match(l) for l in body_lines) if m
            )
            if any(marker in fix_text for marker in NOT_FIXED_MARKERS):
                status = "open"
            elif fix_text.strip():
                status = "fixed"
        if status_m:
            note = ""
        elif status in ("fixed", "open"):
            note = "状态由正文「修复」字段判定（无独立「状态」字段）"
        else:
            note = "记录层无「状态」字段"
        entries.append(
            {
                "id": m.group(1),
                "kind": "bug",
                "date": date_m.group(1) if date_m else "",
                "title": _clean_title(m.group(2)),
                "file": rel,
                "line": i + 1,
                "end_line": nxt,
                "body": body[:BODY_CHARS],
                "status": status,
                "supersedes": [],
                "superseded_by": [],
                "aliases": [],
                "note": note,
            }
        )

    for i, line in enumerate(lines):
        if not DATE_FIELD.match(line):
            continue
        if any(a <= i < b for a, b in covered):
            continue
        body_lines = lines[i : i + 40]
        phen = next((l for l in body_lines if l.startswith("- **现象**")), "")
        title = _clean_title(phen.split("：", 1)[-1]) if phen else "（无标题的调试条目）"
        entries.append(
            {
                "id": f"BUG-UNNUM-{i + 1}",
                "kind": "bug",
                "date": DATE_FIELD.match(line).group(1),
                "title": _first_sentence(title),
                "file": rel,
                "line": i + 1,
                "end_line": i + 40,
                "body": "\n".join(body_lines)[:BODY_CHARS],
                "status": "needs-review",
                "supersedes": [],
                "superseded_by": [],
                "aliases": [],
                "note": "记录层缺 BUG 编号（历史缺号），索引层按行号登记",
            }
        )


def _parse_progress(rel: str, lines: list[str], entries: list[dict]) -> None:
    heads = [i for i, line in enumerate(lines) if PROGRESS_HEAD.match(line)]
    stem = Path(rel).stem
    for idx, i in enumerate(heads):
        m = PROGRESS_HEAD.match(lines[i])
        nxt = heads[idx + 1] if idx + 1 < len(heads) else len(lines)
        entries.append(
            {
                "id": f"PRG-{m.group(1)}-{stem}-{i + 1}",
                "kind": "progress",
                "date": m.group(1),
                "title": _clean_title(m.group(2)) or "（无主题）",
                "file": rel,
                "line": i + 1,
                "end_line": nxt,
                "body": "\n".join(lines[i + 1 : nxt])[:BODY_CHARS],
                "status": "logged",
                "supersedes": [],
                "superseded_by": [],
                "aliases": [],
                "note": "",
            }
        )


def _parse_agents_changelog(rel: str, lines: list[str], entries: list[dict]) -> None:
    for i, line in enumerate(lines):
        m = ACL_LINE.match(line)
        if not m:
            continue
        entries.append(
            {
                "id": f"ACL-{m.group(1)}-{i + 1}",
                "kind": "agents-changelog",
                "date": m.group(1),
                "title": _first_sentence(_clean_title(m.group(2))),
                "file": rel,
                "line": i + 1,
                "end_line": i + 2,
                "body": "",
                "status": "logged",
                "supersedes": [],
                "superseded_by": [],
                "aliases": [],
                "note": "",
            }
        )


def _handoff_date(path: Path, lines: list[str]) -> tuple[str, str]:
    m = re.match(r"^(?:handoff-)?(\d{4})-?(\d{2})-?(\d{2})", path.name)
    fname_date = f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else ""
    title = ""
    fm_date = ""
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            if line.startswith("title:"):
                title = line.split(":", 1)[1].strip()
            elif line.startswith("updated:"):
                fm_date = line.split(":", 1)[1].strip()
    return fm_date or fname_date, title


def _parse_handoff(rel: str, lines: list[str], entries: list[dict]) -> None:
    path = Path(rel)
    date, fm_title = _handoff_date(path, lines)
    title = fm_title
    if not title:
        h1 = next((l for l in lines if l.startswith("# ")), "")
        title = _clean_title(h1.lstrip("#"))
    entries.append(
        {
            "id": f"HO-{date or 'undated'}-{path.stem}",
            "kind": "handoff",
            "date": date,
            "title": _first_sentence(title) or path.stem,
            "file": rel,
            "line": 1,
            "end_line": len(lines) + 1,
            "body": "\n".join(lines[:80])[:BODY_CHARS],
            "status": "logged",
            "supersedes": [],
            "superseded_by": [],
            "aliases": [],
            "note": "" if date else "文件名与 frontmatter 都无日期，按文档标题登记",
        }
    )


def detect_root(explicit: str | None) -> Path:
    if explicit:
        root = Path(explicit).resolve()
        if not root.is_dir():
            raise VibeFindError(f"--root 不是目录：{root}")
        return root
    for cand in (Path.cwd(), *Path.cwd().parents):
        if (cand / "docs" / "agents").is_dir() or (cand / "docs" / ".ai").is_dir():
            return cand
    raise VibeFindError("当前目录及其上级都没有 docs/agents/ 或 docs/.ai/；请用 --root 指定项目根")


def detect_context_root(explicit: str | None) -> Path:
    """--context 专用：允许在尚未初始化的项目根目录运行，不因缺 docs/agents/ 报错。"""
    if explicit:
        root = Path(explicit).resolve()
        if not root.is_dir():
            raise VibeFindError(f"--root 不是目录：{root}")
        return root
    for cand in (Path.cwd(), *Path.cwd().parents):
        if (cand / "docs" / "agents").is_dir() or (cand / "docs" / ".ai").is_dir() or (cand / ".git").exists():
            return cand
    return Path.cwd().resolve()


def _find_docs_root(root: Path) -> Path | None:
    for name in ("agents", ".ai"):
        cand = root / "docs" / name
        if cand.is_dir():
            return cand
    return None


def docs_root(root: Path) -> Path:
    for name in ("agents", ".ai"):
        cand = root / "docs" / name
        if cand.is_dir():
            return cand
    raise VibeFindError(f"{root} 下没有 docs/agents/ 或 docs/.ai/")


def load_vocab(root: Path) -> set[str]:
    """技能名白名单：有 skills-index.json 时用它收敛 area 噪声。"""
    path = root / "skills-index.json"
    if not path.is_file():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    return {str(s.get("name", "")) for s in data.get("skills", []) if s.get("name")}


def _tokens(text: str) -> list[str]:
    text = text.lower()
    out = [t for t in ASCII_WORD.findall(text) if len(t) >= 2 and t not in STOPWORDS]
    out.extend(NUMBER_TOKEN.findall(text))
    for run in CJK_RUN.findall(text):
        if len(run) == 1:
            out.append(run)
        else:
            out.extend(run[i : i + 2] for i in range(len(run) - 1))
    # 去重保序
    seen: set[str] = set()
    return [t for t in out if t not in GENERIC_CJK and not (t in seen or seen.add(t))]


def _digest(text: str, size: int = 6) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:size]


def _area_of(entry: dict, vocab: set[str]) -> list[str]:
    found: set[str] = set()
    for token in ASCII_WORD.findall(entry["title"].lower()):
        if len(token) < 3 or token in STOPWORDS or token.isdigit():
            continue
        if vocab:
            if token in vocab:
                found.add(token)
        else:
            found.add(token)
    for token in HYPHEN_TOKEN.findall(entry["body"].lower()):
        if vocab and token in vocab:
            found.add(token)
    return sorted(found)


TERM_ALIASES = {
    "ember": ["themevault"],
    "themevault": ["ember"],
    "badge-icon-advisor": ["tuyi"],
    "tuyi": ["badge-icon-advisor"],
}


def _aliases_of(entry: dict) -> list[str]:
    """术语别名：改朝换代后旧名仍要能搜到新决策（只登记，不改写正文）。"""
    text = (entry["title"] + " " + entry["body"]).lower()
    found: set[str] = set()
    for term, alts in TERM_ALIASES.items():
        if term in text:
            found.update(alts)
    return sorted(found)


def collect(root: Path) -> tuple[list[dict], list[dict]]:
    d = docs_root(root)
    entries: list[dict] = []
    shards: list[dict] = []
    plan: list[tuple[Path, str, object]] = []
    for name, parser in (
        ("decision-log.md", _parse_decision),
        ("debug-log.md", _parse_debug),
        ("project-progress.md", _parse_progress),
        ("agents-changelog.md", _parse_agents_changelog),
    ):
        path = d / name
        if path.is_file():
            plan.append((path, path.relative_to(root).as_posix(), parser))

    archive = d / "archive"
    if archive.is_dir():
        for path in sorted(archive.glob("*.md")):
            if path.name == "INDEX.md":
                continue
            if path.name.startswith("decision-"):
                parser = _parse_decision
            elif path.name.startswith("debug-"):
                parser = _parse_debug
            elif path.name.startswith("agents-changelog-"):
                parser = _parse_agents_changelog
            else:
                parser = _parse_progress
            plan.append((path, path.relative_to(root).as_posix(), parser))

    handoff_dir = root / "docs" / "handoff"
    if handoff_dir.is_dir():
        for path in sorted(handoff_dir.glob("*.md")):
            plan.append((path, path.relative_to(root).as_posix(), _parse_handoff))

    vocab = load_vocab(root)
    for path, rel, parser in plan:
        lines = _read_lines(path)
        before = len(entries)
        parser(rel, lines, entries)  # type: ignore[operator]
        chunk = entries[before:]
        for e in chunk:
            e["area"] = _area_of(e, vocab)
            e["aliases"] = _aliases_of(e)
        dates = sorted(e["date"] for e in chunk if e["date"])
        ids = sorted(e["id"] for e in chunk if re.match(r"^(DEC|BUG)-\d{3}$", e["id"]))
        shards.append(
            {
                "id": f"SH-{rel}",
                "kind": "shard",
                "date": dates[0] if dates else "",
                "title": rel,
                "file": rel,
                "line": 1,
                "end_line": len(lines) + 1,
                "coverage": f"{dates[0]}..{dates[-1]}" if dates else "",
                "id_range": f"{ids[0]}..{ids[-1]}" if ids else "",
                "n_entries": len(chunk),
                "bytes": _norm_bytes(path),
            }
        )

    index_path = archive / "INDEX.md"
    # 索引本身也作为可检索对象登记（「归档索引在哪」这类文件级问题）。
    shards.append(
        {
            "id": "SH-docs/agents/archive/INDEX.md",
            "kind": "shard",
            "date": "",
            "title": "归档索引：分片层、状态口径与全量条目回查表（生成物）",
            "file": (archive / "INDEX.md").relative_to(root).as_posix(),
            "line": 1,
            "end_line": 1,
            "coverage": "",
            "id_range": "",
            "n_entries": 0,
            # INDEX.md 是生成物，写入它就会改变自身大小；记录字节数会让 --build 首次运行后必报漂移。
            "bytes": 0,
        }
    )
    return entries, shards


def status_path(root: Path) -> Path:
    return docs_root(root) / "archive" / "status.jsonl"


def load_overrides(root: Path) -> list[dict]:
    path = status_path(root)
    if not path.is_file():
        return []
    out = []
    for lineno, raw in enumerate(_read_lines(path), 1):
        raw = raw.strip()
        if not raw or raw.startswith("#"):
            continue
        try:
            item = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise VibeFindError(f"{path}:{lineno} 不是合法 JSON（{exc.msg}）") from exc
        if not item.get("id"):
            raise VibeFindError(f"{path}:{lineno} 缺 id")
        out.append(item)
    return out


def apply_overrides(entries: list[dict], overrides: list[dict]) -> list[str]:
    problems: list[str] = []
    for ov in overrides:
        hits = [e for e in entries if e["id"] == ov["id"]]
        if ov.get("title"):
            hits = [e for e in hits if ov["title"] in e["title"]]
        if not hits:
            problems.append(f"status.jsonl 的 {ov['id']} 在记录层找不到对应条目")
            continue
        if len(hits) > 1:
            problems.append(f"status.jsonl 的 {ov['id']} 命中 {len(hits)} 条（需加 title 消歧）")
            continue
        e = hits[0]
        for key in ("status", "note", "evidence"):
            if key in ov:
                e[key] = ov[key]
        for key in ("supersedes", "superseded_by", "aliases", "area"):
            if key in ov:
                e[key] = list(ov[key])
    problems.extend(link_supersedes(entries))
    return problems


def link_supersedes(entries: list[dict]) -> list[str]:
    """把单向的取代关系补成双向：谁取代了我（superseded_by）也能查到。

    只按「唯一命中」补链——目标编号命中多条（历史重号）时不猜，交给 status.jsonl 用
    「id + title」显式补录。
    """
    problems: list[str] = []
    by_id: dict[str, list[dict]] = {}
    for e in entries:
        by_id.setdefault(e["id"], []).append(e)
    for e in entries:
        for target_id in e.get("supersedes", []):
            targets = by_id.get(target_id, [])
            if not targets:
                problems.append(f"{e['id']} 声明取代 {target_id}，但记录层没有该编号")
                continue
            if len(targets) > 1:
                continue
            target = targets[0]
            if e["id"] not in target["superseded_by"]:
                target["superseded_by"].append(e["id"])
    return problems


def entry_record(e: dict) -> dict:
    keys = (
        "id",
        "kind",
        "date",
        "title",
        "area",
        "status",
        "supersedes",
        "superseded_by",
        "aliases",
        "note",
        "evidence",
        "file",
        "line",
        "end_line",
    )
    rec = {}
    for key in keys:
        value = e.get(key)
        rec[key] = [] if value is None and key in ("area", "supersedes", "superseded_by", "aliases") else value
        if rec[key] is None:
            rec[key] = ""
    rec["anchor"] = f"{rec['file']}#L{rec['line']}"
    return rec


def render_jsonl(entries: list[dict], shards: list[dict]) -> str:
    rows = [entry_record(e) for e in entries] + [dict(s) for s in shards]
    return "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows) + "\n"


def _id_sort_key(entry: dict) -> tuple:
    m = re.match(r"^(DEC|BUG)-(\d+)", entry["id"])
    if m:
        return (0, m.group(1), -int(m.group(2)), entry["line"])
    return (1, entry["kind"], entry["date"], entry["line"])


STATUS_MEANING = {
    "active": "现行有效（显式写现行，或未写状态但未被撤销）",
    "superseded": "已被取代（有显式指针）",
    "fixed": "缺陷已修复（正文有状态字段）",
    "open": "缺陷未修复（正文明确写未修复）",
    "logged": "流水记录，无「现行 / 失效」语义",
    "needs-review": "正文显式写了待裁决 / 待定，尚未落地；不是「缺状态字段」",
}


def print_pending(rows: list[dict], total: int, limit: int) -> int:
    """列出正文显式待定的决策：只报是什么、哪几条、怎么落地，不替人裁决。"""
    print(f"待裁决 {total} 条：正文标题或「决策」段自己写了「待裁决 / 待定 / 未决」。")
    print("没有写「状态」字段的旧决策不在此列——只追加日志默认「未被撤销即现行」，不是欠账。")
    print()
    for e in rows[:limit]:
        print(f"  {e['id']}  {e['date'] or '—'}  {e['title']}")
        print(f"    {e['file']}#L{e['line']}")
        print(f"    注：{e['note']}")
    if len(rows) > limit:
        print(f"  …还有 {len(rows) - limit} 条（--limit 调大）")
    print()
    print("落地：裁决结果写 docs/agents/archive/status.jsonl（不改历史正文），再跑 --build。")
    return 0


def render_index_md(entries: list[dict], shards: list[dict]) -> str:
    by_status: dict[str, int] = {}
    for e in entries:
        by_status[e["status"]] = by_status.get(e["status"], 0) + 1

    out = [
        "# 归档索引",
        "",
        "> **生成物，勿手改**：由 `scripts/vibe_find.py --build` 从记录层重建；",
        "> 漂移检查 `scripts/vibe_find.py --check`（退 1 即索引落后于记录层）。",
        "> 记录层（`decision-log.md` / `debug-log.md` / `project-progress.md` /",
        "> `agents-changelog.md` / `archive/*.md` / `docs/handoff/`）保持 append-only，本文件只是派生索引。",
        "",
        f"条目总数 **{len(entries)}**；分片 **{len(shards)}** 份。",
        "",
        "## 分片层",
        "",
        "| 文件 | 覆盖区间 | 编号区间 | 条数 | 字节 |",
        "|---|---|---|---:|---:|",
    ]
    for s in shards:
        out.append(
            f"| `{s['file']}` | {s['coverage'] or '—'} | {s['id_range'] or '—'} | {s['n_entries']} | {s['bytes']} |"
        )
    out += ["", "## 状态口径", "", "| 状态 | 含义 | 条数 |", "|---|---|---:|"]
    for status in sorted(by_status):
        out.append(f"| `{status}` | {STATUS_MEANING.get(status, '—')} | {by_status[status]} |")
    out += ["", "## 条目索引", ""]
    for kind in ENTRY_KINDS:
        rows = sorted((e for e in entries if e["kind"] == kind), key=_id_sort_key)
        if not rows:
            continue
        out += [f"### {KIND_LABEL[kind]}（{len(rows)}）", "", "| ID | 日期 | 状态 | area | 标题 | 定位 |", "|---|---|---|---|---|---|"]
        for e in rows:
            title = e["title"].replace("|", "\\|")
            area = ", ".join(e["area"]) if e["area"] else "—"
            out.append(
                f"| `{e['id']}` | {e['date'] or '—'} | {e['status']} | {area} | {title} | `{e['file']}#L{e['line']}` |"
            )
        out.append("")
    out += [
        "## 回查",
        "",
        "```bash",
        "python scripts/vibe_find.py DEC-070",
        "python scripts/vibe_find.py --area tuhua --status superseded",
        'python scripts/vibe_find.py --kind decision "品牌主题"',
        "python scripts/vibe_find.py --needs-review",
        "```",
        "",
    ]
    return "\n".join(out)


def validate(entries: list[dict], shards: list[dict]) -> list[str]:
    problems: list[str] = []
    seen: dict[tuple[str, str], dict] = {}
    for e in entries:
        key = (e["id"], e["title"])
        if key in seen:
            prev = seen[key]
            problems.append(
                f"重复条目：{e['id']} / {e['title']}（{e['file']}#L{e['line']} 与 {prev['file']}#L{prev['line']}）"
            )
        seen[key] = e
        if not e["date"] and e["kind"] != "handoff":
            problems.append(f"{e['id']} 缺日期（{e['file']}#L{e['line']}）")
        if e["status"] not in STATUS_MEANING:
            problems.append(f"{e['id']} 状态值非法：{e['status']}")
    counted = sum(s["n_entries"] for s in shards)
    if counted != len(entries):
        problems.append(f"分片条数之和 {counted} != 条目总数 {len(entries)}")
    for s in shards:
        if "/archive/" not in s["file"] or s["file"].endswith("/INDEX.md"):
            continue
        if s["bytes"] > ARCHIVE_MAX_BYTES:
            problems.append(
                f"归档超字节闸：{s['file']} 实测 {s['bytes']} bytes"
                f"（上限 {ARCHIVE_MAX_BYTES}）→ 按条目边界二次切分并重建索引"
            )
    return problems


def build(root: Path) -> int:
    entries, shards = collect(root)
    problems = apply_overrides(entries, load_overrides(root)) + validate(entries, shards)
    if problems:
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        return 1
    archive = docs_root(root) / "archive"
    archive.mkdir(parents=True, exist_ok=True)
    (archive / "index.jsonl").write_text(render_jsonl(entries, shards), encoding="utf-8", newline="\n")
    (archive / "INDEX.md").write_text(render_index_md(entries, shards), encoding="utf-8", newline="\n")
    print(f"索引已生成：{len(entries)} 条条目 / {len(shards)} 份分片")
    print(f"  {(archive / 'index.jsonl').relative_to(root).as_posix()}")
    print(f"  {(archive / 'INDEX.md').relative_to(root).as_posix()}")
    return 0


def check(root: Path) -> int:
    entries, shards = collect(root)
    problems = apply_overrides(entries, load_overrides(root)) + validate(entries, shards)
    archive = docs_root(root) / "archive"
    actual_jsonl = archive / "index.jsonl"
    actual_md = archive / "INDEX.md"
    if not actual_jsonl.is_file():
        problems.append("缺 archive/index.jsonl（先跑 --build）")
    elif actual_jsonl.read_text(encoding="utf-8") != render_jsonl(entries, shards):
        problems.append("archive/index.jsonl 与记录层漂移（跑 --build 重建）")
    if not actual_md.is_file():
        problems.append("缺 archive/INDEX.md（先跑 --build）")
    elif actual_md.read_text(encoding="utf-8") != render_index_md(entries, shards):
        problems.append("archive/INDEX.md 与记录层漂移（跑 --build 重建）")

    cache: dict[str, list[str]] = {}
    for e in entries:
        if e["file"] not in cache:
            path = root / e["file"]
            if not path.is_file():
                problems.append(f"{e['id']} 指向不存在的文件：{e['file']}")
                continue
            cache[e["file"]] = _read_lines(path)
        lines = cache[e["file"]]
        if not 1 <= e["line"] <= len(lines):
            problems.append(f"{e['id']} 锚点越界：{e['file']}#L{e['line']}")
            continue
        text = lines[e["line"] - 1]
        if re.match(r"^(DEC|BUG)-\d{3}$", e["id"]):
            if e["id"] not in text:
                problems.append(f"{e['id']} 锚点未命中编号：{e['file']}#L{e['line']}")
        elif e["kind"] == "progress" and e["date"] not in text:
            problems.append(f"{e['id']} 锚点未命中日期：{e['file']}#L{e['line']}")

    if problems:
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        print(f"索引体检：{len(problems)} 项问题", file=sys.stderr)
        return 1
    print(f"索引体检：通过（{len(entries)} 条 / {len(shards)} 分片，无漂移）")
    return 0


def _index_drift(root: Path, entries: list[dict], shards: list[dict]) -> list[str]:
    archive = docs_root(root) / "archive"
    problems: list[str] = []
    for name, expected in (
        ("index.jsonl", render_jsonl(entries, shards)),
        ("INDEX.md", render_index_md(entries, shards)),
    ):
        path = archive / name
        if not path.is_file():
            problems.append(f"缺 archive/{name}")
        elif path.read_text(encoding="utf-8") != expected:
            problems.append(f"archive/{name} 与记录层漂移")
    return problems


def _current_status(root: Path) -> dict | None:
    path = docs_root(root) / "project-progress.md"
    if not path.is_file():
        return None
    lines = _read_lines(path)
    head = next((i for i, line in enumerate(lines) if re.match(r"^##\s+当前状态\s*$", line)), None)
    if head is None:
        return None
    end = next((i for i in range(head + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    text = "\n".join(lines[head:end]).strip()
    truncated = len(text) > MAP_STATUS_CHARS
    return {
        "file": path.relative_to(root).as_posix(),
        "line": head + 1,
        "end_line": end,
        "text": text[:MAP_STATUS_CHARS].rstrip() + ("\n…[当前状态已截断，读 Full 锚点]" if truncated else ""),
        "truncated": truncated,
    }


def document_map(root: Path, limit: int, as_json: bool) -> int:
    if limit < 1:
        print("--limit 必须大于 0", file=sys.stderr)
        return 2
    entries, shards = collect(root)
    problems = apply_overrides(entries, load_overrides(root)) + validate(entries, shards)
    drift = _index_drift(root, entries, shards)
    status = _current_status(root)
    attention = sorted(
        (e for e in entries if e["status"] in ("open", "needs-review")),
        key=lambda e: (e["date"] or "", e["line"]),
        reverse=True,
    )
    payload = {
        "current_status": status,
        "shards": shards[:limit],
        "shard_total": len(shards),
        "attention": [entry_record(e) for e in attention[:limit]],
        "attention_total": len(attention),
        "index": {
            "status": "stale" if drift else "ok",
            "path": (docs_root(root) / "archive" / "index.jsonl").relative_to(root).as_posix(),
            "problems": problems + drift,
        },
        "lookup": "python <技能目录>/scripts/vibe_find.py <关键词> --root <项目根>",
    }
    if as_json:
        text = json.dumps(payload, ensure_ascii=False, indent=1)
    else:
        out = ["# 文档地图（只读；记录层与 AGENTS.md 仍是唯一事实源）", ""]
        if status:
            out += [status["text"], "", f"Full: {status['file']}#L{status['line']}", ""]
        else:
            out += ["当前状态：未找到 project-progress.md 的「## 当前状态」章节。", ""]
        out += [f"分片：{len(shards)} 份（显示 {min(limit, len(shards))} 份）"]
        for shard in shards[:limit]:
            out.append(
                f"- {shard['file']} | {shard['coverage'] or '无日期范围'} | "
                f"{shard['id_range'] or '无编号范围'} | {shard['n_entries']} 条 | {shard['bytes']} bytes"
            )
        out += ["", f"需关注：{len(attention)} 条（open / needs-review，显示 {min(limit, len(attention))} 条）"]
        for entry in attention[:limit]:
            out.append(f"- {entry['id']} [{entry['status']}] {entry['title']} | {entry['file']}#L{entry['line']}")
        out += ["", f"索引：{payload['index']['status']}"]
        out.extend(f"- {problem}" for problem in payload["index"]["problems"])
        out += ["", f"Lookup: {payload['lookup']}"]
        text = "\n".join(out)
    if len(text) > MAP_MAX_CHARS:
        print(f"地图超过 {MAP_MAX_CHARS} 字符；请减小 --limit", file=sys.stderr)
        return 2
    print(text)
    if problems or drift:
        print("索引缺失或漂移；本次未写文件。由 vibe-sync 执行 --build 修复。", file=sys.stderr)
        return 1
    return 0


def _read_text_safe(path: Path) -> str | None:
    """实际读取文件内容，不以文件大小为 0 判空（兼容符号链接）。"""
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _probe_git(root: Path, no_git: bool) -> dict:
    if no_git or not shutil.which("git"):
        return {"in_repo": False, "scope": "none", "dirty_files": 0, "skipped": True}
    try:
        inside = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return {"in_repo": False, "scope": "none", "dirty_files": 0, "skipped": True}
    if inside.returncode != 0 or inside.stdout.strip().lower() != "true":
        return {"in_repo": False, "scope": "none", "dirty_files": 0, "skipped": False}

    scope = "root"
    try:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=3,
        )
        if top.returncode == 0 and top.stdout.strip():
            top_path = Path(top.stdout.strip()).resolve()
            if top_path != root.resolve():
                scope = "parent"
    except (OSError, subprocess.SubprocessError):
        pass

    dirty = 0
    try:
        st = subprocess.run(
            ["git", "status", "--short"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=3,
        )
        if st.returncode == 0:
            dirty = sum(1 for line in st.stdout.splitlines() if line.strip())
    except (OSError, subprocess.SubprocessError):
        pass

    return {"in_repo": True, "scope": scope, "dirty_files": dirty, "skipped": False}


def _probe_thresholds(root: Path, d: Path, entries: list[dict], shards: list[dict]) -> list[dict]:
    over: list[dict] = []
    prog = d / "project-progress.md"
    if prog.is_file():
        n_lines = len(_read_lines(prog))
        if n_lines > 300:
            over.append({"file": prog.relative_to(root).as_posix(), "metric": "lines", "actual": n_lines, "limit": 300})

    dec = d / "decision-log.md"
    if dec.is_file():
        dec_rel = dec.relative_to(root).as_posix()
        n_dec = sum(1 for e in entries if e["file"] == dec_rel and e["kind"] == "decision")
        if n_dec > 200:
            over.append({"file": dec_rel, "metric": "entries", "actual": n_dec, "limit": 200})

    dbg = d / "debug-log.md"
    if dbg.is_file():
        dbg_rel = dbg.relative_to(root).as_posix()
        n_dbg = sum(1 for e in entries if e["file"] == dbg_rel and e["kind"] == "bug")
        if n_dbg > 100:
            over.append({"file": dbg_rel, "metric": "entries", "actual": n_dbg, "limit": 100})

    acl = d / "agents-changelog.md"
    if acl.is_file():
        n_acl = len(_read_lines(acl))
        if n_acl > 200:
            over.append({"file": acl.relative_to(root).as_posix(), "metric": "lines", "actual": n_acl, "limit": 200})

    ir = d / "init-report.md"
    if ir.is_file():
        n_sec = sum(1 for line in _read_lines(ir) if line.startswith("## ") and not line.startswith("## 条目类型"))
        if n_sec > 3:
            over.append({"file": ir.relative_to(root).as_posix(), "metric": "sections", "actual": n_sec, "limit": 3})

    handoff_dir = root / "docs" / "handoff"
    if handoff_dir.is_dir():
        n_ho = sum(1 for _ in handoff_dir.glob("*.md"))
        if n_ho > 30:
            over.append({"file": "docs/handoff", "metric": "files", "actual": n_ho, "limit": 30})

    audit_dir = d / "audit"
    if audit_dir.is_dir():
        n_aud = sum(1 for _ in audit_dir.glob("*.md"))
        if n_aud > 20:
            over.append({"file": audit_dir.relative_to(root).as_posix(), "metric": "files", "actual": n_aud, "limit": 20})

    for s in shards:
        if "/archive/" in s["file"] and not s["file"].endswith("/INDEX.md") and s["bytes"] > ARCHIVE_MAX_BYTES:
            over.append({"file": s["file"], "metric": "bytes", "actual": s["bytes"], "limit": ARCHIVE_MAX_BYTES})

    return over


def context_probe(root: Path, as_json: bool, no_git: bool) -> int:
    """只读探测项目协作状态、外围缺口与 1-3 条路由建议（零写入、允许未初始化项目）。"""
    # 1. target_type (Skill vs dev)
    skill_text = _read_text_safe(root / "SKILL.md")
    is_skill = False
    if skill_text is not None:
        fm = SKILL_FM_RE.match(skill_text[:2000])
        if fm and SKILL_NAME_RE.search(fm.group(1)):
            is_skill = True
    target_type = "skill" if is_skill else "dev"

    # 2. contract (AGENTS.md / CLAUDE.md / other rules / A-E state / mode)
    agents_text = _read_text_safe(root / "AGENTS.md")
    agents_exists = agents_text is not None
    agents_lines = len(agents_text.splitlines()) if agents_exists else 0
    schema_m = SCHEMA_TAG_RE.search(agents_text[:800]) if agents_exists else None
    agents_schema = int(schema_m.group(1)) if schema_m else None
    legacy_mode_tag = bool(LEGACY_MODE_RE.search(agents_text[:800])) if agents_exists else False

    claude_text = _read_text_safe(root / "CLAUDE.md")
    claude_exists = claude_text is not None

    other_rules: list[str] = []
    for rel in OTHER_RULE_CANDIDATES:
        cand = root / rel
        if cand.is_dir():
            try:
                if any(cand.iterdir()):
                    other_rules.append(rel)
            except OSError:
                pass
        elif cand.is_file():
            txt = _read_text_safe(cand)
            if txt is not None and txt.strip():
                other_rules.append(rel)

    has_claude_dir = (root / ".claude").is_dir()
    if agents_exists and claude_exists:
        init_state = "D"
    elif (not agents_exists) and claude_exists:
        init_state = "C"
    elif agents_exists and has_claude_dir:
        init_state = "E"
    elif agents_exists:
        init_state = "B"
    else:
        init_state = "A"

    has_code = any((root / m).exists() for m in CODE_MARKERS)
    has_docs = any((root / m).is_file() for m in DOC_MARKERS)
    if init_state in ("B", "D", "E"):
        init_mode = "已初始化优化"
    elif init_state == "C":
        init_mode = "半程合成"
    elif other_rules or has_code or has_docs:
        init_mode = "半程合成"
    else:
        init_mode = "全新初始化"

    # 3. docs & index & P10 thresholds
    d = _find_docs_root(root)
    handoff_dir = root / "docs" / "handoff"
    handoff_count = sum(1 for _ in handoff_dir.glob("*.md")) if handoff_dir.is_dir() else 0

    if d is not None:
        docs_rel = d.relative_to(root).as_posix()
        present = [name for name in CORE_DOCS if (d / name).is_file()]
        missing = [name for name in CORE_DOCS if name not in present]
        audit_dir = d / "audit"
        audit_count = sum(1 for _ in audit_dir.glob("*.md")) if audit_dir.is_dir() else 0
        entries, shards = collect(root)
        apply_overrides(entries, load_overrides(root))
        over_threshold = _probe_thresholds(root, d, entries, shards)
        open_bugs = sum(1 for e in entries if e["kind"] == "bug" and e["status"] == "open")
        needs_review = sum(1 for e in entries if e["status"] == "needs-review")

        archive_dir = d / "archive"
        has_index = (archive_dir / "index.jsonl").is_file()
        has_archive_md = archive_dir.is_dir() and any(
            p.name != "INDEX.md" for p in archive_dir.glob("*.md")
        )
        if has_index:
            drift = _index_drift(root, entries, shards)
            index_status = "stale" if drift else "ok"
        elif has_archive_md:
            index_status = "missing"
        else:
            index_status = "n/a"
    else:
        docs_rel = None
        present = []
        missing = list(CORE_DOCS)
        audit_count = 0
        over_threshold = []
        open_bugs = 0
        needs_review = 0
        index_status = "n/a"

    # 4. peripherals
    git_info = _probe_git(root, no_git)
    hygiene = {
        "gitignore": (root / ".gitignore").is_file(),
        "changelog": (root / "CHANGELOG.md").is_file(),
        "readme": (root / "README.md").is_file(),
    }
    codegraph = {
        "installed": shutil.which("codegraph") is not None,
        "has_local_index": (root / ".codegraph").is_dir(),
    }

    # 5. directives & deterministic recommendations (<= 3)
    directives: list[str] = []
    recs: list[dict[str, str]] = []

    def add_rec(cmd: str, reason: str) -> None:
        if len(recs) < 3 and not any(r["command"] == cmd for r in recs):
            recs.append({"command": cmd, "reason": reason})

    if is_skill:
        directives.append("HANDOFF_SKILL_WORKSHOP")
        add_rec("skill-workshop", "命中 Skill 项目红线（含 SKILL.md），审查/体检应转交 skill-workshop")
    else:
        if init_state in ("C", "D"):
            directives.append("CLAUDE_MIGRATION_NEEDED")
            add_rec("vibe-init", f"检测到 CLAUDE.md（状态 {init_state}），需受控迁移并入 AGENTS.md")
        if not agents_exists:
            directives.append("NO_AGENTS_MD")
        if docs_rel is None:
            directives.append("NO_DOCS_ROOT")
        if (not agents_exists) or docs_rel is None:
            add_rec("vibe-init", "尚未初始化协作契约或 docs/agents/ 过程文档")
        if over_threshold:
            directives.append("OVER_THRESHOLD")
        if index_status == "stale":
            directives.append("INDEX_STALE")
        elif index_status == "missing":
            directives.append("INDEX_MISSING")
        if over_threshold or index_status in ("stale", "missing"):
            add_rec("vibe-sync", "存在超 P10 阈值产物或归档索引缺失/漂移，需分片并重建索引")
        if agents_exists and (agents_schema != 2 or legacy_mode_tag):
            directives.append("LEGACY_AGENTS_SCHEMA")
            add_rec("vibe-init", "AGENTS.md 缺少 schema 2 版本锚或仍含旧 mode 注释，可做增量整理")
        if git_info["in_repo"] and git_info["dirty_files"] > 0:
            add_rec("vibe-sync", f"工作区有 {git_info['dirty_files']} 个未提交改动（记进展走 vibe-sync，审改动走 vibe-audit）")
        if needs_review > 0:
            add_rec("vibe-find --needs-review", f"存在 {needs_review} 条显式待裁决条目（open_bugs={open_bugs}）")
        elif open_bugs > 0:
            add_rec("vibe-find --kind bug --status open", f"存在 {open_bugs} 条未修复缺陷")
        if not recs:
            add_rec("vibe-find --map", "协作档案已就绪，可直接查看会话级文档地图或按需执行 vibe-check")

    payload = {
        "root": root.as_posix(),
        "target_type": target_type,
        "directives": directives,
        "contract": {
            "agents_md": {
                "exists": agents_exists,
                "lines": agents_lines,
                "schema": agents_schema,
                "legacy_mode_tag": legacy_mode_tag,
            },
            "claude_md": {"exists": claude_exists},
            "other_rule_files": other_rules,
            "init_state": init_state,
            "init_mode": init_mode,
        },
        "docs": {
            "root": docs_rel,
            "present": present,
            "missing": missing,
            "handoff_count": handoff_count,
            "audit_count": audit_count,
            "index_status": index_status,
            "attention": {"open_bugs": open_bugs, "needs_review": needs_review},
            "over_threshold": over_threshold,
        },
        "peripherals": {
            "git": git_info,
            "repo_hygiene": hygiene,
            "codegraph": codegraph,
        },
        "recommendations": recs,
    }

    if as_json:
        text = json.dumps(payload, ensure_ascii=False, indent=1)
    else:
        hyg_miss = [k for k, ok in hygiene.items() if not ok]
        out = [
            f"# vibe-buddy 上下文探针（只读） | {root.as_posix()}",
            f"- 目标类型：{target_type} | 初始化状态：{init_state}（{init_mode}）",
            f"- 契约：AGENTS.md={'有' if agents_exists else '无'}"
            + (f"（{agents_lines} 行，schema={agents_schema or 'none'}）" if agents_exists else "")
            + f" | CLAUDE.md={'有' if claude_exists else '无'}"
            + (f" | 其他规则：{', '.join(other_rules)}" if other_rules else ""),
            f"- 过程档案：root={docs_rel or '无'} | 核心={len(present)}/{len(CORE_DOCS)}"
            + (f"（缺：{', '.join(missing)}）" if missing else "")
            + f" | handoff={handoff_count} | audit={audit_count} | index={index_status}",
            f"- 待关注：open_bugs={open_bugs} | needs_review={needs_review} | 超阈值={len(over_threshold)}",
            f"- 外围（只读）：git={git_info['scope']}(dirty={git_info['dirty_files']})"
            + f" | 仓库三件缺口={', '.join(hyg_miss) if hyg_miss else '无'}"
            + f" | codegraph={'已装' if codegraph['installed'] else '未装'}/{'有索引' if codegraph['has_local_index'] else '无索引'}",
        ]
        if directives:
            out.append(f"- 指令信号：{', '.join(directives)}")
        if over_threshold:
            out.append("- 超 P10 阈值：")
            for item in over_threshold[:5]:
                out.append(f"  - {item['file']} ({item['metric']}={item['actual']} > {item['limit']})")
        out.append("- 建议下一步：")
        for idx, rec in enumerate(recs, 1):
            out.append(f"  {idx}. {rec['command']} — {rec['reason']}")
        text = "\n".join(out)

    if len(text) > CONTEXT_MAX_CHARS:
        text = text[: CONTEXT_MAX_CHARS - 24].rstrip() + "\n…[探针输出已截断]"
    print(text)
    return 0


def _body_of(entry: dict, root: Path, cache: dict[str, list[str]]) -> str:
    if entry["file"] not in cache:
        cache[entry["file"]] = _read_lines(root / entry["file"])
    lines = cache[entry["file"]]
    start = max(entry["line"], 1)
    end = min(entry["end_line"], len(lines) + 1)
    return "\n".join(lines[start:end])[:BODY_CHARS]


FIELD_WEIGHT = {"id": 12.0, "title": 5.0, "area": 5.0, "alias": 6.0, "focus": 2.2, "body": 0.8}
KIND_PRIOR = {"decision": 1.0, "bug": 1.0, "progress": 0.72, "handoff": 1.0, "agents-changelog": 0.7, "shard": 0.9}

# 检索意图词：只影响排序权重，不进入 BM25 词项
FRESH_WORDS = ("最新", "最近", "最后一次", "当前", "现在", "目前")
STATUS_WORDS = ("还有效", "仍有效", "现行", "是否仍是", "被取代", "替代", "作废", "还是")
ARCHIVE_WORDS = ("归档", "分片", "索引")
CAUSAL_WORDS = ("为什么", "为何", "根因", "原因", "怎么造成", "错在哪")


def _doc_text(entry: dict, root: Path, cache: dict[str, list[str]]) -> str:
    return " ".join(
        (
            entry["id"].lower(),
            entry["title"].lower(),
            " ".join(entry["area"]).lower(),
            " ".join(entry["aliases"]).lower(),
            _body_of(entry, root, cache).lower(),
        )
    )


def score_entry(
    entry: dict,
    q_tokens: list[str],
    q_raw: str,
    root: Path,
    cache: dict[str, list[str]],
    idf: dict[str, float],
) -> float:
    ident = entry["id"].lower()
    if ident and ident in q_raw:
        return 1000.0
    body = _body_of(entry, root, cache).lower()
    # 决策正文的「背景 / 决策」两句信息密度最高；其余多为验证流水
    focus = ""
    for label in ("- **背景**", "- **决策**"):
        start = body.find(label)
        if start >= 0:
            end = body.find("\n- **", start + len(label))
            focus += body[start : end if end > 0 else start + 600]
    if entry["kind"] == "progress":
        # progress 的「范围 / 关键结论 / 落地 / 未做」是问题答案所在
        for label in ("- **范围**", "- **关键结论**", "- **落地**", "- **处置**"):
            start = body.find(label)
            if start >= 0:
                end = body.find("\n  - **", start + len(label))
                focus += body[start : end if end > 0 else start + 600]
    fields = {
        "id": ident,
        "title": entry["title"].lower(),
        "area": " ".join(entry["area"]).lower(),
        "alias": " ".join(entry["aliases"]).lower(),
        "body": body,
        "focus": focus,
    }
    # 类型词与文件路径也参与（「最近一次 progress 条目」「2026-10 归档在哪」）
    fields["title"] += " " + entry["kind"].replace("-", " ") + " " + entry["file"].lower()
    score = 0.0
    for token in q_tokens:
        weight = idf.get(token, 1.0)
        for name, text in fields.items():
            tf = text.count(token)
            if tf:
                score += FIELD_WEIGHT[name] * weight * math.log1p(min(tf, 4))
    # 覆盖率：命中越多不同查询词越可信；单个常见词命中不该压过覆盖 4 个词的长条目
    covered = sum(1 for token in set(q_tokens) if any(token in text for text in fields.values()))
    coverage = covered / max(len(set(q_tokens)), 1)
    score *= 0.4 + 0.9 * coverage
    # 查询里的「年月」是硬过滤信号：文件/标题命中即抬升，其它降权
    ym = re.search(r"20\d{2}-\d{2}", q_raw)
    if ym:
        if ym.group(0) in entry["file"] or ym.group(0) in fields["title"]:
            score *= 1.8
        else:
            score *= 0.55
    if q_raw and q_raw in fields["title"]:
        score += 25.0
    if q_raw and q_raw in fields["area"]:
        score += 15.0
    # 归档文件路径本身也参与（「2026-10 的进度归档在哪」）
    if entry["kind"] == "progress" and re.search(r"20\d{2}-\d{2}", q_raw):
        ym = re.search(r"(20\d{2})-(\d{2})", q_raw)
        if ym and ym.group(0) in entry["file"]:
            score += 20.0
    score *= KIND_PRIOR.get(entry["kind"], 1.0)
    return score / math.sqrt(1.0 + len(body) / 800.0)


def _idf_table(rows: list[dict], q_tokens: list[str], root: Path, cache: dict[str, list[str]]) -> dict[str, float]:
    n = max(len(rows), 1)
    docs = [_doc_text(e, root, cache) for e in rows]
    table: dict[str, float] = {}
    for token in set(q_tokens):
        df = sum(1 for d in docs if token in d)
        table[token] = math.log(1.0 + (n - df + 0.5) / (df + 0.5))
    return table


def _date_ratio(date: str, newest: str) -> float:
    """0..1 的新旧程度；日期不可解析时为 0。"""
    try:
        from datetime import date as _d

        a = _d.fromisoformat(date)
        b = _d.fromisoformat(newest)
    except ValueError:
        return 0.0
    span = 365 * 3
    delta = (b - a).days
    return max(0.0, 1.0 - min(delta, span) / span)


def search(root: Path, args: argparse.Namespace) -> int:
    entries, shards = collect(root)
    problems = apply_overrides(entries, load_overrides(root))
    if problems:
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        return 2

    shard_rows = [
        {
            **s,
            "status": "logged",
            "area": [],
            "aliases": [],
            "supersedes": [],
            "superseded_by": [],
            "note": "分片层：文件级条目，按覆盖区间与编号区间回查",
            "body": " ".join((s["title"], s["coverage"], s["id_range"])),
        }
        for s in shards
    ]
    rows = entries + shard_rows
    if args.kind:
        rows = [e for e in rows if e["kind"] == args.kind]
    if args.area:
        rows = [e for e in rows if args.area.lower() in (a.lower() for a in e["area"])]
    if args.status:
        rows = [e for e in rows if e["status"] == args.status]
    if args.superseded:
        rows = [e for e in rows if e["superseded_by"]]
    if args.supersedes:
        rows = [e for e in rows if e["supersedes"]]
    if args.needs_review:
        rows = [e for e in rows if e["status"] == "needs-review"]
    if args.since:
        rows = [e for e in rows if e["date"] and e["date"] >= args.since]
    if args.until:
        rows = [e for e in rows if e["date"] and e["date"] <= args.until]

    query = " ".join(args.query).strip()
    if query:
        q_raw = query.lower()
        q_tokens = _tokens(query)
        cache: dict[str, list[str]] = {}
        idf = _idf_table(rows, q_tokens, root, cache)
        scored = [(score_entry(e, q_tokens, q_raw, root, cache, idf), e) for e in rows]
        # 意图加权：问「最新 / 最近」→ 偏向新条目；问「归档 / 索引」→ 抬升分片层
        if any(w in q_raw for w in FRESH_WORDS) or "最近一次" in q_raw:
            newest = max((e["date"] for e in rows if e["date"]), default="")
            fresh_only = "最近一次" in q_raw
            for i, (s, e) in enumerate(scored):
                if fresh_only and e["date"] != newest:
                    scored[i] = (0.0, e)
                    continue
                boost = 2.2 if e["date"] == newest else 1.0 + 0.6 * _date_ratio(e["date"], newest)
                # 「最近一次 progress」这类问法：类型词命中时按日期优先，而不是按词频
                if "progress" in q_raw and e["kind"] == "progress":
                    boost *= 3.0
                elif "handoff" in q_raw and e["kind"] == "handoff":
                    boost *= 3.0
                scored[i] = (s * boost, e)
        if any(w in q_raw for w in STATUS_WORDS):
            for i, (s, e) in enumerate(scored):
                if e["kind"] == "decision":
                    scored[i] = (s * 1.25, e)
        if any(w in q_raw for w in CAUSAL_WORDS):
            for i, (s, e) in enumerate(scored):
                if e["kind"] == "bug":
                    scored[i] = (s * 1.6, e)
        if any(w in q_raw for w in ARCHIVE_WORDS):
            for i, (s, e) in enumerate(scored):
                if e["kind"] == "shard" and not re.search(r"20\d{2}-\d{2}", q_raw):
                    scored[i] = (s * 0.9, e)
        scored = [(s, e) for s, e in scored if s > 0]
        scored.sort(key=lambda pair: (-pair[0], pair[1]["date"] or "", pair[1]["line"]))
        hits = scored[: args.limit]
    else:
        ordered = sorted(rows, key=lambda e: (e["date"] or "", e["line"]), reverse=True)
        hits = [(0.0, e) for e in ordered[: args.limit]]

    if args.needs_review and not args.json:
        if not hits:
            print("当前没有正文显式写「待裁决 / 待定」的条目。", file=sys.stderr)
            return 1
        print_pending([e for _score, e in hits], len(rows), args.limit)
        return 0
    if not hits:
        print("未命中：换关键词，或先跑 --build 重建索引", file=sys.stderr)
        return 1
    if args.json:
        payload = []
        for s, e in hits:
            row = {
                "score": round(s, 3),
                "id": e["id"],
                "kind": e["kind"],
                "date": e["date"],
                "status": e["status"],
                "area": e["area"],
                "title": e["title"],
                "anchor": f"{e['file']}#L{e['line']}",
                "supersedes": e["supersedes"],
                "superseded_by": e["superseded_by"],
                "note": e["note"],
            }
            if e["kind"] == "shard":
                row.update(
                    coverage=e["coverage"],
                    id_range=e["id_range"],
                    n_entries=e["n_entries"],
                    bytes=e["bytes"],
                )
            payload.append(row)
        print(json.dumps(payload, ensure_ascii=False, indent=1))
        return 0
    for idx, (_score, e) in enumerate(hits, 1):
        area = ",".join(e["area"]) or "-"
        print(f"{idx}. {e['id']}  [{e['kind']}]  {e['date'] or '—'}  {e['status']}  {area}")
        print(f"   {e['title']}")
        print(f"   {e['file']}#L{e['line']}")
        if e["kind"] == "shard":
            print(
                f"   覆盖：{e['coverage'] or '—'} · 编号：{e['id_range'] or '—'} · "
                f"{e['n_entries']} 条 · {e['bytes']} bytes"
            )
        links = []
        if e["supersedes"]:
            links.append("取代 " + ", ".join(e["supersedes"]))
        if e["superseded_by"]:
            links.append("被取代 " + ", ".join(e["superseded_by"]))
        if links:
            print(f"   关系：{'；'.join(links)}")
        if e["note"]:
            print(f"   注：{e['note']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vibe_find.py",
        description="vibe-buddy 过程档案的生成式索引：按 ID / 主题 / 状态 / 领域回查。",
    )
    parser.add_argument("query", nargs="*", help="检索词（ID 或自然语言主题）")
    parser.add_argument("--root", help="项目根目录（默认从当前目录向上找 docs/agents/ 或 docs/.ai/）")
    parser.add_argument("--build", action="store_true", help="重建 index.jsonl 与 INDEX.md")
    parser.add_argument("--check", action="store_true", help="校验索引是否漂移；漂移退 1")
    parser.add_argument("--map", action="store_true", help="只读输出当前状态、分片与关注项；缺索引/漂移退 1")
    parser.add_argument("--context", action="store_true", help="只读探测项目协作状态、外围缺口与路由建议（允许未初始化项目）")
    parser.add_argument("--no-git", action="store_true", help="仅与 --context 联用：跳过 git 只读探测")
    parser.add_argument("--kind", choices=ENTRY_KINDS + ("shard",), help="按条目类型过滤（含分片层 shard）")
    parser.add_argument("--area", help="按技能 / 领域过滤")
    parser.add_argument("--status", help="按状态过滤：active / superseded / fixed / open / logged / needs-review")
    parser.add_argument(
        "--superseded",
        action="store_true",
        help="只列有「被取代」指针的条目（含局部取代；不同于 --status superseded）",
    )
    parser.add_argument("--supersedes", action="store_true", help="只列声明取代他人的条目")
    parser.add_argument("--needs-review", action="store_true", help="只列正文显式写了待裁决 / 待定的条目")
    parser.add_argument("--since", help="起始日期（YYYY-MM-DD，含）")
    parser.add_argument("--until", help="结束日期（YYYY-MM-DD，含）")
    parser.add_argument("--limit", type=int, default=5, help="最多返回条数（默认 5）")
    parser.add_argument("--json", action="store_true", help="机读输出")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        modes = (args.build, args.check, args.map, args.context)
        if sum(bool(mode) for mode in modes) > 1:
            print("--build、--check、--map 与 --context 互斥", file=sys.stderr)
            return 2
        if args.no_git and not args.context:
            print("--no-git 只能与 --context 联用", file=sys.stderr)
            return 2
        if args.context:
            if args.query or any(
                (
                    args.kind,
                    args.area,
                    args.status,
                    args.superseded,
                    args.supersedes,
                    args.needs_review,
                    args.since,
                    args.until,
                )
            ):
                print("--context 不接受检索词或检索过滤条件", file=sys.stderr)
                return 2
            return context_probe(detect_context_root(args.root), args.json, args.no_git)
        root = detect_root(args.root)
        if args.build:
            return build(root)
        if args.check:
            return check(root)
        if args.map:
            if args.query or any(
                (
                    args.kind,
                    args.area,
                    args.status,
                    args.superseded,
                    args.supersedes,
                    args.needs_review,
                    args.since,
                    args.until,
                )
            ):
                print("--map 不接受检索词或检索过滤条件", file=sys.stderr)
                return 2
            return document_map(root, args.limit, args.json)
        if not args.query and not any(
            (
                args.kind,
                args.area,
                args.status,
                args.superseded,
                args.supersedes,
                args.needs_review,
                args.since,
                args.until,
            )
        ):
            parser.print_help()
            return 2
        return search(root, args)
    except VibeFindError as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"输入错误：{exc.strerror or exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
