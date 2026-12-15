#!/usr/bin/env python3
"""Read exact source bytes and compute lexical/AST facts; never import the project."""
from __future__ import annotations
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import stat
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
INPUT = HERE / "SOURCE_INPUTS.json"
OUTPUT = HERE / "ANALYSIS.json"

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def observe(path):
    first = path.lstat()
    if not stat.S_ISREG(first.st_mode) or first.st_nlink != 1:
        raise ValueError("source is not a single-link ordinary file: " + str(path))
    raw = path.read_bytes()
    last = path.lstat()
    def stamp(s):
        return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
                s.st_size, s.st_mtime_ns, s.st_ctime_ns]
    if stamp(first) != stamp(last):
        raise ValueError("source changed during data read: " + str(path))
    return raw, {**pin(raw), "physical": stamp(last)}

def number(node):
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value
    if isinstance(node, ast.BinOp):
        a, b = number(node.left), number(node.right)
        if isinstance(node.op, ast.LShift): return a << b
    raise ValueError("not a closed literal integer expression")

def census(raw):
    text = raw.decode("utf-8")
    matches = list(re.finditer(r"^fn (f\d+)\(([^)]*)\) -> \(([^)]*)\) effects\(([^)]*)\) entry\(([^)]*)\)\n", text, re.M))
    rows = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[match.start():end]
        params = [x.rsplit(":", 1)[1] for x in match[2].split(",") if x]
        block_names = re.findall(r"^block (b\d+)\(", body, re.M)
        if len(block_names) != len(set(block_names)):
            raise ValueError("duplicate lexical block name")
        block_index = {n: i for i, n in enumerate(block_names)}
        op_matches = list(re.finditer(r"^  (?:v\d+:\w+|_) = ([\w.]+)\(", body, re.M))
        calls = sorted(set(re.findall(r'\{"function":"(f\d+)"\}', body)), key=lambda n: int(n[1:]))
        edges = []
        current = None
        for line in body.splitlines():
            if line.startswith("block "): current = re.match(r"block (b\d+)", line)[1]
            if line.startswith(("  jump ", "  branch ")):
                for target in re.findall(r"\b(b\d+)\(", line):
                    if target not in block_index: raise ValueError("unknown lexical block edge")
                    edges.append({"from": current, "to": target,
                                  "nonforward": block_index[target] <= block_index[current]})
        rows.append({"name": match[1], "params": params, "returns": match[3],
                     "effects": match[4].split(","), "entry": match[5],
                     "blocks": len(block_names), "lexical_value_and_resource_op_lines": len(op_matches),
                     "ops": dict(sorted(Counter(m[1] for m in op_matches).items())),
                     "call_targets": calls, "edges": edges, **pin(body.encode())})
    by_name = {r["name"]: r for r in rows}
    if len(by_name) != len(rows): raise ValueError("duplicate lexical function name")
    for row in rows:
        if any(n not in by_name for n in row["call_targets"]):
            raise ValueError("unknown lexical call target")
    active, finished, path, cycles = set(), set(), [], set()
    def visit(name):
        if name in active:
            cycle = tuple(path[path.index(name):] + [name]); cycles.add(cycle); return
        if name in finished: return
        active.add(name); path.append(name)
        for target in by_name[name]["call_targets"]: visit(target)
        path.pop(); active.remove(name); finished.add(name)
    for name in by_name: visit(name)
    def closure(name):
        seen, todo = set(), [name]
        while todo:
            n = todo.pop()
            if n in seen: continue
            seen.add(n); todo.extend(by_name[n]["call_targets"])
        ordered = sorted(seen, key=lambda n: int(n[1:]))
        return {"root": name, "functions": ordered, "function_count": len(seen),
                "blocks": sum(by_name[n]["blocks"] for n in seen),
                "lexical_ops": sum(by_name[n]["lexical_value_and_resource_op_lines"] for n in seen),
                "contains_lexical_call_cycle": any(set(c).issubset(seen) for c in cycles),
                "nonforward_cfg_edges": sum(e["nonforward"] for n in seen for e in by_name[n]["edges"]),
                "ops": sorted({op for n in seen for op in by_name[n]["ops"]})}
    return {"schema_header": text.splitlines()[0],
            "function_count": len(rows), "blocks": sum(r["blocks"] for r in rows),
            "lexical_ops": sum(r["lexical_value_and_resource_op_lines"] for r in rows),
            "multiple_borrow_parameter_functions": sum(sum(t in ("readbuf", "mutbuf") for t in r["params"]) > 1 for r in rows),
            "mem_parameter_functions": sum("mem" in r["params"] for r in rows),
            "call_cycles": [list(c) for c in sorted(cycles)],
            "selected_closures": [closure(n) for n in ("f15", "f25", "f71", "f112", "f76", "f45")],
            "functions": rows}

def require_contains(texts, path, fragments):
    text = texts[path]
    for fragment in fragments:
        if fragment not in text: raise ValueError("source anchor missing: " + path + ": " + fragment)
    return {"path": path, "anchors": list(fragments)}

