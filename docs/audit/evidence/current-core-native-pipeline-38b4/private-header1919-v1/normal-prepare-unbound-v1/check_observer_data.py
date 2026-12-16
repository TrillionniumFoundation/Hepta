"""Pure stdlib checks for the new physical-write distinction; no observer run."""
from pathlib import Path
import ast
import difflib
import gzip
import hashlib
import json
import os
import stat
import tempfile
import time

ROOT = Path(__file__).resolve().parent
before = (ROOT / "before/observe_native_prepare.py").read_bytes()
after = (ROOT / "draft/observe_native_prepare.py").read_bytes()
old = ast.parse(before)
new = ast.parse(after)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def functions(raw, tree):
    lines = raw.splitlines(keepends=True)
    return {node.name: b"".join(lines[node.lineno - 1:node.end_lineno])
            for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}

old_functions, new_functions = functions(before, old), functions(after, new)
assert set(old_functions) == set(new_functions) and len(old_functions) == 18
changed = [name for name in old_functions if old_functions[name] != new_functions[name]]
assert changed == ["capture"], changed
assignments = {node.targets[0].id: node.value for node in new.body
               if isinstance(node, ast.Assign) and len(node.targets) == 1
               and isinstance(node.targets[0], ast.Name)}
for key in ("HEAD", "TREE", "SOURCE_COUNT", "SOURCE_BYTES"):
    assert ast.literal_eval(assignments[key]) is None
declared = assignments["NORMAL_SAME_BYTES_WRITES"]
assert isinstance(declared, ast.Call) and isinstance(declared.func, ast.Name)
assert declared.func.id == "frozenset" and len(declared.args) == 1 and not declared.keywords
same_names = frozenset(ast.literal_eval(declared.args[0]))
assert same_names == {
    "docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json",
    "examples/hia_bootstrap/cold_plans/base.json",
    "examples/hia_bootstrap/cold_plans/reference-names.json"}
owner_marker = b"    begin, timed = time.monotonic(), False\n"
old_owner = before[before.index(owner_marker):before.index(owner_marker) + 1347]
new_owner = after[after.index(owner_marker):after.index(owner_marker) + 1347]
assert old_owner == new_owner
assert pin(new_owner)["sha256"] == "70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259"
tail = b"\nfinally:\n    post_errors = []"
assert before[before.index(tail):] == after[after.index(tail):]
assert len(after[after.index(tail):]) == 5276
declared_unchanged = ("EXPECTED_CALL_LABELS", "RETAINED_ARTIFACT", "ROOT_ROWS",
                      "EXPECTED_SEED_SOURCES", "EXPECTED_SEED_CALLS", "EXPECTED_PRODUCTS")
old_assignments = {node.targets[0].id: node.value for node in old.body
                  if isinstance(node, ast.Assign) and len(node.targets) == 1
                  and isinstance(node.targets[0], ast.Name)}
for name in declared_unchanged:
    assert ast.dump(old_assignments[name], include_attributes=False) == ast.dump(assignments[name], include_attributes=False), name

names = {"pin", "blob", "canonical", "stamp", "ordinary", "capture"}
definitions = [node for node in new.body if isinstance(node, ast.FunctionDef) and node.name in names]
assert {node.name for node in definitions} == names
cases = [("same-bytes-mtime", path) for path in sorted(same_names)]
cases += [(name, sorted(same_names)[0]) for name in
          ("same-bytes-content-change", "same-bytes-inode-replacement", "same-bytes-mode-change")]
cases += [("outside-mtime-change", "retained.txt"),
          ("declared-content-output", "output.bin"),
          ("missing-source", "retained.txt")]
