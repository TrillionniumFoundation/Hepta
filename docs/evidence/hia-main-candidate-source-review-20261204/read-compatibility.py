#!/usr/bin/env python3
"""Read-only source comparison of the seven files changed on Hepta main.

Inputs are complete UTF-8 Git snapshots, an exact GitHub compare response, and
the candidate's native source authority. This file imports no product modules,
spawns no process, and reads no executable or process memory. Its tiny symbolic
reader accepts only the operations actually present in four byte-word helpers;
it is a source comparison, not a compiler/VM/native qualification.
"""
import argparse
import ast
import collections
import hashlib
import json
import re
import time
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def require(value, detail):
    if not value:
        raise ValueError(detail)


def ast_text(node):
    return ast.dump(node, include_attributes=False)


def word_trace(source, arity):
    """Expand only constant branches; return symbolic ordered accesses and value.

    u64/usize are the reviewed Linux x86-64 domain. Unknown operations, symbolic
    branch conditions, shifts outside 0..63, and more than 1000 steps are refused.
    This never invokes the HIA parser, interpreter, compiler, or loaded target.
    """
    bits = {"u8": 8, "u32": 32, "u64": 64, "usize": 64, "bool": 1}
    blocks = {}
    for match in re.finditer(r"^block (b\d+)\(([^\n]*)\)\n(.*?)(?=^block |^end\n)", source, re.M | re.S):
        parameters = [tuple(x.split(":")) for x in match[2].split(",")]
        blocks[match[1]] = (parameters, [x.strip() for x in match[3].splitlines() if x.strip()])
    require(len(blocks) in (1, 4), "unexpected helper control flow")
    env = {}
    types = {}
    trace = []
    current = "b0"
    incoming = [("buffer", "arg0"), ("u64", "arg1"), ("u64", "arg2")][:arity]
    steps = 0
    while True:
        parameters, statements = blocks[current]
        require(len(parameters) == len(incoming), "block argument arity")
        for (name, kind), value in zip(parameters, incoming):
            env[name], types[name] = value, kind
        jumped = False
        for statement in statements:
            steps += 1
            require(steps <= 1000, "finite helper step limit")
            if statement.startswith("ret("):
                return {"accesses": trace, "return": env[statement[4:-1]]}
            match = re.fullmatch(r"jump (b\d+)\(([^)]*)\)", statement)
            if match:
                current, incoming = match[1], [env[x] for x in match[2].split(",")]
                jumped = True
                break
            match = re.fullmatch(r"branch (v\d+) (b\d+)\(([^)]*)\) (b\d+)\(([^)]*)\)", statement)
            if match:
                condition = env[match[1]]
                require(type(condition) is bool, "symbolic branch refused")
                current, names = (match[2], match[3]) if condition else (match[4], match[5])
                incoming = [env[x] for x in names.split(",")]
                jumped = True
                break
            match = re.fullmatch(r"(_|v\d+)(?::(\w+))? = ([a-z.]+)\(([^)]*)\)(?: (\{.*\}))?", statement)
            require(match is not None, "unrecognized helper statement: " + statement)
            name, kind, op, names, attributes = match.groups()
            names = names.split(",") if names else []
            args = [env[x] for x in names]
            attributes = json.loads(attributes) if attributes else {}
            if op == "const":
                value = attributes["value"]
                require(type(value) is int and 0 <= value < 2**bits[kind], "integer constant domain")
            elif op == "buffer.len":
                value = ("length", args[0])
                trace.append((op, args[0]))
            elif op == "buffer.load":
                trace.append((op, *args))
                value = ("byte", *args)
            elif op == "buffer.store":
                trace.append((op, *args))
                value = None
            elif op == "int.cast":
                require(attributes == {"mode": "wrap"}, "non-wrap cast")
                src, dst = bits[types[names[0]]], bits[kind]
                value = args[0]
                if dst < src:
                    value = value & ((1 << dst) - 1) if type(value) is int else ("mask", dst, value)
            elif op == "compare.lt":
                require(all(type(x) is int for x in args), "nonconstant loop condition")
                value = args[0] < args[1]
            elif op in ("int.add.wrap", "int.sub.wrap", "int.mul.wrap"):
                require(kind == "u64", "unexpected arithmetic domain")
                if all(type(x) is int for x in args):
                    a, b = args
                    value = {"int.add.wrap": lambda: a+b, "int.sub.wrap": lambda: a-b,
                             "int.mul.wrap": lambda: a*b}[op]() & ((1 << 64) - 1)
                else:
                    value = (op, *args)
            elif op in ("int.shl.checked", "int.shr.checked"):
                require(kind == "u64" and type(args[1]) is int and 0 <= args[1] < 64, "nonconstant/invalid shift")
                trace.append(("checked_shift", op, args[1]))
                if type(args[0]) is int:
                    value = ((args[0] << args[1]) & ((1 << 64) - 1)) if op == "int.shl.checked" else args[0] >> args[1]
                else:
                    value = (op, *args)
            elif op in ("bit.or", "bit.and"):
                if all(type(x) is int for x in args):
                    value = (args[0] | args[1]) if op == "bit.or" else (args[0] & args[1])
                else:
                    value = (op, *args)
            else:
                raise ValueError("unexpected helper operation " + op)
            if name != "_":
                env[name], types[name] = value, kind
        require(jumped, "unterminated helper block")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshots", type=Path, required=True)
    ap.add_argument("--compare", type=Path, required=True)
    ap.add_argument("--authority", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    start = time.monotonic_ns()
    original_inputs = {str(p): p.read_bytes() for p in (args.snapshots, args.compare, args.authority)}
    inputs = json.loads(original_inputs[str(args.snapshots)])
    refs = {"base": "f33d8da316de8fdf27b504371f1a5310997ff548",
            "main": "7ee785c601009ffe1ae4b215fe20cf4e3232391a",
            "candidate": "c3796719e1a57028d33ae3de28a67a39c14466d1"}
    require(inputs["refs"] == refs, "unexpected source revisions")
    rows = inputs["files"]
    require(len(rows) == 21, "exactly seven files at three revisions required")
    files = {}
    source_pins = []
    for row in rows:
        require(row["ref"] == refs[row["label"]], "source row ref")
        raw = row["content"].encode("utf-8")
        require(blob(raw) == row["git_blob"], "source Git blob mismatch")
        key = (row["label"], row["path"])
        require(key not in files, "duplicate source row")
        files[key] = row["content"]
        source_pins.append({k: row[k] for k in ("label", "ref", "path", "git_blob")} |
                           {"bytes": len(raw), "sha256": sha(raw)})
    compare = json.loads(original_inputs[str(args.compare)])
    require(compare["base"] == refs["base"] and compare["head"] == refs["main"] and
            compare["ahead_by"] == 3 and compare["behind_by"] == 0 and compare["total_commits"] == 3,
            "unexpected main-only compare")
    paths = {r["filename"] for r in compare["files"]}
    require(len(paths) == 7 and set(files) == {(lab, p) for lab in refs for p in paths}, "complete main delta domain")
    records = []

    def record(name, facts):
        records.append({"check": name, "passed": True, **facts})

    catalog_path = "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
    report_path = "docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json"
    generator_path = "tools/generate_hia_agent_native_contract.py"
    proof_path = "hepta/hia_proof_contract.py"
    test_path = "tests/test_hia_agent_native_proof_contract.py"
    journal_path = "examples/hia_bootstrap/agent_journal.hepta"
    support_path = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
    jsons = {(lab, p): json.loads(files[lab, p]) for lab in refs for p in paths if p.endswith(".json")}
    main_checks = {x["case"]: x for x in jsons["main", report_path]["checks"]}
    candidate_checks = {x["case"]: x for x in jsons["candidate", report_path]["checks"]}
    require(len(main_checks) == 84 and len(candidate_checks) == 98, "schema case counts")
    require(all(candidate_checks.get(k) == v for k, v in main_checks.items()), "lost/changed main schema case")
    for lab in ("main", "candidate"):
        report = jsons[lab, report_path]
        require(report["tool_count"] == 11 and report["schema_count"] == 22, "catalog tool/schema count")
        require(report["catalog_sha256"] == sha(files[lab, catalog_path].encode()), "catalog report pin")
        require(report["generator_sha256"] == sha(files[lab, generator_path].encode()), "generator report pin")
    record("all_main_schema_records_and_actual_source_pins_retained", {"main_cases": 84, "candidate_cases": 98,
           "new_case_names": sorted(set(candidate_checks) - set(main_checks)), "schema_validation_executed": False})

    def find_checker_shapes(value):
        found = []
        if isinstance(value, dict):
            if "native_selection_sha256" in value.get("properties", {}):
                found.append(value)
            for child in value.values():
                found.extend(find_checker_shapes(child))
        elif isinstance(value, list):
            for child in value:
                found.extend(find_checker_shapes(child))
        return found

    shapes = find_checker_shapes(jsons["candidate", catalog_path])
    require(len(shapes) == 2, "exact two checker alternatives")
    for shape in shapes:
        require(shape["properties"]["native_selection_sha256"] == {"type": "string", "pattern": "^[0-9a-f]{64}$"}
                and "native_selection_sha256" in shape["required"] and shape["additionalProperties"] is False,
                "required closed SHA64 scope")
    record("both_candidate_checker_schemas_require_native_selection", {"alternatives": 2,
           "provenance_keys": ["python", "native"], "additionalProperties": False})

    def selected_values(source):
        return [ast_text(value) for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Dict)
                for key, value in zip(node.keys, node.values)
                if isinstance(key, ast.Constant) and key.value == "native_selection_sha256"]

    require(selected_values(files["main", proof_path]) == selected_values(files["candidate", proof_path]),
            "changed native selection digest AST")
    record("proof_binding_digest_expression_identical", {"expression_sha256": sha(selected_values(files["main", proof_path])[0].encode())})
    test_asts = {lab: ast.parse(files[lab, test_path]) for lab in ("main", "candidate")}
    for name in ("test_cached_checker_selection_cannot_be_substituted", "test_cached_checker_requires_its_original_native_selection"):
        methods = [next(x for x in ast.walk(test_asts[lab]) if isinstance(x, ast.FunctionDef) and x.name == name)
                   for lab in ("main", "candidate")]
        require(ast_text(methods[0]) == ast_text(methods[1]), "changed cached-proof rejection test")
    scope_methods = [next(x for x in ast.walk(test_asts[lab]) if isinstance(x, ast.FunctionDef) and x.name == "assert_scope")
                     for lab in ("main", "candidate")]
    scope_methods[1].body = [x for x in scope_methods[1].body if not
        (isinstance(x, ast.ImportFrom) and x.module == "hepta.hia_agent_store" and [(a.name, a.asname) for a in x.names] == [("digest", None)])]
    require(ast_text(scope_methods[0]) == ast_text(scope_methods[1]), "changed proof assertion beyond digest import location")
    record("two_cached_rejection_tests_and_scope_assertion_retained", {"methods": 3, "tests_executed": False,
           "digest_import_difference": "main module import; candidate local import from same module"})
    fixtures = []
    for lab in ("main", "candidate"):
        body = ast.parse(files[lab, generator_path]).body
        index = next(i for i, n in enumerate(body) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                     and any(isinstance(x, ast.Constant) and x.value == "verify.complete_proof_scope" for x in n.value.args))
        fixtures.append("\n".join(ast_text(x) for x in body[index+1:index+5]))
    require(fixtures[0] == fixtures[1], "changed missing/invalid native selection fixture code")
    record("all_five_main_negative_fixture_definitions_identical", {"ast_sha256": sha(fixtures[0].encode()), "cases": 5})

    functions = {lab: dict(re.findall(r"^fn (f\d+)(\([^\n]*\n.*?^end\n)", files[lab, journal_path], re.M | re.S))
                 for lab in refs}
    words = {lab: [int.from_bytes(hashlib.sha256(files[lab, catalog_path].encode()).digest()[i:i+8], "little")
                   for i in range(0, 32, 8)] for lab in refs}
    base_to_main = files["base", journal_path]
    for before, after in zip(words["base"], words["main"]):
        require(base_to_main.count('"value":'+str(before)+'}') == 1, "base digest constant multiplicity")
        base_to_main = base_to_main.replace('"value":'+str(before)+'}', '"value":'+str(after)+'}')
    require(base_to_main == files["main", journal_path], "main journal has additional unreviewed changes")
    pattern = re.compile(r'"function":"(f\d+)"')
    pairs = {}
    pending = [("f21", "f30")]
    unrolled = []
    while pending:
        old, new = pending.pop()
        if old in pairs:
            require(pairs[old] == new, "inconsistent callee renumbering")
            continue
        pairs[old] = new
        left, right = functions["main"][old], functions["candidate"][new]
        if old == "f21":
            for before, after in zip(words["main"], words["candidate"]):
                require(left.count('"value":'+str(before)+'}') == 1 and right.count('"value":'+str(after)+'}') == 1,
                        "guard digest constant multiplicity")
                left = left.replace('"value":'+str(before)+'}', '"value":'+str(after)+'}')
        if pattern.sub('"function":"CALLEE"', left) != pattern.sub('"function":"CALLEE"', right):
            require((old, new) in (("f91", "f100"), ("f92", "f101")), "unexpected guard closure difference")
            arity = 2 if old == "f91" else 3
            lt, rt = word_trace(left, arity), word_trace(right, arity)
            require(lt == rt, "byte helper symbolic access/return mismatch")
            counts = dict(collections.Counter(x[0] for x in lt["accesses"]))
            require(counts.get("buffer.len") == 8 and counts.get("buffer.load" if arity == 2 else "buffer.store") == 8,
                    "expected eight ordered byte accesses")
            unrolled.append({"main_function": old, "candidate_function": new, "access_counts": counts,
                             "equal_complete_trace_sha256": sha(json.dumps(lt, sort_keys=True).encode())})
        else:
            a, b = pattern.findall(left), pattern.findall(right)
            require(len(a) == len(b), "callee count")
            pending.extend(zip(a, b))
    require(len(pairs) == 11 and len(unrolled) == 2, "complete journal guard callee closure")
    record("journal_guard_and_all_reachable_helpers_source_comparison", {"main_changes_only_four_catalog_words": True,
           "catalog_u64_little_endian": words, "callee_pairs": pairs, "unrolled_byte_helpers": unrolled,
           "scope": "nine whole bodies identical after exact pins/callee renumbering; two finite byte helpers have identical symbolic accesses and returns in the Linux x86-64 domain",
           "product_interpreter_executed": False, "native_execution": False, "formal_compiler_proof": False})

    authority_bytes = original_inputs[str(args.authority)]
    require(blob(authority_bytes) == "78595c55b0b4a558954afc6ac0dcee8136d452fb", "native authority Git blob")
    authority = json.loads(authority_bytes)
    candidate_identity = jsons["candidate", support_path]["source_identity"]["files"]
    require(set(authority["paths"]) == set(candidate_identity) | {support_path} and len(authority["paths"]) == 1910
            and len(candidate_identity) == 1909 and not any(p.endswith(".py") for p in authority["paths"]), "native-only identity domain")
    base_identity = jsons["base", support_path]["source_identity"]["files"]
    main_identity = jsons["main", support_path]["source_identity"]["files"]
    main_changed_pins = {p for p in set(base_identity) | set(main_identity) if base_identity.get(p) != main_identity.get(p)}
    require(main_changed_pins == {catalog_path, journal_path, proof_path}, "main identity change scope")
    for path in main_changed_pins:
        require(main_identity[path] == sha(files["main", path].encode()), "main current file binding")
    for path in (catalog_path, journal_path):
        require(candidate_identity[path] == sha(files["candidate", path].encode()), "candidate current file binding")
    require(proof_path not in candidate_identity, "unexpected Python native authority membership")
    record("native_source_identity_binds_current_catalog_and_journal", {"native_authority_paths": 1910,
           "source_identity_files": 1909, "python_paths": 0, "authority_git_blob": blob(authority_bytes),
           "python_reference_checker": "present and binding AST retained; outside the entire native source authority, not silently accepted as native execution evidence"})

    require(all(p.read_bytes() == original_inputs[str(p)] for p in (args.snapshots, args.compare, args.authority)),
            "input file changed during source read")
    result = {"schema": "hepta.hia.main-candidate-three-way-review.v1", "passed": True, "refs": refs,
              "source_files": source_pins, "main_only_commits": 3, "main_changed_files": sorted(paths),
              "checks": records, "elapsed_ns": time.monotonic_ns()-start,
              "inputs_unchanged": True, "scope": {"main_delta_source_review_complete": True,
              "main_merged": False, "active_candidate_modified": False, "runtime_candidate_modified": False,
              "mcp_calls_executed": 0, "native_calls_executed": 0, "candidate_qualification_inferred": False,
              "current_main_milestone_closed": False, "all_blockers_closed": False}}
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "source_blobs": len(source_pins), "checks": len(records),
                      "journal_callee_pairs": len(pairs), "elapsed_ns": result["elapsed_ns"],
                      "output_bytes": args.output.stat().st_size, "output_sha256": sha(args.output.read_bytes())}))


if __name__ == "__main__":
    main()