def main():
    start = time.monotonic_ns()
    rows, before, after, raw_by_path = [], {}, {}, {}
    result = {"schema": "hepta.static-multiobject-compiler-analysis.v1",
              "scope": "Source bytes / lexical syntax / Python AST only; not semantic admission, native execution, emitted or loaded code verification",
              "product_executed": False, "project_imported": False, "status": "INCOMPLETE"}
    try:
        inputs = json.loads(INPUT.read_bytes())
        result["source_commit"], result["source_tree"] = inputs["source_commit"], inputs["source_tree"]
        result["inputs_manifest"] = pin(INPUT.read_bytes())
        rows = inputs["files"]
        source_map, map_observation = observe(Path(inputs["source_map"]["path"]))
        for key in ("bytes", "sha256", "git_blob"):
            if map_observation[key] != inputs["source_map"][key]: raise ValueError("source map pin mismatch")
        entries = json.loads(source_map)["files"]
        for row in rows:
            raw, obs = observe(Path(row["location"]))
            for key in ("bytes", "sha256", "git_blob"):
                if obs[key] != row[key] or obs[key] != entries[row["path"]][key]:
                    raise ValueError("fixed source pin mismatch: " + row["path"])
            before[row["path"]] = obs
            raw_by_path[row["path"]] = raw
        texts = {p: b.decode("utf-8") for p, b in raw_by_path.items()}
        result["current_compiler"] = census(raw_by_path["examples/hia_bootstrap/selfhost.hepta"])
        constants = {}
        for node in ast.parse(texts["tools/hia_selfhost_limits.py"]).body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                name = node.targets[0].id
                if name in ("MAX_INSTRUCTIONS", "MAX_CORE_NODES", "MAX_RESULTS", "MAX_CALL_DEPTH",
                            "MAX_CALL_STACK_BYTES", "MAX_FUNCTIONS", "MAX_BLOCKS", "MAX_RELOCATIONS"):
                    constants[name] = number(node.value)
        result["declared_current_limits"] = constants
        n = result["current_compiler"]
        result["lexical_inventory_headroom"] = {
            "functions": constants["MAX_FUNCTIONS"] - n["function_count"],
            "blocks": constants["MAX_BLOCKS"] - n["blocks"],
            "operations": constants["MAX_INSTRUCTIONS"] - n["lexical_ops"],
            "qualification": "Counting only; does not establish input parser, semantic checker or codegen success"}
        anchors = [
            ("tools/hia_scalar_module_support.py", ("two-argument", "recursive-budget ABI", "def check_calls(w:mutbuf)", "return fail(w, 56)")),
            ("tools/generate_hia_selfhost.py", ("CALL_BUDGET = (MAX_CALL_STACK_BYTES << 9) | MAX_CALL_DEPTH", "Native signatures", "admit cycles; private frames enforce the declared runtime budgets.", "Exact direct tail calls reuse the frame", "def copy_argument", "def function_start")),
            ("tools/generate_hia_scalar_workspace_projector.py", ("def scalar_workspace", "def module_packet", "def project")),
            ("hepta/hia_borrowed_cfg_modules.py", ("'hepta.hia.program.v8'", "not 1 <= len(blocks) <= 3", "target <= index", "args[0] != origin", "len(indexes) + len(imports) > 128")),
            ("hepta/hia_borrowed_modules.py", ("def _link_borrowed_internal_core", "verified = verify_program(candidate)", "'external_borrowed_ABI_issued': False")),
            ("tools/generate_hia_core_admission.py", ("def call_instruction", "cap(o, previous, 16) == cap(o, actual, 16)", "K_return_loans")),
            ("hepta/hia_resource_workspace_json_native.py", ("native_admission.admit(core)", "'single_native_executable_pipeline': False", "'fresh_cold_qualified': False")),
            ("tools/generate_hia_borrowed_module_linker.py", ("ELF_FLAGS = int.from_bytes(b'HBR1'", "borrowed_descriptor", "code = 7")),
        ]
        result["source_anchors"] = [require_contains(texts, p, a) for p, a in anchors]
        result["status"] = "SOURCE_DATA_ANALYSIS_PASS"
    except BaseException as error:
        result["status"] = "SOURCE_DATA_ANALYSIS_FAIL"
        result["exception"] = {"type": type(error).__name__, "message": str(error),
                               "traceback": traceback.format_exc()}
    finally:
        errors = {}
        for row in rows:
            try:
                _, obs = observe(Path(row["location"]))
                after[row["path"]] = obs
            except BaseException as error:
                errors[row["path"]] = {"type": type(error).__name__, "message": str(error)}
        result["sources_before"] = before
        result["sources_after"] = after
        result["after_observation_errors"] = errors
        result["all_selected_sources_unchanged"] = len(before) == len(rows) == len(after) and before == after and not errors
        if not result["all_selected_sources_unchanged"]: result["status"] = "SOURCE_DATA_ANALYSIS_FAIL"
        result["elapsed_ns"] = time.monotonic_ns() - start
        OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("status", "source_commit", "source_tree", "all_selected_sources_unchanged", "elapsed_ns")}, sort_keys=True))
    if result["status"] != "SOURCE_DATA_ANALYSIS_PASS":
        print(json.dumps(result.get("exception"), ensure_ascii=False), file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
