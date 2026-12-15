"""Bind the reviewed source53 runner to actual normal-package data only.

This program never imports project modules, executes a product, runs a gate,
uses the network, or changes a Git ref. Its input is an explicitly pinned set
of original data files and the actual final commit/tree. The resulting runner
remains unactivated and grants no source/native/whole-cold qualification.
"""
from pathlib import Path
import argparse
import ast
import difflib
import hashlib
import json
import re
import stat

INPUT_SOURCE = {
    "head": "c5ba1b963bc6c0b993c4b0ed79591526fa154d94",
    "tree": "c15c2f8884d44074892c747485dc8fc753fa0937",
    "files": 11342, "bytes": 709247002,
}
BRANCH = "audit/hia-current53-normal-package-38b4-v1"
AUTHORITY_PATH = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
CONTRACT_PATH = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
AUTHORITY_SHA256 = "08f2fa3ea89c9e0cc62570c21c9a216d2a170a4f6493a380a1d26a55d7c16e2c"
GENERATED = (
    "tools/hia_build_profile_current_package.py",
    "tests/fixtures/hia_build_profile_current_package_v1.json",
    "tests/fixtures/hia_build_profile_current_package_history_v1.json.gz",
)
TEMPLATES = {
    "observer": {"bytes": 19341, "git_blob": "c319a131660f5f70e3b8fa967d284e0b00dc442e"},
    "workflow": {"bytes": 2922, "git_blob": "401d64f2363e70e3c98a725082b8dfd588dd1f17"},
}
OWNER = {"bytes": 2144, "sha256": "676e0ff104eb97552f33198c9104b476e90ff521576f469bf13093f1fa57881e"}
TAIL_SHA256 = "792f340c02ef02bd360ba226de33affe034897d1d7a37477866abd4be4a8ac73"
FIELDS = {"bytes", "sha256", "git_blob", "mode", "inode", "device", "mtime_ns", "ctime_ns", "nlink"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def digest(raw, kind="blob"):
    return hashlib.sha1(kind.encode() + b" " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "git_blob": digest(raw)}

def pairs(rows):
    result = {}
    for key, value in rows:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def document(raw):
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("non-finite JSON")))

def canonical(name):
    return (type(name) is str and name and not name.startswith("/")
            and "\0" not in name and "\\" not in name
            and all(part not in ("", ".", "..") for part in name.split("/")))

def sha(value, length=40):
    return type(value) is str and re.fullmatch("[0-9a-f]{" + str(length) + "}", value) is not None

def ordinary(path, maximum=33554432):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and 0 <= before.st_size <= maximum, "nonordinary data input")
    raw = path.read_bytes()
    after = path.lstat()
    stamp = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
                          value.st_size, value.st_mtime_ns, value.st_ctime_ns)
    require(stamp(before) == stamp(after) and len(raw) == before.st_size, "data input changed")
    return raw

def read_bound(row):
    require(type(row) is dict and set(row) == {"path", "pin"}, "bound data shape differs")
    raw = ordinary(row["path"])
    require(pin(raw) == row["pin"], "complete bound data pin differs")
    return raw

def source_map(raw):
    value = document(raw)
    require(type(value) is dict and set(value) == {"files", "errors"} and value["errors"] == {}
            and type(value["files"]) is dict, "complete original source map differs")
    for name, row in value["files"].items():
        require(canonical(name) and type(row) is dict and set(row) == FIELDS, "source row differs")
        require(all(type(row[key]) is int and row[key] >= 0 for key in FIELDS - {"sha256", "git_blob"})
                and row["mode"] in (0o644, 0o755) and row["nlink"] == 1 and row["inode"] > 0
                and sha(row["sha256"], 64) and sha(row["git_blob"]), "source row identity differs")
    return value["files"]

def merkle(rows):
    root = {}
    for name, row in rows.items():
        require(canonical(name), "noncanonical tree leaf")
        cursor = root
        parts = name.split("/")
        for part in parts[:-1]:
            cursor = cursor.setdefault(part, {})
            require(type(cursor) is dict, "file/tree collision")
        require(parts[-1] not in cursor, "duplicate tree leaf")
        cursor[parts[-1]] = ("100755" if row["mode"] == 0o755 else "100644", row["git_blob"])
    nodes = {}
    def visit(node, prefix):
        body = bytearray()
        for name in sorted(node, key=lambda key: (key + "/" if type(node[key]) is dict else key).encode()):
            value = node[name]
            path = prefix + name
            mode, object_sha = ("40000", visit(value, path + "/")) if type(value) is dict else value
            body.extend(mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(object_sha))
        object_sha = digest(bytes(body), "tree")
        nodes[prefix[:-1]] = object_sha
        return object_sha
    return visit(root, ""), nodes

