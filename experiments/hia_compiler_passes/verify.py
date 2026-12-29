"""Check all 16 serialized stage-eight reports. Optionally check the original solver inputs."""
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
HEAD = "9d09dd2fe6974e26d95beec95fe51ce002852f70"
TREE = "95061afc1e0d61eb91c6b8a3c6fe0c8702c926d5"
SUMMARY_SHA = "6b8b7db504e28e3857387cca843049424499b7729ba41c9205f37be41b644c33"
TRIALS = ("first", "checked-first", "checked-cross", "checked-local")
SITES = {"b9": "f22", "b12": "f111", "b18": "f120", "b19": "f40", "b22": "f107",
         "b25": "f13", "b37": "f12", "b42": "f121", "b45": "f81", "b47": "f123",
         "b48": "f41", "b51": "f109"}


def require(ok, detail):
    if not ok:
        raise ValueError("inconsistent pass evidence: " + detail)


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()


def canonical(raw):
    """Expand SMT-LIB let names and sort only commutative Boolean operands."""
    # Only the two pinned inputs under comparison are in scope. Neither
    # contains quoted symbols, string literals or comments.
    require(not set(b'|";') & set(raw), "unexpected syntax")
    tokens = iter(re.findall(rb"[^()\s]+|[()]", raw))

    def parse(word):
        if word != b"(":
            return word
        values = []
        while (word := next(tokens)) != b")":
            values.append(parse(word))
        return values

    def key(expr, env):
        if isinstance(expr, bytes):
            return env.get(expr, sha256(b"symbol " + expr).digest())
        if expr and expr[0] == b"let":
            require(len(expr) == 3, "malformed let")
            added = {name: key(value, env) for name, value in expr[1]}
            return key(expr[2], {**env, **added})
        fields = [key(item, env) for item in expr]
        if expr and expr[0] in (b"and", b"or"):
            fields[1:] = sorted(fields[1:])
        return sha256(b"list " + b"".join(fields)).digest()

    return digest(b"".join(key(parse(token), {}) for token in tokens))


def verify_files(folder, section, queries):
    directory = folder / (section + "-queries")
    require({p.name for p in directory.iterdir()} == {k + ".smt2" for k in queries}, section + " inventory")
    for name, row in queries.items():
        raw = (directory / (name + ".smt2")).read_bytes()
        require(digest(raw) == row["sha256"], section + " " + name)
        if section == "scanner" and name == "f31_b6_step":
            # The older serialization put this disjunct first. Reconstruct
            # the old bytes and check the exact historical digest as well.
            alt = raw.replace(b"(or (and a!14 a!15) a!16 (not a!14))",
                              b"(or (not a!14) (and a!14 a!15) a!16)")
            require(digest(alt) == "804fa5b1f470cc3a29069b004267e69813b56bb6523e49fd0f76e0d1f98189e3",
                    "scanner disjunct order")


