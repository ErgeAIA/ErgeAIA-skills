"""vibe_find.py 的单元测试。

跑法：
    python -m unittest discover -s scripts/tests -p "test_*.py" -v
    uv run --no-project python -m unittest discover -s scripts/tests -p "test_*.py" -v

测试全部在临时目录里造最小工程，不依赖任何真实项目档案。
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "vibe_find.py"

DECISION_LOG = """---
type: decision-log
updated: 2026-11-20
---

# Decision Log

## DEC-001: 首个决策——保留单一真源
- **日期**：2026-09-01
- **背景**：契约散落两处。
- **决策**：统一到 `AGENTS.md`。
- **验证**：读过，无异议。

## DEC-002: 第二个决策——归档按月分片
- **日期**：2026-10-05
- **状态**：现行
- **背景**：progress 涨到 578KB。
- **决策**：按月分片到 `archive/`。
- **验证**：条目数守恒。

## DEC-003: 第三个决策——旧口径被取代
- **日期**：2026-10-06
- **状态**：已被取代
- **背景**：DEC-002 的粒度不合理。
- **决策**：改按周分片。
- **取代**：DEC-002
- **验证**：条目数守恒。

## DEC-004: 第四个决策——只废止子条款
- **日期**：2026-10-07
- **状态**：局部取代
- **背景**：DEC-002 的归档落点仍对，只是粒度要改。
- **决策**：保留落点，改粒度。
- **验证**：不影响其他决策。

## DEC-022: 重号样本甲——tupu 夹具
- **日期**：2026-10-18
- **背景**：tupu 目录夹具需要一条独立决策。
- **决策**：保留原号，不改历史正文。

## DEC-022: 重号样本乙——huiyi 高亮
- **日期**：2026-10-18
- **背景**：huiyi 高亮需求另起一条。
- **决策**：同样保留原号，靠标题消歧。
"""

DEBUG_LOG = """---
type: debug-log
updated: 2026-11-20
---

# Debug Log

## BUG-002: 索引漏写归档条目
- **日期**：2026-11-10
- **现象**：查不到 10 月的决策。
- **根因**：分片层没建。
- **修复**：本轮只记录不修。
- **教训**：索引层不能靠手写。

## BUG-003: 校验器误报漂移
- **日期**：2026-11-11
- **现象**：`--check` 每次都红。
- **根因**：生成物自身大小写进索引。
- **修复**：已修复——索引分片不记自身 bytes。
- **验证**：连续两次 `--check` 均 exit 0。
"""

PROGRESS_LOG = """---
type: project-progress
updated: 2026-11-20
---

# Project Progress

## 当前状态

- **阶段**：只读地图基线。
- **下一步**：按需回查历史。

## 近期更新

- **最后更新**：2026-11-19 **索引脚本落地**
  - **范围**：新增 `vibe_find.py`。
  - **结论**：分片归档必须带索引。

- **最后更新**：2026-10-08 **第一版分片**
  - **范围**：progress 按月归档。
  - **结论**：先归档再写新条目。
"""

AGENTS_CHANGELOG = """---
type: agents-changelog
updated: 2026-11-20
---

# Agents Changelog

- 2026-11-19 把 P10 阈值补上 bytes 约束
- 2026-09-01 建立本仓
"""

HANDOFF = """---
title: 交接文档
updated: 2026-11-18
---

# 交接

