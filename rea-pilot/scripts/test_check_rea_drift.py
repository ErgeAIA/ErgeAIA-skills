#!/usr/bin/env python3
"""Tests for check_rea_drift.py (Stage 4 hardening).

Run:
    python ErgeAIA-skills/rea-pilot/scripts/test_check_rea_drift.py
Golden integration test (optional, needs the real tarball extracts):
    REA_AUDIT_DIR=D:\\Workspace\\Code\\temp\\rea-audit python scripts/test_check_rea_drift.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "check_rea_drift.py")
FIX = os.path.join(HERE, "fixtures")
sys.path.insert(0, HERE)
import check_rea_drift as m  # noqa: E402


def write_source(d, tools, families, version="1.0.0", cli=None, caps=None, doctor=None):
    os.makedirs(d, exist_ok=True)
    cat = {"version": version, "tools": tools, "toolFamilies": families, "prompts": []}
    with open(os.path.join(d, "mcp-catalog.json"), "w", encoding="utf-8") as f:
        json.dump(cat, f)
    if cli is not None:
        with open(os.path.join(d, "llms.md"), "w", encoding="utf-8") as f:
            for name, desc in cli.items():
                f.write(f"| `{name} <p>` | {desc} |\n")
    if caps is not None:
        with open(os.path.join(d, "capabilities.json"), "w", encoding="utf-8") as f:
            json.dump(caps, f)
    if doctor is not None:
        with open(os.path.join(d, "doctor.json"), "w", encoding="utf-8") as f:
            json.dump(doctor, f)


def tool(name, desc="A tool.", props=None, required=None, out=None):
    return {"name": name, "description": desc,
            "inputSchema": {"type": "object", "properties": props or {}, "required": required or []},
            "outputSchema": out or {"type": "object"}}


def run(base, cand, extra=None):
    cmd = [sys.executable, SCRIPT, "--format", "json", "--base-pkg", base, "--cand-pkg", cand]
    if extra:
        cmd += extra
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    data = json.loads(p.stdout) if p.stdout.strip().startswith("{") else None
    return p.returncode, data, p


class EngineUnit(unittest.TestCase):
    def test_resolve_refs(self):
        schema = {"type": "object",
                  "properties": {"a": {"$ref": "#/$defs/A"}},
                  "$defs": {"A": {"type": "string", "properties": {"x": {"$ref": "#/$defs/B"}}},
                            "B": {"type": "integer"}}}
        r = m.resolve_refs(schema, schema["$defs"])
        self.assertEqual(r["properties"]["a"]["type"], "string")
        self.assertEqual(r["properties"]["a"]["properties"]["x"]["type"], "integer")

    def test_enum_added_additive(self):
        d = m._schema_delta({"properties": {"m": {"type": "string", "enum": ["a"]}}},
                            {"properties": {"m": {"type": "string", "enum": ["a", "b"]}}})
        self.assertEqual(d["enum_added"], ["m"])
        self.assertFalse(m._delta_breaking(d))

    def test_enum_removed_breaking(self):
        d = m._schema_delta({"properties": {"m": {"enum": ["a", "b"]}}},
                            {"properties": {"m": {"enum": ["a"]}}})
        self.assertEqual(d["enum_removed"], ["m"])
        self.assertTrue(m._delta_breaking(d))

    def test_required_and_prop_removed_breaking(self):
        d = m._schema_delta({"required": ["x"], "properties": {"x": {}}},
                            {"required": [], "properties": {}})
        self.assertEqual(d["required_removed"], ["x"])
        self.assertEqual(d["prop_removed"], ["x"])
        self.assertTrue(m._delta_breaking(d))

    def test_prop_added_optional_additive(self):
        d = m._schema_delta({"properties": {}}, {"properties": {"y": {"type": "string"}}})
        self.assertEqual(d["prop_added"], ["y"])
        self.assertFalse(m._delta_breaking(d))

    def test_type_changed_breaking(self):
        d = m._schema_delta({"properties": {"p": {"type": "string"}}},
                            {"properties": {"p": {"type": "integer"}}})
        self.assertEqual(d["type_changed"], ["p"])
        self.assertTrue(m._delta_breaking(d))


class PkgMode(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()

    def paths(self):
        return os.path.join(self.td, "b"), os.path.join(self.td, "c")

    def test_add_remove_and_exit(self):
        b, c = self.paths()
        write_source(b, [tool("a"), tool("b")], {"a": "direct", "b": "native"},
                     version="1", cli={"rea a": "A", "rea b": "B"})
        write_source(c, [tool("a"), tool("c")], {"a": "direct", "c": "native"},
                     version="2", cli={"rea a": "A"})
        code, data, _ = run(b, c)
        self.assertEqual(code, 1)
        self.assertEqual(data["added_tools"], ["c"])
        self.assertEqual(data["removed_tools"], ["b"])
        self.assertEqual(data["added_cli"], [])
        self.assertEqual(data["removed_cli"], ["rea b"])

    def test_no_drift_exit0(self):
        b, c = self.paths()
        write_source(b, [tool("a")], {"a": "direct"})
        write_source(c, [tool("a")], {"a": "direct"})
        code, data, _ = run(b, c)
        self.assertEqual(code, 0)
        self.assertFalse(data["drift"])

    def test_doctor_scope_delta(self):
        b, c = self.paths()
        write_source(b, [tool("a")], {"a": "direct"},
                     doctor={"checks": [{"name": "n", "classification": "healthy"}],
                             "scope_checks": [{"name": "s"}]})
        write_source(c, [tool("a")], {"a": "direct"},
                     doctor={"checks": [{"name": "n", "classification": "healthy"}]})
        _, data, _ = run(b, c)
        self.assertEqual(data["doctor_delta"]["scope_checks"], [True, False])

    def test_family_missing_flags_material(self):
        b, c = self.paths()
        write_source(b, [tool("a")], {"a": "direct"})
        write_source(c, [tool("a")], {})
        _, data, _ = run(b, c)
        self.assertTrue(data["material_drift"])
        self.assertEqual(data["cand"]["family_partition"]["missing_family"], ["a"])

    def test_check_sha_reproducible_and_guard(self):
        b, c = self.paths()
        write_source(b, [tool("a", props={"m": {"type": "string", "enum": ["x"]}})], {"a": "direct"})
        write_source(c, [tool("a", props={"m": {"type": "string", "enum": ["x", "y"]}})], {"a": "direct"})
        _, data, _ = run(b, c)
        sha = data["canonical_sha256"]
        _, data2, _ = run(b, c)
        self.assertEqual(sha, data2["canonical_sha256"])
        code_ok, _, _ = run(b, c, ["--check-sha", sha])
        self.assertEqual(code_ok, 0)
        code_bad, _, _ = run(b, c, ["--check-sha", "0" * 64])
        self.assertEqual(code_bad, 1)

    def test_mini_fixture(self):
        b = os.path.join(FIX, "base")
        c = os.path.join(FIX, "cand")
        code, data, _ = run(b, c)
        self.assertEqual(code, 1)
        self.assertEqual(data["added_tools"], ["gamma"])
        self.assertEqual(data["removed_tools"], [])
        self.assertEqual(data["added_cli"], ["rea gamma"])
        self.assertEqual(data["breaking_schema"], [])
        self.assertEqual(sorted(x["name"] for x in data["schema_changes"]), ["alpha", "beta"])

    def test_golden_real_packages(self):
        root = os.environ.get("REA_AUDIT_DIR")
        if not root or not os.path.isdir(root):
            self.skipTest("set REA_AUDIT_DIR to run the golden integration test")
        b = os.path.join(root, "pkg-6.10.1", "package")
        br = os.path.join(root, "raw", "6.10.1")
        c = os.path.join(root, "pkg-7.0.0", "package")
        cr = os.path.join(root, "raw", "7.0.0")
        if not (os.path.isdir(b) and os.path.isdir(c)):
            self.skipTest("packages not found under REA_AUDIT_DIR")
        cmd = [sys.executable, SCRIPT, "--format", "json",
               "--base-pkg", b, "--base-raw", br, "--cand-pkg", c, "--cand-raw", cr]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 1)
        d = json.loads(p.stdout)
        self.assertEqual(len(d["added_tools"]), 11)
        self.assertEqual(len(d["removed_tools"]), 0)
        self.assertEqual(len(d["added_cli"]), 13)
        self.assertEqual(len(d["removed_cli"]), 0)
        self.assertEqual(len(d["description_changed"]), 81)
        self.assertEqual(len(d["description_material"]), 5)
        self.assertEqual(d["breaking_schema"], [])
        self.assertEqual(d["family_changed"], [])
        self.assertEqual(sum(len(x["prop_added"]) for x in d["schema_changes"]), 83)
        self.assertEqual(len([x for x in d["schema_changes"] if x["enum_added"]]), 9)
        for field in ("required_added", "required_removed", "prop_removed",
                      "type_changed", "enum_removed", "default_changed"):
            self.assertEqual(sum(len(x[field]) for x in d["schema_changes"]), 0, field)
        self.assertEqual(d["doctor_delta"]["scope_checks"], [True, False])
        self.assertEqual(d["cand"]["family_partition"]["family_count"], 19)
        self.assertFalse(d["cand"]["family_partition"]["missing_family"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
