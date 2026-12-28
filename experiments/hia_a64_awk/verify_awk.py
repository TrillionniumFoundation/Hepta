"""Verify the source-only cold path, optional replay comparison and byte reconstruction."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_awk as boot
from run_awk import pin, need, canonical
import verify_resident as resident
from verify_resident import audit

PILOT = "773fe6070b87dc7ff0e2c4a23f734f7bd7571fcb34fa923f2c525c77346e7068"
FIRST = "dd2677df588dca5c2543082db761db36e72f67527707d797f38818d8410619bb"
SECOND = "e17952a3cafed61c773246204a25fcdccbdefe33813628204220a57da82c6044"
TRACE = "73f61e521ff4d44c59e5957bb49907d8cd036a8a9b78cb41f8acbe8d94101b80"
FIXED = "62cbc6b8a369e0b8dcbd655d45a302aa472cececfdf5a769a020147537cb62bc"


def stable(doc):
    base = deepcopy(doc)
    del base["measured"]
    for key, digest in (("device", "stdout_sha256"), ("suite", "stream_sha256")):
        del base[key]["elapsed_ns"], base[key][digest]
    for row in base["generations"]:
        del row["elapsed_ns"], row["response_sha256"]
    return pin(canonical(base))


def verify(doc, held, plan):
    device, suite = doc["device"], doc["suite"]
    files = boot.sources()
    need(doc["schema"] == "hepta.hia.a64-awk.v1" and "incomplete" not in doc and
         doc["prior"] == audit.FIRST and doc["commit"] == held["commit"] and
         doc["sources"] == {k:pin(v) for k,v in files.items()} and
         device["sources"] == {k:pin(files[k]) for k in boot.BASE} and
         all(files[k].isascii() and b"\0" not in files[k] for k in boot.BASE), "four plain-text sources")
    need(device["abi"] == "arm64-v8a" and device["api"] == 36 and
         device["awk_version"] == "awk version 20240728" and
         device["awk_sha256"] == "bed7a7fa5c2b7dfd1e16be852ec87b6a179706ce5fc30e4dfc949b2d18a3ed37" and
         device["pin_rechecked"] is True and device["cleanup_confirmed"] is True and "failure" not in device and
         device["stdout_bytes"] == 2617583 and len(bytes.fromhex(device["stdout_sha256"])) == 32 and
         0 < device["elapsed_ns"] <= 240000000000, "physical cold start")
    gen = doc["generations"]
    need([row["generation"] for row in gen] == [1, 2, 3] and
         all(0 < row["elapsed_ns"] <= 20000000000 and row["loaded_before"] == row["loaded_after"] == boot.TEXT
             and row["output_sha256"] == boot.IMAGE and len(bytes.fromhex(row["response_sha256"])) == 32
             for row in gen) and sum(row["elapsed_ns"] for row in gen) < device["elapsed_ns"], "generations")
    need(suite["controls"] == {"badseed":91, "badchild":92} and suite["driver_sha256"] == boot.DRIVER and
         suite["files"] == 127 and suite["upload_bytes"] == 23448627 and
         suite["uploaded"] == "37bebdc5dc6d068490ed3cc24d39f1f6764ed2a74d0712cf8a996731264dd121" and
         doc["plan"] == plan and plan["steps_sha256"] == boot.STEPS, "identical plan with no seed upload")
    need(doc["host_process_requests"] == {"adb":75, "spawn-adb":75, "git-archive":2, "git-rev-parse":4,
                                          "git-show":54}, "host requests")
    resident.clocked(dict(device=suite, device_session_ns=suite["elapsed_ns"], measured=doc["measured"]), held)
    need(stable(doc) == FIXED, "semantic identity")


def traced(doc, trace):
    need(trace["schema"] == "hepta.hia.a64-awk-trace.v1" and trace["manifest_keys"] == ["adb", "device"] and
         trace["counts"] == {"python":1, "git":60, "adb":75} and
         set(trace["binaries"]) == {"python", "git", "adb"} and
         all(trace["binaries"][k] == doc[k+"_sha256"] for k in ("git", "adb")) and
         trace["results_sha256"] == pin(canonical(doc)) and
         trace["trace_driver_sha256"] == pin((HERE/"trace_awk.py").read_bytes()) and
         trace["transfer_order"] == ["push", "seed.sh", "push", "badseed", "badchild", "full"],
         "source boot before suite upload")


def fresh(a, b):
    need(a["device"]["stdout_sha256"] != b["device"]["stdout_sha256"] and
         a["suite"]["stream_sha256"] != b["suite"]["stream_sha256"] and
         all(x["response_sha256"] != y["response_sha256"] for x,y in zip(a["generations"], b["generations"])) and
         sum(x != y for x,y in zip(a["measured"]["streams"], b["measured"]["streams"], strict=True)) >= 165,
         "fresh trial")


def retained():
    held, prior, _ = resident.retained()
    first = audit.load(HERE/"first.json", FIRST)
    second = audit.load(HERE/"second.json", SECOND)
    pilot = audit.load(HERE/"pilot.json", PILOT)
    need(pilot["device"]["cleanup_confirmed"] is True and pilot["plan"] == prior["plan"] and
         pilot["sources"]["machine.awk"] != first["sources"]["machine.awk"], "pre-fix pilot recorded separately")
    for doc in (first, second):
        verify(doc, held, prior["plan"])
    traced(second, audit.load(HERE/"trace.json", TRACE))
    fresh(first, second)
    return held, first, second


def rebuild(docs, root):
    sys.path.insert(0, str(root))
    from schedule import OnDevice, r
    schedule = OnDevice(root)
    # Reference encoding is used only to compare the historical bytes.
    reference, _ = r.reference(schedule.sources[0])
    exe, _, code, _ = reference
    for doc in docs:
        streams = [code+pack("<3Q", len(exe), row["elapsed_ns"], 0)+exe+code for row in doc["generations"]]
        raw = boot.HEADER+b"".join(streams)
        need(boot.cold_stream(raw) == (exe, doc["generations"]) and pin(raw) == doc["device"]["stdout_sha256"],
             "all three device generation streams")
    schedule.prepare(exe)
    files, _ = boot.test_files(schedule)
    manifest = pin(canonical({k:pin(v) for k,v in files.items()}))
    for doc in docs:
        need(manifest == doc["suite"]["uploaded"] and schedule.observations() == doc["plan"], "exact suite")
        count = 0
        for i, (step, (_, rows, cases)) in enumerate(zip(schedule.steps, schedule.controls, strict=True)):
            if cases is None or any(c.digest for c in cases):
                continue
            text = schedule.bodies[step["program"]]
            parts = [text]
            if not step["status"]:
                for row, case, ns in zip(rows, cases, doc["measured"]["clocks"][i], strict=True):
                    need(pin(case.expected) == row["output_sha256"], "expected result")
                    parts.extend([pack("<3Q", row["rc"], ns, int(row["output_unchanged"])), case.expected])
                parts.append(text)
            need(pin(b"".join(parts)) == doc["measured"]["streams"][i], "returned bytes")
            count += len(cases)
        need(count == 531, "full response count")
    print("PASS three whole cold generations and 531 full suite calls per observation, 94 images and suite inputs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    held, first, second = retained()
    docs = [first, second]
    if args.compare:
        raw = args.compare.read_bytes()
        doc = json.loads(raw)
        need(raw == canonical(doc), "canonical receipt")
        verify(doc, held, first["plan"])
        fresh(first, doc)
        docs.append(doc)
    if args.root:
        rebuild(docs, args.root.resolve(strict=True))
    print("PASS two Android source-only cold starts including complete resident workloads")
