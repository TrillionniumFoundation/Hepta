"""Check all 32 serialized entry reports. Optionally check the original solver inputs."""
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
SCANNER = HERE.parent / "hia_compiler_scanner"
BUFFER = HERE.parent / "hia_compiler_buffer_proof"
HEAD = "6097a49dbc379f6e90c5d2ae87936f5fa9af6dec"
TREE = "1f02e3e1fc4d269c16598d7c5058a1ac500cb6ce"
SUMMARY_SHA = "22ab8220b9d41bbd0e5805ba90c6dd1d61c326dc8e3f095a2de0f8f102129cf7"
TRIALS = ("first", "checked-first", "checked-cross", "checked-local")
TABLES = HERE.parent / "hia_compiler_tables"
PROGRESS = HERE.parent / "hia_compiler_progress"
PARSER = HERE.parent / "hia_compiler_parser"
PASSES = HERE.parent / "hia_compiler_passes"


def require(ok, detail):
    if not ok:
        raise ValueError("inconsistent entry evidence at " + detail)


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()


def profile(entry, tables, tag):
    require(entry["status"] == "b1_seed_entry_progress_checked"
            and entry["b1_seed_entry_profile_checked"] is True and entry["b1_loop_termination_proved"] is True
            and entry["b1_normal_return_proved"] is False and entry["b1_compilation_success_proved"] is False
            and entry["f1_termination_proved"] is False and entry["f0_loop_termination_proved"] is False
            and entry["assumptions"][:-1] == tables["assumptions"], "scope")
    shape = entry["shape"]
    caller = shape["caller"]
    require(caller["source_bytes"] == 468872 and caller["image_format"] == "seed-shared"
            and caller["capacity"] == caller["workspace_bytes"] == 1048576 and caller["workspace_fill"] == 0
            and caller["workspace_sha256"] == digest(bytes(1048576))
            and caller["seed_rebuilt"] is (tag == "first"), "request")
    reject = dict.fromkeys(("b1", "b5", "b56"), 4294967294)
    reject.update(dict.fromkeys(("b3", "b33", "b39", "b43", "b64"), 4294967295))
    require(shape["core_rejection_blocks"] == reject and shape["output_count_block"] == "b65"
            and shape["output_count_offset"] == 56 and shape["abi_rejection_statuses"] == [1, 2, 3, 4],
            "return inventory")
    queries = entry["queries"]
    required = {"seed_profile_abi", "seed_profile_exists", "seed_first_scanner", "seed_header_written",
                "oversized_workspace_rejected", "seed_table_bytes_untouched", "nonzero_arity_survives_prefix",
                "foreign_wrapper_status_and_result"} | {"seed_" + k + "_result" for k in reject.keys() | {"b65"}}
    require(set(queries) == required and len(queries) == 17, "entry queries")
    for k, q in queries.items():
        expected = "sat" if k in ("seed_profile_exists", "nonzero_arity_survives_prefix") else "unsat"
        require(q["result"] == q["replay"] == expected and re.fullmatch("[0-9a-f]{64}", q["sha256"]), k)


