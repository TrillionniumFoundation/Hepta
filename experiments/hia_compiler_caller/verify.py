"""Verify four caller checks on the original compiler and join them to both SSH trials."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import re
import sys

HERE = Path(__file__).resolve().parent
PREV = HERE.parent/"hia_compiler_buffer_proof"
HEAD = "31f37178e6431f076b83aafd8a224daba9047a3b"
TREE = "4d15f7bf0bbe718a36eeb5b5d6daabeffc1f91b8"
TRIALS = ("first","checked-first","checked-cross","checked-local")


def check(value, what):
    if not value:
        raise ValueError("inconsistent qualification: " + what)


def digest(raw):
    return sha256(raw).hexdigest()


def encoded(obj):
    return (json.dumps(obj,sort_keys=True,indent=2)+"\n").encode()


baseline = json.loads((PREV/"combined.json").read_bytes())
support = runpy.run_path(str(PREV/"verify.py"))
support["verify"](baseline,support["SSH"])
raw = (HERE/"summary.json").read_bytes()
check(digest(raw) == "ab408ce02543ad5550ee58e124b04124fef57946967345d456c6e4459ceadf7e","summary")
saved = json.loads(raw)
check(saved["fields"] == baseline["fields"] and set(saved["inputs"]) == set(TRIALS),"validation fields")
original = saved["caller"]
if len(sys.argv) > 2:
    raise SystemExit("usage: verify.py [ORIGINAL_FOUR_PASS_DIRECTORY]")
root = Path(sys.argv[1]).resolve(strict=True) if len(sys.argv) == 2 else None
if root:
    from contextlib import redirect_stdout
    from io import StringIO
    out = StringIO()
    with redirect_stdout(out):
        runpy.run_path(str(PREV/"reconcile.py"))["reconcile"](root)
    check(json.loads(out.getvalue()) == saved["fields"], "raw helper reconciliation")
results = []
for tag in TRIALS:
    record = saved["inputs"][tag]
    helper = record["helper"]
    report_hash = digest(encoded(helper))
    calls = dict(original,helper_report_sha256=report_hash)
    check(report_hash == record["helper_sha256"] and digest(encoded(calls)) == record["caller_sha256"],
          "original serialized reports")
    if root:
        folder = root/tag
        helper = json.loads((folder/"report.json").read_bytes())
        calls = json.loads((folder/"f0-calls.json").read_bytes())
        report_hash = digest((folder/"report.json").read_bytes())
        check(calls == dict(original,helper_report_sha256=report_hash), "different caller")
        qdir = folder/"caller-queries"
        check({p.name for p in qdir.iterdir()} == {k+".smt2" for k in original["queries"]},"inventory")
        for key,item in original["queries"].items():
            check(digest((qdir/(key+".smt2")).read_bytes()) == item["sha256"], "caller query file")
    prev = baseline[tag]
    skip = {"head","tree","source_inventory_sha256","entries"}
    check(helper.keys() == prev.keys() and all(helper[k] == prev[k] for k in helper.keys()-skip), "helper scope")
    for k,v in helper["entries"].items():
        before = prev["entries"][k]
        check(v.keys() == before.keys() and all(v[p] == before[p] for p in v if p != "validation_sha256")
              and re.fullmatch("[0-9a-f]{64}", v["validation_sha256"]), "helper result")
    for row in (helper, calls):
        check(row["head"] == HEAD and row["tree"] == TREE, "isolated checkout")
        check(all(row[k] == prev[k] for k in ("core_sha256","object_sha256","final_image_sha256")), "compiler")
        check(not any(row[k] for k in ("compiler_executed", "execution_authority_granted", "f0_refinement_proved",
                                       "whole_compiler_semantics_proved")), "claim boundary")
    check(helper["complete"] and helper["source_inventory_sha256"] == calls["source_inventory_sha256"] and
          calls["helper_report_sha256"] == report_hash, "helper evidence")
    check(helper["supplied_originals"] == (tag != TRIALS[0]) == (helper["encoding"] is None), "input origin")
    if tag == TRIALS[0]:
        identity = helper["encoding"]["identity"]
        check(identity["image_sha256"] == "b684aaa4de74f6f2661b2454807f1601fb6156a1880c86d5d35e5220512c0445"
              and identity["manifest_sha256"] == "ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e",
              "encoder identity")
    check(list(helper["entries"]) == ["f15","f26","f35","f36","f37","f38","f39","f44","f55","f91"], "helper set")
    hd = []
    for name, v in helper["entries"].items():
        check(v["status"] == "smt_validated" and v["obligation_count"] == len(v["query_sha256"]) == v["fresh_replays"],
              "helper replay")
        hd.extend(v["query_sha256"])
    check(len(hd) == 95, "helper query count")
    check(calls["status"] == "conditional_caller_steps_checked" and not calls["loop_termination_proved"],
          "conditional result")
    shape = calls["shape"]
    check(shape["backedges"] == [["b31","b28"],["b61","b7"],["b62","b7"]], "loop cutpoints")
    check(len(shape["blocks"]) == 52 and shape["source_operations"] == 209 and shape["internal_instructions"] == 3276,
          "f0 inventory")
    counts = {k:0 for k in ("verified","open","libc")}
    pcs = set()
    for block in shape["blocks"].values():
        for event in block["events"]:
            counts[event["kind"]] += 1
            pcs.add(event["pc"])
    check(counts == {"verified":26, "open":24, "libc":3} and len(pcs) == 53, "event counts")
    check(len(shape["conditional_functions"]) == 16, "open calls")
    queries = calls["queries"]
    expected = {"foreign_wrapper_status_and_result", "nested_stack_caller_exists",
                "nested_stack_disjointness_and_alignment", "first_f30_interface", "first_f30_interface_exists",
                "short_workspace_return", "short_workspace_return_exists"}
    expected |= {n + "_word_effect" for n in ("f36", "f37", "f38", "f39")}
    expected |= {n + suffix for n in shape["blocks"] for suffix in ("_live_in_exists", "_step")}
    check(set(queries) == expected and len(queries) == 115, "caller obligations")
    for key, q in queries.items():
        check(q["result"] == q["replay"] == ("sat" if key.endswith("_exists") else "unsat"), key)
    results.append((hd, queries, shape, calls["source_inventory_sha256"]))
    check(shape["wrapper_instructions"] == 117 and shape["verified_helper_sites"] == 26
          and shape["conditional_sites"] == 24 and shape["memset_sites"] == 3, "profile")
    proven = {"f36":10,"f37":2,"f38":2,"f39":12}
    check({k:shape["targets"][k] for k in proven} == proven and
          set(shape["conditional_functions"]) == shape["targets"].keys()-proven.keys()-{"memset"}, "contracts")
    seen, totals, end = {}, {}, None
    for block, row in sorted(shape["blocks"].items(), key=lambda kv:kv[1]["interval"][0]):
        start, stop = row["interval"]
        check(start < stop and (end is None or end == start), "interval")
        end = stop
        for ev in row["events"]:
            pc, target = ev["pc"],ev["target"]
            kind = "verified" if target in proven else "libc" if target == "memset" else "open"
            check(start <= pc < stop and ev["kind"] == kind and ev["argument_words"] > 0, "call")
            seen[pc] = (block,target,kind)
            totals[target] = totals.get(target,0)+1
    check(totals == shape["targets"] and end == 0x67d0, "body")
    check(min(pc for pc,e in seen.items() if e[2] == "open") == 0x1e8e and
          seen[0x1e8e] == ("b8","f30","open"), "first unresolved call")
check(all(item == results[0] for item in results), "four runs")
print(json.dumps(dict(passes=4,helper_replays=380,caller_replays=460,open_sites=24,
                      open_functions=16,first_open="f30",whole_compiler_semantics_proved=False), sort_keys=True))
