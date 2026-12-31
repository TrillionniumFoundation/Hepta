"""Generate current-source native Worker capsule recipes and explicit input plans.

The result is authoring data, never an installation or release qualification.
Use --admit-materials to require complete, physically captured source/product
inputs before any output directory is created.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import stat
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.hia_native_worker_capsule_roles import KINDS
from tools.hia_native_worker_recipe import (
    admit_recipe, generate_recipe, member_relation, parse_member_plan,
    recipe_requirements, relative_name,
)

CONTEXT_SCHEMA = "hepta.hia.current-native-worker-recipe-context.v1"
MATERIAL_SCHEMA = "hepta.hia.current-native-worker-recipe-materials.v1"
REPORT_SCHEMA = "hepta.hia.current-native-worker-recipe-generation.v1"
PHYSICAL = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
            "st_size", "st_mtime_ns", "st_ctime_ns")
CORE_DECLARATIONS = (
    "hepta/hia_core_lowering_selection.py",
    "hepta/hia_native_helpers.py",
    "hepta/hia_native_continuation_selection.py",
    "tools/build_hia_json_preflight.py",
    "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json",
)


def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate input field: " + key)
        result[key] = value
    return result


def json_bytes(raw):
    return json.loads(raw, object_pairs_hook=object_pairs)


def stamp(value):
    return {name: getattr(value, name) for name in PHYSICAL}


def digest(value, width=64):
    return (type(value) is str and len(value) == width
            and all(c in "0123456789abcdef" for c in value))


class Capture:
    def __init__(self):
        self.held = {}
        self.directories = {}

    def read(self, path, *, maximum=64 << 20):
        path = Path(path)
        if not path.is_absolute() or path.resolve(strict=True) != path:
            raise ValueError("canonical absolute input required")
        for parent in reversed(path.parents):
            before = parent.lstat()
            if not stat.S_ISDIR(before.st_mode):
                raise ValueError("input ancestor is not a directory")
            fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
            try:
                now = stamp(os.fstat(fd))
                if now != stamp(parent.lstat()) or now != stamp(before):
                    raise ValueError("input ancestor changed during open")
            finally:
                os.close(fd)
            identity = {k: now[k] for k in ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid")}
            old = self.directories.setdefault(str(parent), identity)
            if old != identity:
                raise ValueError("input ancestor changed during capture")
        before = path.lstat()
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or not 0 <= before.st_size <= maximum):
            raise ValueError("bounded single-link regular input required")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            original = stamp(before)
            if stamp(os.fstat(fd)) != original:
                raise ValueError("input changed while opening")
            chunks, size = [], 0
            while True:
                chunk = os.read(fd, 1 << 20)
                if not chunk:
                    break
                size += len(chunk)
                if size > maximum:
                    raise ValueError("input exceeded its bounded extent")
                chunks.append(chunk)
            raw = b"".join(chunks)
            if (len(raw) != before.st_size or stamp(os.fstat(fd)) != original
                    or stamp(path.lstat()) != original):
                raise ValueError("input changed during capture")
        finally:
            os.close(fd)
        old = self.held.setdefault(str(path), (raw, original))
        if old != (raw, original):
            raise ValueError("input changed since initial capture")
        return raw

    def pinned(self, ref):
        if (type(ref) is not dict or set(ref) != {"path", "bytes", "sha256"}
                or type(ref["path"]) is not str or type(ref["bytes"]) is not int
                or not 0 <= ref["bytes"] <= 64 << 20 or not digest(ref["sha256"])):
            raise ValueError("invalid captured input reference")
        raw = self.read(ref["path"])
        if len(raw) != ref["bytes"] or sha256(raw).hexdigest() != ref["sha256"]:
            raise ValueError("captured input pin differs")
        return raw

    def close(self):
        for name, (raw, physical) in tuple(self.held.items()):
            if self.read(name) != raw or stamp(Path(name).lstat()) != physical:
                raise ValueError("complete held input changed")
        for name, physical in self.directories.items():
            if {k: getattr(Path(name).lstat(), k) for k in physical} != physical:
                raise ValueError("held input directory changed")


def _literal(tree, name):
    values = [node.value for node in tree.body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)]
    if len(values) != 1:
        raise ValueError("current declaration is not unique: " + name)
    return ast.literal_eval(values[0])


def current_declarations(capture, root, rows):
    """Read actual current declarations without importing obsolete interfaces."""
    values, pins = {}, {}
    for name in CORE_DECLARATIONS:
        if name not in rows:
            raise ValueError("current Core declaration absent: " + name)
        raw = capture.read(root / name)
        if len(raw) != rows[name]["bytes"] or sha256(raw).hexdigest() != rows[name]["sha256"]:
            raise ValueError("current Core declaration differs from its complete source rows")
        pins[name] = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
        values[name] = raw
    lowering = ast.parse(values[CORE_DECLARATIONS[0]])
    abi = _literal(lowering, "ABI_SOURCE")
    schema = _literal(lowering, "SCHEMA")
    if (type(abi) is not str or type(schema) is not str
            or not any(isinstance(n, ast.FunctionDef) and n.name == "checked_abi" for n in lowering.body)):
        raise ValueError("current Core lowering declaration differs")
    relative_name(abi)
    if abi not in rows:
        raise ValueError("current lowering ABI source is absent")
    abi_raw = capture.read(root / abi)
    if len(abi_raw) != rows[abi]["bytes"] or sha256(abi_raw).hexdigest() != rows[abi]["sha256"]:
        raise ValueError("current lowering ABI bytes differ")
    abi_value = json_bytes(abi_raw)
    if (type(abi_value) is not dict or type(abi_value.get("units")) is not list
            or any(type(u) is not str for u in abi_value["units"])):
        raise ValueError("current lowering ABI unit declarations differ")
    pins[abi] = {"bytes": len(abi_raw), "sha256": sha256(abi_raw).hexdigest()}
    builder = ast.parse(values["tools/build_hia_json_preflight.py"])
    build = [n for n in builder.body if isinstance(n, ast.FunctionDef) and n.name == "build"]
    if len(build) != 1:
        raise ValueError("current JSON build entry is not unique")
    assignments = [n for n in build[0].body if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "candidates" for t in n.targets)]
    if len(assignments) != 1:
        raise ValueError("current explicit JSON candidate table is not unique")
    candidates = ast.literal_eval(assignments[0].value)
    if (type(candidates) is not dict or not candidates
            or any(type(k) is not str or type(v) is not tuple or len(v) != 2
                   or any(type(x) is not str for x in v) for k, v in candidates.items())):
        raise ValueError("current JSON candidate table differs")
    helpers = ast.parse(values["hepta/hia_native_helpers.py"])
    helper_rows = _literal(helpers, "HELPERS")
    if type(helper_rows) is not dict or not helper_rows:
        raise ValueError("current native helper declaration differs")
    catalog = json_bytes(values["docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"])
    return {
        "source_pins": pins,
        "lowering_abi": abi,
        "lowering_schema": schema,
        "lowering_units": list(abi_value["units"]),
        "legacy_v2_lowering_interface_present": any(
            isinstance(n, ast.FunctionDef) and n.name == "checked_abi_v2" for n in lowering.body),
        "json_candidates": {k: list(v) for k, v in candidates.items()},
        "native_helpers": sorted(helper_rows),
        "catalog_schema": catalog.get("schema") if type(catalog) is dict else None,
    }


def context_inputs(capture, context):
    if (type(context) is not dict or set(context) != {
            "schema", "core", "member_plan", "member_inventory",
            "member_closure_report", "member_closure_result"}
            or context["schema"] != CONTEXT_SCHEMA):
        raise ValueError("current recipe context schema differs")
    core = context["core"]
    if (type(core) is not dict or set(core) != {"root", "head", "tree", "raw_commit", "source_rows"}
            or not digest(core["head"], 40) or not digest(core["tree"], 40)):
        raise ValueError("current Core identity differs")
    root = Path(core["root"])
    if not root.is_absolute() or root.resolve(strict=True) != root:
        raise ValueError("current Core root must be canonical")
    commit = capture.pinned(core["raw_commit"])
    oid = sha1(b"commit " + str(len(commit)).encode() + b"\0" + commit).hexdigest()
    if oid != core["head"] or commit.splitlines()[0] != ("tree " + core["tree"]).encode():
        raise ValueError("actual current Core commit or tree differs")
    rows_raw = capture.pinned(core["source_rows"])
    rows = json_bytes(rows_raw)
    if type(rows) is not dict or not rows:
        raise ValueError("complete current Core source rows required")
    for name, row in rows.items():
        relative_name(name)
        if (type(row) is not dict or type(row.get("bytes")) is not int
                or row["bytes"] < 0 or not digest(row.get("sha256"))):
            raise ValueError("current Core source row differs")
    declarations = current_declarations(capture, root, rows)
    plan_raw = capture.pinned(context["member_plan"])
    plan = parse_member_plan(plan_raw)
    inventory = json_bytes(capture.pinned(context["member_inventory"]))
    closure = json_bytes(capture.pinned(context["member_closure_report"]))
    result = json_bytes(capture.pinned(context["member_closure_result"]))
    if (type(closure) is not dict
            or closure.get("schema") != "hepta.audit.current-native-worker-member-inventory-closure.v1"
            or closure.get("status") != "PASS_CURRENT_NATIVE_WORKER_COMPLETE_MEMBER_INVENTORY"
            or closure.get("core") != core["head"] or closure.get("closure_errors") != []
            or closure.get("complete_tool_members") != 11282 or closure.get("complete_tool_roles") != 60
            or closure.get("source_before", {}).get("sha256") != closure.get("source_after", {}).get("sha256")
            or closure.get("git_before", {}).get("sha256") != closure.get("git_after", {}).get("sha256")
            or closure.get("tools_before", {}).get("sha256") != closure.get("tools_after", {}).get("sha256")
            or type(result) is not dict
            or result.get("schema") != "hepta.audit.current-native-worker-complete-member-inventory.v1"
            or result.get("passed") is not True
            or result.get("core") != core["head"] or result.get("closure_errors") != []
            or result.get("members") != len(plan)):
        raise ValueError("actual complete native member production is required")
    if ({k: result["products"][k] for k in ("path", "bytes", "sha256")}
            != context["member_inventory"]
            or type(inventory) is not dict or set(inventory) != {r["name"] for r in plan}):
        raise ValueError("complete native member inventory relation differs")
    commands = closure.get("commands")
    if (type(commands) is not list or len(commands) != 1
            or commands[0].get("result") != context["member_closure_result"]
            or commands[0].get("passed") is not True or commands[0].get("closed") is not True):
        raise ValueError("native member closure child relation differs")
    owner = commands[0].get("owner", {})
    if (owner.get("schema") != "hepta.hia.selfhost-process-owner.v1"
            or owner.get("qualification_started") is not True
            or owner.get("returncode") != 0 or owner.get("supervisor_returncode") != 0
            or owner.get("timed_out") is not False
            or owner.get("qualification_seconds") != 120 or owner.get("cleanup_seconds") != 3
            or owner.get("cleanup", {}).get("complete") is not True
            or owner.get("cleanup", {}).get("observed_echild") is not True
            or owner.get("cleanup", {}).get("errors") != []):
        raise ValueError("actual native member owner did not close")
    for before, after in (("source_before", "source_after"),
                          ("git_before", "git_after"), ("tools_before", "tools_after")):
        before_raw = capture.pinned(closure[before])
        if capture.pinned(closure[after]) != before_raw:
            raise ValueError("native production complete closure differs")
    source_admission = json_bytes(capture.pinned(closure["source_admission"]))
    if (source_admission.get("status") != "PASS_NORMAL_GIT_NONPROMISOR_TIP_CONSUMER"
            or source_admission.get("source_admitted") is not True
            or source_admission.get("normal_repository") != str(root)
            or source_admission.get("head") != core["head"]
            or source_admission.get("tree") != core["tree"]
            or source_admission.get("source_rows") != core["source_rows"]
            or source_admission.get("commit_raw") != core["raw_commit"]
            or source_admission.get("closure_errors") != []):
        raise ValueError("member production is not bound to the selected current Core")
    checks = result.get("checks")
    if (type(checks) is not list or len(checks) != 3
            or {x.get("name") for x in checks} != {
                "eight-authoritative-complete-original-groups",
                "all-207-exact-first-use-recipes-and-no-gaps",
                "all-original-streams-and-exact-copied-native-bytes"}
            or any(x.get("passed") is not True for x in checks)):
        raise ValueError("complete native member controls differ")
    images = {}
    for row in plan:
        actual = inventory[row["name"]]
        if (actual.get("index") != row["index"]
                or actual.get("recipe") != [row["name"], row["packer"], row["sources"]]):
            raise ValueError("native member source DAG relation differs")
        ref = {k: actual["image"][k] for k in ("path", "bytes", "sha256")}
        raw = capture.pinned(ref)
        physical = capture.held[ref["path"]][1]
        if (not raw.startswith(b"\x7fELF\x02\x01\x01")
                or stat.S_IMODE(physical["st_mode"]) != 0o500
                or actual.get("receipt", {}).get("returncode") != 0):
            raise ValueError("actual native member image or original generation differs")
        images[row["name"]] = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
    return {
        "core": {"head": core["head"], "tree": core["tree"],
                 "source_rows_sha256": sha256(rows_raw).hexdigest()},
        "declarations": declarations, "member_plan": plan_raw,
        "member_pins": images, "source_rows": rows, "core_root": root,
    }


def bind_materials(capture, path, inputs):
    material = json_bytes(capture.read(path))
    if (type(material) is not dict or set(material) != {"schema", "sources", "products"}
            or material["schema"] != MATERIAL_SCHEMA):
        raise ValueError("complete current native materials schema differs")
    sources, products = material["sources"], material["products"]
    required_sources = set().union(*(set(recipe_requirements(k)["source_paths"]) for k in KINDS))
    required_products = set().union(*(set(recipe_requirements(k)["product_names"]) for k in KINDS))
    if (type(sources) is not dict or set(sources) != required_sources
            or type(products) is not dict or set(products) != required_products):
        raise ValueError("complete exact source and native product material is required")
    source_pins, product_pins = {}, {}
    for name, ref in sources.items():
        raw = capture.pinned(ref)
        pin = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
        if name in inputs["source_rows"]:
            current = inputs["source_rows"][name]
            if (Path(ref["path"]) != inputs["core_root"] / name
                    or pin != {k: current[k] for k in ("bytes", "sha256")}):
                raise ValueError("existing current source cannot be replaced by a migration input")
        source_pins[name] = pin
    for name, ref in products.items():
        raw = capture.pinned(ref)
        pin = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
        if name in inputs["member_pins"] and pin != inputs["member_pins"][name]:
            raise ValueError("selected native member differs from actual production")
        product_pins[name] = pin
    return source_pins, product_pins


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--admit-materials", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    capture = Capture()
    report = None
    try:
        context = json_bytes(capture.read(args.context))
        inputs = context_inputs(capture, context)
        material = bind_materials(capture, args.admit_materials, inputs) if args.admit_materials else None
        recipes, plans = {}, {}
        for kind in KINDS:
            raw = generate_recipe(kind)
            requirements = recipe_requirements(kind)
            if material is not None:
                sources, products = material
                requirements = admit_recipe(
                    raw, kind,
                    source_pins={name: sources[name] for name in requirements["source_paths"]},
                    product_pins={name: products[name] for name in requirements["product_names"]})
            recipes[kind] = raw
            plans[kind] = {**requirements, "member_relation": member_relation(kind, inputs["member_plan"])}
        report = {
            "schema": REPORT_SCHEMA,
            "status": "CURRENT_NATIVE_RECIPE_MATERIALS_ADMITTED" if material is not None else "CURRENT_NATIVE_RECIPES_AUTHORED",
            "core": inputs["core"], "current_declarations": inputs["declarations"],
            "member_count": len(inputs["member_pins"]), "recipes": plans,
            "complete_recipe_inputs": material is not None,
            "native_execution_observed": False, "installed_worker_observed": False,
            "worker_release_qualified": False, "same_key_recovery_observed": False,
        }
        capture.close()
        output = args.output
        if args.check:
            if not output.is_absolute() or output.resolve(strict=True) != output:
                raise ValueError("canonical recipe output required")
            expected = {"REPORT.json", *("worker_install_" + k.replace("-", "_") + ".hiastd" for k in KINDS)}
            if {p.name for p in output.iterdir()} != expected:
                raise ValueError("generated recipe output members differ")
            for kind, raw in recipes.items():
                if capture.read(output / ("worker_install_" + kind.replace("-", "_") + ".hiastd")) != raw:
                    raise ValueError("generated native recipe differs: " + kind)
            if capture.read(output / "REPORT.json") != (json.dumps(report, sort_keys=True, indent=2) + "\n").encode():
                raise ValueError("generated native recipe report differs")
        else:
            if not output.is_absolute() or output.parent.resolve(strict=True) != output.parent:
                raise ValueError("canonical create-only recipe output required")
            output.mkdir(mode=0o700)
            for kind, raw in recipes.items():
                with (output / ("worker_install_" + kind.replace("-", "_") + ".hiastd")).open("xb") as stream:
                    stream.write(raw)
            with (output / "REPORT.json").open("xb") as stream:
                stream.write((json.dumps(report, sort_keys=True, indent=2) + "\n").encode())
        capture.close()
        print(json.dumps({"status": report["status"], "core": report["core"],
                          "recipes": len(recipes), "members": report["member_count"],
                          "complete_recipe_inputs": report["complete_recipe_inputs"],
                          "worker_release_qualified": False}, sort_keys=True))
        return 0
    finally:
        capture.close()


if __name__ == "__main__":
    raise SystemExit(main())
