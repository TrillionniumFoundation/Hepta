"""Verify original monitor clocks, outputs and resident execution ordering."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from struct import pack
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"hia_a64_cold")]
from flow import canonical, need, pin, recipe
import audit

FIRST = "014281b78ed64e4b90e7d33f5e4f73f906683cdc9be5fc9318c6c8a7722f56ca"
UNTRACED = "78ed0f3664105d22f2de5343f6af66815efe27c805fd225881fc866aa419fe7e"
SECOND = "bac93598d0a0bf0329feac116147971f9c0946a1119028e58903ce49f8ed62af"
TRACE = "850d1510047cb33212d8f1b4b7018b98219cd25670bfe1326d867f53db404824"
FIXED = "4f33d332ceac522ac02fbcd8b805fd2cc9099b739c2621bb775d0407d4e9eeb6"
ORDER = "06e64a7e8c1d19649fd18d7f97e2e193058c28d7302fd42245ccdf85a0c703b4"
ROWS = "86b2f7e8a3e35f320bb383d1aab34d5e4065dd0222c052950549052109f93479"


def stable(doc):
    base = deepcopy(doc)
    del base["boot"]["elapsed_ns"], base["device"]["stream_sha256"]
    del base["device_session_ns"], base["measured"]
    return pin(canonical(base))


def controls(held):
    compiler = {i for phase in held["phases"] for i in range(phase["begin"], phase["end"])}
    for i, run in enumerate(held["device"]["runs"]):
        if i in compiler:
            for row in run["rows"][3::4]:
                yield run, [row]
        else:
            yield run, run["rows"]


def clocked(doc, held):
    device, metrics = doc["device"], doc["measured"]
    rows, n, guards, clocks, total = [], 0, 0, 0, 0
    for (run, group), times, digest in zip(controls(held), metrics["clocks"], metrics["streams"], strict=True):
        n += 1
        rows.append(audit.stable_rows(dict(rows=group)))
        image = held["images"][run["key"]]
        code = image["rx_bytes"]-8192
        need(len(bytes.fromhex(digest)) == 32, "timed response")
        if run["status"]:
            need(not times and run["status"] == 86 and digest == image["text_sha256"], "guarded readback")
            guards += 1
            total += code
        else:
            need(len(times) == len(group) and all(type(t) is int and 0 < t <= 20000000000 for t in times),
                 "all successful clock intervals")
            clocks += sum(times)
            total += 2*code+sum(24+r["output_bytes"] for r in group)
    need(n == 212 and guards == 34 and sum(map(len, rows)) == 689 and
         len(bytes.fromhex(device["stream_sha256"])) == 32 and total == device["stream_bytes"] == 116638174 and
         pin(canonical(rows)) == ROWS and 0 < clocks < doc["device_session_ns"] < 300000000000, "entire stream")


def rebuilt(root, docs):
    sys.path.insert(0, str(root))
    from plan import Schedule
    with tempfile.TemporaryDirectory() as tmp:
        schedule = Schedule(root)
        seed = schedule.build(Path(tmp))
    driver, names, wires = recipe(schedule.steps)
    pins = {"driver":pin(driver), "m000":pin(seed), **{v:k for k,v in wires.items()}}
    uploaded = len(driver)+len(seed)+sum(map(len, schedule.wires.values()))
    for doc in docs:
        device = doc["device"]
        need(schedule.observations() == doc["plan"] and len(names) == 94 and len(wires) == 126 and
             pin(canonical(pins)) == device["uploaded"] and uploaded == device["upload_bytes"] and
             pin(driver) == device["driver_sha256"] and audit.COLD == pin(seed), "complete input directory")
        count = 0
        for i, (step, (_, rows, cases)) in enumerate(zip(schedule.steps, schedule.controls, strict=True)):
            if cases is None or any(c.digest for c in cases):
                continue
            text = schedule.bodies[step["program"]]
            block = [text]
            if not step["status"]:
                for row, case, ns in zip(rows, cases, doc["measured"]["clocks"][i], strict=True):
                    need(row["output_sha256"] == pin(case.expected), "exact expected payload")
                    block.extend((pack("<3Q", row["rc"], ns, int(row["output_unchanged"])), case.expected))
                block.append(text)
            need(pin(b"".join(block)) == doc["measured"]["streams"][i], "recreated response")
            count += len(cases)
        need(count == 531, "full streamed cases")
    print("PASS rebuilt interpreted boot, resident script and inputs, 94 programs, 531 complete responses per trial")


def verify(doc, prior):
    device = doc["device"]
    need(doc["schema"] == "hepta.hia.a64-resident.v1" and "incomplete" not in doc and
         doc["commit"] == prior["commit"] and doc["prior"] == audit.FIRST and
         device["api"] == 36 and device["abi"] == "arm64-v8a" and device["pin_rechecked"] is True and
         device["cleanup_confirmed"] is True and device["controls"] == {"badseed":91, "badchild":92},
         "bound hardware and cleanup")
    need(device["files"] == 128 and device["upload_bytes"] == 23776307 and device["seed_sha256"] == audit.COLD and
         device["driver_sha256"] == "8d166da62464bec19f2c6edfe49957ea506c5fcb89f43c5a6f1834043b8f424b" and
         device["uploaded"] == "9be5d58a14196697be857103b78a1f946a23c2607aff5e6dd708c65747daf45e",
         "one checked input directory")
    need(doc["plan"] == dict(steps_sha256=ORDER, rows_sha256=ROWS, programs=94, processes=212, generated=93,
                              calls=689, guards=34, dynamic_requests=8, response_slices=86,
                              response_bytes_reused=10081703), "resident order and responses")
    need(doc["host_process_requests"] == {"adb":49, "spawn-adb":49, "git-archive":2, "git-rev-parse":4,
                                           "git-show":54} and 0 < doc["boot"]["elapsed_ns"] < 300000000000 and
         dict(doc["boot"], elapsed_ns=prior["boot"]["elapsed_ns"]) == prior["boot"], "interpreted first seed")
    for k in ("plan.py", "flow.py", "run_resident.py"):
        need(pin((HERE/k).read_bytes()) == doc["sources"][k], "retained sources")
    clocked(doc, prior)
    need(stable(doc) == FIXED, "semantic digest")


def traced(doc, trace):
    need(trace["schema"] == "hepta.hia.a64-resident-trace.v1" and
         trace["results_sha256"] == pin(canonical(doc)) and trace["manifest_keys"] == ["adb", "device"] and
         trace["counts"] == {"python":1, "git":60, "adb":49} and set(trace["binaries"]) == {"python", "git", "adb"}
         and all(trace["binaries"][name] == doc[name+"_sha256"] for name in ("git", "adb"))
         and trace["transfer_order"] == ["push", "badseed", "badchild", "full"] and
         trace["trace_driver_sha256"] == pin((HERE/"trace_resident.py").read_bytes()), "one-transfer trace")


def fresh(left, right):
    changed = sum(a != b for a, b in zip(left["measured"]["streams"], right["measured"]["streams"], strict=True))
    need(left["device_session_ns"] != right["device_session_ns"] and
         left["boot"]["elapsed_ns"] != right["boot"]["elapsed_ns"] and
         left["device"]["stream_sha256"] != right["device"]["stream_sha256"] and changed >= 165,
         "independent observation streams")


def retained():
    historical, _ = audit.retained()
    first = audit.load(HERE/"first.json", FIRST)
    second = audit.load(HERE/"second.json", SECOND)
    extra = audit.load(HERE/"untraced.json", UNTRACED)
    for doc in (first, second, extra):
        verify(doc, historical)
    traced(second, audit.load(HERE/"trace.json", TRACE))
    fresh(first, second)
    fresh(first, extra)
    fresh(second, extra)
    return historical, first, second


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    original, first, second = retained()
    docs = [first, second, audit.load(HERE/"untraced.json", UNTRACED)]
    if args.compare:
        raw = args.compare.read_bytes()
        trial = json.loads(raw)
        need(canonical(trial) == raw, "exact receipt encoding")
        verify(trial, original)
        fresh(first, trial)
        docs.append(trial)
    if args.root:
        rebuilt(args.root.resolve(strict=True), docs)
    print("PASS two primary physical chains plus extra output replay, each 689 calls in 212 processes")
