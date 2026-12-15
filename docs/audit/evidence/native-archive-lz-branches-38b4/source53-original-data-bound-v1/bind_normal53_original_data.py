"""Bind the reviewed original 61/11 observer after actual source53 success.

This program reads retained data and writes a new, unactivated runner. It never
imports project code, downloads inputs or executes any original source/native gate.
The native observer will itself read the complete fixed twelve-member ZIP and
all current source bytes before any native preparation is permitted.
"""
from pathlib import Path
import argparse
import ast
import difflib
import hashlib
import json
import re

BASE = Path(__file__).resolve().parent
HEAD = "1c4823c96d1223ced35020124fc4467e92bdf9c5"
TREE = "d62ba5cbf0c34b6c2cd15e7ce6b7713ca0d4b2df"
SOURCE_RUNNER = "60d0af9ba7a55d73419f8d9e951e08e1af9734f7"
SOURCE_RUNNER_TREE = "e460e648d17fdf9196f9c6ca2e15b3aa2ba0edfe"
SOURCE_RUN = 49637204289
SOURCE_JOB = 152874008168

def require(ok, message):
    if not ok:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def pairs(rows):
    value = {}
    for key, item in rows:
        require(key not in value, "duplicate JSON field")
        value[key] = item
    return value

def document(raw):
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))

def literal(tree, name):
    found = [node for node in tree.body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)]
    require(len(found) == 1, "unique top-level literal differs: " + name)
    return ast.literal_eval(found[0].value)

def exact_transport(row, raw):
    require({key: row[key] for key in ("bytes", "sha256", "git_blob")} == pin(raw)
            and row.get("complete_git_readback") is True, "complete published original pin differs")