def profile(report, caller, scanner):
    require(report["status"] == "pass_closures_and_conditional_progress_checked" and
            report["schema"] == "hepta.hia.selfhost-pass-composition.v1", "scope")
    require(len(report["open_obligations"]) == 3 and len(report["assumptions"]) == 3, "conditions")
    shape, proof = report["shape"], report["queries"]
    pending = {event["pc"]: (key, event["target"]) for key, block in caller["shape"]["blocks"].items()
               for event in block["events"] if event["kind"] == "open"}
    require(len(pending) == 24, "original calls")
    covered = scanner["shape"]["caller_sites"]
    require(len(covered) == 11 and len(shape["caller_sites"]) == 12, "checked sites")
    for site in covered + shape["caller_sites"]:
        require(pending.pop(site["pc"], None) == (site["block"], site["target"]), "linked call")
    require({s["block"]: s["target"] for s in shape["caller_sites"]} == SITES, "direct targets")
    require(pending == {17197: ("b31", "f1")} and
            shape["open_sites"] == [{"block": "b31", "target": "f1", "pc": 17197}], "open parser")
    outer, inner = shape["conditional_ranks"]
    require(outer["strict"] == [["b61", "b7"], ["b62", "b7"]]
            and inner["strict"] == [["b31", "b28"]], "conditional edges")
    stack = shape["stack"]
    require((stack["reserved_bytes"], stack["maximum_charged_bytes"], stack["recursive_bound"]) ==
            (49152, 40992, 8), "stack composition")
    funcs = shape["functions"]
    require(len(funcs) == 39 and set(SITES.values()) <= funcs.keys(), "body inventory")
    counts = [sum(len(f["blocks"]) for f in funcs.values()),
              sum(f["source_operations"] for f in funcs.values()),
              sum(f["internal_instructions"] for f in funcs.values()),
              sum(len(f["ranks"]) for f in funcs.values()),
              sum(sum(f["targets"].values()) for f in funcs.values())]
    require(counts == [322, 1866, 23239, 22, 568] ==
            [shape[k] for k in ("blocks", "source_operations", "internal_instructions",
                                "ranked_components", "call_sites")], "body counts")
    helpers = {"f26", "f35", "f36", "f37", "f38", "f39", "f44"}
    old = scanner["shape"]["functions"]
    expected = {k + "_frame" for k in helpers}
    expected.update({"f25_padding", "f42_disabled_stall", "f42_disabled_stall_exists",
                     "pass_stack_exists", "pass_stack_reservation", "f1_stall_exists",
                     "f1_retry_reset_exists", "f0_b31_f1_arguments"})
    expected.update(k + "_stack_layout" for k in funcs.keys() | old.keys() | {"f0"})
    expected.update("f0_" + k + "_" + target + "_admitted" for k, target in SITES.items())
    expected.update("f0_" + k + suffix for k in outer["members"] for suffix in ("_rank", "_rank_exists"))
    for name, fn in {**old, **funcs}.items():
        if name in funcs:
            expected.add(name + "_entry")
            require(len(fn["recursive_sites"]) == int(name == "f45"), "recursive calls")
            require(len(fn["linked_span_sha256"]) == 64, "span")
            targets, last, seen = {}, None, set()
            for block in sorted(fn["blocks"].values(), key=lambda row: row["interval"][0]):
                start, stop = block["interval"]
                require(start < stop and last in (None, start), "block intervals")
                last = stop
                for event in block["events"]:
                    pc, target = event["pc"], event["target"]
                    require(start <= pc < stop and pc not in seen and event["kind"] == "verified"
                            and target in funcs.keys() | old.keys() | helpers, "pass call")
                    seen.add(pc)
                    targets[target] = targets.get(target, 0) + 1
            require(targets == fn["targets"], "call counts")
        for b in fn["blocks"]:
            suffixes = ["_frame", "_frame_exists"]
            if name in funcs:
                suffixes += ["_exists", "_step"]
            expected.update(name + "_" + b + suffix for suffix in suffixes)
    require(set(proof) == expected and len(proof) == 1685, "query set")
    for k, row in proof.items():
        require(row["result"] == row["replay"] == ("sat" if k.endswith("_exists") else "unsat")
                and re.fullmatch("[0-9a-f]{64}", row["sha256"]), k)


def verify(root=None):
    raw = (HERE / "summary.json").read_bytes()
    require(digest(raw) == SUMMARY_SHA, "summary pin")
    summary = json.loads(raw)
    saved = summary["passes"]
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
        require(json.loads(out.getvalue()) == earlier["fields"], "helper files")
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
        passes = dict(deepcopy(saved), scanner_report_sha256=digest(encode(scanner)))
        require(set(record["variants"]) <= {"f111_b4_frame", "f111_b4_step"}, "variant set")
        for k, pin in record["variants"].items():
            passes["queries"][k]["sha256"] = pin
            if root:
                filename = k + ".smt2"
                require(canonical((root / tag / "pass-queries" / filename).read_bytes()) ==
                        canonical((root / "first" / "pass-queries" / filename).read_bytes()),
                        "different pass formula " + k)
        for name, obj in (("report", helper), ("f0-calls", caller), ("scanner", scanner), ("passes", passes)):
            raw = encode(obj)
            require(digest(raw) == record[name], name + " receipt")
            require(obj["head"] == HEAD and obj["tree"] == TREE and all(obj[k] == helper[k]
                    for k in ("core_sha256", "object_sha256", "final_image_sha256")), "input identity")
            require(all(obj[k] is False for k in ("f0_refinement_proved", "whole_compiler_semantics_proved",
                                                  "execution_authority_granted", "compiler_executed")), "authority")
            if root:
                require(raw == (root / tag / (name + ".json")).read_bytes(), name + " raw report")
        require(passes["f1_proved"] is False and passes["f0_loop_termination_proved"] is False, "open claim")
        profile(passes, caller, scanner)
        if root:
            for key, report in (("caller", caller), ("scanner", scanner), ("pass", passes)):
                verify_files(root / tag, key, report["queries"])
            for filename, key in (("compiler.o", "object_sha256"), ("compiler.so", "final_image_sha256")):
                require(digest((root / tag / filename).read_bytes()) == helper[key], filename)
    return dict(trials=4, reports=16, recorded_replays=9408, original_queries_checked=9408 if root else 0,
                pass_queries_per_trial=1685, pass_sites=12, open_sites=1, conditional_backedges=3,
                f0_loop_termination_proved=False, whole_compiler_semantics_proved=False)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("usage: verify.py [ORIGINAL_FOUR_PASS_DIRECTORY]")
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True) if len(sys.argv) == 2 else None), sort_keys=True))
