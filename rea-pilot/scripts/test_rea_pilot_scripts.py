#!/usr/bin/env python3
"""Unit tests for generate_toolset_snapshot.py and audit_skill_refs.py."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
GEN_SCRIPT = HERE / "generate_toolset_snapshot.py"
AUDIT_SCRIPT = HERE / "audit_skill_refs.py"
sys.path.insert(0, str(HERE))

import audit_skill_refs as audit_mod  # noqa: E402
import check_rea_drift as drift_mod  # noqa: E402
import generate_toolset_snapshot as gen_mod  # noqa: E402


def _make_raw_dir(root: Path, version: str = "7.1.0", missing_family: bool = False) -> Path:
    d = root / f"raw-{version}"
    d.mkdir(parents=True, exist_ok=True)
    tools = [
        {
            "name": "alpha_tool",
            "description": "Inspect alpha artifact offline without executing code.",
            "inputSchema": {
                "type": "object",
                "properties": {"target": {"$ref": "#/$defs/Path"}},
                "$defs": {"Path": {"type": "string"}},
            },
        },
        {
            "name": "beta_tool",
            "description": "Sample running process state read-only.",
            "inputSchema": {"type": "object", "properties": {}},
        },
    ]
    families = {"alpha_tool": "artifact"} if missing_family else {"alpha_tool": "artifact", "beta_tool": "native"}
    (d / "mcp-catalog.json").write_text(
        json.dumps(
            {
                "version": 1,
                "tools": tools,
                "toolFamilies": families,
                "prompts": [{"name": "investigate_feature", "description": "Trace a feature."}],
            }
        ),
        encoding="utf-8",
    )
    (d / "package.json").write_text(json.dumps({"version": version}), encoding="utf-8")
    (d / "capabilities.json").write_text(
        json.dumps(
            {
                "capabilities": [
                    {
                        "provider": "p",
                        "groups": [
                            {"operations": ["beta_tool"], "effects": ["launches_process"], "available": True}
                        ],
                    }
                ],
                "server_identity": {
                    "catalog": {
                        "counts": {"mcp_tools": 2, "mcp_prompts": 1, "cli_commands": 2},
                        "digests": {
                            "tools_sha256": "t" * 64,
                            "prompts_sha256": "p" * 64,
                            "combined_sha256": "c" * 64,
                        },
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    (d / "doctor.json").write_text(
        json.dumps(
            {
                "server": {"version": version, "protocol_version": "2025-11-25"},
                "inventory": {
                    "tools": {"expected": 2, "observed": 2},
                    "prompts": {"expected": 1, "observed": 1},
                },
                "identity": {"observed_catalog_digest": "c" * 64},
            }
        ),
        encoding="utf-8",
    )
    (d / "llms.md").write_text(
        "| `rea alpha <path>` | Run alpha |\n| `rea beta <pid>` | Run beta |\n",
        encoding="utf-8",
    )
    return d


class TestGenerateToolsetSnapshot(unittest.TestCase):
    def test_generate_and_check_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            raw = _make_raw_dir(root, "7.1.0")
            out = root / "rea-7.1.0.md"
            p = subprocess.run(
                [sys.executable, str(GEN_SCRIPT), "--raw-dir", str(raw), "--out", str(out), "--format", "json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(p.returncode, 0, p.stderr)
            meta = json.loads(p.stdout)
            self.assertEqual(meta["tools"], 2)
            self.assertEqual(meta["families"], 2)
            self.assertEqual(meta["cli"], 2)
            self.assertEqual(meta["prompts"], 1)

            # Verify check_rea_drift.parse_snapshot parses generated file cleanly
            parsed = drift_mod.parse_snapshot(out)
            self.assertEqual(parsed["version"], "7.1.0")
            self.assertEqual(set(parsed["tools"].keys()), {"alpha_tool", "beta_tool"})
            self.assertEqual(parsed["tools"]["beta_tool"]["effect"], "启动进程")
            self.assertEqual(parsed["declared_cli_count"], 2)

            # --check must pass
            chk = subprocess.run(
                [sys.executable, str(GEN_SCRIPT), "--raw-dir", str(raw), "--out", str(out), "--check"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(chk.returncode, 0, chk.stderr)

    def test_missing_family_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            raw = _make_raw_dir(root, "7.1.0", missing_family=True)
            out = root / "rea-7.1.0.md"
            p = subprocess.run(
                [sys.executable, str(GEN_SCRIPT), "--raw-dir", str(raw), "--out", str(out)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(p.returncode, 2)
            self.assertIn("toolFamilies partition mismatch", p.stderr)


class TestAuditSkillRefs(unittest.TestCase):
    def _build_mini_skill(self, root: Path, *, bad_deprecated: bool = False, bad_version: bool = False, miss_tool: bool = False, stale_path: bool = False) -> tuple[Path, Path]:
        repo = root / "ErgeAIA-skills"
        skill = repo / "rea-pilot"
        (skill / "references" / "toolset").mkdir(parents=True)
        (skill / "references" / "config").mkdir(parents=True)
        (skill / "references" / "specs").mkdir(parents=True)

        # Two snapshots: 1.0.0 (alpha_tool) and 2.0.0 (alpha_tool + beta_tool)
        raw1 = _make_raw_dir(root, "1.0.0")
        raw2 = _make_raw_dir(root, "2.0.0")
        # Remove beta_tool from 1.0.0
        cat1 = json.loads((raw1 / "mcp-catalog.json").read_text(encoding="utf-8"))
        cat1["tools"] = [t for t in cat1["tools"] if t["name"] == "alpha_tool"]
        cat1["toolFamilies"] = {"alpha_tool": "artifact"}
        (raw1 / "mcp-catalog.json").write_text(json.dumps(cat1), encoding="utf-8")
        caps1 = json.loads((raw1 / "capabilities.json").read_text(encoding="utf-8"))
        caps1["server_identity"]["catalog"]["counts"]["mcp_tools"] = 1
        (raw1 / "capabilities.json").write_text(json.dumps(caps1), encoding="utf-8")
        doc1 = json.loads((raw1 / "doctor.json").read_text(encoding="utf-8"))
        doc1["inventory"]["tools"] = {"expected": 1, "observed": 1}
        (raw1 / "doctor.json").write_text(json.dumps(doc1), encoding="utf-8")

        for r, ver in ((raw1, "1.0.0"), (raw2, "2.0.0")):
            inp = gen_mod.collect_inputs(None, r)
            md, _ = gen_mod.build_snapshot(inp)
            (skill / "references" / "toolset" / f"rea-{ver}.md").write_text(md, encoding="utf-8")

        extra_skill = "\n- bad: REA_MCP_INPUT_SCHEMA_PROFILE=full\n" if bad_deprecated else ""
        stale_line = "\nsee references/toolset/rea-1.0.0.md\n" if stale_path else ""
        (skill / "SKILL.md").write_text(
            f'---\nname: rea-pilot\nmetadata:\n  version: "1.1.0"\n---\n{extra_skill}{stale_line}',
            encoding="utf-8",
        )
        (skill / "CHANGELOG.md").write_text("## [Unreleased]\n\n## v1.1.0 (2026-11-16)\n", encoding="utf-8")
        readme_ver = "1.2.0" if bad_version else "1.1.0"
        (skill / "README.md").write_text(f"当前版本：**v{readme_ver}**\n", encoding="utf-8")
        (skill / "test-prompts.json").write_text(json.dumps({"version": "1.1.0", "prompts": []}), encoding="utf-8")
        (repo / "README.md").write_text("| [rea-pilot](rea-pilot/) | desc | ex | v1.1.0 |\n", encoding="utf-8")
        (repo / "README.en.md").write_text("| [rea-pilot](rea-pilot/) | desc | ex | v1.1.0 |\n", encoding="utf-8")

        routing_rows = "| a | `alpha_tool` | W-ROUTE | — |\n"
        if not miss_tool:
            routing_rows += "| b | `beta_tool` | W-ROUTE | — |\n"
        (skill / "references" / "config" / "intent-routing.md").write_text(
            f"## 当前接管的意图（2.0.0 起）\n\n| u | t | w | e |\n| --- | --- | --- | --- |\n{routing_rows}",
            encoding="utf-8",
        )
        return skill, repo

    def test_clean_skill_passes(self):
        with tempfile.TemporaryDirectory() as td:
            skill, repo = self._build_mini_skill(Path(td))
            res = audit_mod.run_audit(skill, repo)
            self.assertTrue(res["ok"], res["findings"])

    def test_catches_all_four_violation_classes(self):
        with tempfile.TemporaryDirectory() as td:
            skill, repo = self._build_mini_skill(
                Path(td), bad_deprecated=True, bad_version=True, miss_tool=True, stale_path=True
            )
            res = audit_mod.run_audit(skill, repo)
            self.assertFalse(res["ok"])
            checks = {f["check"] for f in res["findings"]}
            self.assertIn("deprecated_input_schema_full", checks)
            self.assertIn("stale_snapshot_path", checks)
            self.assertIn("unclassified_new_tool", checks)
            self.assertIn("version_mismatch", checks)


if __name__ == "__main__":
    unittest.main(verbosity=2)