def bind(reader_raw, result_raw, stderr, declaration):
    old = (BASE / "observe_native_prepare_source53_unbound.py").read_bytes()
    old_workflow = (BASE / "source53_normal_workflow_unbound.yml").read_bytes()
    require(pin(old)["git_blob"] == "edc95f034e556ec57b60d4e4f9c8ba97940b23b9"
            and pin(old_workflow)["git_blob"] == "8f7fcacce16827a1b82e604ec234c2184347cb41",
            "reviewed source53 normal templates differ")
    tree = ast.parse(old)
    reader, result = document(reader_raw), document(result_raw)
    require(reader.get("schema") == "hepta.audit.fixed-source53-original-data-readback.v1"
            and reader.get("status") == "DATA_READBACK_PASS_WITH_ORIGINAL_SOURCE_GATE_PASS"
            and reader.get("data_integrity_passed") is True
            and reader.get("original_source_gate_accepted") is True
            and reader.get("reader_unchanged") is True
            and reader.get("errors") == reader.get("publication_errors") == [],
            "actual source53 data readback is not accepted")
    require(reader["retained_data_after"]["errors"] == []
            and reader["member_count"] == 12
            and 0 < reader["expanded_bytes"] <= 32 << 20,
            "original twelve-member readback or final custody differs")
    for key in ("original_source_gate_reexecuted", "project_code_imported", "native_executed",
                "vm_executed", "worker_executed", "native_construct_qualified", "whole_cold_qualified",
                "whole_native_delivery_qualified", "source_bytes_reread", "historical_physical_stamps_reused_as_current",
                "refs_modified"):
        require(reader.get(key) is False, "data reader has an expanded scope: " + key)
    source = {"head": HEAD, "tree": TREE, "files": 11344, "bytes": 722051881}
    binding = reader["binding"]
    require(binding["source"] == source and binding["original"] == {
        "run_id": SOURCE_RUN, "run_attempt": 1, "job_id": SOURCE_JOB,
        "runner_head": SOURCE_RUNNER, "runner_tree": SOURCE_RUNNER_TREE,
        "runner_branch": "audit/hia-final-common-source53-actions-38b4-v1", "conclusion": "success"},
        "actual source53 run identity differs")
    require(tuple(binding["protocol"]["files"]) == literal(tree, "SOURCE_CONTROL_FILES")
            and tuple(binding["protocol"]["selectors"]) == literal(tree, "SOURCE_TEST_SELECTORS")
            and binding["protocol"]["tests"] == 53,
            "actual source53 member or selector protocol differs")
    expected_gate_checks = {"original_passed", "source_unchanged", "runner_unchanged", "returncode_zero",
                            "no_timeout", "process_group_terminal", "echild", "waitpid_none", "exact_53",
                            "zero_skips", "complete_success_output"}
    require(set(reader["original_gate_checks"]) == expected_gate_checks
            and all(value is True for value in reader["original_gate_checks"].values()),
            "not all complete original source53 success predicates passed")
    require(result["schema"] == "hepta.audit.current1913-authority-entry-actions-source-controls.v1"
            and result["passed"] is True and result["source_only"] is True
            and result["source_unchanged"] is result["runner_unchanged"] is True,
            "actual original source gate did not pass")
    require(result["source_head"] == HEAD and result["source_tree"] == TREE
            and result["source_count"] == source["files"] and result["source_bytes"] == source["bytes"]
            and result["expected_tests"] == 53 and result["test_seconds"] == 180
            and result["cleanup_seconds"] == result["cleanup_escalation_seconds"] == 3,
            "actual original source or owner budgets differ")
    require(tuple(result["all_test_selectors"]) == literal(tree, "SOURCE_TEST_SELECTORS"),
            "actual original selectors differ")
    for key in ("native_executed", "native_construct_qualified", "whole_cold_qualified", "whole_native_delivery_qualified"):
        require(result[key] is False, "original source gate has an expanded native qualification")
    test = result["test"]
    terminal = {"passed": True, "returncode": 0, "tests": 53, "skipped": 0, "timeout": False,
                "group_terminal": True, "echild": True, "waitpid": None}
    require(binding["original_terminal"] == terminal
            and all(test[key] == value and type(test[key]) is type(value)
                    for key, value in terminal.items() if key != "passed"),
            "actual source53 terminal differs")
    require(test["stderr"] == {key: pin(stderr)[key] for key in ("bytes", "sha256")}
            and binding["stderr"] == test["stderr"]
            and re.findall(rb"Ran (\d+) tests? in", stderr) == [b"53"]
            and re.search(rb"\nOK\n?$", stderr) is not None
            and not re.search(rb"skipped=[1-9][0-9]*", stderr),
            "complete actual source53 stderr differs")
    require(result["source_before"] == result["source_after"]
            and result["runner_before"] == result["runner_after"]
            and result["runner_before"]["head"] == SOURCE_RUNNER
            and result["runner_before"]["tree"] == SOURCE_RUNNER_TREE,
            "original source or runner snapshots differ")
    require(result["environment"]["trigger_head"] == SOURCE_RUNNER
            and str(result["environment"]["run_id"]) == str(SOURCE_RUN)
            and str(result["environment"]["run_attempt"]) == "1",
            "original environment differs")
    transport = reader["transport"]
    require({name[len("original/"):] for name in transport if name.startswith("original/")}
            == set(literal(tree, "SOURCE_CONTROL_FILES")), "complete original publication inventory differs")
    require(all(transport["original/" + name].get("complete_git_readback") is True
                for name in literal(tree, "SOURCE_CONTROL_FILES")), "an original member was not fully read back")
    exact_transport(transport["original/RESULT.json"], result_raw)
    exact_transport(transport["original/stderr.bin"], stderr)
    require({key: reader["original_result"][key] for key in ("bytes", "sha256", "git_blob")} == pin(result_raw),
            "actual original result differs from complete data reader")
    require(set(declaration) == {"commit", "path", "bytes", "sha256", "git_blob"}
            and re.fullmatch(r"[0-9a-f]{40}", declaration["commit"]) is not None
            and not Path(declaration["path"]).is_absolute()
            and all(part not in ("", ".", "..") for part in declaration["path"].split("/"))
            and 0 < declaration["bytes"] <= 16 << 20,
            "complete immutable original ZIP locator is required")
    actual_zip = transport["ORIGINAL_ARTIFACT.zip"]
    require(actual_zip["complete_git_readback"] is True
            and {key: declaration[key] for key in ("bytes", "sha256", "git_blob")}
                == {key: actual_zip[key] for key in ("bytes", "sha256", "git_blob")},
            "native consumer ZIP is not the actual original source53 artifact")
    replacements = [("\n" + name + " = None\n", "\n" + name + " = " + repr(value) + "\n") for name, value in (
        ("HEAD", HEAD), ("TREE", TREE), ("SOURCE_COUNT", 11344), ("SOURCE_BYTES", 722051881),
        ("SOURCE_CONTROL_HEAD", SOURCE_RUNNER), ("SOURCE_CONTROL_TREE", SOURCE_RUNNER_TREE),
        ("SOURCE_CONTROL_RUN", SOURCE_RUN), ("SOURCE_CONTROL_JOB", SOURCE_JOB))]
    replacements.append(("'source_control': None", "'source_control': " + repr(declaration)))
    source = old.decode()
    updated = source
    for before, after in replacements:
        require(updated.count(before) == 1, "normal source binding is not unique")
        updated = updated.replace(before, after, 1)
    inverse = updated
    for before, after in reversed(replacements):
        require(inverse.count(after) == 1, "normal binding inverse is not unique")
        inverse = inverse.replace(after, before, 1)
    require(inverse == source, "complete normal binding inverse differs")
    functions = lambda text: {node.name: ast.get_source_segment(text, node) for node in ast.parse(text).body
                              if isinstance(node, ast.FunctionDef)}
    require(functions(updated) == functions(source), "any original normal function changed")
    marker = b"    begin, timed = time.monotonic(), False\n"
    owners = [old[match.start():match.start()+1347] for match in re.finditer(re.escape(marker), old)]
    require(len(owners) == 2 and owners[0] == owners[1]
            and pin(owners[0])["sha256"] == "70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259",
            "original normal process owners differ")
    require(old[-5398:] == updated.encode()[-5398:]
            and pin(old[-5398:])["sha256"] == "a1c77062cc597a1d38a166474e58263ebf8c55bb2cbf838b569c1cb6848416c9",
            "complete original normal finalization differs")
    workflow = old_workflow.decode()
    require(workflow.count("UNBOUND_FINAL_PRODUCT_COMMIT") == 1, "normal workflow source slot differs")
    new_workflow = workflow.replace("UNBOUND_FINAL_PRODUCT_COMMIT", HEAD)
    require(new_workflow.replace(HEAD, "UNBOUND_FINAL_PRODUCT_COMMIT") == workflow, "normal workflow inverse differs")
    review = {"schema": "hia.actual-source53-normal-61-11-binding-review.v1", "status": "BOUND_NOT_ACTIVATED",
              "source_identity": {"head": HEAD, "tree": TREE, "files": 11344, "bytes": 722051881},
              "source53_run": SOURCE_RUN, "source53_job": SOURCE_JOB,
              "actual_source53_reader": pin(reader_raw), "actual_source53_result": pin(result_raw),
              "actual_source53_stderr": pin(stderr), "original_source53_zip": declaration,
              "binding_assignments": 9, "complete_inverse_equal": True,
              "whole_byte_identical_functions": len(functions(source)), "owner_copies": 2, "owner": pin(owners[0]),
              "finally": pin(old[-5398:]), "native_preseed_calls": 61, "normal_prepare_calls": 11,
              "native_executed_by_binder": False, "original_source_gate_reexecuted": False,
              "native_construct_qualified": False, "whole_cold_qualified": False,
              "runner_files": {"observe_native_prepare.py": pin(updated.encode()),
                               ".github/workflows/hia-fresh-preseed-normal.yml": pin(new_workflow.encode())}}
    return {
        "observe_native_prepare.py": updated.encode(), "hia-fresh-preseed-normal.yml": new_workflow.encode(),
        "BINDING_REVIEW.json": (json.dumps(review, indent=2, sort_keys=True) + "\n").encode(),
        "SOURCE.diff": "".join(difflib.unified_diff(source.splitlines(True), updated.splitlines(True),
            fromfile="unbound/observe_native_prepare.py", tofile="bound/observe_native_prepare.py")).encode(),
        "WORKFLOW.diff": "".join(difflib.unified_diff(workflow.splitlines(True), new_workflow.splitlines(True),
            fromfile="unbound/workflow.yml", tofile="bound/workflow.yml")).encode(),
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--stderr", type=Path, required=True)
    parser.add_argument("--zip-declaration", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    outputs = bind(args.reader.read_bytes(), args.result.read_bytes(), args.stderr.read_bytes(),
                   document(args.zip_declaration.read_bytes()))
    require(not args.output.exists(), "normal binding output must be a new directory")
    args.output.mkdir(mode=0o700)
    for name, raw in outputs.items():
        with (args.output / name).open("xb") as stream:
            stream.write(raw)
    print(json.dumps({name: pin(raw) for name, raw in outputs.items()}, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