def check_tree(raw, rows, expected):
    tree = document(raw)
    require(tree.get("sha") == expected and tree.get("truncated") is False
            and type(tree.get("tree")) is list, "actual complete recursive tree differs")
    leaves, directories = {}, {}
    for item in tree["tree"]:
        name = item.get("path")
        require(canonical(name) and sha(item.get("sha")), "invalid actual Git entry")
        require(name not in leaves and name not in directories, "duplicate actual Git entry")
        if item.get("type") == "tree":
            require(item.get("mode") == "040000", "actual directory mode differs")
            directories[name] = item["sha"]
        else:
            require(item.get("type") == "blob" and item.get("mode") in ("100644", "100755")
                    and type(item.get("size")) is int and item["size"] >= 0, "actual source kind differs")
            leaves[name] = item
    require(set(leaves) == set(rows), "final Git and complete original map names differ")
    for name, row in rows.items():
        item = leaves[name]
        require((item["sha"], item["size"], item["mode"]) ==
                (row["git_blob"], row["bytes"], "100755" if row["mode"] == 0o755 else "100644"),
                "final Git leaf differs from actual normal map: " + name)
    actual, nodes = merkle(rows)
    require(actual == expected and directories == {key: value for key, value in nodes.items() if key},
            "complete final Merkle relation differs")
    return len(directories)

def templates(observer_path, workflow_path):
    values = {"observer": ordinary(observer_path), "workflow": ordinary(workflow_path)}
    for key, raw in values.items():
        require({field: pin(raw)[field] for field in ("bytes", "git_blob")} == TEMPLATES[key],
                "reviewed unbound template differs: " + key)
    raw = values["observer"]
    marker = b'\n    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]'
    begin = raw.index(marker) + 1
    end_marker = b'    report["passed"] = True\n'
    end = raw.index(end_marker, begin) + len(end_marker)
    owner = raw[begin:end]
    require({"bytes": len(owner), "sha256": hashlib.sha256(owner).hexdigest()} == OWNER,
            "complete original source owner differs")
    require(hashlib.sha256(raw[-1068:]).hexdigest() == TAIL_SHA256, "complete original tail differs")
    return values

