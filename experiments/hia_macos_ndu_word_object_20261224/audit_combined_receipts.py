"""Compare source-derived object/corpus evidence with historical sanitized target receipts.

This is an offline consistency check. It calculates the expected serialized
result digest from actual same-source x64 reference calls; it does not create
or read purported device output or qualify either device or target linker.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import struct

ROOT = Path(__file__).resolve().parents[2]


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def audit(platform, object_dir, x64_dir):
    experiment = ROOT / "experiments" / f"hia_{platform}_ndu_word_object_20261224"
    evidence = experiment / "evidence"
    original = read(evidence / "target-observation.json")
    previous_object = read(evidence / "final-source-object.json")
    previous_x64 = read(evidence / "original-x64-replay.json")
    current_object = read(object_dir / "report.json")
    current_x64 = read(x64_dir / "expected-summary.json")
    actual_obj = object_dir / ("android-selected.o" if platform == "android" else "mac-selected.o")
    identity = digest(actual_obj.read_bytes())
    require(identity == current_object["object_sha256"] == previous_object["object_sha256"] ==
            original["link"]["object_sha256"] == previous_x64[f"{platform}_object_sha256"] ==
            current_x64[f"{platform}_object_sha256"], "all exact object identities")
    # Implementation source digest must remain distinct from physical artifact identity.
    require({k:v for k,v in current_object.items() if k != "implementation_sha256"} ==
            {k:v for k,v in previous_object.items() if k != "implementation_sha256"},
            "all original object/refusal fields")
    require(original["final_source_reemitted_exact_object"] and original["authority"] == "DENY_ALL"
            and not original["production_activated"] and not current_object["device_execution_qualified"],
            "historical scope; no new device qualification")
    require(original["source_sha256"] == current_object["source_sha256"] ==
            current_x64["source_sha256"] and original["core_sha256"] ==
            current_object["core_sha256"] == current_x64["core_sha256"], "pinned source/core")
    linked_sha = original["link"]["linked_sha256"]
    require(linked_sha == current_x64[f"{platform}_linked_sha256"] ==
            previous_x64[f"{platform}_linked_sha256"], "historical target link binding")
    for key, name in (("c_sha256","observer.c"), ("assembly_sha256","observer.S")):
        require(digest((experiment / name).read_bytes()) == original["observer"][key],
                "historical observer exact source bytes")
    require(all(row["refused"] for row in original["link_controls"])
            and len(original["link_controls"]) == (3 if platform=="android" else 4),
            "historical target-link refusal inventory")
    # Full original same-source x64 reference response and canary receipts.
    # A different host linker can vary only its own artifact digest, not the
    # historical ARM binding, reference records or exact raw case bytes.
    omit = {"actual_x64_linked_sha256"}
    require({k:v for k,v in current_x64.items() if k not in omit} ==
            {k:v for k,v in previous_x64.items() if k not in omit},
            "exact reference cases and prior response comparisons")
    require(digest((x64_dir / "x64-same-source.o").read_bytes()) ==
            current_x64["actual_x64_object_sha256"], "actual x64 reference object")
    require(digest((x64_dir / "x64-same-source.so").read_bytes()) ==
            current_x64["actual_x64_linked_sha256"], "actual x64 reference linked bytes")
    corpus = (x64_dir / "cases.bin").read_bytes()
    require(digest(corpus) == current_x64["cases_sha256"] and
            len(corpus) == current_x64["cases_bytes"], "actual x64 reference corpus")
    expected_header = b"HANDUV91" if platform == "android" else b"HMACUV91"
    count = struct.unpack_from("<Q",corpus,8)[0]
    require(corpus[:8] == expected_header and count == len(current_x64["cases"]) == 11,
            "complete finite case inventory")
    expected_hash = sha256(corpus[:16])
    expected_size = p = 16
    accepts = 0
    for i,row in enumerate(current_x64["cases"]):
        _, raw_n, _, binding_n, _, _, status, output_n = struct.unpack_from("<8Q",corpus,p)
        p += 64
        raw = corpus[p:p+raw_n]; p += raw_n
        binding = corpus[p:p+binding_n]; p += binding_n
        output = corpus[p:p+output_n]; p += output_n
        require(row["index"] == i and len(raw) == row["wire_bytes"] and
                digest(raw) == row["wire_sha256"] and
                row[f"actual_x64_{platform}_binding_return"] == status and
                row[f"expected_{platform}_output_bytes"] == output_n and
                row[f"expected_{platform}_output_sha256"] == digest(output),
                "actual x64 reference record")
        require(digest(b"hepta.hia.experimental.ndu-one-owner-provider-binding.v1\0"+binding) ==
                current_x64[f"{platform}_binding_digest"], "target-specific original binding")
        # Flag 1 is the expected observer guard/ABI/loaded-text success marker,
        # not a device observation by this offline program.
        expected_hash.update(struct.pack("<4Q",i,status,output_n,1))
        expected_hash.update(output)
        expected_size += 32 + output_n
        accepts += bool(output)
    require(p == len(corpus), "complete actual reference corpus")
    physical = original["physical"]
    require((count, accepts, count-accepts, expected_size, expected_hash.hexdigest()) ==
            (physical["actual_calls"],physical["accepted"],physical["refused"],
             physical["actual_raw_bytes"],physical["actual_raw_sha256"]),
            "expected reference digest equals published historical physical digest")
    return {"target":platform,"object_sha256":identity,
            "historical_report_sha256":digest((evidence/"target-observation.json").read_bytes()),
            "historical_object_implementation_sha256":previous_object["implementation_sha256"],
            "combined_object_implementation_sha256":current_object["implementation_sha256"],
            "combined_object_report_sha256":digest((object_dir/"report.json").read_bytes()),
            "historical_target_linked_sha256":linked_sha,
            "reference_calls":current_x64["actual_x64_calls"],
            "local_x64_linked_matches_historical":current_x64["actual_x64_linked_sha256"] ==
                 previous_x64["actual_x64_linked_sha256"],
            "reference_corpus_sha256":digest(corpus),
            "reference_case_count":count,"reference_accepted":accepts,"reference_refused":count-accepts,
            "derived_expected_result_bytes":expected_size,
            "derived_expected_result_sha256":expected_hash.hexdigest(),
            "matches_historical_reported_physical_digest":True,
            "historical_private_raw_reread":False,
            "new_physical_execution":False,"new_target_link_execution":False}


def main():
    ap = ArgumentParser(description=__doc__)
    for name in ("android-object","android-reference","macos-object","macos-reference","output"):
        ap.add_argument("--"+name,type=Path,required=True)
    a = ap.parse_args()
    results = [audit("android",a.android_object,a.android_reference),audit("macos",a.macos_object,a.macos_reference)]
    report = {"schema":"hepta.audit.combined-arm64-ndu-reference-digest.v1","rows":results,
              "scope":"local x64 actual reference replay plus historical sanitized target receipt consistency only",
              "authority":"DENY_ALL","production_activated":False}
    with a.output.open("x") as out:
        out.write(json.dumps(report,indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    main()
