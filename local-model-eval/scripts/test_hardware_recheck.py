#!/usr/bin/env python3
"""Unit tests for local-model-eval hardware fit & manual recheck (stdlib unittest)."""

from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

import hardware  # noqa: E402
import recheck  # noqa: E402


def _model(name: str = "Demo-14B", weight_q4: float = 8.5, attention: str = "standard") -> dict:
    return {
        "name": name,
        "params_b": 14,
        "layers": 48,
        "kv_heads": 8,
        "head_dim": 128,
        "kv_bytes": 2,
        "attention": attention,
        "weights": {"Q4_K_M": weight_q4},
    }


class HardwareMatrixTests(unittest.TestCase):
    def test_state_gpu_when_fits_vram_budget(self):
        hw = {
            "gpu": {"available": True, "name": {"value": "RTX 5080"}, "vram_free_mib": {"value": 16384}},
            "ram": {"available_gib": {"value": 24.0}},
        }
        mat = hardware.compute_matrix(hw, [_model(weight_q4=8.5)], [4096], ["Q4_K_M"])
        r = mat["rows"][0]
        self.assertEqual(r["state"], hardware.STATE_GPU)

    def test_state_offload_when_gpu_plus_ram_fits(self):
        hw = {
            "gpu": {"available": True, "name": {"value": "RTX 4060"}, "vram_free_mib": {"value": 8192}},
            "ram": {"available_gib": {"value": 10.0}},  # gpu_budget=7.2, ram_budget=9.0 => 16.2
        }
        # weight=8.5, kv@32k=6.0, runtime=0.68 => total=15.18 <= 16.2, > 7.2
        mat = hardware.compute_matrix(hw, [_model(weight_q4=8.5)], [32768], ["Q4_K_M"])
        r = mat["rows"][0]
        self.assertEqual(r["state"], hardware.STATE_OFFLOAD)
        self.assertNotIn("≤ 9.00", r["detail"])

    def test_weight_fits_ram_but_total_exceeds_combined_budget_is_state_no(self):
        # Regression for Bug 1: weight (8.5) <= ram_budget (9.0), but total (15.18) > gpu(2.0)+ram(9.0)=11.0
        hw = {
            "gpu": {"available": True, "name": {"value": "GTX 1650"}, "vram_free_mib": {"value": 2275}},
            "ram": {"available_gib": {"value": 10.0}},
        }
        mat = hardware.compute_matrix(hw, [_model(weight_q4=8.5)], [32768], ["Q4_K_M"])
        r = mat["rows"][0]
        self.assertEqual(r["state"], hardware.STATE_NO)

    def test_no_gpu_fits_ram_is_state_cpu_not_offload(self):
        # Regression for Bug 3: vram=0 / available=False must never be labeled STATE_OFFLOAD
        hw = {
            "gpu": {"available": False, "name": {"value": "None"}, "vram_free_mib": {"value": 0}},
            "ram": {"available_gib": {"value": 24.0}},
        }
        mat = hardware.compute_matrix(hw, [_model(weight_q4=8.5)], [4096], ["Q4_K_M"])
        r = mat["rows"][0]
        self.assertEqual(r["state"], hardware.STATE_CPU)

    def test_non_standard_attention_is_unknown(self):
        hw = {
            "gpu": {"available": True, "name": {"value": "RTX 5080"}, "vram_free_mib": {"value": 16384}},
            "ram": {"available_gib": {"value": 24.0}},
        }
        mat = hardware.compute_matrix(hw, [_model(attention="mla")], [8192], ["Q4_K_M"])
        self.assertEqual(mat["rows"][0]["state"], hardware.STATE_UNKNOWN)

    def test_pick_conclusion_never_recommends_state_no(self):
        # Regression for Bug 2: when all candidates fail, first must not recommend a STATE_NO row
        hw = {
            "gpu": {"available": True, "name": {"value": "GTX 1650"}, "vram_free_mib": {"value": 3072}},
            "ram": {"available_gib": {"value": 4.0}},
        }
        mat = hardware.compute_matrix(hw, [_model(weight_q4=8.5)], [4096, 32768], ["Q4_K_M"])
        self.assertTrue(all(r["state"] == hardware.STATE_NO for r in mat["rows"]))
        conc = hardware.pick_conclusion(mat, hw)
        self.assertIn("暂无可运行档位", conc["first"])
        self.assertNotIn("Demo-14B", conc["first"])
        self.assertEqual(conc["second"], "无备选")

    def test_eval_cli_hardware_supports_custom_and_empty_brand(self):
        tmp = Path(tempfile.mkdtemp(prefix="lme-hw-test-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        hw_path = tmp / "hw.json"
        models_path = tmp / "models.json"
        out_default = tmp / "default.html"
        out_empty = tmp / "empty.html"
        hw_path.write_text(json.dumps({
            "gpu": {"available": True, "name": {"value": "RTX 5080"}, "vram_free_mib": {"value": 16384}},
            "ram": {"available_gib": {"value": 24.0}},
        }), encoding="utf-8")
        models_path.write_text(json.dumps({"models": [_model()]}), encoding="utf-8")

        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        p1 = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "eval.py"), "hardware",
             "--hardware", str(hw_path), "--models", str(models_path),
             "--contexts", "4096", "--quants", "Q4_K_M", "--out", str(out_default)],
            capture_output=True, text=True, encoding="utf-8", env=env, check=False,
        )
        self.assertEqual(p1.returncode, 0, p1.stderr)
        self.assertIn(hardware.DEFAULT_BRAND, out_default.read_text(encoding="utf-8"))

        p2 = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "eval.py"), "hardware",
             "--hardware", str(hw_path), "--models", str(models_path),
             "--contexts", "4096", "--quants", "Q4_K_M", "--out", str(out_empty), "--brand", ""],
            capture_output=True, text=True, encoding="utf-8", env=env, check=False,
        )
        self.assertEqual(p2.returncode, 0, p2.stderr)
        html_empty = out_empty.read_text(encoding="utf-8")
        self.assertNotIn(hardware.DEFAULT_BRAND, html_empty)
        self.assertNotIn('<meta name="author"', html_empty)


class RecheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="lme-recheck-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_export_and_agree_grades_trusted_and_degraded(self):
        run_dir = self.tmp / "run"
        run_dir.mkdir()
        raws, scores = [], []
        for idx in range(4):
            tid = f"math-{idx+1:02d}"
            raws.append({"id": tid, "dim": "math", "prompt": f"q{idx}", "content": f"a{idx}"})
            scores.append({"id": tid, "dim": "math", "score": 1.0 if idx < 2 else 0.0, "reason": "ok"})
        for idx in range(4):
            tid = f"tool-{idx+1:02d}"
            raws.append({"id": tid, "dim": "tools", "prompt": f"tq{idx}", "content": f"ta{idx}"})
            scores.append({"id": tid, "dim": "tools", "score": 1.0 if idx < 2 else 0.0, "reason": "ok"})

        (run_dir / "raw.jsonl").write_text("\n".join(json.dumps(x) for x in raws), encoding="utf-8")
        (run_dir / "scores.jsonl").write_text("\n".join(json.dumps(x) for x in scores), encoding="utf-8")

        csv_path = self.tmp / "recheck.csv"
        recheck.export(str(run_dir), str(csv_path), per_dim=4, seed=42)
        with csv_path.open(encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 8)

        # Fill manual labels: math 100% agreement, tools 50% agreement (kappa=0.0 => degraded)
        for row in rows:
            auto = 1 if float(row["auto_score"]) >= 1.0 else 0
            if row["dim"] == "math":
                row["manual_pass_0or1"] = str(auto)
            else:
                row["manual_pass_0or1"] = "1"
        with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

        res = recheck.agree(str(csv_path))
        self.assertEqual(res["by_dim"]["math"]["grade"], "可信")
        self.assertEqual(res["by_dim"]["tools"]["grade"], "降级为参考")
        self.assertEqual(len(res["mismatch_rows"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
