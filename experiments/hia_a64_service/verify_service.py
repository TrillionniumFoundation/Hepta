"""Verify two physical service trials and optionally reconstruct every returned byte."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_service import boot, canonical, prior, pin, need, sources

FIRST = "c9bd1643bbe2c3676ebab7c369a1f671516d401fdcc4c92986c3deafd341db41"
SECOND = "5564f48e4b2b7a7962a6d8e861cb94f9020aab1b27493784869350c07f24f6aa"
TRACE = "711372a756dee584690becb37978afc5c5898fbf4c502ccb0f27b1f87e7d2175"
PLAN = "5f94bc87cd5a84213fcb1d224fd8e6374b9530ee26127bfa2680011b18b08dd9"
FIXED = "65e05b055f99be77d17d4666d0eccf6951cbde144b7c63dfd2a97ae62298263d"


def stable(doc):
    plain = deepcopy(doc)
    del plain["device"]["elapsed_ns"], plain["device"]["stdout_sha256"]
    del plain["suite"]["elapsed_ns"], plain["suite"]["stream_sha256"]
    for item in plain["generations"]:
        del item["elapsed_ns"], item["response_sha256"]
    for row in plain["measured"]:
        del row["elapsed_ns"], row["stream_sha256"]
    return pin(canonical(plain))


def digest(data):
    return type(data) is str and len(data) == 64 and all(x in "0123456789abcdef" for x in data)


def verify(doc, old):
    need(doc["schema"] == "hepta.hia.a64-service.v1" and "incomplete" not in doc and
         doc["commit"] == old["commit"] and doc["prior"] == prior.SECOND and doc["sources"] == sources(),
         "retained source identities")
    device = doc["device"]
    for k in ("api","abi","awk_sha256","awk_version","sources","stdout_bytes"):
        need(device[k] == old["device"][k], "same mobile source profile")
    need(device["pin_rechecked"] is True and device["cleanup_confirmed"] is True and "failure" not in device
         and digest(device["stdout_sha256"]) and 0 < device["elapsed_ns"] <= 240000000000, "physical cleanup")
    need([r["generation"] for r in doc["generations"]] == [1,2,3] and
         all(g["loaded_before"] == g["loaded_after"] == boot.TEXT and g["output_sha256"] == boot.IMAGE and
             0 < g["elapsed_ns"] <= 20000000000 and digest(g["response_sha256"]) for g in doc["generations"]) and
         sum(g["elapsed_ns"] for g in doc["generations"]) < device["elapsed_ns"], "three source generations")
    plan, suite, rows = doc["plan"], doc["suite"], doc["measured"]
    need(pin(canonical(plan)) == PLAN and suite["controls"] == {"badseed":91,"badchild":92} and
         digest(suite["stream_sha256"]) and sum(r["stream_bytes"] for r in rows) == suite["stream_bytes"] and
         sum(r["elapsed_ns"] for r in rows) < suite["elapsed_ns"], "service transcript")
    need([r["name"] for r in rows] == ["linker", "bad-extent", "prefix", *["p"+str(i) for i in range(12)],
                                     "alpha", "beta", "blocked", "bad-length", "short-report", "fresh-alpha"],
         "three builds, fragments and independent processes")
    need(all(r["before"] == r["after"] and 0 < r["elapsed_ns"] <= 20000000000 and digest(r["stream_sha256"])
             for r in rows), "native readback and elapsed intervals")
    need([r["output_sha256"] for r in rows[3:15]] == [p["text_sha256"] for p in plan["programs"]] and
         sum(p["text_bytes"] for p in plan["programs"]) == plan["text_bytes"] and
         all(r["before"] == plan["text_sha256"] for r in rows[15:]), "all AArch64 service bodies")
    need(rows[15]["output_sha256"] == rows[-1]["output_sha256"] != rows[16]["output_sha256"] and
         rows[15]["input_sha256"] == rows[-1]["input_sha256"] and
         [r["output_unchanged"] for r in rows[17:20]] == [False,True,True] and
         all(r["output_bytes"] == 0 for r in rows[17:20]) and rows[1]["rc"] == 0xffffffff,
         "different owners, refusals and restored cold result")
    need(stable(doc) == FIXED, "identical semantic record")


def traced(doc, trace):
    counts = trace["counts"]
    requests = doc["host_process_requests"]
    need(trace["schema"] == "hepta.hia.a64-service-trace.v1" and trace["results_sha256"] == pin(canonical(doc))
         and trace["trace_driver_sha256"] == pin((HERE/"trace_service.py").read_bytes())
         and set(trace["binaries"]) == {"adb","python","git"} and set(counts) == {"adb","python","git"}
         and all(trace["binaries"][k] == doc[k+"_sha256"] for k in ("adb","git"))
         and trace["transfer_order"] == ["push","seed.sh","push","badseed","badchild","full"]
         and trace["manifest_keys"] == ["adb","device"] and counts["python"] == 1
         and counts["adb"] == requests["adb"] and
         counts["git"] == sum(n for k,n in requests.items() if k.startswith("git-")), "system execution trace")


def fresh(a,b):
    need(a["device"]["stdout_sha256"] != b["device"]["stdout_sha256"] and
         a["suite"]["stream_sha256"] != b["suite"]["stream_sha256"] and
         all(x["response_sha256"] != y["response_sha256"] for x,y in zip(a["generations"], b["generations"])) and
         sum(x["stream_sha256"] != y["stream_sha256"] for x,y in zip(a["measured"], b["measured"])) >= 18,
         "independent observations")


def retained():
    _, _, old = prior.retained()
    first = prior.audit.load(HERE/"first.json", FIRST)
    second = prior.audit.load(HERE/"second.json", SECOND)
    for doc in (first,second):
        verify(doc, old)
    fresh(first,second)
    traced(second, prior.audit.load(HERE/"trace.json", TRACE))
    return old,first,second


def rebuild(root, docs):
    sys.path.insert(0, str(root))
    from service_plan import Replay, r
    seed = r.reference(r.inputs(root)[0])[0][0]
    replay = Replay(root,seed)
    code = seed[8192:280600]
    for doc in docs:
        need(canonical(replay.report) == canonical(doc["plan"]), "rebuilt reference, sources, plan, driver")
        parts = [code+pack("<3Q", len(seed), row["elapsed_ns"], 0)+seed+code for row in doc["generations"]]
        cold = boot.HEADER+b"".join(parts)
        need(boot.cold_stream(cold) == (seed,doc["generations"]) and pin(cold) == doc["device"]["stdout_sha256"],
             "complete Android source stream")
        raw = replay.reconstruct(doc["measured"])
        need(replay.check(raw) == doc["measured"] and pin(raw) == doc["suite"]["stream_sha256"],
             "all service readbacks, linked fragments and replies")
    print("PASS reconstructed every observed byte and checked all JSON replies for", len(docs), "trials")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path)
    parser.add_argument("--compare",type=Path)
    args = parser.parse_args()
    old,first,second = retained()
    docs = [first,second]
    if args.compare:
        doc = json.loads(args.compare.read_bytes())
        verify(doc,old)
        for item in docs:
            fresh(item,doc)
        docs.append(doc)
    if args.root:
        rebuild(args.root.resolve(strict=True), docs)
    print("PASS physical Android service records", len(docs))
