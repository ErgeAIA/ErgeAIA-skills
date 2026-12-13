#!/usr/bin/env python3
"""Unit tests for zuiti/scripts/validate_skill.py (stdlib unittest only)."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = TESTS_DIR.parent
SKILL_DIR = SCRIPTS_DIR.parent
SCRIPT = SCRIPTS_DIR / "validate_skill.py"
sys.path.insert(0, str(SCRIPTS_DIR))

import validate_skill as vs  # noqa: E402


def _make_valid_skill(root: Path) -> Path:
    d = root / "zuiti-demo"
    refs = d / "references"
    refs.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(
        "---\nname: zuiti-demo\ndescription: \"测试。Use when 怼回去。\"\n---\n\n"
        "# zuiti-demo\n\n"
        "> ⚠️ 未过审·发送前请人工核对\n\n"
        "- 不断言任何关于可识别个人的虚假事实。\n"
        "- 风格含 格局·路转粉。\n",
        encoding="utf-8",
    )
    (refs / "forbidden-zones.md").write_text("# 禁区\n", encoding="utf-8")
    (refs / "styles.md").write_text("# 风格\n", encoding="utf-8")
    (refs / "quotes-verified.md").write_text(
        "# 名言\n\n"
        "- [核验] 《论语·为政》：「知之为知之，不知为不知。」 来源：《论语·为政》\n",
        encoding="utf-8",
    )
    (refs / "net-memes-verified.md").write_text(
        "# 热梗\n\n"
        "- [核验] [常青] 「你家住海边吗」— 调侃管太宽。 来源：抖音 2020\n",
        encoding="utf-8",
    )
    return d


class ValidateSkillTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="zuiti-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_real_zuiti_skill_passes(self):
        self.assertEqual(vs.verify(SKILL_DIR), [])

    def test_pure_markdown_without_workflow_markup_passes(self):
        d = _make_valid_skill(self.tmp)
        self.assertNotIn("## @工作流:", (d / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(vs.verify(d), [])

    def test_missing_d10_and_a3_block(self):
        d = _make_valid_skill(self.tmp)
        (d / "SKILL.md").write_text("# zuiti\n\n只有格局。\n", encoding="utf-8")
        msgs = [m for m, _ in vs.verify(d)]
        self.assertTrue(any("D10" in m for m in msgs), msgs)
        self.assertTrue(any("A3" in m for m in msgs), msgs)

    def test_drawer_missing_verified_and_source_block(self):
        d = _make_valid_skill(self.tmp)
        (d / "references" / "quotes-verified.md").write_text(
            "- 《论语》：「既无标记也无引用」\n", encoding="utf-8"
        )
        msgs = [m for m, _ in vs.verify(d)]
        self.assertTrue(any("缺 [核验]" in m for m in msgs), msgs)
        self.assertTrue(any("缺 来源/出处" in m for m in msgs), msgs)

    def test_intra_drawer_duplicate_blocks_but_cross_drawer_allowed(self):
        d = _make_valid_skill(self.tmp)
        # Cross-drawer same quote is allowed
        (d / "references" / "net-memes-verified.md").write_text(
            "- [核验] 「知之为知之，不知为不知。」 来源：测试 2026\n", encoding="utf-8"
        )
        self.assertEqual(vs.verify(d), [])

        # Intra-drawer duplicate must block
        (d / "references" / "quotes-verified.md").write_text(
            "- [核验] 「白马非马」 来源：《公孙龙子》\n"
            "- [核验] 「白马非马！」 来源：《公孙龙子》\n",
            encoding="utf-8",
        )
        msgs = [m for m, _ in vs.verify(d)]
        self.assertTrue(any("抽屉内同文重复" in m for m in msgs), msgs)

    def test_cli_offset_and_output_truncation(self):
        d = _make_valid_skill(self.tmp)
        (d / "SKILL.md").write_text("# empty [TODO]\n", encoding="utf-8")
        env = {**__import__("os").environ, "PYTHONIOENCODING": "utf-8"}
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--skill", str(d), "--offset", "1", "--output", "2"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, check=False,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("[VALIDATE] 显示 2/", proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
