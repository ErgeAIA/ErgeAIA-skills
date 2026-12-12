"""vibe-buddy 历史缺陷与版本号一致性的属性测试（Property-Based Tests）。

覆盖范围（零第三方依赖，固定随机种子可复现）：
1. 换行符不变性（BUG-010 / 9e9bf6b）：LF / CRLF 混用不触发索引漂移，字节数按 LF 规范化。
2. 生成物自引用闭环（c01f99e）：--build 幂等，生成后首次 --check 必通过。
3. 归档分片守恒与重复检测（c01f99e）：活跃 + 归档总数守恒，未移出活跃导致的重键必拦截。
4. 决策默认现行与显式待定分离（34a11b5）：缺状态字段默认 active，排除「待定项」与引号内干扰词。
5. 取代指针双向闭合与局部取代（1d326c2 / 34a11b5）：supersedes 与 superseded_by 对称，局部取代保持 needs-review。
6. 缺陷修复否定措辞判定（c01f99e）：含「未修复/不修/待修」等否定词判 open，否则判 fixed。
7. 归档 200KB 字节闸单调性（1d326c2）：<=200KB 放行，>200KB 必拒收并指名文件。
8. 历史重号双键消歧（c01f99e / C6）：同 ID 不同标题豁免，同 ID 同标题拒收。
9. 只读探针零写入与状态机完备性（v1.15.0 --context）：任意组合下零文件改动且 A–E/skill 路由准确。
10. 全技能版本号多处一致性（check_skill_versions.py）：任意单点版本篡改 100% 检出漂移，--staged 精准过滤。

跑法：
    python -m unittest discover -s scripts/tests -p "test_*.py" -v
"""

from __future__ import annotations

import hashlib
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

VIBE_FIND_SCRIPT = Path(__file__).resolve().parents[1] / "vibe_find.py"
VERSION_CHECK_SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "check_skill_versions.py"