当前阶段：检索实现。
"""


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def make_project(base: Path, decision_log: str = DECISION_LOG) -> Path:
    agents = base / "docs" / "agents"
    write(agents / "decision-log.md", decision_log)
    write(agents / "debug-log.md", DEBUG_LOG)
    write(agents / "project-progress.md", PROGRESS_LOG)
    write(agents / "agents-changelog.md", AGENTS_CHANGELOG)
    write(base / "docs" / "handoff" / "handoff-2026-11-18-index.md", HANDOFF)
    return base


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class BuildIndexTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_project(Path(self._tmp.name))
        self.addCleanup(self._tmp.cleanup)

    def test_build_creates_index_and_index_md(self) -> None:
        result = run(["--build"], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / "docs/agents/archive/index.jsonl").is_file())
        self.assertTrue((self.root / "docs/agents/archive/INDEX.md").is_file())

    def test_build_is_idempotent(self) -> None:
        run(["--build"], self.root)
        index = self.root / "docs/agents/archive/index.jsonl"
        first = sha(index)
        run(["--build"], self.root)
        self.assertEqual(first, sha(index))

    def test_check_passes_right_after_build(self) -> None:
        run(["--build"], self.root)
        result = run(["--check"], self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_check_detects_drift(self) -> None:
        run(["--build"], self.root)
        write(self.root / "docs/agents/decision-log.md", DECISION_LOG + "\n## DEC-003: 后加的决策\n- **日期**：2026-12-01\n")
        result = run(["--check"], self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("漂移", result.stdout + result.stderr)

    def test_entry_kinds_and_ids(self) -> None:
        run(["--build"], self.root)
        rows = jsonl(self.root / "docs/agents/archive/index.jsonl")
        kinds = {r["kind"] for r in rows}
        self.assertTrue({"decision", "bug", "progress", "agents-changelog", "handoff"} <= kinds)
        ids = {r["id"] for r in rows}
        self.assertIn("DEC-001", ids)
        self.assertIn("BUG-003", ids)

    def test_bug_status_from_body_evidence(self) -> None:
        run(["--build"], self.root)
        rows = {r["id"]: r for r in jsonl(self.root / "docs/agents/archive/index.jsonl")}
        self.assertEqual(rows["BUG-002"]["status"], "open")
        self.assertEqual(rows["BUG-003"]["status"], "fixed")

    def test_decision_defaults_to_active(self) -> None:
        run(["--build"], self.root)
        rows = {r["id"]: r for r in jsonl(self.root / "docs/agents/archive/index.jsonl")}
        self.assertEqual(rows["DEC-001"]["status"], "active")

    def test_decision_status_field_is_read(self) -> None:
        run(["--build"], self.root)
        rows = {r["id"]: r for r in jsonl(self.root / "docs/agents/archive/index.jsonl")}
        self.assertEqual(rows["DEC-002"]["status"], "active")
        self.assertEqual(rows["DEC-003"]["status"], "superseded")
        self.assertEqual(rows["DEC-004"]["status"], "needs-review")
        self.assertIn("局部取代", rows["DEC-004"]["note"])

    def test_supersedes_is_linked_both_ways(self) -> None:
        run(["--build"], self.root)
        rows = {r["id"]: r for r in jsonl(self.root / "docs/agents/archive/index.jsonl")}
        self.assertEqual(rows["DEC-003"]["supersedes"], ["DEC-002"])
        self.assertIn("DEC-003", rows["DEC-002"]["superseded_by"])

    def test_shard_carries_coverage_and_id_range(self) -> None:
        run(["--build"], self.root)
        rows = jsonl(self.root / "docs/agents/archive/index.jsonl")
        shard = next(r for r in rows if r["kind"] == "shard" and r["file"].endswith("decision-log.md"))
        self.assertEqual(shard["id_range"], "DEC-001..DEC-022")
        self.assertTrue(shard["coverage"])

    def test_archive_over_byte_gate_is_rejected(self) -> None:
        big = "---\ntype: project-progress-archive\n---\n\n# Archive\n\n" + (
            "- **最后更新**：2026-10-01 填充条目\n  - 说明：占位\n" * 9000
        )
        write(self.root / "docs/agents/archive/progress-2026-10.md", big)
        self.assertGreater((self.root / "docs/agents/archive/progress-2026-10.md").stat().st_size, 200 * 1024)
        result = run(["--build"], self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("字节闸", result.stdout + result.stderr)
        self.assertIn("progress-2026-10.md", result.stdout + result.stderr)

    def test_bytes_are_line_ending_independent(self) -> None:
        """索引里的体积口径必须与检出方式无关：CRLF 工作区不能被判漂移。"""
        target = self.root / "docs/agents/archive/progress-2026-10.md"
        lf_text = (
            "---\ntype: project-progress-archive\n---\n\n# Archive\n\n"
            "- **最后更新**：2026-10-01 条目\n  - 说明：占位\n"
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(lf_text, encoding="utf-8", newline="")
        run(["--build"], self.root)
        lf_index = (self.root / "docs/agents/archive/index.jsonl").read_text(encoding="utf-8")
        # 换成 CRLF 检出形态重建，索引必须逐字节一致
        target.write_bytes(lf_text.encode("utf-8").replace(b"\n", b"\r\n"))
        self.assertGreater(target.stat().st_size, len(lf_text.encode("utf-8")))
        result = run(["--build"], self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        crlf_index = (self.root / "docs/agents/archive/index.jsonl").read_text(encoding="utf-8")
        self.assertEqual(lf_index, crlf_index)
        check = run(["--check"], self.root)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)


class OverrideTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_project(Path(self._tmp.name))
        self.addCleanup(self._tmp.cleanup)

    def test_duplicate_id_needs_title_to_disambiguate(self) -> None:
        write(
            self.root / "docs/agents/archive/status.jsonl",
            json.dumps({"id": "DEC-022", "title": "重号样本甲", "superseded_by": ["DEC-001"]}) + "\n",
        )
        result = run(["--build"], self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        rows = jsonl(self.root / "docs/agents/archive/index.jsonl")
        target = next(r for r in rows if r["id"] == "DEC-022" and "重号样本甲" in r["title"])
        self.assertEqual(target["superseded_by"], ["DEC-001"])
        other = next(r for r in rows if r["id"] == "DEC-022" and "重号样本乙" in r["title"])
        self.assertEqual(other["superseded_by"], [])

    def test_ambiguous_override_is_rejected(self) -> None:
        write(
            self.root / "docs/agents/archive/status.jsonl",
            json.dumps({"id": "DEC-022", "status": "superseded"}) + "\n",
        )
        result = run(["--build"], self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("title", result.stdout + result.stderr)

    def test_unknown_id_override_is_rejected(self) -> None:
        write(
            self.root / "docs/agents/archive/status.jsonl",
            json.dumps({"id": "DEC-999", "status": "superseded"}) + "\n",
        )
        result = run(["--build"], self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("DEC-999", result.stdout + result.stderr)

    def test_malformed_jsonl_is_input_error(self) -> None:
        write(self.root / "docs/agents/archive/status.jsonl", "{not json}\n")
        result = run(["--build"], self.root)
        self.assertEqual(result.returncode, 2)


class SearchTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_project(Path(self._tmp.name))
        self.addCleanup(self._tmp.cleanup)
        run(["--build"], self.root)

    def test_search_by_id_returns_anchor(self) -> None:
        result = run(["DEC-001", "--json"], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload[0]["id"], "DEC-001")
        self.assertIn("decision-log.md#L", payload[0]["anchor"])

    def test_search_by_topic(self) -> None:
        result = run(["归档", "分片", "--json"], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload)

    def test_search_no_result_exits_one(self) -> None:
        result = run(["绝对不存在的关键词zzzqqq"], self.root)
        self.assertEqual(result.returncode, 1)

    def test_status_filter(self) -> None:
        result = run(["--status", "open", "--json"], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload)
        self.assertTrue(all(r["status"] == "open" for r in payload))

    def test_kind_filter(self) -> None:
        result = run(["--kind", "bug", "--json"], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(all(r["kind"] == "bug" for r in payload))

    def test_kind_shard_filter_lists_shards(self) -> None:
        result = run(["--kind", "shard", "--json"], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload)
        self.assertTrue(all(r["kind"] == "shard" for r in payload))
        decision_shard = next(r for r in payload if r["anchor"].startswith("docs/agents/decision-log.md#L"))
        self.assertEqual(decision_shard["id_range"], "DEC-001..DEC-022")
        self.assertTrue(decision_shard["coverage"])
        self.assertGreater(decision_shard["bytes"], 0)

    def test_superseded_filter_includes_partial_replacement(self) -> None:
        write(
            self.root / "docs/agents/archive/status.jsonl",
            json.dumps(
                {
                    "id": "DEC-004",
                    "superseded_by": ["DEC-003"],
                    "note": "局部：只废粒度，落点仍有效",
                    "evidence": "docs/agents/decision-log.md:50",
                }
            )
            + "\n",
        )
        result = run(["--superseded", "--json"], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = {r["id"]: r for r in json.loads(result.stdout)}
        self.assertIn("DEC-004", payload)
        self.assertEqual(payload["DEC-004"]["status"], "needs-review")
        self.assertEqual(payload["DEC-004"]["superseded_by"], ["DEC-003"])

    def test_supersedes_filter_shows_relation_in_text(self) -> None:
        result = run(["--supersedes"], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("DEC-003", result.stdout)
        self.assertIn("关系：取代 DEC-002", result.stdout)

    def test_needs_review_lists_pending_decisions(self) -> None:
        result = run(["--needs-review", "--json"], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(all(r["status"] == "needs-review" for r in payload))

    def test_pending_lists_only_explicitly_deferred(self) -> None:
        log = """# Decision Log

