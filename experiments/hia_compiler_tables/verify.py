"""Check all 28 serialized table reports. Optionally check the original solver inputs."""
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
HEAD = "5765a0be83ace860ec18b18a46dfd33c679620a5"
TREE = "7329677cfb5c82289b76f027807b6ff392c8aceb"
SUMMARY_SHA = "c6edd7ead2e823fbf5a72fc27df3a282a8942635ad088b526e358475691eb6e6"
TRIALS = ("first", "checked-first", "checked-cross", "checked-local")
PROGRESS = HERE.parent / "hia_compiler_progress"
PARSER = HERE.parent / "hia_compiler_parser"
PASSES = HERE.parent / "hia_compiler_passes"


def require(ok, detail):
    if not ok:
        raise ValueError("inconsistent table evidence at " + detail)


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()


def profile(tables, progress):
    require(tables["status"] == "zero_workspace_loop_progress_checked" and tables["f1_steps_checked"] is True
            and tables["f1_termination_proved"] is False and tables["f0_loop_termination_proved"] is False
            and tables["zero_workspace_f0_loop_termination_proved"] is True
            and tables["zero_workspace_f1_termination_from_f0_proved"] is True
            and tables["assumptions"] == [*progress["assumptions"], "initial f0 workspace of 1048576 zero bytes"]
            and len(tables["open_obligations"]) == 2, "scope")
    shape = tables["shape"]
    require(shape["entry_site"] == progress["shape"]["entry_site"] and shape["nonleaf_bodies"] == 115
            and shape["entry_workspace"] == {"bytes": 1048576, "fill": 0}
            and (shape["arity_slots"], shape["parameter_slots"]) == (128, 24576)
            and shape["resolved_in_profile"] == progress["shape"]["table_requirements"]
            and shape["components"] == progress["shape"]["conditional_components"], "table facts")
    queries = tables["queries"]
    required = {"zero_tables", "arity_slot_exists", "parameter_slot_exists", "slots_in_workspace",
                "f36_aligned_slot_update", "invalid_slot_exists", "separate_4_byte_store", "separate_8_byte_store",
                "f59_b23_table_lookup", "f94_b4_table_lookup", "f103_b0_table_lookup", "f2_b15_table", "f93_b18_table"}
    require(len(queries) == 492 and required <= queries.keys(), "table queries")
    for k, q in queries.items():
        require(q["result"] == q["replay"] == ("sat" if k.endswith("_exists") else "unsat")
                and re.fullmatch("[0-9a-f]{64}", q["sha256"]), k)


def verify(root=None):
    raw = (HERE / "summary.json").read_bytes()
    require(digest(raw) == SUMMARY_SHA, "summary pin")
    summary = json.loads(raw)
    saved = summary["tables"]
    prior = runpy.run_path(str(PARSER / "verify.py"))
    previous_progress = runpy.run_path(str(PROGRESS / "verify.py"))
    previous_progress["verify"]()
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
                obj["queries"][key]["sha256"] = pin
                if root:
                    normalize = support["canonical"]
                    relative = Path(("table" if section == "tables" else section) + "-queries") / (key + ".smt2")
                    require(normalize((root / tag / relative).read_bytes()) ==
                            normalize((root / "first" / relative).read_bytes()), "different formula " + key)

        variants("parser", parser)
        prior["profile"](parser, passes, scanner)
        progress = dict(deepcopy(progress_template), parser_report_sha256=digest(encode(parser)),
                        head=HEAD, tree=TREE, source_inventory_sha256=saved["source_inventory_sha256"])
        variants("progress", progress)
        previous_progress["profile"](progress, parser)
        tables = dict(deepcopy(saved), progress_report_sha256=digest(encode(progress)))
        variants("tables", tables)
        profile(tables, progress)
        for name, obj in (("report", helper), ("f0-calls", caller), ("scanner", scanner), ("passes", passes),
                          ("parser", parser), ("progress", progress), ("tables", tables)):
            raw = encode(obj)
            require(digest(raw) == record[name], name + " receipt")
            require(obj["head"] == HEAD and obj["tree"] == TREE and all(obj[k] == helper[k]
                    for k in ("core_sha256", "object_sha256", "final_image_sha256")), "input identity")
            require(all(obj[k] is False for k in ("f0_refinement_proved", "whole_compiler_semantics_proved",
                                                  "execution_authority_granted", "compiler_executed")), "authority")
            if root:
                require(raw == (root / tag / (name + ".json")).read_bytes(), name + " raw report")
        if root:
            for key, report in (("caller", caller), ("scanner", scanner), ("pass", passes), ("parser", parser), ("progress", progress), ("tables", tables)):
                support["verify_files"](root / tag, "table" if key == "tables" else key, report["queries"])
            for filename, key in (("compiler.o", "object_sha256"), ("compiler.so", "final_image_sha256")):
                require(digest((root / tag / filename).read_bytes()) == helper[key], filename)
    return dict(trials=4, reports=28, recorded_replays=25112, original_queries_checked=25112 if root else 0,
                table_queries_per_trial=492, zero_workspace_f0_loop_termination_proved=True,
                f1_termination_proved=False, f0_loop_termination_proved=False, whole_compiler_semantics_proved=False)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("usage: verify.py [ORIGINAL_FOUR_PASS_DIRECTORY]")
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True) if len(sys.argv) == 2 else None), sort_keys=True))
