"""Check all 24 serialized progress reports. Optionally check the original solver inputs."""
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
HEAD = "080eca9bd85e3c0237dec7e9aea76360071ad229"
TREE = "c9fdc713ddd88cb15d6eda18ec868e59966cefa1"
SUMMARY_SHA = "e546def2353e78683769c87a6b7a32204f93f25564a4140541d195dae7300d1d"
TRIALS = ("first", "checked-first", "checked-cross", "checked-local")
PARSER = HERE.parent / "hia_compiler_parser"
PASSES = HERE.parent / "hia_compiler_passes"


def require(ok, detail):
    if not ok:
        raise ValueError("inconsistent progress evidence at " + detail)


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()


def profile(progress, parser):
    require(progress["status"] == "conditional_parser_progress_checked" and progress["f1_steps_checked"] is True
            and progress["f1_termination_proved"] is False and progress["f0_loop_termination_proved"] is False
            and progress["assumptions"] == parser["assumptions"] and len(progress["open_obligations"]) == 2, "scope")
    shape = progress["shape"]
    require(shape["entry_site"] == parser["shape"]["entry_site"] and shape["nonleaf_bodies"] == 96
            and shape["preserved_on_f1_return"] == [432] and shape["f1_progress_if_no_error"] == 64
            and shape["conditional_components"] == parser["shape"]["open_components"], "progress profile")
    expected = [("f59", "b23", 389221, 4294967295), ("f94", "b4", 511351, 3)]
    functions = parser["shape"]["functions"]
    for row, (name, key, pc, maximum) in zip(shape["table_requirements"], expected, strict=True):
        require(row == dict(function=name, block=key, pc=pc, maximum=maximum, target="f37")
                and functions[name]["blocks"][key]["events"][0] ==
                dict(target="f37", pc=pc, argument_words=3, kind="verified"), "table site")
    queries = progress["queries"]
    require(len(queries) == 953 and {"f1_caller_contract", "f1_progress_exists", "f59_unbounded_parameter_exists",
                                    "f94_unbounded_result_exists"} <= queries.keys(), "progress queries")
    for name in ("f1", "f3", "f6", "f11"):
        require(name + "_progress_entry" in queries, name)
        for key, block in functions[name]["blocks"].items():
            base = name + "_" + key + "_progress"
            require(base in queries and base + "_exists" in queries, base)
            if any(e["target"] in ("f26", "f36", "f37", "f38", "f39") for e in block["events"]):
                require(base + "_loans" in queries, "loan " + base)
    for key in functions["f94"]["blocks"]:
        require("f94_" + key + "_results" in queries, key)
    for k, q in queries.items():
        require(q["result"] == q["replay"] == ("sat" if k.endswith("_exists") else "unsat")
                and re.fullmatch("[0-9a-f]{64}", q["sha256"]), k)


def verify(root=None):
    raw = (HERE / "summary.json").read_bytes()
    require(digest(raw) == SUMMARY_SHA, "summary pin")
    summary = json.loads(raw)
    saved = summary["progress"]
    prior = runpy.run_path(str(PARSER / "verify.py"))
    prior["verify"]()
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
                    relative = Path(section + "-queries") / (key + ".smt2")
                    require(normalize((root / tag / relative).read_bytes()) ==
                            normalize((root / "first" / relative).read_bytes()), "different formula " + key)

        variants("parser", parser)
        prior["profile"](parser, passes, scanner)
        progress = dict(deepcopy(saved), parser_report_sha256=digest(encode(parser)))
        variants("progress", progress)
        profile(progress, parser)
        for name, obj in (("report", helper), ("f0-calls", caller), ("scanner", scanner), ("passes", passes),
                          ("parser", parser), ("progress", progress)):
            raw = encode(obj)
            require(digest(raw) == record[name], name + " receipt")
            require(obj["head"] == HEAD and obj["tree"] == TREE and all(obj[k] == helper[k]
                    for k in ("core_sha256", "object_sha256", "final_image_sha256")), "input identity")
            require(all(obj[k] is False for k in ("f0_refinement_proved", "whole_compiler_semantics_proved",
                                                  "execution_authority_granted", "compiler_executed")), "authority")
            if root:
                require(raw == (root / tag / (name + ".json")).read_bytes(), name + " raw report")
        if root:
            for key, report in (("caller", caller), ("scanner", scanner), ("pass", passes), ("parser", parser), ("progress", progress)):
                support["verify_files"](root / tag, key, report["queries"])
            for filename, key in (("compiler.o", "object_sha256"), ("compiler.so", "final_image_sha256")):
                require(digest((root / tag / filename).read_bytes()) == helper[key], filename)
    return dict(trials=4, reports=24, recorded_replays=23144, original_queries_checked=23144 if root else 0,
                progress_queries_per_trial=953, conditional_components=3, unresolved_table_bounds=2,
                f1_termination_proved=False, f0_loop_termination_proved=False, whole_compiler_semantics_proved=False)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("usage: verify.py [ORIGINAL_FOUR_PASS_DIRECTORY]")
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True) if len(sys.argv) == 2 else None), sort_keys=True))