## DEC-201: 主题甲留待后续裁决
- **日期**：2026-11-01
- **决策**：先按旧主题。

## DEC-202: 主题乙
- **日期**：2026-11-02
- **决策**：配色暂未决，等样张。

## DEC-203: 主题丙
- **日期**：2026-11-03
- **决策**：直接采用新主题。

## DEC-204: 主题丁
- **日期**：2026-11-04
- **决策**：取消多选题式交互，待定项由 Agent 给结论。

## DEC-205: 「待裁决」语义说明
- **日期**：2026-11-05
- **决策**：只有正文写「待定」才算；缺状态字段默认现行。
"""
        root = make_project(Path(self._tmp.name) / "pending", decision_log=log)
        result = run(["--needs-review", "--json"], root)
        self.assertEqual(result.returncode, 0, result.stderr)
        ids = {r["id"] for r in json.loads(result.stdout)}
        self.assertEqual(ids, {"DEC-201", "DEC-202"})

    def test_pending_output_explains_and_gives_landing_path(self) -> None:
        result = run(["--needs-review"], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("待裁决", result.stdout)
        self.assertIn("status.jsonl", result.stdout)
        self.assertIn("未被撤销即现行", result.stdout)
        self.assertIn("不是欠账", result.stdout)

    def test_pending_does_not_change_status(self) -> None:
        before = run(["--needs-review", "--json"], self.root).stdout
        run(["--needs-review"], self.root)
        after = run(["--needs-review", "--json"], self.root).stdout
        self.assertEqual(before, after)

    def test_no_explicit_pending_exits_one(self) -> None:
        log = """# Decision Log