results = []
started = time.monotonic_ns()
with tempfile.TemporaryDirectory(prefix="private1919-physical-data-") as tmp:
    for index, (case, target) in enumerate(cases):
        base = Path(tmp) / str(index)
        source, out = base / "source", base / "observations"
        source.mkdir(parents=True)
        out.mkdir()
        originals = {name: ("ordinary source " + name + "\n").encode()
                     for name in sorted(same_names | {"retained.txt", "output.bin"})}
        for name, raw in originals.items():
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        inventory = b"".join(b"100644 blob " + pin(raw)["git_blob"].encode() +
                             b"\t" + name.encode() + b"\0"
                             for name, raw in sorted(originals.items()))
        def git(*args, **kwargs):
            if args[0] == "ls-tree":
                return inventory
            assert args == ("ls-files", "--others", "-z")
            return b""
        namespace = dict(Path=Path, hashlib=hashlib, json=json, gzip=gzip, stat=stat,
            SOURCE=source, OUT=out, TREE="0" * 40, SOURCE_COUNT=len(originals),
            SOURCE_BYTES=sum(map(len, originals.values())), source_physical_before={},
            NORMAL_SAME_BYTES_WRITES=same_names, allowed={"output.bin"}, git=git)
        exec(compile(ast.Module(body=definitions, type_ignores=[]),
                     str(ROOT / "draft/observe_native_prepare.py"), "exec"), namespace)
        before_rows, first = namespace["capture"]("BEFORE", True)
        assert first["errors"] == []
        path = source / target
        if case in ("same-bytes-mtime", "outside-mtime-change"):
            observed = path.stat()
            os.utime(path, ns=(observed.st_atime_ns, observed.st_mtime_ns + 1000000000))
        elif case == "same-bytes-content-change":
            path.write_bytes(bytes([originals[target][0] ^ 1]) + originals[target][1:])
        elif case == "same-bytes-inode-replacement":
            temp = source / "replacement"
            temp.write_bytes(originals[target])
            temp.chmod(0o644)
            temp.replace(path)
        elif case == "same-bytes-mode-change":
            path.chmod(0o600)
        elif case == "declared-content-output":
            path.write_bytes(b"new actual output bytes\n")
        elif case == "missing-source":
            path.unlink()
        after_rows, last = namespace["capture"]("AFTER", False)
        reject = case not in ("same-bytes-mtime", "declared-content-output")
        assert bool(last["errors"]) is reject, (case, last)
        if not reject:
            actual_changes = [a["path"] for b, a in zip(before_rows, after_rows) if a != b]
            assert all(name in namespace["allowed"] for name in actual_changes)
            if case == "same-bytes-mtime":
                assert before_rows == after_rows
                physical = last["physical_source"]["changes"]
                assert len(physical) == 1 and physical[0]["path"] == target
                assert physical[0]["declared_output_domain"] is False
                assert physical[0]["declared_same_bytes_write_domain"] is True
                assert physical[0]["same_bytes_metadata_change_admitted"] is True
        assert len(after_rows) == len(originals)
        assert (out / "BEFORE.json.gz").is_file() and (out / "AFTER.json.gz").is_file()
        assert (out / "BEFORE_PHYSICAL.json.gz").is_file() and (out / "AFTER_PHYSICAL.json.gz").is_file()
        results.append({"case": case, "path": target, "passed": True,
                        "expected_rejection": reject, "errors": last["errors"],
                        "physical_changes": last["physical_source"]["changes"]})
static = {"schema": "hepta.audit.private-header1919-normal-observer-static.v1",
          "before": pin(before), "after": pin(after), "same_functions": len(old_functions) - 1,
          "changed_function": "capture", "complete_owner_unchanged": pin(new_owner),
          "complete_finally_unchanged": pin(after[after.index(tail):]),
          "unchanged_full_literal_declarations": list(declared_unchanged),
          "unbound": ["HEAD", "TREE", "SOURCE_COUNT", "SOURCE_BYTES"],
          "observer_not_executed": True, "old_failure_reclassified": False}
data = {"schema": "hepta.audit.private-header1919-physical-data-controls.v1", "status": "PASS",
        "observer": pin(after), "cases": results, "tests": len(results), "skips": 0,
        "elapsed_ns": time.monotonic_ns() - started, "extracted_functions": sorted(names),
        "input_domain": "five owned ordinary text files and a declared Git-listing stub",
        "observer_module_body_executed": False, "project_imports": False,
        "normal_preparation_executed": False, "native_executed": False,
        "installed_operations": False, "qualification_transferred": False}
(ROOT / "STATIC.json").write_text(json.dumps(static, sort_keys=True, indent=2) + "\n")
(ROOT / "PHYSICAL_DATA_CONTROLS.json").write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
(ROOT / "SOURCE.diff").write_text("".join(difflib.unified_diff(
    before.decode().splitlines(keepends=True), after.decode().splitlines(keepends=True),
    fromfile="original1918/observe_native_prepare.py", tofile="unbound1919/observe_native_prepare.py")))
old_workflow = (ROOT / "before/workflow.yml").read_text()
new_workflow = (ROOT / "draft/workflow.yml").read_text()
(ROOT / "WORKFLOW.diff").write_text("".join(difflib.unified_diff(
    old_workflow.splitlines(keepends=True), new_workflow.splitlines(keepends=True),
    fromfile="original1918/workflow.yml", tofile="unbound1919/workflow.yml")))
print(json.dumps({"status": data["status"], "tests": data["tests"], "skips": 0,
                  "elapsed_ns": data["elapsed_ns"], "changed_function": changed}, sort_keys=True))
