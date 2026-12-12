#!/usr/bin/env python3
"""Check REA tool/CLI/anchor drift between a baseline snapshot and the installed package.

Read-only. No network, no writes.
Exit codes: 0 = no drift, 1 = drift found, 2 = error.
"""
from __future__ import annotations
import argparse, json, re, shutil, subprocess, sys, hashlib
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path

EFFECT_LABELS = {
    "launches_process": "启动进程",
    "may_show_ui": "可能弹窗",
    "may_access_network": "可能联网",
    "may_write_filesystem": "可能写盘",
}

_RE_MCP_SEC = re.compile(r"## MCP 工具（(\d+)）(.*?)(?=\n## CLI 命令)", re.S)
_RE_CLI_SEC = re.compile(r"## CLI 命令（(\d+)）(.*?)(?=\n## 官方 prompt)", re.S)
_RE_MCP_ROW = re.compile(r"\|\s*`([^`]+)`\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|")
_RE_CLI_ROW = re.compile(r"\|\s*`rea\s+([^`]+)`\s*\|\s*(.*?)\s*\|\s*$")
_RE_NORM = re.compile(r"[^a-z0-9]+")


def run(cmd: str) -> str:
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"command failed ({p.returncode}): {cmd}\n{p.stderr.strip()[:400]}")
    return p.stdout


def resolve_package_root(package_root: str | None) -> Path:
    """Resolve rea-agents root with shutil.which fast-path before falling back to npm root -g."""
    if package_root:
        return Path(package_root)
    rea_bin = shutil.which("rea")
    if rea_bin:
        cand = Path(rea_bin).resolve().parent / "node_modules" / "rea-agents"
        if (cand / "dist" / "mcp-catalog.json").exists():
            return cand
    return Path(run("npm root -g").strip().splitlines()[-1]) / "rea-agents"