## DEC-301: 普通决策
- **日期**：2026-11-04
- **决策**：直接落地。
"""
        root = make_project(Path(self._tmp.name) / "no-pending", decision_log=log)
        result = run(["--needs-review"], root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("没有正文显式写", result.stderr)


class CliContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_project(Path(self._tmp.name))
        self.addCleanup(self._tmp.cleanup)

    def test_help_exits_zero(self) -> None:
        result = run(["--help"], self.root)
        self.assertEqual(result.returncode, 0)
        self.assertIn("--build", result.stdout)

    def test_no_args_prints_help_and_exits_two(self) -> None:
        result = run([], self.root)
        self.assertEqual(result.returncode, 2)

    def test_build_and_check_together_is_input_error(self) -> None:
        result = run(["--build", "--check"], self.root)
        self.assertEqual(result.returncode, 2)

    def test_missing_root_is_input_error(self) -> None:
        empty = Path(self._tmp.name) / "empty"
        empty.mkdir()
        result = run(["--root", str(empty), "--build"], empty)
        self.assertEqual(result.returncode, 2)

    def test_missing_index_check_exits_one(self) -> None:
        result = run(["--check"], self.root)
        self.assertEqual(result.returncode, 1)


class DocumentMapTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_project(Path(self._tmp.name))
        self.addCleanup(self._tmp.cleanup)

    def snapshot(self) -> dict[str, str]:
        return {
            str(path.relative_to(self.root)): sha(path)
            for path in self.root.rglob("*")
            if path.is_file()
        }

    def test_map_reuses_shards_current_status_and_attention(self) -> None:
        self.assertEqual(run(["--build"], self.root).returncode, 0)
        result = run(["--map", "--json", "--limit", "2"], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertIn("## 当前状态", payload["current_status"]["text"])
        self.assertNotIn("索引脚本落地", payload["current_status"]["text"])
        self.assertEqual(len(payload["shards"]), 2)
        self.assertGreater(payload["shard_total"], 2)
        self.assertIn("coverage", payload["shards"][0])
        self.assertTrue(all(row["status"] in ("open", "needs-review") for row in payload["attention"]))
        self.assertEqual(payload["index"]["status"], "ok")

    def test_map_missing_index_reports_without_writing(self) -> None:
        before = self.snapshot()
        result = run(["--map"], self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("index.jsonl", result.stdout)
        self.assertIn("未写文件", result.stderr)
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.root / "docs/agents/archive/index.jsonl").exists())

    def test_map_drift_reports_without_writing(self) -> None:
        self.assertEqual(run(["--build"], self.root).returncode, 0)
        write(self.root / "docs/agents/decision-log.md", DECISION_LOG + "\n## DEC-003: 漂移\n- **日期**：2026-12-01\n")
        before = self.snapshot()
        result = run(["--map", "--json"], self.root)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["index"]["status"], "stale")
        self.assertEqual(before, self.snapshot())

    def test_map_output_is_bounded(self) -> None:
        self.assertEqual(run(["--build"], self.root).returncode, 0)
        write(
            self.root / "docs/agents/decision-log.md",
            DECISION_LOG + "\n## DEC-099: " + "超长决策" * 4000 + "\n- **日期**：2026-12-01\n- **状态**：待裁决\n",
        )
        self.assertEqual(run(["--build"], self.root).returncode, 0)
        result = run(["--map"], self.root)
        self.assertEqual(result.returncode, 2)
        self.assertLessEqual(len(result.stdout), 12000)
        self.assertIn("减小 --limit", result.stderr)

    def test_map_truncates_long_current_status(self) -> None:
        self.assertEqual(run(["--build"], self.root).returncode, 0)
        progress = self.root / "docs/agents/project-progress.md"
        text = progress.read_text(encoding="utf-8").replace("## 近期更新", "长状态" * 3000 + "\n\n## 近期更新")
        progress.write_text(text, encoding="utf-8")
        self.assertEqual(run(["--build"], self.root).returncode, 0)
        result = run(["--map", "--json"], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertLessEqual(len(result.stdout), 12000)
        self.assertTrue(json.loads(result.stdout)["current_status"]["truncated"])

    def test_map_rejects_search_filters_and_other_modes(self) -> None:
        for args in (["--map", "DEC-001"], ["--map", "--kind", "shard"], ["--map", "--build"]):
            with self.subTest(args=args):
                self.assertEqual(run(args, self.root).returncode, 2)

    def test_map_uses_legacy_docs_root_in_index_path(self) -> None:
        legacy = self.root / "legacy"
        make_project(legacy)
        (legacy / "docs/agents").rename(legacy / "docs/.ai")
        self.assertEqual(run(["--build"], legacy).returncode, 0)
        result = run(["--map", "--json"], legacy)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["index"]["path"], "docs/.ai/archive/index.jsonl")


class ContextProbeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_empty_dir_state_a_zero_writes(self) -> None:
        result = run(["--context", "--no-git", "--json", "--root", str(self.root)], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["target_type"], "dev")
        self.assertEqual(data["contract"]["init_state"], "A")
        self.assertEqual(data["contract"]["init_mode"], "全新初始化")
        self.assertIn("NO_AGENTS_MD", data["directives"])
        self.assertIn("NO_DOCS_ROOT", data["directives"])
        self.assertEqual(data["recommendations"][0]["command"], "vibe-init")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_skill_project_detected_and_routed_to_skill_workshop(self) -> None:
        write(self.root / "SKILL.md", "---\nname: demo-skill\ndescription: demo\n---\n# demo\n")
        result = run(["--context", "--no-git", "--json", "--root", str(self.root)], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["target_type"], "skill")
        self.assertEqual(data["directives"], ["HANDOFF_SKILL_WORKSHOP"])
        self.assertEqual(data["recommendations"][0]["command"], "skill-workshop")

    def test_claude_migration_states_c_and_d(self) -> None:
        write(self.root / "CLAUDE.md", "# Claude rules\n")
        r_c = run(["--context", "--no-git", "--json", "--root", str(self.root)], self.root)
        self.assertEqual(r_c.returncode, 0, r_c.stderr)
        d_c = json.loads(r_c.stdout)
        self.assertEqual(d_c["contract"]["init_state"], "C")
        self.assertEqual(d_c["contract"]["init_mode"], "半程合成")
        self.assertIn("CLAUDE_MIGRATION_NEEDED", d_c["directives"])

        write(self.root / "AGENTS.md", "# AGENTS.md\n\n<!-- vibe-buddy:agents-schema 2 -->\n")
        r_d = run(["--context", "--no-git", "--json", "--root", str(self.root)], self.root)
        d_d = json.loads(r_d.stdout)
        self.assertEqual(d_d["contract"]["init_state"], "D")
        self.assertEqual(d_d["contract"]["init_mode"], "已初始化优化")
        self.assertEqual(d_d["contract"]["agents_md"]["schema"], 2)

    def test_state_e_and_legacy_mode_tag(self) -> None:
        write(self.root / "AGENTS.md", "# AGENTS.md\n\n<!-- mode: 半程合成 -->\n")
        write(self.root / ".claude" / "settings.json", "{}")
        result = run(["--context", "--no-git", "--json", "--root", str(self.root)], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["contract"]["init_state"], "E")
        self.assertTrue(data["contract"]["agents_md"]["legacy_mode_tag"])
        self.assertIn("LEGACY_AGENTS_SCHEMA", data["directives"])
        self.assertIn(".claude", data["contract"]["other_rule_files"])

    def test_initialized_project_threshold_and_index_drift(self) -> None:
        make_project(self.root)
        write(self.root / "AGENTS.md", "# AGENTS.md\n\n<!-- vibe-buddy:agents-schema 2 -->\n")
        write(self.root / "docs" / "agents" / "init-report.md", "# Init Report\n")
        self.assertEqual(run(["--build"], self.root).returncode, 0)
        # 触发 progress 超 300 行 + 索引漂移
        big_prog = PROGRESS_LOG + "\n" + "\n".join(f"- padding line {i}" for i in range(310))
        write(self.root / "docs" / "agents" / "project-progress.md", big_prog)

        result = run(["--context", "--no-git", "--json", "--root", str(self.root)], self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["docs"]["index_status"], "stale")
        self.assertIn("OVER_THRESHOLD", data["directives"])
        self.assertIn("INDEX_STALE", data["directives"])
        self.assertEqual(data["docs"]["over_threshold"][0]["metric"], "lines")
        self.assertEqual(data["recommendations"][0]["command"], "vibe-sync")

    def test_text_output_and_mutually_exclusive_flags(self) -> None:
        txt = run(["--context", "--no-git", "--root", str(self.root)], self.root)
        self.assertEqual(txt.returncode, 0, txt.stderr)
        self.assertIn("vibe-buddy 上下文探针", txt.stdout)
        self.assertIn("建议下一步", txt.stdout)

        bad1 = run(["--context", "--map", "--root", str(self.root)], self.root)
        self.assertEqual(bad1.returncode, 2)
        bad2 = run(["--context", "DEC-001", "--root", str(self.root)], self.root)
        self.assertEqual(bad2.returncode, 2)
        bad3 = run(["--no-git", "--check", "--root", str(self.root)], self.root)
        self.assertEqual(bad3.returncode, 2)


if __name__ == "__main__":
    unittest.main()