def bind(config, values):
    require(config["schema"] == "hia.actual-normal-final-source53-binding-inputs.v1", "binding schema differs")
    final = config["final_source"]
    require(set(final) == {"head", "tree"} and all(sha(value) for value in final.values()),
            "actual final identity required")
    required = {"normal_reader", "normal_result", "normal_before", "normal_after", "authority",
                "contract", "final_commit", "final_tree", *("output/" + name for name in GENERATED)}
    require(set(config["data"]) == required, "complete data binding inventory differs")
    data = {name: read_bound(row) for name, row in config["data"].items()}
    review, result = document(data["normal_reader"]), document(data["normal_result"])
    require(review.get("schema") == "hepta.normal-package-original-data-publication.v1"
            and review.get("source") == INPUT_SOURCE
            and review.get("status") == "ORIGINAL_NORMAL_PASS_DATA_PUBLISHED",
            "this actual input has no accepted normal package observation")
    for key in ("original_success_accepted", "data_integrity_passed", "publication_complete",
                "complete_success_protocol_verified", "complete_input_map_verified",
                "input_tree_index_verified", "input_raw_commit_verified", "retained_raw_commit_verified",
                "preflight_verified", "complete_original_byte_and_physical_recheck"):
        require(review.get(key) is True, "normal data review is incomplete: " + key)
    for key in ("capture_errors", "validation_errors", "publication_errors", "retained_data_errors"):
        require(review.get(key) == [], "normal data review has errors: " + key)
    environment = review["environment"]
    require(environment["GITHUB_REPOSITORY"] == "TrillionniumFoundation/Hepta"
            and environment["GITHUB_REF"] == "refs/heads/" + BRANCH
            and environment["GITHUB_RUN_ATTEMPT"] == "1"
            and environment["GITHUB_SHA"] == config["normal_run"]["runner_head"]
            and environment["GITHUB_RUN_ID"] == str(config["normal_run"]["run_id"]),
            "normal data run identity differs")
    require(review["original_result"]["pin"] == pin(data["normal_result"])
            and review["source_maps"]["BEFORE.json"]["pin"] == pin(data["normal_before"])
            and review["source_maps"]["AFTER_CONTROLS.json"]["pin"] == pin(data["normal_after"]),
            "normal originals differ from complete reader pins")
    require(result.get("status") == "PASS" and result.get("source_input") == INPUT_SOURCE["head"]
            and result.get("source_tree") == INPUT_SOURCE["tree"]
            and result.get("native_vm_install_or_worker_executed") is False
            and result.get("source_input_files") == INPUT_SOURCE["files"],
            "normal top result differs")
    require(result.get("tests") == {"tests_run": 8, "failures": 0, "errors": 0, "skipped": 0, "successful": True}
            and review.get("tests") == result["tests"], "original eight controls not accepted")
    require(set(result["stages"]) == {"generate", "check", "controls"}, "normal stages incomplete")
    for name, row in result["stages"].items():
        require(review["stages"][name]["original_owner"] == row and row["successful"] is True
                and row["returncode"] == 0 and row["timed_out"] is False
                and row["timeout_seconds"] == 180 and row["cleanup_grace_seconds"] == [3, 3]
                and row["root_process_reaped"] is True and row["exception"] is None
                and row["cleanup_errors"] == [] and row["residual_process_group_after_root_wait"] is False
                and row["process_group_present_after_cleanup"] is False, "original normal owner differs")
    before, after = source_map(data["normal_before"]), source_map(data["normal_after"])
    require(len(before) == INPUT_SOURCE["files"] and sum(row["bytes"] for row in before.values()) == INPUT_SOURCE["bytes"]
            and merkle(before)[0] == INPUT_SOURCE["tree"], "original complete input relation differs")
    changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
    require(changed == sorted(GENERATED) and result["changed_after_generation"] == changed
            and set(after) - set(before) == set(GENERATED[1:]) and not set(before) - set(after)
            and result["check_changes"] == result["control_changes"] == [],
            "actual normal output domain differs")
    for name in GENERATED:
        actual = pin(data["output/" + name])
        require(actual == result["generated_outputs"][name] == review["generated_outputs"][name]
                == {key: after[name][key] for key in ("bytes", "sha256", "git_blob")}
                and after[name]["mode"] == 0o644, "complete normal output differs: " + name)
    directories = check_tree(data["final_tree"], after, final["tree"])
    commit = data["final_commit"]
    require(digest(commit, "commit") == final["head"]
            and commit.split(b"\n", 1)[0] == ("tree " + final["tree"]).encode()
            and [line for line in commit.split(b"\n\n", 1)[0].splitlines() if line.startswith(b"parent ")]
                == [("parent " + INPUT_SOURCE["head"]).encode()], "actual final commit or sole parent differs")
    require(review["generated_tree"] == final["tree"] and review["generated_source_files"] == len(after)
            and review["generated_source_bytes"] == sum(row["bytes"] for row in after.values()),
            "actual final tree is not this normal package output")
    authority, contract = document(data["authority"]), document(data["contract"])
    for key, path in (("authority", AUTHORITY_PATH), ("contract", CONTRACT_PATH)):
        require(pin(data[key]) == {field: after[path][field] for field in ("bytes", "sha256", "git_blob")},
                "actual native relation file differs from final source: " + path)
    require(pin(data["authority"])["sha256"] == AUTHORITY_SHA256
            and authority.get("schema") == "hepta.hia.native-source-authority.v1"
            and len(authority["paths"]) == len(set(authority["paths"])) == 1913
            and all(canonical(name) and name in after for name in authority["paths"]),
            "complete native authority differs")
    require(not set(GENERATED) & set(authority["paths"]), "normal package altered native authority inputs")
    native = contract["source_identity"]["files"]
    require(type(native) is dict and len(native) == 1912
            and set(native) == set(authority["paths"]) - {CONTRACT_PATH}
            and all(sha(value, 64) for value in native.values()), "pending native contract domain differs")
    native_changed = sorted(name for name, old in native.items() if after[name]["sha256"] != old)
    binding = {"head": final["head"], "tree": final["tree"], "source_count": len(after),
               "source_bytes": sum(row["bytes"] for row in after.values()),
               "pending_native_contract": {key: pin(data["contract"])[key] for key in ("bytes", "sha256")},
               "expected_changed_native_inputs": native_changed}
    source = values["observer"].decode()
    replacements = [('    "' + key + '": None,', '    "' + key + '": ' + repr(binding[key]) + ",")
                    for key in ("head", "tree", "source_count", "source_bytes")]
    replacements += [("PENDING_NATIVE_CONTRACT_PIN = None", "PENDING_NATIVE_CONTRACT_PIN = " + repr(binding["pending_native_contract"])),
                     ("EXPECTED_CHANGED_NATIVE_INPUTS = None", "EXPECTED_CHANGED_NATIVE_INPUTS = " + repr(native_changed))]
    updated = source
    for old, new in replacements:
        require(updated.count(old) == 1, "unique source binding location differs")
        updated = updated.replace(old, new, 1)
    restored = updated
    for old, new in reversed(replacements):
        require(restored.count(new) == 1, "unique source inverse location differs")
        restored = restored.replace(new, old, 1)
    require(restored == source, "complete source inverse differs")
    functions = lambda text: {node.name: ast.get_source_segment(text, node)
                              for node in ast.parse(text).body if isinstance(node, ast.FunctionDef)}
    require(functions(updated) == functions(source), "source53 function bytes changed")
    require(updated.encode()[-1068:] == values["observer"][-1068:], "source53 final tail changed")
    workflow = values["workflow"].decode()
    require(workflow.count("UNBOUND_FINAL_SOURCE53_COMMIT") == 1, "workflow source slot differs")
    new_workflow = workflow.replace("UNBOUND_FINAL_SOURCE53_COMMIT", final["head"])
    report = {"schema": "hia.actual-normal-final-source53-binding-review.v1", "status": "BOUND_NOT_ACTIVATED",
              "bindings": binding, "normal_run": config["normal_run"], "input_pins": {key: pin(raw) for key, raw in data.items()},
              "complete_final_tree_verified": True, "final_directories": directories,
              "source53_functions_byte_identical": len(functions(source)), "complete_binding_inverse": True,
              "original_owner": OWNER, "original_tail_bytes": 1068, "original_tail_sha256": TAIL_SHA256,
              "source53_passed": False, "native_executed": False, "whole_cold_qualified": False,
              "all_source_payloads_reread_by_this_mapper": False,
              "scope": "Actual immutable normal maps and final Git identities only; source53 must re-read all actual source bytes.",
              "runner_files": {"observe_current1913.py": pin(updated.encode()),
                               ".github/workflows/hia-current1913-source.yml": pin(new_workflow.encode())}}
    diff = "".join(difflib.unified_diff(source.splitlines(True), updated.splitlines(True),
                                      fromfile="unbound/observe_current1913.py", tofile="bound/observe_current1913.py"))
    return {"observe_current1913.py": updated.encode(),
            ".github/workflows/hia-current1913-source.yml": new_workflow.encode(),
            "BINDING_REVIEW.json": (json.dumps(report, indent=2, sort_keys=True) + "\n").encode(),
            "SOURCE_BINDING.diff": diff.encode()}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observer", required=True, type=Path)
    parser.add_argument("--workflow", required=True, type=Path)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--review-templates", action="store_true")
    args = parser.parse_args()
    values = templates(args.observer, args.workflow)
    if args.review_templates:
        require(args.input is None and args.output is None, "template review has no final bindings or output directory")
        print(json.dumps({"schema": "hia.source53-template-review.v1", "unbound_only": True,
                          "templates": {key: pin(raw) for key, raw in values.items()},
                          "original_owner": OWNER, "tail_bytes": 1068, "tail_sha256": TAIL_SHA256,
                          "product_executed": False, "workflow_activated": False}, sort_keys=True))
        return
    require(args.input is not None and args.output is not None, "actual complete data bindings and new output directory required")
    config_raw = ordinary(args.input)
    outputs = bind(document(config_raw), values)
    require(not args.output.exists(), "binding output must be a new directory")
    args.output.mkdir(mode=0o700)
    for name, raw in outputs.items():
        path = args.output / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
    print(json.dumps({"binding_input": pin(config_raw), "files": {name: pin(raw) for name, raw in outputs.items()},
                      "source53_passed": False, "native_executed": False, "workflow_activated": False}, sort_keys=True))

if __name__ == "__main__":
    main()
