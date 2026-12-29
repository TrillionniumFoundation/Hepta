"""Check all 36 serialized fill reports. Optionally check the original solver inputs."""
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
HEAD = "baa99c30d12db9442b8d859d6e9145b104778c9c"
TREE = "2b62be32dfa46fd45a41af8e0ca35f9bbc449701"
SUMMARY_SHA = "6456c2f554b8887aa5f6a0151756c7b36f7f78838c77215e670a27d03c6310e8"
TRIALS = ("first", "checked-first", "checked-cross", "checked-local")
ENTRY = HERE.parent / "hia_compiler_seed_entry"
TABLES = HERE.parent / "hia_compiler_tables"
PROGRESS = HERE.parent / "hia_compiler_progress"
PARSER = HERE.parent / "hia_compiler_parser"
PASSES = HERE.parent / "hia_compiler_passes"


def require(ok, detail):
    if not ok:
        raise ValueError("inconsistent fill evidence at " + detail)


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()


def profile(fill, entry):
    require(fill["status"] == "core_fill_progress_and_b3_capture_checked"
            and fill["fill_5a_core_loop_termination_proved"] is True and fill["b3_normal_return_observed"] is True
            and fill["b3_flat_machine_termination_proved"] is False and fill["b3_normal_return_proved"] is False
            and fill["f1_termination_proved"] is False and fill["f0_loop_termination_proved"] is False
            and fill["assumptions"][:-1] == entry["assumptions"][:-2], "scope")
    shape, obs = fill["shape"], fill["observed"]
    require(shape["workspace_fill"] == 90 and shape["initial_word"] == int("5a" * 8, 16)
            and shape["parameter_abort_precedes_store"] is True and shape["arity_bounded_at_result_lookup"] is True
            and len(shape["signature_paths"]) == 8, "signature control")
    FLAT_BYTES = 628108
    FLAT_SHA = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
    HEADER = {"0": 468872, "8": 0, "16": 0, "24": 468872, "40": 0, "48": 2, "56": 628108,
              "64": 126, "72": 125, "80": 1520, "88": 1519, "96": 31, "104": 0, "112": 8057,
              "224": 3612, "248": 128054, "1024": 126}
    files = obs["files"]
    require(obs["workspace_fills"] == [0, 0, 90] and obs["observed_images_equal"] is True
            and obs["flat_bytes"] == obs["observed_return_u32"] == FLAT_BYTES
            and obs["observed_headers"] == HEADER and obs["flat_sha256"] == FLAT_SHA, "B3 capture")
    require(len(files) == 22 and files["B0.so"] == entry["final_image_sha256"]
            and all(re.fullmatch("[0-9a-f]{64}", v) for v in files.values()), "file inventory")
    for k in ("B1", "B2", "B3"):
        require(files[k + ".image.bin"] == FLAT_SHA and files[k + ".input.bin"] == files["B1.input.bin"]
                and files[k + ".output.bin"] == files["B1.output.bin"]
                and files[k + ".stderr.log"] == digest(b""), k + " image")
    queries = fill["queries"]
    require(len(queries) == 231 and {"fill_initial", "fill_outside_old_bounds", "initial_parameter_stops",
            "initial_parameter_exists", "f94_b4_fill"}.issubset(queries), "fill queries")
    for k, q in queries.items():
        expected = "sat" if k.endswith("_exists") else "unsat"
        require(q["result"] == q["replay"] == expected and re.fullmatch("[0-9a-f]{64}", q["sha256"]), k)

def verify(root=None):
    raw = (HERE / "summary.json").read_bytes()
    require(digest(raw) == SUMMARY_SHA, "summary pin")
    summary = json.loads(raw)
    saved = summary["fill"]
    prior = runpy.run_path(str(PARSER / "verify.py"))
    previous_progress = runpy.run_path(str(PROGRESS / "verify.py"))
    previous_tables = runpy.run_path(str(TABLES / "verify.py"))
    previous_entry = runpy.run_path(str(ENTRY / "verify.py"))
    previous_entry["verify"]()
    entry_template = json.loads((ENTRY / "summary.json").read_bytes())["entry"]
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
        entry = dict(deepcopy(entry_template), table_report_sha256=digest(encode(tables)),
                     head=HEAD, tree=TREE, source_inventory_sha256=saved["source_inventory_sha256"])
        entry["shape"]["caller"]["seed_rebuilt"] = tag == "first"
        variants("seed-entry", entry)
        previous_entry["profile"](entry, tables, tag)
        fill = dict(deepcopy(saved), entry_report_sha256=digest(encode(entry)))
        variants("fill", fill)
        profile(fill, entry)
        for name, obj in (("report", helper), ("f0-calls", caller), ("scanner", scanner), ("passes", passes),
                          ("parser", parser), ("progress", progress), ("tables", tables), ("seed-entry", entry), ("fill", fill)):
            raw = encode(obj)
            require(digest(raw) == record[name], name + " receipt")
            require(obj["head"] == HEAD and obj["tree"] == TREE and all(obj[k] == helper[k]
                    for k in ("core_sha256", "object_sha256", "final_image_sha256")), "input identity")
            require(all(obj[k] is False for k in ("f0_refinement_proved", "whole_compiler_semantics_proved",
                                                  "execution_authority_granted", "compiler_executed")), "authority")
            if root:
                require(raw == (root / tag / (name + ".json")).read_bytes(), name + " raw report")
        if root:
            for key, report in (("caller", caller), ("scanner", scanner), ("pass", passes), ("parser", parser), ("progress", progress), ("tables", tables), ("seed-entry", entry), ("fill", fill)):
                support["verify_files"](root / tag, {"tables": "table", "seed-entry": "entry"}.get(key, key), report["queries"])
            for filename, key in (("compiler.o", "object_sha256"), ("compiler.so", "final_image_sha256")):
                require(digest((root / tag / filename).read_bytes()) == helper[key], filename)
    return dict(trials=4, reports=36, recorded_replays=26104, original_queries_checked=26104 if root else 0,
                fill_queries_per_trial=231, b3_normal_return_observed=True, b3_normal_return_proved=False,
                fill_5a_core_loop_termination_proved=True, entry_queries_per_trial=17, b1_loop_termination_proved=True, b1_normal_return_proved=False,
                f1_termination_proved=False, f0_loop_termination_proved=False, whole_compiler_semantics_proved=False)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("usage: verify.py [ORIGINAL_FOUR_PASS_DIRECTORY]")
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True) if len(sys.argv) == 2 else None), sort_keys=True))