def verify(root=None):
    raw = (HERE / "summary.json").read_bytes()
    require(digest(raw) == SUMMARY_SHA, "summary pin")
    summary = json.loads(raw)
    saved = summary["entry"]
    prior = runpy.run_path(str(PARSER / "verify.py"))
    previous_progress = runpy.run_path(str(PROGRESS / "verify.py"))
    previous_tables = runpy.run_path(str(TABLES / "verify.py"))
    previous_tables["verify"]()
    table_template = json.loads((TABLES / "summary.json").read_bytes())["tables"]
    progress_template = json.loads((PROGRESS / "summary.json").read_bytes())["progress"]
    parser_template = json.loads((PARSER / "summary.json").read_bytes())["parser"]
    support = runpy.run_path(str(PASSES / "verify.py"))
    previous = json.loads((PASSES / "summary.json").read_bytes())
    require(set(summary["inputs"]) == set(TRIALS), "inputs")
    # The scanner verifier checks its own pin and all prerequisite reports.
    argv = sys.argv
    try:
        sys.argv = [str(SCANNER / "verify.py")]
        with redirect_stdout(StringIO()):
            earlier = runpy.run_path(sys.argv[0])["saved"]
    finally:
        sys.argv = argv
    if root:
        out = StringIO()
        with redirect_stdout(out):
            runpy.run_path(str(BUFFER / "reconcile.py"))["reconcile"](root)
        current = json.loads(out.getvalue())
        require(current["validation_records"] == 40 and current["checked_query_files"] == 380, "helper files")
        # This revision changed one tracked native helper. Bind its new
        # identity, then recover the previous non-timing digest by changing
        # exactly that field in both copies of the source inventory.
        old = "789022ff0514877512f27fcaf330f14b1bc681f6361e65952047b7b6b8122d39"
        new = "9c70153d11a86b2d1cb9f5c97627fd04a335ed76ae2c8713aecc8099a2f49dc5"
        for name, pin in current["normalized_sha256"].items():
            entry = json.loads((root / "first" / name / "validation.json").read_bytes())
            del entry["elapsed_seconds"]
            for q in entry["obligations"]:
                del q["elapsed_seconds"], q["solver_timeout_ms"]
            def normalized():
                return digest(json.dumps(entry, sort_keys=True, separators=(",", ":")).encode())
            require(normalized() == pin, "current helper")
            for item in (entry, entry["checker"]):
                require(item["source_identity"]["hia_native_helpers.py"] == new, "new helper source")
                item["source_identity"]["hia_native_helpers.py"] = old
            require(normalized() == earlier["fields"]["normalized_sha256"][name], "prior helper")
    for tag in TRIALS:
        record = summary["inputs"][tag]
        helper = deepcopy(earlier["inputs"][tag]["helper"])
        caller, scanner = deepcopy(earlier["caller"]), deepcopy(earlier["scanner"])
        for report in (helper, caller, scanner):
            report.update(head=HEAD, tree=TREE, source_inventory_sha256=saved["source_inventory_sha256"])
        require(record["validation"].keys() == helper["entries"].keys(), "helpers")
        for k, pin in record["validation"].items():
            helper["entries"][k]["validation_sha256"] = pin
        caller["helper_report_sha256"] = digest(encode(helper))
        scanner["caller_report_sha256"] = digest(encode(caller))
        scanner["queries"]["f31_b6_step"]["sha256"] = "6f2c2a448c428616bba45e18eda5e20e86f214cf061af7a9f6c130987beb6469"
        passes = dict(deepcopy(previous["passes"]), scanner_report_sha256=digest(encode(scanner)),
                      head=HEAD, tree=TREE, source_inventory_sha256=saved["source_inventory_sha256"])
        require(set(record["pass_digests"]) == {"f111_b4_frame", "f111_b4_step"}, "pass variants")
        for key, pin in record["pass_digests"].items():
            allowed = {previous["passes"]["queries"][key]["sha256"]}
            allowed.update(v["variants"][key] for v in previous["inputs"].values() if key in v["variants"])
            require(pin in allowed, "unknown pass encoding")
            passes["queries"][key]["sha256"] = pin
        parser = dict(deepcopy(parser_template), pass_report_sha256=digest(encode(passes)),
                      head=HEAD, tree=TREE, source_inventory_sha256=saved["source_inventory_sha256"])

        def variants(section, obj):
            for key, pin in record[section + "_variants"].items():
                baseline = obj["queries"][key]["sha256"]
                matches = [other for other in TRIALS if key not in summary["inputs"][other][section + "_variants"]]
                require(matches and baseline != pin, "missing baseline for " + key)
                obj["queries"][key]["sha256"] = pin
                if root:
                    normalize = support["canonical"]
                    folder = {"tables": "table", "seed-entry": "entry"}.get(section, section)
                    relative = Path(folder + "-queries") / (key + ".smt2")
                    base = (root / matches[0] / relative).read_bytes()
                    require(digest(base) == baseline and normalize((root / tag / relative).read_bytes()) ==
                            normalize(base), "different formula " + key)

        variants("parser", parser)
        prior["profile"](parser, passes, scanner)
        progress = dict(deepcopy(progress_template), parser_report_sha256=digest(encode(parser)),
                        head=HEAD, tree=TREE, source_inventory_sha256=saved["source_inventory_sha256"])
        variants("progress", progress)
        previous_progress["profile"](progress, parser)
        tables = dict(deepcopy(table_template), progress_report_sha256=digest(encode(progress)),
                      head=HEAD, tree=TREE, source_inventory_sha256=saved["source_inventory_sha256"])
        variants("tables", tables)
        previous_tables["profile"](tables, progress)
        entry = dict(deepcopy(saved), table_report_sha256=digest(encode(tables)))
        entry["shape"]["caller"]["seed_rebuilt"] = tag == "first"
        variants("seed-entry", entry)
        profile(entry, tables, tag)
        for name, obj in (("report", helper), ("f0-calls", caller), ("scanner", scanner), ("passes", passes),
                          ("parser", parser), ("progress", progress), ("tables", tables), ("seed-entry", entry)):
            raw = encode(obj)
            require(digest(raw) == record[name], name + " receipt")
            require(obj["head"] == HEAD and obj["tree"] == TREE and all(obj[k] == helper[k]
                    for k in ("core_sha256", "object_sha256", "final_image_sha256")), "input identity")
            require(all(obj[k] is False for k in ("f0_refinement_proved", "whole_compiler_semantics_proved",
                                                  "execution_authority_granted", "compiler_executed")), "authority")
            if root:
                require(raw == (root / tag / (name + ".json")).read_bytes(), name + " raw report")
        if root:
            for key, report in (("caller", caller), ("scanner", scanner), ("pass", passes), ("parser", parser), ("progress", progress), ("tables", tables), ("seed-entry", entry)):
                support["verify_files"](root / tag, {"tables": "table", "seed-entry": "entry"}.get(key, key), report["queries"])
            for filename, key in (("compiler.o", "object_sha256"), ("compiler.so", "final_image_sha256")):
                require(digest((root / tag / filename).read_bytes()) == helper[key], filename)
    return dict(trials=4, reports=32, recorded_replays=25180, original_queries_checked=25180 if root else 0,
                entry_queries_per_trial=17, b1_loop_termination_proved=True, b1_normal_return_proved=False,
                f1_termination_proved=False, f0_loop_termination_proved=False, whole_compiler_semantics_proved=False)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("usage: verify.py [ORIGINAL_FOUR_PASS_DIRECTORY]")
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True) if len(sys.argv) == 2 else None), sort_keys=True))