def write_utf8(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def run_vibe_find(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(VIBE_FIND_SCRIPT), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def jsonl_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def snapshot_tree(root: Path) -> dict[str, str]:
    snap: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            snap[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return snap


def seed_minimal_project(root: Path) -> None:
    write_utf8(
        root / "docs/agents/decision-log.md",
        "---\ntype: decision-log\nupdated: 2026-12-12\n---\n\n# Decision Log\n",
    )
    write_utf8(
        root / "docs/agents/debug-log.md",
        "---\ntype: debug-log\nupdated: 2026-12-12\n---\n\n# Debug Log\n",
    )
    write_utf8(
        root / "docs/agents/project-progress.md",
        "---\ntype: project-progress\nupdated: 2026-12-12\n---\n\n# Project Progress\n\n## 当前状态\n\n- **阶段**：基线\n",
    )
    write_utf8(
        root / "docs/agents/agents-changelog.md",
        "---\ntype: agents-changelog\nupdated: 2026-12-12\n---\n\n# Agents Changelog\n",
    )


class HistoricalBugPropertyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.rng = random.Random(20261212)
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        seed_minimal_project(self.root)
        self.addCleanup(self._tmp.cleanup)

    def test_prop_line_endings_never_cause_index_drift(self) -> None:
        """属性 1（BUG-010）：任意混用 LF/CRLF 的文本，--build 后 --check 恒通过且 bytes 口径一致。"""
        for trial in range(12):
            header_lines = [
                "---",
                "type: project-progress-archive",
                "updated: 2026-11-20",
                "---",
                "",
                "# Progress Archive",
                "",
            ]
            chunks: list[bytes] = []
            for line in header_lines:
                sep = b"\r\n" if self.rng.random() < 0.5 else b"\n"
                chunks.append(line.encode("utf-8") + sep)

            n_items = self.rng.randint(2, 8)
            for idx in range(n_items):
                day = 1 + (idx % 28)
                s1 = b"\r\n" if self.rng.random() < 0.5 else b"\n"
                s2 = b"\r\n" if self.rng.random() < 0.5 else b"\n"
                chunks.append(f"- **最后更新**：2026-11-{day:02d} 样本-{trial}-{idx}".encode("utf-8") + s1)
                chunks.append(f"  - **结论**：混用换行符测试-{idx}".encode("utf-8") + s2)

            raw = b"".join(chunks)
            expected_norm_bytes = len(raw.replace(b"\r\n", b"\n"))
            arch = self.root / "docs/agents/archive/progress-2026-11.md"
            arch.parent.mkdir(parents=True, exist_ok=True)
            arch.write_bytes(raw)

            b_res = run_vibe_find(["--build"], self.root)
            self.assertEqual(b_res.returncode, 0, b_res.stderr)
            c_res = run_vibe_find(["--check"], self.root)
            self.assertEqual(c_res.returncode, 0, c_res.stderr)

            rows = jsonl_rows(self.root / "docs/agents/archive/index.jsonl")
            shard = next(
                r for r in rows if r["kind"] == "shard" and r["file"] == "docs/agents/archive/progress-2026-11.md"
            )
            self.assertEqual(shard["bytes"], expected_norm_bytes)
            self.assertEqual(shard["n_entries"], n_items)

    def test_prop_build_idempotency_and_immediate_check(self) -> None:
        """属性 2（c01f99e）：任意随机条目集合下，连续两次 --build 产物逐字节一致且 --check 恒过。"""
        for trial in range(8):
            n_dec = self.rng.randint(1, 10)
            dec_lines = ["---", "type: decision-log", "updated: 2026-12-12", "---", "", "# Decision Log", ""]
            for i in range(1, n_dec + 1):
                dec_lines.extend(
                    [
                        f"## DEC-{i:03d}: 随机决策-{trial}-{i}",
                        f"- **日期**：2026-10-{1 + (i % 28):02d}",
                        f"- **决策**：采用方案 {self.rng.choice(['A', 'B', 'C'])}。",
                        "",
                    ]
                )
            write_utf8(self.root / "docs/agents/decision-log.md", "\n".join(dec_lines))

            self.assertEqual(run_vibe_find(["--build"], self.root).returncode, 0)
            idx_path = self.root / "docs/agents/archive/index.jsonl"
            md_path = self.root / "docs/agents/archive/INDEX.md"
            h1_jsonl = hashlib.sha256(idx_path.read_bytes()).hexdigest()
            h1_md = hashlib.sha256(md_path.read_bytes()).hexdigest()

            self.assertEqual(run_vibe_find(["--build"], self.root).returncode, 0)
            self.assertEqual(h1_jsonl, hashlib.sha256(idx_path.read_bytes()).hexdigest())
            self.assertEqual(h1_md, hashlib.sha256(md_path.read_bytes()).hexdigest())
            self.assertEqual(run_vibe_find(["--check"], self.root).returncode, 0)

    def test_prop_sharding_conservation_and_duplicate_guard(self) -> None:
        """属性 3（c01f99e）：分片切分后总条目数守恒；未从活跃文件移除导致的重键必被拦截。"""
        for trial in range(6):
            total = self.rng.randint(4, 14)
            split = self.rng.randint(1, total - 1)
            blocks = [
                "\n".join(
                    [
                        f"## DEC-{i:03d}: 守恒样本-{trial}-{i}",
                        f"- **日期**：2026-09-{1 + (i % 28):02d}",
                        "- **决策**：保持守恒。",
                    ]
                )
                for i in range(1, total + 1)
            ]
            # 故意制造重复（第 split 条同时留在活跃与归档）→ 必须失败
            dup_active = "---\ntype: decision-log\n---\n\n# Decision Log\n\n" + "\n\n".join(blocks[split - 1 :])
            arch_part = "---\ntype: decision-log-archive\n---\n\n# Archive\n\n" + "\n\n".join(blocks[:split])
            write_utf8(self.root / "docs/agents/decision-log.md", dup_active)
            write_utf8(self.root / "docs/agents/archive/decision-2026.md", arch_part)
            self.assertEqual(run_vibe_find(["--build"], self.root).returncode, 1)

            # 正确移出活跃后再构建 → 总条数严格等于 total
            clean_active = "---\ntype: decision-log\n---\n\n# Decision Log\n\n" + "\n\n".join(blocks[split:])
            write_utf8(self.root / "docs/agents/decision-log.md", clean_active)
            self.assertEqual(run_vibe_find(["--build"], self.root).returncode, 0)
            rows = jsonl_rows(self.root / "docs/agents/archive/index.jsonl")
            dec_rows = [r for r in rows if r["kind"] == "decision"]
            self.assertEqual(len(dec_rows), total)

    def test_prop_decision_default_active_and_explicit_pending_only(self) -> None:
        """属性 4（34a11b5）：无状态字段默认 active（含「待定项」/引号内词）；显式待定词才进 needs-review。"""
        distractors = [
            "待定项统一由 Agent 给出推荐结论。",
            "文档里提到「待定」或“待裁决”仅作术语示例。",
            "按既定口径执行，无需额外改动。",
        ]
        defer_markers = ["待裁决", "待定", "未决", "留待", "悬而未决"]

        lines = ["---", "type: decision-log", "---", "", "# Decision Log", ""]
        expected_status: dict[str, str] = {}
        for i in range(1, 21):
            dec_id = f"DEC-{i:03d}"
            is_deferred = self.rng.random() < 0.4
            if is_deferred:
                marker = self.rng.choice(defer_markers)
                body_line = f"- **决策**：该方案目前{marker}，下轮补充基准后再定。"
                expected_status[dec_id] = "needs-review"
            else:
                body_line = f"- **决策**：{self.rng.choice(distractors)}"
                expected_status[dec_id] = "active"
            lines.extend([f"## {dec_id}: 语义测试-{i}", "- **日期**：2026-11-15", body_line, ""])

        write_utf8(self.root / "docs/agents/decision-log.md", "\n".join(lines))
        self.assertEqual(run_vibe_find(["--build"], self.root).returncode, 0)
        by_id = {
            r["id"]: r["status"]
            for r in jsonl_rows(self.root / "docs/agents/archive/index.jsonl")
            if r["kind"] != "shard"
        }
        for dec_id, exp in expected_status.items():
            self.assertEqual(by_id[dec_id], exp, f"{dec_id} 状态判定偏离预期")

    def test_prop_supersedes_bidirectional_links_and_partial_replacement(self) -> None:
        """属性 5（1d326c2 / 34a11b5）：取代关系双向对称；局部取代保留 needs-review 不误标整条作废。"""
        for trial in range(6):
            partial = self.rng.random() < 0.5
            new_status_label = "局部取代" if partial else "已被取代"
            expected_new_status = "needs-review" if partial else "superseded"
            content = "\n".join(
                [
                    "---",
                    "type: decision-log",
                    "---",
                    "",
                    "# Decision Log",
                    "",
                    f"## DEC-010: 基础约定-{trial}",
                    "- **日期**：2026-10-01",
                    "- **状态**：现行",
                    "- **决策**：原始规则。",
                    "",
                    f"## DEC-011: 修订约定-{trial}",
                    "- **日期**：2026-10-10",
                    f"- **状态**：{new_status_label}",
                    "- **决策**：调整其中部分条款。",
                    "- **取代**：DEC-010",
                    "",
                ]
            )
            write_utf8(self.root / "docs/agents/decision-log.md", content)
            self.assertEqual(run_vibe_find(["--build"], self.root).returncode, 0)
            rows = {r["id"]: r for r in jsonl_rows(self.root / "docs/agents/archive/index.jsonl")}
            self.assertEqual(rows["DEC-011"]["status"], expected_new_status)
            self.assertEqual(rows["DEC-011"]["supersedes"], ["DEC-010"])
            self.assertIn("DEC-011", rows["DEC-010"]["superseded_by"])

            sup_res = run_vibe_find(["--superseded", "--json"], self.root)
            self.assertEqual(sup_res.returncode, 0)
            self.assertEqual([r["id"] for r in json.loads(sup_res.stdout)], ["DEC-010"])

    def test_prop_debug_negative_fix_markers_classify_as_open(self) -> None:
        """属性 6（c01f99e）：无独立状态字段时，含否定修复词必判 open，否则判 fixed。"""
        negatives = ["本轮只记录不修", "暂不修，留待下期", "未修复（缺复现样本）", "尚未修完", "问题未解决"]
        positives = ["已补全路径校验并加回归测试", "改用 LF 规范化字节统计", "修复锚点越界"]

        lines = ["---", "type: debug-log", "---", "", "# Debug Log", ""]
        expected: dict[str, str] = {}
        for i in range(1, 17):
            bug_id = f"BUG-{i:03d}"
            is_open = self.rng.random() < 0.5
            fix_val = self.rng.choice(negatives if is_open else positives)
            expected[bug_id] = "open" if is_open else "fixed"
            lines.extend(
                [
                    f"## {bug_id}: 缺陷样本-{i}",
                    "- **日期**：2026-11-12",
                    "- **现象**：测试现象",
                    "- **根因**：测试根因",
                    f"- **修复**：{fix_val}",
                    "",
                ]
            )
        write_utf8(self.root / "docs/agents/debug-log.md", "\n".join(lines))
        self.assertEqual(run_vibe_find(["--build"], self.root).returncode, 0)
        by_id = {
            r["id"]: r["status"]
            for r in jsonl_rows(self.root / "docs/agents/archive/index.jsonl")
            if r["kind"] != "shard"
        }
        for bug_id, exp in expected.items():
            self.assertEqual(by_id[bug_id], exp)

    def test_prop_archive_200kb_byte_gate_boundary(self) -> None:
        """属性 7（1d326c2）：单份归档规范化字节数 <=200KB 放行，>200KB 必拒收。"""
        limit = 200 * 1024
        arch = self.root / "docs/agents/archive/progress-2026-10.md"
        prefix = "---\ntype: project-progress-archive\n---\n\n# Archive\n\n- **最后更新**：2026-10-05 边界样本\n  - 说明："

        # 1) 刚好 == limit（用 CRLF 结尾验证按 LF 规范化口径计算为 204800 bytes，应放行）
        pad_exact = limit - len(prefix.encode("utf-8")) - 1
        text_exact = prefix + ("a" * pad_exact) + "\r\n"
        arch.parent.mkdir(parents=True, exist_ok=True)
        arch.write_bytes(text_exact.encode("utf-8"))
        self.assertEqual(run_vibe_find(["--build"], self.root).returncode, 0)

        # 2) 超出 limit 即使仅多出 1 字节（204801 bytes），也必须被拒收
        for extra in (1, 17, 1024):
            text_over = prefix + ("b" * (pad_exact + extra)) + "\n"
            arch.write_bytes(text_over.encode("utf-8"))
            res = run_vibe_find(["--build"], self.root)
            self.assertEqual(res.returncode, 1)
            self.assertIn("progress-2026-10.md", res.stderr)

    def test_prop_duplicate_id_disambiguation_invariant(self) -> None:
        """属性 8（C6）：同 ID 不同标题合法豁免，同 ID 同标题必报错。"""
        for trial in range(5):
            distinct_doc = "\n".join(
                [
                    "---",
                    "type: decision-log",
                    "---",
                    "",
                    "# Decision Log",
                    "",
                    f"## DEC-022: 历史重号甲-{trial}",
                    "- **日期**：2026-10-18",
                    "- **决策**：保留甲。",
                    "",
                    f"## DEC-022: 历史重号乙-{trial}",
                    "- **日期**：2026-10-18",
                    "- **决策**：保留乙。",
                    "",
                ]
            )
            write_utf8(self.root / "docs/agents/decision-log.md", distinct_doc)
            self.assertEqual(run_vibe_find(["--build"], self.root).returncode, 0)
            self.assertEqual(run_vibe_find(["--check"], self.root).returncode, 0)

            identical_doc = distinct_doc.replace(f"历史重号乙-{trial}", f"历史重号甲-{trial}")
            write_utf8(self.root / "docs/agents/decision-log.md", identical_doc)
            self.assertEqual(run_vibe_find(["--build"], self.root).returncode, 1)

    def test_prop_context_probe_is_strictly_read_only_across_states(self) -> None:
        """属性 9（v1.15.0 --context）：任意仓库形态组合下，--context 零文件改动且路由准确。"""
        for has_agents in (False, True):
            for has_claude in (False, True):
                for has_claude_dir in (False, True):
                    for is_skill in (False, True):
                        with tempfile.TemporaryDirectory() as td:
                            p = Path(td)
                            if has_agents:
                                write_utf8(p / "AGENTS.md", "# AGENTS.md\n\n<!-- vibe-buddy:agents-schema 2 -->\n")
                            if has_claude:
                                write_utf8(p / "CLAUDE.md", "# CLAUDE.md\n")
                            if has_claude_dir:
                                write_utf8(p / ".claude/rules.md", "rule\n")
                            if is_skill:
                                write_utf8(p / "SKILL.md", "---\nname: sample-skill\n---\n")

                            before = snapshot_tree(p)
                            res = run_vibe_find(["--context", "--no-git", "--json", "--root", str(p)], p)
                            self.assertEqual(res.returncode, 0, res.stderr)
                            after = snapshot_tree(p)
                            self.assertEqual(before, after, "--context 探针产生了文件写入副作用")

                            data = json.loads(res.stdout)
                            if is_skill:
                                self.assertEqual(data["target_type"], "skill")
                                self.assertEqual(data["recommendations"][0]["command"], "skill-workshop")
                            else:
                                self.assertEqual(data["target_type"], "dev")
                                state = data["contract"]["init_state"]
                                if has_agents and has_claude:
                                    self.assertEqual(state, "D")
                                elif (not has_agents) and has_claude:
                                    self.assertEqual(state, "C")
                                elif has_agents and has_claude_dir:
                                    self.assertEqual(state, "E")
                                elif has_agents:
                                    self.assertEqual(state, "B")
                                else:
                                    self.assertEqual(state, "A")


@unittest.skipUnless(VERSION_CHECK_SCRIPT.is_file(), "未找到仓库级 check_skill_versions.py")
class VersionConsistencyPropertyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.rng = random.Random(20261212)
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _run_ver_check(self, args: list[str]) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(VERSION_CHECK_SCRIPT), "--root", str(self.repo), *args],
            cwd=str(self.repo),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def _build_skill_fixture(self, skill_versions: dict[str, str]) -> dict[str, list[str]]:
        """构造多技能仓库，返回每个技能写入的来源文件列表。"""
        root_zh = ["# Skills", "", "| 技能 | 说明 | 入口 | 版本 |", "| --- | --- | --- | --- |"]
        root_en = ["# Skills", "", "| Skill | Desc | Entry | Version |", "| --- | --- | --- | --- |"]
        sources_by_skill: dict[str, list[str]] = {}

        for name, ver in skill_versions.items():
            skill_dir = self.repo / name
            if skill_dir.exists():
                for stale in skill_dir.iterdir():
                    if stale.is_file():
                        stale.unlink()
            files: list[str] = []
            # 1. SKILL.md
            write_utf8(
                self.repo / name / "SKILL.md",
                f'---\nname: {name}\ndescription: "demo"\nmetadata:\n  version: "{ver}"\n---\n# {name}\n',
            )
            files.append(f"{name}/SKILL.md")

            # 2. CHANGELOG.md（随机带或不带 v 前缀与 [Unreleased] 置顶区块）
            prefix = "v" if self.rng.random() < 0.5 else ""
            unrel = "## [Unreleased]\n\n- 暂未发布条目\n\n" if self.rng.random() < 0.5 else ""
            write_utf8(
                self.repo / name / "CHANGELOG.md",
                f"# {name} Changelog\n\n{unrel}## {prefix}{ver} (2026-12-12)\n\n- 变更说明\n",
            )
            files.append(f"{name}/CHANGELOG.md")

            # 3. 可选 CHANGELOG.en.md
            if self.rng.random() < 0.6:
                write_utf8(
                    self.repo / name / "CHANGELOG.en.md",
                    f"# {name} Changelog\n\n## {prefix}{ver} (2026-12-12)\n\n- Changes\n",
                )
                files.append(f"{name}/CHANGELOG.en.md")

            # 4. 可选技能自身 README.md / README.en.md
            if self.rng.random() < 0.6:
                write_utf8(
                    self.repo / name / "README.md",
                    f"# {name}\n\n当前版本：**v{ver}**\n",
                )
                files.append(f"{name}/README.md")
            if self.rng.random() < 0.5:
                write_utf8(
                    self.repo / name / "README.en.md",
                    f"# {name}\n\nCurrent version: **v{ver}**\n",
                )
                files.append(f"{name}/README.en.md")

            root_zh.append(f"| [{name}]({name}/) | 说明 | `{name}` | v{ver} |")
            root_en.append(f"| [{name}]({name}/) | Desc | `{name}` | v{ver} |")
            files.extend(["README.md", "README.en.md"])
            sources_by_skill[name] = files

        write_utf8(self.repo / "README.md", "\n".join(root_zh) + "\n")
        write_utf8(self.repo / "README.en.md", "\n".join(root_en) + "\n")
        return sources_by_skill

    def test_prop_any_single_version_mutation_is_detected(self) -> None:
        """属性 10a：多技能仓库中，任意一个技能的任意一处版本来源被篡改，检查器必报 DRIFT（exit 1）。"""
        candidate_versions = ["0.1.0", "0.4.0", "1.2.0", "1.15.0", "2.8.0", "3.0.0-rc.1"]
        for trial in range(8):
            chosen = self.rng.sample(candidate_versions, k=3)
            skill_map = {
                "alpha-skill": chosen[0],
                "beta-skill": chosen[1],
                "gamma-skill": chosen[2],
            }
            sources_by_skill = self._build_skill_fixture(skill_map)

            # 基线：全部对齐时必须返回 0
            ok_res = self._run_ver_check(["--json"])
            self.assertEqual(ok_res.returncode, 0, ok_res.stderr)
            self.assertEqual(json.loads(ok_res.stdout)["failed_count"], 0)

            # 随机挑选一个技能与其中任意一处来源篡改版本号
            target_skill = self.rng.choice(list(skill_map.keys()))
            orig_ver = skill_map[target_skill]
            wrong_ver = next(v for v in candidate_versions if v != orig_ver)
            target_rel = self.rng.choice(sources_by_skill[target_skill])
            target_path = self.repo / target_rel
            old_text = target_path.read_text(encoding="utf-8")

            if target_rel in ("README.md", "README.en.md"):
                new_lines = [
                    line.replace(f"v{orig_ver}", f"v{wrong_ver}") if f"[{target_skill}]" in line else line
                    for line in old_text.splitlines()
                ]
                write_utf8(target_path, "\n".join(new_lines) + "\n")
            else:
                write_utf8(target_path, old_text.replace(orig_ver, wrong_ver, 1))

            drift_res = self._run_ver_check(["--json"])
            self.assertEqual(drift_res.returncode, 1, f"trial={trial} 未检出 {target_rel} 漂移")
            payload = json.loads(drift_res.stdout)
            self.assertEqual(payload["failed_count"], 1)
            failed_skill = next(r["skill"] for r in payload["results"] if not r["ok"])
            self.assertEqual(failed_skill, target_skill)

    def test_prop_staged_mode_only_checks_touched_skills(self) -> None:
        """属性 10b：--staged 仅检查暂存区触及的技能；无关技能的未暂存漂移不阻塞当前提交。"""
        subprocess.run(["git", "init"], cwd=self.repo, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.repo, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.repo, check=True)

        self._build_skill_fixture({"clean-skill": "1.0.0", "dirty-skill": "2.0.0"})
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=self.repo, capture_output=True, check=True)

        # 制造 dirty-skill 工作区漂移（未暂存）
        write_utf8(
            self.repo / "dirty-skill/SKILL.md",
            '---\nname: dirty-skill\ndescription: "demo"\nmetadata:\n  version: "9.9.9"\n---\n',
        )
        # 仅暂存 clean-skill 的正常内容改动
        write_utf8(self.repo / "clean-skill/notes.md", "normal change\n")
        subprocess.run(["git", "add", "clean-skill/notes.md"], cwd=self.repo, check=True)

        staged_ok = self._run_ver_check(["--staged"])
        self.assertEqual(staged_ok.returncode, 0, staged_ok.stderr)

        # 一旦把 dirty-skill 暂存，必须立刻拦截
        subprocess.run(["git", "add", "dirty-skill/SKILL.md"], cwd=self.repo, check=True)
        staged_fail = self._run_ver_check(["--staged"])
        self.assertEqual(staged_fail.returncode, 1)
        self.assertIn("dirty-skill", staged_fail.stderr)


if __name__ == "__main__":
    unittest.main()