def _run_rea(argv: list[str], package_root: Path) -> str:
    """Invoke rea CLI directly via node + rea.mjs (avoids shell wrapper overhead)."""
    node_bin = shutil.which("node")
    rea_mjs = package_root / "scripts" / "rea.mjs"
    if node_bin and rea_mjs.exists():
        p = subprocess.run([node_bin, str(rea_mjs), *argv], capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise RuntimeError(f"command failed ({p.returncode}): rea {' '.join(argv)}\n{p.stderr.strip()[:400]}")
        return p.stdout
    return run("rea " + " ".join(argv))


def _count_refs(node) -> int:
    """Count '$ref' occurrences without serializing the schema to JSON."""
    if isinstance(node, dict):
        return (1 if "$ref" in node else 0) + sum(_count_refs(v) for v in node.values())
    if isinstance(node, list):
        return sum(_count_refs(x) for x in node)
    return 0


def parse_snapshot(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    mcp = _RE_MCP_SEC.search(text)
    cli = _RE_CLI_SEC.search(text)
    if not mcp or not cli:
        raise ValueError("snapshot missing MCP/CLI sections")

    tools: dict[str, dict[str, str]] = {}
    for line in mcp.group(2).splitlines():
        mm = _RE_MCP_ROW.match(line)
        if mm:
            tools[mm.group(1)] = {"description": mm.group(2), "effect": mm.group(3).strip()}

    cmds: dict[str, str] = {}
    for line in cli.group(2).splitlines():
        mm = _RE_CLI_ROW.match(line)
        if mm:
            cmds["rea " + mm.group(1).split()[0]] = mm.group(2)

    def anchor(label: str) -> str | None:
        mm = re.search(r"\|\s*" + re.escape(label) + r"\s*\|\s*([^|]+?)\s*\|", text)
        return mm.group(1).strip() if mm else None

    def digest(label: str) -> str | None:
        mm = re.search(r"\|\s*" + re.escape(label) + r"\s*\|\s*`([^`]+)`", text)
        return mm.group(1) if mm else None

    return {
        "version": anchor("REA CLI 版本"),
        "tools": tools,
        "cli": cmds,
        "declared_tool_count": int(mcp.group(1)),
        "declared_cli_count": int(cli.group(1)),
        "digest": digest("目录摘要"),
        "tools_digest": digest("工具目录摘要"),
    }


def parse_live(package_root: Path) -> dict:
    cat = json.loads((package_root / "dist" / "mcp-catalog.json").read_text(encoding="utf-8"))
    with ThreadPoolExecutor(max_workers=3) as ex:
        f_caps = ex.submit(_run_rea, ["capabilities", "--format", "json"], package_root)
        f_llms = ex.submit(_run_rea, ["--llms"], package_root)
        f_doc = ex.submit(_run_rea, ["mcp", "doctor", "--json"], package_root)
        caps = json.loads(f_caps.result())
        llms = f_llms.result()
        doc = json.loads(f_doc.result())

    raw_eff: dict[str, set[str]] = {}
    unavail_code: dict[str, str] = {}
    for provider in caps.get("capabilities", []):
        for group in provider.get("groups", []):
            effs = group.get("effects", [])
            is_avail = group.get("available", True)
            code = str(group.get("availability_code") or "unavailable")
            for op in group.get("operations", []):
                raw_eff.setdefault(op, set()).update(effs)
                if not is_avail and op not in unavail_code:
                    unavail_code[op] = code

    tools: dict[str, dict[str, str]] = {}
    for tool in cat["tools"]:
        name = tool["name"]
        effects = sorted(EFFECT_LABELS[e] for e in raw_eff.get(name, ()) if e in EFFECT_LABELS)
        effect_text = ", ".join(effects) if effects else "—"
        if name in unavail_code:
            effect_text += "；不可用：" + unavail_code[name]
        tools[name] = {
            "description": " ".join(tool.get("description", "").split()),
            "effect": effect_text,
        }

    cli: dict[str, str] = {}
    for line in llms.splitlines():
        mm = _RE_CLI_ROW.match(line)
        if mm:
            cli["rea " + mm.group(1).split()[0]] = mm.group(2).strip()

    pkg = json.loads((package_root / "package.json").read_text(encoding="utf-8"))
    identity = doc.get("identity", {})
    catalog = caps.get("server_identity", {}).get("catalog", {})
    return {
        "version": pkg.get("version"),
        "tools": tools,
        "cli": cli,
        "doctor_tools": doc.get("inventory", {}).get("tools", {}),
        "digest": identity.get("observed_catalog_digest"),
        "tools_digest": catalog.get("digests", {}).get("tools_sha256"),
        "counts": catalog.get("counts", {}),
    }


def norm(text: str) -> str:
    return _RE_NORM.sub(" ", text.lower()).strip()


# ---------------------------------------------------------------------------
# PKG mode: package-vs-package, schema-aware, offline & deterministic.
# Compares input contracts (required/enum/default/type) as the caller-facing
# schema. Output schemas are transport-only: 7.0.0 moved body to
# compactOutputSchemas and did NOT preserve 6.10.1 resolved shape (220/263 top
# level property sets differ), so output structure is recorded but never diffed
# to avoid false breaking positives. resolve_refs() is provided for the
# snapshot generator (Stage 5) and future output-aware tooling.
# ---------------------------------------------------------------------------

def resolve_refs(node, defs):
    """Deep-resolve local ``#/$defs/<key>`` references (draft 2020-12 transport)."""
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith("#/$defs/"):
            target = defs.get(ref[len("#/$defs/"):])
            if target is not None:
                resolved = resolve_refs(target, defs)
                extra = {k: v for k, v in node.items() if k != "$ref"}
                if extra and isinstance(resolved, dict):
                    merged = dict(resolved)
                    merged.update(resolve_refs(extra, defs))
                    return merged
                return resolved
            return node
        return {k: resolve_refs(v, defs) for k, v in node.items()}
    if isinstance(node, list):
        return [resolve_refs(x, defs) for x in node]
    return node


def _input_contract(schema):
    schema = schema or {}
    props = schema.get("properties") or {}
    out = {}
    for name, p in props.items():
        p = p or {}
        enum = p.get("enum")
        out[name] = {
            "type": p.get("type"),
            "enum": sorted(str(x) for x in enum) if enum else None,
            "default": p.get("default"),
        }
    return {"required": sorted(schema.get("required") or []), "properties": out}


def _schema_delta(old_schema, new_schema):
    o = _input_contract(old_schema)
    nw = _input_contract(new_schema)
    po, pn = o["properties"], nw["properties"]
    delta = {
        "required_added": sorted(set(nw["required"]) - set(o["required"])),
        "required_removed": sorted(set(o["required"]) - set(nw["required"])),
        "prop_added": sorted(set(pn) - set(po)),
        "prop_removed": sorted(set(po) - set(pn)),
        "type_changed": [],
        "enum_added": [],
        "enum_removed": [],
        "default_changed": [],
    }
    for k in sorted(set(po) & set(pn)):
        a, b = po[k], pn[k]
        if a["type"] != b["type"]:
            delta["type_changed"].append(k)
        ea, eb = set(a["enum"] or ()), set(b["enum"] or ())
        if eb - ea:
            delta["enum_added"].append(k)
        if ea - eb:
            delta["enum_removed"].append(k)
        if a["default"] != b["default"]:
            delta["default_changed"].append(k)
    return delta


def _delta_breaking(delta) -> bool:
    return bool(delta["required_added"] or delta["prop_removed"]
                or delta["type_changed"] or delta["enum_removed"])


def _delta_nonempty(delta) -> bool:
    return any(delta.values())


def _find_named(base: Path, names):
    for n in names:
        p = Path(base) / n
        if p.exists():
            return p
    for n in names:
        p = Path(base) / "dist" / n
        if p.exists():
            return p
    return None


def _load_source(pkg_dir, raw_dir) -> dict:
    pkg = Path(pkg_dir)
    raw = Path(raw_dir) if raw_dir else pkg
    cat_path = _find_named(pkg, ["mcp-catalog.json", "catalog.json"])
    if not cat_path:
        raise FileNotFoundError(f"no mcp-catalog.json under {pkg}")
    cat = json.loads(cat_path.read_text(encoding="utf-8"))
    families = cat.get("toolFamilies") or {}

    effects: dict[str, set] = {}
    counts: dict = {}
    digests: dict = {}
    caps_path = _find_named(raw, ["capabilities.json"])
    if caps_path:
        caps = json.loads(caps_path.read_text(encoding="utf-8"))
        for prov in caps.get("capabilities", []):
            for g in prov.get("groups", []):
                for op in g.get("operations", []):
                    effects.setdefault(op, set()).update(g.get("effects", []) or [])
        cc = caps.get("server_identity", {}).get("catalog", {})
        counts = cc.get("counts", {}) or {}
        digests = cc.get("digests", {}) or {}

    doctor: dict = {}
    doc_path = _find_named(raw, ["doctor.json"])
    if doc_path:
        doc = json.loads(doc_path.read_text(encoding="utf-8"))
        checks = doc.get("checks") or []
        doctor = {
            "has_scope_checks": doc.get("scope_checks") is not None,
            "scope_check_count": len(doc.get("scope_checks") or []),
            "check_count": len(checks),
            "classes": sorted({c.get("classification") for c in checks if c.get("classification")}),
        }

    cli: dict = {}
    llms_path = _find_named(raw, ["llms.md"])
    if llms_path:
        for line in llms_path.read_text(encoding="utf-8").splitlines():
            mm = re.match(r"\|\s*`rea\s+([^`]+)`\s*\|\s*(.*?)\s*\|\s*$", line)
            if mm:
                cli["rea " + mm.group(1).split()[0]] = mm.group(2).strip()

    tools: dict = {}
    for t in cat.get("tools") or []:
        name = t.get("name")
        out = t.get("outputSchema") or {}
        tools[name] = {
            "description": " ".join((t.get("description") or "").split()),
            "inputSchema": t.get("inputSchema") or {},
            "family": families.get(name),
            "effect": sorted(effects.get(name, set())),
            "output_refs": _count_refs(out),
        }

    if not counts:
        counts = {"mcp_tools": len(tools),
                  "mcp_prompts": len(cat.get("prompts") or []),
                  "cli_commands": len(cli)}
    return {
        "version": cat.get("version"),
        "tools": tools,
        "families": families,
        "cli": cli,
        "counts": counts,
        "digests": digests,
        "doctor": doctor,
        "has_compact_output": "compactOutputSchemas" in cat,
    }


def _family_partition(snapshot) -> dict:
    names = set(snapshot["tools"])
    fams = snapshot["families"]
    return {
        "missing_family": sorted(n for n in names if n not in fams),
        "extra_family": sorted(n for n in fams if n not in names),
        "family_count": len(set(fams.values())),
    }


def _canonical_sha256(data) -> str:
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).replace("\r\n", "\n")
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def run_pkg_mode(args) -> int:
    if not (args.base_pkg and args.cand_pkg):
        print("ERROR: PKG mode requires both --base-pkg and --cand-pkg", file=sys.stderr)
        return 2
    try:
        base = _load_source(args.base_pkg, args.base_raw)
        cand = _load_source(args.cand_pkg, args.cand_raw)
        bt, ct = base["tools"], cand["tools"]

        added = sorted(set(ct) - set(bt))
        removed = sorted(set(bt) - set(ct))
        common = sorted(set(bt) & set(ct))
        added_cli = sorted(set(cand["cli"]) - set(base["cli"]))
        removed_cli = sorted(set(base["cli"]) - set(cand["cli"]))

        desc_changed = []
        for k in common:
            if bt[k]["description"] != ct[k]["description"]:
                ratio = round(SequenceMatcher(
                    None, norm(bt[k]["description"])[:180],
                    norm(ct[k]["description"])[:180]).ratio(), 2)
                desc_changed.append({"name": k, "similarity": ratio, "material": ratio < 0.60})

        effect_changed = [k for k in common if bt[k]["effect"] != ct[k]["effect"]]

        schema_changes = []
        for k in common:
            d = _schema_delta(bt[k]["inputSchema"], ct[k]["inputSchema"])
            if _delta_nonempty(d):
                d = dict(d)
                d["name"] = k
                d["breaking"] = _delta_breaking(d)
                schema_changes.append(d)
        breaking_schema = [d["name"] for d in schema_changes if d["breaking"]]
        additive_schema = [d["name"] for d in schema_changes if not d["breaking"]]

        fam_changed = sorted(k for k in common if bt[k]["family"] != ct[k]["family"])
        base_part, cand_part = _family_partition(base), _family_partition(cand)

        doctor_delta = {}
        if base["doctor"] and cand["doctor"]:
            doctor_delta = {
                "scope_checks": [base["doctor"]["has_scope_checks"], cand["doctor"]["has_scope_checks"]],
                "check_count": [base["doctor"]["check_count"], cand["doctor"]["check_count"]],
                "classes_added": sorted(set(cand["doctor"]["classes"]) - set(base["doctor"]["classes"])),
                "classes_removed": sorted(set(base["doctor"]["classes"]) - set(cand["doctor"]["classes"])),
            }

        digests_changed = {k: base["digests"].get(k) != cand["digests"].get(k)
                           for k in ("tools_sha256", "prompts_sha256", "combined_sha256")}

        material = bool(added or removed or added_cli or removed_cli or breaking_schema
                        or fam_changed or any(digests_changed.values())
                        or base_part["missing_family"] or cand_part["missing_family"]
                        or cand_part["extra_family"] or any(d["material"] for d in desc_changed))
        drift = bool(material or desc_changed or effect_changed or additive_schema or doctor_delta)

        data = {
            "mode": "pkg",
            "base": {"version": base["version"], "counts": base["counts"],
                     "family_partition": base_part, "has_compact_output": base["has_compact_output"]},
            "cand": {"version": cand["version"], "counts": cand["counts"],
                     "family_partition": cand_part, "has_compact_output": cand["has_compact_output"]},
            "added_tools": added,
            "removed_tools": removed,
            "added_cli": added_cli,
            "removed_cli": removed_cli,
            "description_changed": desc_changed,
            "description_material": [d["name"] for d in desc_changed if d["material"]],
            "effect_changed": effect_changed,
            "schema_changes": schema_changes,
            "breaking_schema": breaking_schema,
            "family_changed": fam_changed,
            "doctor_delta": doctor_delta,
            "digests_changed": digests_changed,
            "material_drift": material,
            "drift": drift,
        }
        data["canonical_sha256"] = _canonical_sha256(data)

        if args.format == "json":
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(f"REA drift [PKG]: {'DRIFT' if drift else 'NO DRIFT'} | "
                  f"base={base['version']} cand={cand['version']}")
            print(f"MCP +{len(added)}/-{len(removed)} | CLI +{len(added_cli)}/-{len(removed_cli)} | "
                  f"desc={len(desc_changed)} (material {len(data['description_material'])}) | "
                  f"schema_breaking={len(breaking_schema)} additive={len(additive_schema)} | "
                  f"family_changed={len(fam_changed)} | material={'yes' if material else 'no'}")
            print(f"canonical_sha256={data['canonical_sha256']}")

        if args.emit_sha:
            print(data["canonical_sha256"], file=sys.stderr)
        if args.check_sha:
            ok = data["canonical_sha256"] == args.check_sha
            print(f"CHECK {'OK' if ok else 'MISMATCH'} expected={args.check_sha} "
                  f"actual={data['canonical_sha256']}",
                  file=sys.stderr)
            return 0 if ok else 1
        return 1 if drift else 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Check REA tool/CLI/anchor drift against a baseline toolset snapshot (read-only).")
    ap.add_argument("--base",
                    help="baseline toolset markdown, e.g. references/toolset/rea-6.8.0.md (MD mode)")
    ap.add_argument("--package-root",
                    help="installed rea-agents root; default from npm root -g")
    ap.add_argument("--base-pkg", dest="base_pkg",
                    help="PKG mode: baseline package dir containing dist/mcp-catalog.json")
    ap.add_argument("--cand-pkg", dest="cand_pkg",
                    help="PKG mode: candidate package dir containing dist/mcp-catalog.json")
    ap.add_argument("--base-raw", dest="base_raw",
                    help="PKG mode: dir with capabilities.json/doctor.json/llms.md for baseline")
    ap.add_argument("--cand-raw", dest="cand_raw",
                    help="PKG mode: dir with capabilities.json/doctor.json/llms.md for candidate")
    ap.add_argument("--emit-sha", action="store_true",
                    help="print canonical sha256 of the result for --check pinning")
    ap.add_argument("--check-sha", dest="check_sha",
                    help="compare canonical sha256 against this value (exit 1 on mismatch)")
    ap.add_argument("--format", choices=["json", "md"], default="md",
                    help="output format (default: md)")
    ap.add_argument("--offset", type=int, default=0,
                    help="skip first N delta rows in md output")
    ap.add_argument("--limit", type=int, default=100,
                    help="max delta rows in md output (0 = all)")
    args = ap.parse_args()

    if args.base_pkg or args.cand_pkg:
        return run_pkg_mode(args)
    if not args.base:
        print("ERROR: --base is required in MD mode (or pass --base-pkg/--cand-pkg)",
              file=sys.stderr)
        return 2

    try:
        base = parse_snapshot(Path(args.base))
        root = resolve_package_root(args.package_root)
        live = parse_live(root)

        added_tools = sorted(set(live["tools"]) - set(base["tools"]))
        removed_tools = sorted(set(base["tools"]) - set(live["tools"]))
        added_cli = sorted(set(live["cli"]) - set(base["cli"]))
        removed_cli = sorted(set(base["cli"]) - set(live["cli"]))

        renamed = []
        for old in removed_tools:
            pairs = sorted(
                ((SequenceMatcher(None, norm(base["tools"][old]["description"])[:180],
                                  norm(live["tools"][new]["description"])[:180]).ratio(), new)
                 for new in added_tools), reverse=True)
            if pairs and pairs[0][0] >= 0.55:
                renamed.append({"from": old, "to": pairs[0][1],
                                "similarity": round(pairs[0][0], 2)})

        desc_changed = []
        for name in sorted(set(base["tools"]) & set(live["tools"])):
            a = norm(base["tools"][name]["description"])[:100]
            b = norm(live["tools"][name]["description"])[:100]
            if a != b:
                desc_changed.append({
                    "name": name,
                    "similarity": round(SequenceMatcher(None, a, b).ratio(), 2),
                })

        effect_changed = []
        for name in sorted(set(base["tools"]) & set(live["tools"])):
            before = base["tools"][name]["effect"]
            after = live["tools"][name]["effect"]
            if after and before != after:
                effect_changed.append({"name": name, "from": before, "to": after})

        digest_changed = {
            "catalog": base["digest"] != live["digest"],
            "tools": base["tools_digest"] != live["tools_digest"],
        }
        material = bool(added_tools or removed_tools or added_cli or removed_cli
                        or renamed or effect_changed or any(digest_changed.values())
                        or any(x["similarity"] < 0.60 for x in desc_changed))
        drift = material or bool(desc_changed)

        data = {
            "base": {"path": args.base, "version": base["version"],
                     "tools": base["declared_tool_count"], "cli": base["declared_cli_count"]},
            "live": {"version": live["version"], "tools": len(live["tools"]),
                     "cli": len(live["cli"]), "counts": live["counts"]},
            "added_tools": [{"name": n, "description": live["tools"][n]["description"],
                             "effect": live["tools"][n]["effect"]} for n in added_tools],
            "removed_tools": removed_tools,
            "rename_candidates": renamed,
            "description_changed": desc_changed,
            "effect_changed": effect_changed,
            "added_cli": added_cli,
            "removed_cli": removed_cli,
            "digest_changed": digest_changed,
            "material_drift": material,
            "drift": drift,
        }

        data["canonical_sha256"] = _canonical_sha256(data)
        if args.emit_sha:
            print(data["canonical_sha256"], file=sys.stderr)
        if args.check_sha:
            ok = data["canonical_sha256"] == args.check_sha
            print(f"CHECK {'OK' if ok else 'MISMATCH'} expected={args.check_sha} "
                  f"actual={data['canonical_sha256']}",
                  file=sys.stderr)
            if not ok:
                return 1
        if args.format == "json":
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(f"REA drift: {'DRIFT' if drift else 'NO DRIFT'} | "
                  f"base={base['version']} live={live['version']}")
            print(f"MCP +{len(added_tools)}/-{len(removed_tools)} | "
                  f"CLI +{len(added_cli)}/-{len(removed_cli)} | "
                  f"rename={len(renamed)} | description={len(desc_changed)} | "
                  f"effect={len(effect_changed)} | material={'yes' if material else 'no'}")
            rows = []
            rows += [("ADDED_TOOL", x["name"], x["description"][:160]) for x in data["added_tools"]]
            rows += [("REMOVED_TOOL", n, "") for n in removed_tools]
            rows += [("RENAME?", x["from"] + " -> " + x["to"], str(x["similarity"]))
                     for x in renamed]
            rows += [("DESC", x["name"], str(x["similarity"])) for x in desc_changed]
            rows += [("EFFECT", x["name"], x["from"] + " -> " + x["to"])
                     for x in effect_changed]
            rows += [("ADDED_CLI", n, "") for n in added_cli]
            rows += [("REMOVED_CLI", n, "") for n in removed_cli]
            end = None if args.limit == 0 else args.offset + args.limit
            for kind, name, detail in rows[args.offset:end]:
                print(f"- {kind}: {name}" + (f" :: {detail}" if detail else ""))
            if material:
                print("Intent review required: for each ADDED_TOOL, decide (a) what it does, "
                      "(b) which user intent triggers it, (c) whether rea-pilot should route/call it.")
        return 1 if drift else 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
