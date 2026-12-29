"""Check all 20 serialized parser reports. Optionally check the original solver inputs."""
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
HEAD = "d133a7197eb91e3e6b102bb5ce78d8c4f870fd4f"
TREE = "ff4a547219112aa7f0fdf652840c238c0e022300"
SUMMARY_SHA = "c20be2d10b3957dd357565aa6b8cfc35d52aaf3caf4bdef04f3674db71cbafa7"
TRIALS = ("first", "checked-first", "checked-cross", "checked-local")
PASSES = HERE.parent / "hia_compiler_passes"


def require(ok, detail):
    if not ok:
        raise ValueError("inconsistent parser evidence: " + detail)


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()


def profile(report, passes, scanner):
    require(report["status"] == "parser_steps_and_line_cursor_checked" and report["f1_steps_checked"] is True
            and report["f1_termination_proved"] is False and report["f0_loop_termination_proved"] is False
            and len(report["open_obligations"]) == 3, "scope")
    shape = report["shape"]
    require(shape["entry_site"] == {"block": "b31", "target": "f1", "pc": 17197}
            and passes["shape"]["open_sites"] == [shape["entry_site"]], "caller")
    stack = shape["stack"]
    require((stack["reserved_bytes"], stack["maximum_charged_bytes"], stack["recursive_bound"]) ==
            (65536, 62736, 8), "stack")
    funcs = shape["functions"]
    older = {**scanner["shape"]["functions"], **passes["shape"]["functions"]}
    helpers = {"f15", "f26", "f35", "f36", "f37", "f38", "f39", "f44", "f55", "f91"}
    names = funcs.keys() | older.keys() | helpers
    require(len(funcs) == 71 and names == {"f" + str(i) for i in range(1, 126)}, "body coverage")
    expected = {"pass_stack_exists", "pass_stack_reservation", "f35_cursor"}
    expected.update(k + "_stack_layout" for k in (funcs.keys() | older.keys() | {"f0"}))
    for name in ("f110", "f31", "f30", "f111", "f112", "f113", "f117", "f118", "f119"):
        expected.add(name + "_initial_cursor")
        for b in (funcs.get(name) or older[name])["blocks"]:
            expected.update({name + "_" + b + "_cursor", name + "_" + b + "_cursor_exists"})
    counts = {k: 0 for k in ("internal_instructions", "blocks", "source_operations",
                             "internal_calls", "memset_calls", "ranked_components")}
    unresolved, seen, graph = [], set(), {}
    for name, fn in funcs.items():
        expected.add(name + "_entry")
        counts["blocks"] += len(fn["blocks"])
        counts["source_operations"] += fn["source_operations"]
        counts["internal_instructions"] += fn["internal_instructions"]
        require(not fn["recursive_sites"] and re.fullmatch("[0-9a-f]{64}", fn["linked_span_sha256"]), name)
        end, targets = None, {}
        for key, block in sorted(fn["blocks"].items(), key=lambda t: t[1]["interval"][0]):
            expected.update({name + "_" + key + "_step", name + "_" + key + "_exists"})
            start, stop = block["interval"]
            require(start < stop and end in (None, start), "interval")
            end = stop
            for e in block["events"]:
                target, pc = e["target"], e["pc"]
                require(start <= pc < stop and pc not in seen, "address")
                seen.add(pc)
                targets[target] = targets.get(target, 0) + 1
                if target == "memset":
                    require(name == "f1" and key == "b7" and e["kind"] == "libc" and e["argument_words"] == 3,
                            "memset site")
                    counts["memset_calls"] += 1
                else:
                    require(target in names and e["kind"] == "verified" and e["argument_words"] >= 1, "target")
                    counts["internal_calls"] += 1
        require(targets == fn["targets"], name + " transfers")
        graph[name] = set(targets) & funcs.keys()
        for row in fn["ranks"]:
            if row["direction"] == "open":
                require("strict" not in row and bool(row["cut"]), "open rank")
                unresolved.append([name, row["header"]])
            else:
                require(row["direction"] in ("increase", "decrease", "line_cursor") and bool(row["strict"]),
                        "rank direction")
                counts["ranked_components"] += 1
    while graph:
        ready = {k for k, v in graph.items() if not v}
        require(ready, "recursive parser subtree")
        graph = {k: v - ready for k, v in graph.items() if k not in ready}
    require(counts == dict(internal_instructions=67027, blocks=1017, source_operations=4909,
                           internal_calls=1157, memset_calls=3, ranked_components=35)
            and counts == {k: shape[k] for k in counts}, "totals")
    require(sorted(unresolved) == shape["open_components"] == [["f1", "b32"], ["f11", "b1"], ["f3", "b21"]],
            "open components")
    line, inner = funcs["f119"]["ranks"]
    require(line["direction"] == "line_cursor" and line["strict"] == [["b23", "b1"]]
            and inner["strict"] == [["b20", "b17"]], "line progress")
    require(funcs["f1"]["blocks"]["b7"]["trap_guards"] == 6, "fill guards")
    queries = report["queries"]
    require(set(queries) == expected and len(queries) == 2481, "obligations")
    for k, q in queries.items():
        require(q["result"] == q["replay"] == ("sat" if k.endswith("_exists") else "unsat")
                and re.fullmatch("[0-9a-f]{64}", q["sha256"]), k)


def verify(root=None):
    raw = (HERE / "summary.json").read_bytes()
    require(digest(raw) == SUMMARY_SHA, "summary pin")
    summary = json.loads(raw)
    saved = summary["parser"]
    support = runpy.run_path(str(PASSES / "verify.py"))
    support["verify"]()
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
        parser = dict(deepcopy(saved), pass_report_sha256=digest(encode(passes)))
        for key, pin in record["variants"].items():
            parser["queries"][key]["sha256"] = pin
            if root:
                normalize = support["canonical"]
                relative = Path("parser-queries") / (key + ".smt2")
                require(normalize((root / tag / relative).read_bytes()) ==
                        normalize((root / "first" / relative).read_bytes()), "different formula " + key)
        profile(parser, passes, scanner)
        for name, obj in (("report", helper), ("f0-calls", caller), ("scanner", scanner), ("passes", passes),
                          ("parser", parser)):
            raw = encode(obj)
            require(digest(raw) == record[name], name + " receipt")
            require(obj["head"] == HEAD and obj["tree"] == TREE and all(obj[k] == helper[k]
                    for k in ("core_sha256", "object_sha256", "final_image_sha256")), "input identity")
            require(all(obj[k] is False for k in ("f0_refinement_proved", "whole_compiler_semantics_proved",
                                                  "execution_authority_granted", "compiler_executed")), "authority")
            if root:
                require(raw == (root / tag / (name + ".json")).read_bytes(), name + " raw report")
        if root:
            for key, report in (("caller", caller), ("scanner", scanner), ("pass", passes), ("parser", parser)):
                support["verify_files"](root / tag, key, report["queries"])
            for filename, key in (("compiler.o", "object_sha256"), ("compiler.so", "final_image_sha256")):
                require(digest((root / tag / filename).read_bytes()) == helper[key], filename)
    return dict(trials=4, reports=20, recorded_replays=19332, original_queries_checked=19332 if root else 0,
                parser_queries_per_trial=2481, parser_ranked_components=35, open_parser_components=3,
                f1_termination_proved=False, f0_loop_termination_proved=False, whole_compiler_semantics_proved=False)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("usage: verify.py [ORIGINAL_FOUR_PASS_DIRECTORY]")
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True) if len(sys.argv) == 2 else None), sort_keys=True))
