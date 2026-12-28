"""Check the public observations and, optionally, raw packets in the private run."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct

DENIALS = {
    "canonical-scan": "E_HIA_REJECTED", "tool-option": "E_HIA_SCHEMA", "codegen-option": "E_HIA_SCHEMA",
    "unissued-profile": "E_HIA_PROFILE_STALE", "root-profile-reuse": "E_HIA_PROFILE_STALE",
    "no-root": "E_HIA_PATH_AUTHORITY", "uploaded-receipt": "E_HIA_ARTIFACT_AUTHORITY",
    "foreign-library": "E_HIA_RECEIPT_BINDING",
}
EXITS = {"worker-simd-option": 2, "wrong-execution-profile": 2, "ambient-scan-manifest": 2,
         "wrong-manifest-pin": 2, "cli-simd-option": 2, "identity": 0, "recheck": 0}


def check(ok, where):
    if not ok:
        raise ValueError("inconsistent " + where)


def digest(data):
    return sha256(data).hexdigest()


def releases(data, root):
    a, b = data["release_ids"]
    stages = data["stages"]
    history = [(0, None, None), (1, a, None), (2, b, a), (3, a, b)]
    seq = 0
    verified, refused = Counter(), Counter()
    for i, row in enumerate(data["native_calls"]):
        label, op, code = row["case"], row["operation"], row["exit"]
        if root:
            path = root / f"{i:03d}-{label}"
            raw = path.with_suffix(".stdout").read_bytes()
            check(digest(raw) == row["stdout_sha256"] and not path.with_suffix(".stderr").read_bytes(),
                  "publication streams")
            check(not raw if code else json.loads(raw) == row["receipt"], label)
        if code:
            refused[label, code] += 1
            continue
        r = row["receipt"]
        if row["tool"] == "hia-release":
            check(r["sha256"] == row["input_sha256"] in (a, b) and
                  r["files"] == (1 if r["sha256"] == a else 3) and r["published"] is (op == "install"),
                  "installation")
            continue
        check(row["tool"] == "hia-select" and op == r["operation"], "selection operation")
        if op in ("activate", "rollback"):
            seq += 1
            check(op == ("rollback" if seq == 3 else "activate"), "transition")
        check(history[seq] == (r["sequence"], r["current"], r["previous"])
              and r["release_verified"] is (op != "status"), "verified receipt")
        if op == "verify":
            verified[seq] += 1
            check(row["input_sha256"] == r["current"], "verified package")
    check(seq == 3 and verified == Counter({1: 2, 2: 2, 3: 2}) and refused ==
          Counter({("busy-selection", 18): 3, ("stale-sequence", 19): 1, ("stale-after-rollback", 19): 1}),
          "publication controls")
    check(len(stages) == 3 and a != b, "release count")
    for n, stage in enumerate(stages, 1):
        name = ("initial", "selected", "restored")[n-1]
        check(stage["status"] == "PASS" and stage["stage"] == name and
              (stage["sequence"], stage["release_sha256"]) == history[n][:2], "stage linkage")
        check(stage["selector_exits"] == (EXITS if n == 2 else {"identity": 0, "recheck": 0}), "selector exits")
        check(stage["wheel_payload_sha256"] == data["inputs"]["wheel_payload_sha256"], "wheel inventory")
        if n > 1:
            check(stage["stale_backend_exit"] == 2, "stale backend")
        if root:
            folder = root / name
            check(digest((folder / "report.json").read_bytes()) == stage["subreport_sha256"] and
                  not (folder / "stale-pin-state").exists(), "subreport or stale state")
            check(digest((root / (stage["release_sha256"] + ".hiapack")).read_bytes()) == stage["release_sha256"],
                  "package digest")
    first, active, last = stages
    check(first["installation"] == last["installation"] and
          first["installation"]["backend_sha256"] != active["installation"]["backend_sha256"], "rollback")
    for key in ("ordinary_sha256", "explicit_sse2_sha256"):
        check(first[key] == active[key] == last[key], "owner leakage")
    for key in ("worker_sha256", "catalog_sha256"):
        check(first["installation"][key] == active["installation"][key], key)
    if root:
        body = struct.pack("<8sQQQ64s64s", b"HIASEL01", 3, 2, 0, a.encode(), b.encode())
        check((root / "releases/.hia-selection.current").read_bytes() == body + sha256(body).digest(), "CAS state")


def isolation(active, root):
    scan = active["simd"]
    modes = scan["modes"]
    check(active["encoder_calls_for_ordinary_scan"] > 0 and active["direct_borrowed_export_refused"]
          and set(modes) == {"sse2", "avx2", "avx512"} and scan["ordinary_object_sha256"] == active["ordinary_sha256"]
          and modes["sse2"]["object_sha256"] == active["explicit_sse2_sha256"], "ordinary and explicit scans")
    check(len({m["artifact_sha256"] for m in modes.values()}) == 3 and
          len({m["observation_sha256"] for m in modes.values()}) == 1, "ISA bytes and behavior")
    for isa, mode in modes.items():
        check(mode["profile"].endswith("." + isa) and mode["universal_refinement_proved"] is False
              and mode["calls"] == mode["rechecked_calls"] == 46
              and mode["refused_operations"] == ["emit", "compile-existing", "build", "verify", "install"],
              "ISA gate " + isa)
        if root:
            folder = root / "selected/scans"
            for suffix in ("release.so", "installed.so"):
                check(digest((folder / (isa + "." + suffix)).read_bytes()) == mode["artifact_sha256"], isa)
            check(not (folder / (isa + ".forbidden.so")).exists(), "forbidden publication")
    boundary = active["worker_boundary"]
    rows = boundary["calls"]
    check(boundary["rejections"] == DENIALS and boundary["capture_grants_execution"] is False
          and boundary["captured_sha256"][0] == modes["sse2"]["artifact_sha256"]
          and boundary["scan_admission"] == boundary["scalar_refinement"] == "proved", "Worker authority")
    check(len(rows) == 28 and sum(not row["valid_input_schema"] for row in rows) == 2
          and sum(row["status"] == "rejected" for row in rows) == 8
          and rows[-1]["tool"] == "hia_verify" and rows[-1]["status"] == "completed", "Worker probes")
    proof = active["checked_release"]
    check(proof["installation"] == active["installation"] and proof["profile"]["id"] == "hia-checked-release-v1"
          and proof["distinct_execution_children"] == 3 and proof["execution_queries"] == 45
          and proof["loaded_checks"] == 6 and proof["worker_calls"] == 40 and proof["lease_result"] == [32]
          and proof["proof"] == ["sat", "unsat", "unsat"] and proof["refutation"] == ["sat", "unsat", "sat"]
          and sum(proof["audit"]["rejections"].values()) == 8, "checked scalar proof")
    if root:
        rejected = Counter()
        for i, row in enumerate(rows):
            base = root / "selected/boundary" / f"{i:02d}-{row['tool']}"
            req = base.with_suffix(".in").read_bytes()
            res = base.with_suffix(".out").read_bytes()
            check(digest(req) == row["request_sha256"] and digest(res) == row["response_sha256"]
                  and not base.with_suffix(".err").read_bytes(), "request and response")
            request, terminal = json.loads(req), json.loads(res)
            check(terminal["complete"] and all(terminal[k] == request[k] for k in
                  ("catalog_sha256", "request_sha256", "profile_sha256", "tool"))
                  and all(terminal[k] == v for k, v in active["installation"].items()), "correlation")
            response = terminal["response"]
            check(response["status"] == row["status"], "status")
            if row["status"] == "rejected":
                rejected[response["error"]["code"]] += 1
        check(rejected == Counter(DENIALS.values()), "rejection responses")


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--private", type=Path)
    folder = Path(__file__).resolve().parent
    root = p.parse_args().private
    raw = ((root or folder) / "report.json").read_bytes()
    report = json.loads(raw)
    inputs = report["inputs"]
    check(report["status"] == "PASS" and not any(report[k] for k in
          ("production_activated", "simd_worker_authorized", "default_changed", "runtime_mcp_qualified")),
          "claims")
    check(inputs["cold_sha256"] != inputs["independent_cold_sha256"] and inputs["cold_checks"] == 11
          and inputs["cold_sources"] == 2079 and inputs["wheel_files"] == 515, "qualification inputs")
    for name in ("boundary.py", "qualify.py"):
        check(digest((folder / name).read_bytes()) == inputs["scripts"][name], name)
    releases(report, root)
    isolation(report["stages"][1], root)
    print(json.dumps({"report_sha256": digest(raw), "worker_tool_calls": 68, "simd_calls": 276,
                      "mixed_owner_refusals": 15, "private_evidence": bool(root)}, sort_keys=True))


if __name__ == "__main__":
    main()
