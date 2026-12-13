# -*- coding: utf-8 -*-
"""skill-workshop 自身回归测试（unittest，零第三方依赖）。

运行（在 skill-workshop/ 下）：
  python -m unittest discover -s scripts/tests -t .
  python scripts/tests/test_validator.py

存在理由：v2.2.0 及更早的 validator 用词法统计（意图词表、触发词计数、引号词数量）
代理 description 的语义质量，实测出现两类反向结果——裸词表被判合规高分、自然中文描述
被判硬错误（证据见 CHANGELOG v2.3.0）。本文件锁住修正后的契约：
**CLI 只判结构，语义质量归评审/优化模式**。
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
SKILL_DIR = TESTS_DIR.parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
CLI = SCRIPTS_DIR / "skill_cli.py"
sys.path.insert(0, str(SCRIPTS_DIR))

from _impl.quick_validate import (  # noqa: E402
    validate_description_format,
    validate_description_symbols,
)

# 推荐句式：What 在前的两段式（做什么 + Use when 何时用；v2.8.0 起为标准模型），无引号关键词
DESC_A = ("提供规范的 Git 工作流指导，并在可能改写历史或删除数据的危险操作前要求确认。"
          "Use when 用户需要提交代码、管理分支或处理 Git 操作。")
# 裸词表：格式合法但语义质量低，validator 不得因词多给出任何「更好」的判定
DESC_B = "Git commit branch merge push pull rebase PR review audit check validate"
# 自然中文、且刻意不含旧词表里的意图动词（提取/评审/校验/create/review…）
DESC_C = ("当用户把写好的 Markdown 贴过来、要一份能直接粘进微信公众号编辑器的排版结果时，"
          "负责把源文转成带主题样式的编辑器 HTML。")


def write_skill(root: Path, name: str, description: str, *, body: str = "# 占位\n",
                changelog: bool = True, raw_description_line: str | None = None) -> Path:
    """造一个最小可校验技能目录（结构合规，只让 description 成为变量）。"""
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    desc_line = raw_description_line if raw_description_line is not None else f'description: "{description}"'
    (d / "SKILL.md").write_text(
        "---\n"
        f"name: {name}\n"
        f"{desc_line}\n"
        "metadata:\n"
        '  author: t\n'
        '  version: "1.0.0"\n'
        "---\n\n"
        f"# {name}\n\n{body}\n",
        encoding="utf-8",
    )
    if changelog:
        (d / "CHANGELOG.md").write_text(
            "# 版本历史\n\n## [1.0.0] - 2026-01-01\n\n- 初始版本。\n", encoding="utf-8")
    return d


def run_cli(command: str, target: Path) -> subprocess.CompletedProcess:
    # 子进程默认继承控制台编码（Windows 常为 cp936），中文 finding 会变成乱码，
    # 那时 assertNotIn 类断言会「因为读不到而通过」——固定 UTF-8 才有意义。
    env = {**__import__("os").environ, "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(
        [sys.executable, str(CLI), command, str(target)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, check=False)


class DescriptionStructureContract(unittest.TestCase):
    """CLI 只判结构：A / B / C 三者结构判定必须一致，且不再输出任何计数。"""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="sw-test-"))
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_three_styles_are_structurally_equal(self):
        results = {}
        for tag, desc in (("a", DESC_A), ("b", DESC_B), ("c", DESC_C)):
            skill = write_skill(self.root, f"demo-{tag}", desc)
            proc = run_cli("validate", skill)
            blob = proc.stdout + proc.stderr
            desc_lines = [ln for ln in blob.splitlines() if "description" in ln.lower()
                          or "Description" in ln]
            results[tag] = (proc.returncode, desc_lines)
        for tag, (rc, lines) in results.items():
            self.assertEqual(rc, 0, f"{tag} 结构校验应通过：{lines}")
            self.assertEqual([l for l in lines if "symbol" in l or "format" in l], [],
                             f"{tag} 不该出现 description 报错：{lines}")

    def test_no_lexical_counters_anywhere(self):
        skill = write_skill(self.root, "demo-count", DESC_B)
        blob = (run_cli("validate", skill).stdout + run_cli("validate", skill).stderr)
        for banned in ("个触发词", "核心意图关键词", "引号内触发词", "疑似裸词表"):
            self.assertNotIn(banned, blob, f"词法计数判据必须已废除，但仍出现：{banned}")

    def test_intent_keyword_table_is_gone(self):
        import _impl.quick_validate as qv
        for removed in ("INTENT_KEYWORDS",):
            self.assertFalse(hasattr(qv, removed), f"{removed} 应已删除")

    def test_placeholder_and_multiline_are_errors(self):
        for desc, needle in (
            (DESC_A + " {{TODO_TARGET}}", "占位符"),
            ("待补 TODO 再写", "占位符"),
        ):
            ok, msg, sev = validate_description_format({"description": desc})
            self.assertFalse(ok, desc)
            self.assertEqual(sev, "error")
            self.assertIn(needle, msg)

    def test_block_scalar_multiline_is_error(self):
        ok, msg, _sev = validate_description_format({"description": "第一行\n第二行"})
        self.assertFalse(ok)
        self.assertIn("单行", msg)

    def test_overlong_is_error(self):
        ok, msg, _sev = validate_description_format({"description": "字" * 1025})
        self.assertFalse(ok)
        self.assertIn("1024", msg)

    def test_missing_or_non_string(self):
        self.assertFalse(validate_description_format({})[0])
        self.assertFalse(validate_description_format({"description": ["a"]})[0])


class InitSkeletonTwoPartContract(unittest.TestCase):
    """v2.8.0：init 骨架必须示范两段式 description——frontmatter 不得出现 Not for，
    正文「何时使用」节的 Not for 行必须保留（边界的归宿）。

    背景：v2.6.0 把正文口径改成两段式，但 init 骨架 TODO 仍示范三段式
    （「…触发。Not for: 通用文件管理」），新技能照骨架填写继续写三段，
    miti v1.0.0 的 description 即此残留的受害者。锁死骨架防回退。
    """

    def setUp(self):
        from _impl.init_skill import SKILL_TEMPLATE
        parts = SKILL_TEMPLATE.split("---", 2)
        self.frontmatter = parts[1]
        self.body = parts[2]
        self.desc_lines = [ln for ln in self.frontmatter.splitlines()
                           if ln.strip().startswith("description:")]

    def test_frontmatter_description_has_no_not_for(self):
        self.assertEqual(len(self.desc_lines), 1, self.frontmatter)
        self.assertNotIn("Not for", self.desc_lines[0],
                         f"frontmatter description 不得示范 Not for：{self.desc_lines[0]}")

    def test_frontmatter_description_demonstrates_use_when(self):
        self.assertEqual(len(self.desc_lines), 1, self.frontmatter)
        self.assertIn("Use when", self.desc_lines[0],
                      f"骨架 description 须示范两段式 Use when：{self.desc_lines[0]}")

    def test_body_keeps_not_for_section(self):
        self.assertIn("Not for:", self.body, "正文「何时使用」节须保留 Not for 行（边界归宿）")


class CliNeverCrashesAndStillReports(unittest.TestCase):
    """反例必须被「报告」而不是把 CLI 打崩；同时证明中文 finding 确实可读回（正向对照）。"""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="sw-crash-"))
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_unquoted_description_with_colon_reports_instead_of_traceback(self):
        # 未加引号 + 含 `: ` → YAML 解析失败（v2.3.0 前 main() 解包 2 元组直接 ValueError）
        d = write_skill(self.root, "demo-unquoted", "", raw_description_line="description: 当用户要提交代码时给指导，Not for: 通用审查。")
        proc = run_cli("validate", d)
        blob = proc.stdout + proc.stderr
        self.assertNotIn("Traceback", blob, blob[:400])
        self.assertNotIn("ValueError", blob, blob[:400])
        self.assertEqual(proc.returncode, 1, blob[:400])
        self.assertIn("双引号", blob, f"应给出可执行的修复建议：{blob[:400]}")

    def test_positive_control_chinese_findings_are_decodable(self):
        # 若这条断言失败，说明上面所有 assertNotIn 都在拿乱码比较（形同虚设）
        d = write_skill(self.root, "demo-backslash", "路径 C:\\\\tmp 下的技能。")
        blob = run_cli("validate", d).stdout + run_cli("validate", d).stderr
        self.assertIn("反斜杠", blob, blob[:400])

    def test_overlong_description_still_reports_symbol_problem(self):
        long_desc = "字" * 1030
        d = write_skill(self.root, "demo-overlong", "",
                        raw_description_line=f"description: {long_desc}")
        proc = run_cli("validate", d)
        blob = proc.stdout + proc.stderr
        self.assertIn("too long", blob)
        self.assertIn("双引号", blob, "超长时不得连带跳过其余结构检查")


class SymbolSeverityContract(unittest.TestCase):
    """YAML 真实风险留 HARD；纯风格符号降为 advisory。"""

    def test_hard_only_for_parse_risk(self):
        problems, advisories = validate_description_symbols(
            'description: 处理 A/B 与 C: 边界')
        self.assertTrue(any("双引号" in p for p in problems), problems)
        self.assertFalse(any("斜杠" in p for p in problems), problems)
        self.assertFalse(any("冒号" in p for p in problems), problems)
        self.assertEqual(advisories, [], "未加引号时风格项不该叠加报错，双引号问题优先")

    def test_backslash_is_hard(self):
        problems, _adv = validate_description_symbols('description: "路径 C:\\\\tmp 与 A/B"')
        self.assertTrue(any("反斜杠" in p for p in problems), problems)

    def test_slash_and_halfwidth_colon_are_advisory(self):
        problems, advisories = validate_description_symbols(
            'description: "当用户要处理 GitHub Actions: 部署或 A/B 实验时给出指导。"')
        self.assertEqual(problems, [], f"斜杠与半角冒号不得再判硬错：{problems}")
        self.assertTrue(any("斜杠" in a for a in advisories), advisories)
        self.assertTrue(any("半角冒号" in a for a in advisories), advisories)

    def test_not_for_colon_is_exempt(self):
        problems, advisories = validate_description_symbols(
            'description: "当用户要提交代码时给出指导。Not for: 通用代码审查。"')
        self.assertEqual(problems, [])
        self.assertFalse(any("半角冒号" in a for a in advisories), advisories)


class SpecOrderIsAdvisory(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="sw-spec-"))
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_wrong_field_order_does_not_block(self):
        d = write_skill(self.root, "demo-order", DESC_A)
        text = (d / "SKILL.md").read_text(encoding="utf-8")
        # 把 metadata 提到 description 之前，制造顺序不一致
        reordered = text.replace('description: "' + DESC_A + '"\n', "", 1)
        reordered = reordered.replace("name: demo-order\n",
                                      'name: demo-order\nmetadata:\n  author: t\n  version: "1.0.0"\n', 1)
        reordered = reordered.replace("metadata:\n  author: t\n  version: \"1.0.0\"\n---",
                                      'description: "' + DESC_A + '"\n---', 1)
        (d / "SKILL.md").write_text(reordered, encoding="utf-8")
        proc = run_cli("spec", d)
        self.assertEqual(proc.returncode, 0, f"顺序不应阻塞：{proc.stderr}")
        self.assertIn("顺序", proc.stderr)

    def test_angle_bracket_stays_hard_but_is_labeled_convention(self):
        d = write_skill(self.root, "demo-angle", "当用户要 <插件> 时提供指导。")
        proc = run_cli("spec", d)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("本仓约定", proc.stderr)

    def test_missing_frontmatter_field_blocks(self):
        d = write_skill(self.root, "demo-noname", DESC_A)
        (d / "SKILL.md").write_text(
            "---\n" + f'description: "{DESC_A}"\n' + "---\n\n# demo-noname\n", encoding="utf-8")
        self.assertEqual(run_cli("spec", d).returncode, 1)


class MetadataTypeContract(unittest.TestCase):
    """官方契约：metadata 是 string→string map（裸 true/1/null 违规）；无 PyYAML 时亦须阻断。"""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="sw-meta-"))
        self.addCleanup(shutil.rmtree, self.root, True)

    def _mk(self, name: str, meta_extra: str) -> Path:
        skill = self.root / name
        skill.mkdir()
        (skill / "SKILL.md").write_text(
            f"---\nname: {name}\n"
            'description: "当用户要提交代码时给指导。"\n'
            "metadata:\n  author: t\n  version: \"1.0.0\"\n"
            f"{meta_extra}"
            f"---\n\n# {name}\n",
            encoding="utf-8",
        )
        (skill / "CHANGELOG.md").write_text(
            "# 版本历史\n\n## [1.0.0] - 2026-01-01\n\n- 初始版本。\n", encoding="utf-8"
        )
        return skill

    def test_bare_non_string_metadata_values_always_block(self):
        for tag, line in (
            ("bool", "  flag: true\n"),
            ("int", "  retries: 3\n"),
            ("null", "  empty: null\n"),
        ):
            with self.subTest(kind=tag):
                skill = self._mk(f"demo-{tag}", line)
                proc = run_cli("validate", skill)
                blob = proc.stdout + proc.stderr
                self.assertEqual(proc.returncode, 1, f"裸 {tag} 应阻断：{blob}")
                self.assertIn("must be a string", blob)

    def test_quoted_metadata_values_pass(self):
        skill = self._mk("demo-quoted", '  flag: "true"\n  retries: "3"\n')
        proc = run_cli("validate", skill)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


ARCHETYPES = {
    "simple-only-skillmd": {"files": ["SKILL.md"], "desc": DESC_A},
    "single-responsibility": {"files": ["SKILL.md", "references/x.md"], "desc": DESC_C},
    "multi-responsibility": {"files": ["SKILL.md", "references/x.md", "references/y.md"],
                             "desc": DESC_B},
    "script-heavy": {"files": ["SKILL.md", "scripts/run.py"], "desc": DESC_A},
    "reference-heavy": {"files": ["SKILL.md"] + [f"references/r{i}.md" for i in range(6)],
                        "desc": DESC_C},
    "very-short-desc": {"files": ["SKILL.md"], "desc": "当用户要提交代码时给出 Git 指导。"},
    "long-but-good": {"files": ["SKILL.md"], "desc": DESC_A + " " + DESC_C},
    "keyword-stuffed-poor": {"files": ["SKILL.md"],
                             "desc": "review audit check inspect validate verify assess "
                                     "evaluate examine vet test 评审 审计 校验 检查 评测"},
    "sparse-but-good": {"files": ["SKILL.md", "CHANGELOG.md"], "desc": DESC_C},
}


class ArchetypesNeverPenalisedForMissingAssets(unittest.TestCase):
    """缺 assets / scripts / eval / Gotchas 不是缺陷；结构合规就应通过。"""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="sw-arch-"))
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_all_archetypes_pass_structure(self):
        for name, cfg in ARCHETYPES.items():
            with self.subTest(archetype=name):
                d = write_skill(self.root, name, cfg["desc"])
                for rel in cfg["files"]:
                    if rel in ("SKILL.md", "CHANGELOG.md"):
                        continue
                    p = d / rel
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text("---\n" f"trigger-when: 需要时\nname: {p.stem}\n"
                                 "description: 占位\n---\n\n# 占位\n"
                                 if rel.endswith(".md") else "print('ok')\n", encoding="utf-8")
                proc = run_cli("validate", d)
                blob = proc.stdout + proc.stderr
                for banned in ("缺少 scripts", "必须有 eval", "缺 Gotchas", "建议增加示例",
                               "触发词", "核心意图关键词"):
                    self.assertNotIn(banned, blob, f"{name} 因缺资产或被词法计数评判：{banned}")
                self.assertEqual(proc.returncode, 0, f"{name} 结构应通过：{blob}")


class TopLevelInvocationFlag(unittest.TestCase):
    """harness 扩展字段：顶层 disable-model-invocation 须被接受，真正未知的顶层字段仍报 warning。"""

    def _mk(self, extra: str) -> Path:
        root = Path(tempfile.mkdtemp(prefix="sw-inv-"))
        self.addCleanup(shutil.rmtree, root, True)
        d = root / "demo-inv"
        d.mkdir()
        (d / "SKILL.md").write_text(
            "---\nname: demo-inv\n"
            'description: "当用户要把母稿转成视频口播稿时，产出可直接朗读的文案。"\n'
            f"{extra}"
            'metadata:\n  author: t\n  version: "1.0.0"\n---\n\n# demo-inv\n',
            encoding="utf-8",
        )
        (d / "CHANGELOG.md").write_text(
            "# 版本历史\n\n## [1.0.0] - 2026-01-01\n\n- 初始版本。\n", encoding="utf-8")
        return d

    def test_top_level_flag_is_accepted(self):
        """顶层 disable-model-invocation 须被接受，不得报 Unexpected key。"""
        proc = run_cli("validate", self._mk("disable-model-invocation: true\n"))
        blob = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, blob)
        self.assertNotIn("Unexpected top-level", blob, blob)

    def test_unknown_top_level_key_still_warns(self):
        """放宽不得过头：真正未知的顶层字段仍须报 warning。"""
        proc = run_cli("validate", self._mk("foo: bar\n"))
        blob = proc.stdout + proc.stderr
        self.assertIn("Unexpected top-level", blob, blob)


class SpecCheckHyphenKeyAndNoiseContract(unittest.TestCase):
    """回归锁死：spec 必须识别带连字符的顶层字段；合规技能 validate 不得吐常驻噪音警告。"""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="sw-hyphen-"))
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_spec_blocks_unknown_hyphenated_top_level_key(self):
        d = self.root / "demo-bad-key"
        d.mkdir()
        (d / "SKILL.md").write_text(
            "---\nname: demo-bad-key\n"
            f'description: "{DESC_A}"\n'
            "foo-bar: 123\n"
            "---\n\n# demo-bad-key\n",
            encoding="utf-8",
        )
        proc = run_cli("spec", d)
        self.assertEqual(proc.returncode, 1, f"非法连字符键 foo-bar 必须阻断：{proc.stdout}{proc.stderr}")
        self.assertIn("foo-bar", proc.stderr)

    def test_spec_accepts_allowed_hyphenated_keys(self):
        d = self.root / "demo-good-key"
        d.mkdir()
        (d / "SKILL.md").write_text(
            "---\nname: demo-good-key\n"
            f'description: "{DESC_A}"\n'
            "disable-model-invocation: true\n"
            'allowed-tools: "Read"\n'
            "---\n\n# demo-good-key\n",
            encoding="utf-8",
        )
        proc = run_cli("spec", d)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("未知顶层属性", proc.stderr)

    def test_clean_skill_has_zero_noise_warnings(self):
        d = write_skill(self.root, "demo-clean", DESC_A)
        proc = run_cli("validate", d)
        blob = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, blob)
        self.assertNotIn("Semantic markup classification", blob, blob)
        self.assertNotIn("PyYAML 不可用", blob, blob)
        self.assertNotIn("passed with warnings", blob, blob)


class HygieneProjectWarningsContract(unittest.TestCase):
    """v2.9.1：五项高信噪比卫生巡检（均以 project warning 报告，不破坏官方 spec 退出码）。"""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="sw-hygiene-"))
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_machine_local_path_warns_and_generic_paths_exempt(self):
        d_bad = write_skill(self.root, "demo-local-bad", DESC_A,
                            body="读取 `D:\\Workspace\\Code\\Secret` 获取数据。\n")
        proc = run_cli("validate", d_bad)
        blob = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, blob)
        self.assertIn("Hardcoded machine-local path", blob, blob)

        d_ok = write_skill(self.root, "demo-local-ok", DESC_A,
                           body="系统字体在 `C:\\Windows\\Fonts`，示例 `/Users/username/project`。\n")
        proc_ok = run_cli("validate", d_ok)
        self.assertNotIn("Hardcoded machine-local path", proc_ok.stdout + proc_ok.stderr)

    def test_retired_v1_markup_in_skill_warns_but_code_fence_exempt(self):
        d_bad = write_skill(self.root, "demo-v1-bad", DESC_A,
                            body="## @工作流: 主流程\n\n### @步骤1: 开始\n- @动作: 执行\n")
        proc = run_cli("validate", d_bad)
        blob = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, blob)
        self.assertIn("Retired v1", blob, blob)

        d_ok = write_skill(self.root, "demo-v1-ok", DESC_A,
                           body="```markdown\n## @工作流: 仅示例\n```\n")
        proc_ok = run_cli("validate", d_ok)
        self.assertNotIn("Retired v1", proc_ok.stdout + proc_ok.stderr)

    def test_reference_standalone_version_warns_but_toolset_exempt(self):
        d = write_skill(self.root, "demo-ref-ver", DESC_A)
        (d / "references" / "toolset").mkdir(parents=True)
        (d / "references" / "guide.md").write_text(
            "---\nname: guide\nversion: 1.0.0\ntrigger-when: 需要时\n---\n# Guide\n",
            encoding="utf-8",
        )
        (d / "references" / "toolset" / "app-2.0.0.md").write_text(
            "---\nname: app-2.0.0\nversion: 2.0.0\ntrigger-when: 查工具时\n---\n# Toolset\n",
            encoding="utf-8",
        )
        proc = run_cli("validate", d)
        blob = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, blob)
        self.assertIn("references/guide.md", blob, blob)
        self.assertNotIn("app-2.0.0.md", blob, blob)

    def test_posix_env_prefix_in_code_block_warns(self):
        d = write_skill(self.root, "demo-posix", DESC_A,
                        body="```bash\nPYTHONIOENCODING=utf-8 python scripts/run.py\n```\n")
        (d / "scripts").mkdir()
        (d / "scripts" / "run.py").write_text("print('ok')\n", encoding="utf-8")
        proc = run_cli("validate", d)
        blob = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, blob)
        self.assertIn("POSIX inline env-var", blob, blob)

    def test_cross_file_broken_asset_path_in_references_warns(self):
        d = write_skill(self.root, "demo-cross", DESC_A)
        (d / "references").mkdir()
        (d / "references" / "a.md").write_text(
            "---\nname: a\ntrigger-when: 需要时\n---\n"
            "详见 `references/missing.md` 与 `references/a.md`。\n",
            encoding="utf-8",
        )
        proc = run_cli("validate", d)
        blob = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, blob)
        self.assertIn("Broken cross-file referenced asset", blob, blob)
        self.assertIn("references/missing.md", blob, blob)


if __name__ == "__main__":
    unittest.main(verbosity=2)
