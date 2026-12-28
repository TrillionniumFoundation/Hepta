"""Verify the published projection against code, controls, prior evidence and timings."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / "benchmarks/hia_source_scan_x86_simd"
EXPECTED = {
    "zen5": ("610441548c9644e7bc6610d3e1fe6d750e9a2c0ee9ea055360a1640eaf63afba",
             "1537843cb2ab759e4e865f7513bb4cb42fd97485e05600e5af975fc9097fe5ad"),
    "ivy": ("f5c7f41056a0cd671e499eeaf950ec3ef3258fcedf995dcce831c6c004eb3dcd",
            "6f83cabdfbfc9c35d2cc90da2f7d37fdd7c689f772fc9ca4eee5239bf4490948"),
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(name):
    result, prior = HERE / (name + ".json"), STUDY / (name + ".json")
    require((digest(result), digest(prior)) == EXPECTED[name], "receipt identity")
    run = json.loads(result.read_bytes())
    ref = json.loads(prior.read_bytes())
    require(digest(HERE / "qualify.py") == run["driver_sha256"] and
            run["benchmark_sources"] == ref["sources"], "timing driver")
    for filename, expected in run["sources"].items():
        require(digest(ROOT / "hepta" / filename) == expected, "producer " + filename)
    require(run["post_timing_reverified"] is True and run["input_commit"] == ref["commit"], "recheck")
    for field in ("hardware", "tree", "files", "versions", "warmups_per_arm", "guard",
                  "control_calls", "extra_buffers_per_arm", "order"):
        require(run[field] == ref[field], "protocol " + field)
    targets = run["hardware"]["targets"]
    require(set(run["releases"]) == set(targets) and set(run["builds"]) == set(ref["builds"]), "arms")
    for key, build in run["builds"].items():
        before = ref["builds"][key]
        if key not in targets:
            require(build == before, "control binary changed")
            continue
        item = run["releases"][key]
        require(item["kind"] == "shared" and item["profile"] == build["profile"] ==
                "hepta.hia.program.direct-linux-x86_64-scan-simd.v1." + key, "specialization")
        require(item["artifact_sha256"] == item["independent_recheck_sha256"] == build["sha256"],
                "installed bytes")
        require(item["core_sha256"] == build["core_sha256"] == before["core_sha256"] and
                item["object_sha256"] == build["object_sha256"], "Core and object")
        evidence = item["scan_simd"]
        require(evidence["isa"] == key and len(evidence["scans"]) == 2 and
                evidence["universal_refinement_proved"] is False, "finite scope")
        require(not item["claims"]["backend_refinement_proved"] and not item["claims"]["self_hosted"],
                "claim boundaries")
        for scan in evidence["scans"]:
            require(scan["predicate_cases"] == 512 and scan["core_reduction_max"] == 128 and
                    scan["extent"] == 1048576 and scan["packed_lane_max"] <= 255, "lane bounds")
            require(before["text"][scan["symbol"]] ==
                    dict(sha256=scan["text_sha256"], bytes=scan["text_bytes"]), "original body")
    require(set(run["corpora"]) == set(ref["corpora"]), "inputs")
    for label, group in run["corpora"].items():
        old = ref["corpora"][label]
        for field in ("bytes", "files", "sha256", "suffixes"):
            require(group[field] == old[field], "corpus " + field)
        for kernel in ("count_lf", "count_starts"):
            record = group[kernel]
            require(record["chunks"] == old[kernel]["chunks"] and record["result"] == old[kernel]["result"],
                    "checksums")
            require(set(record["summary"]) == set(run["builds"]) == set(record["samples_ns"]), "timing arms")
            for arm, times in record["samples_ns"].items():
                require(len(times) == 112 and all(type(t) is int and t > 0 for t in times), "sample")
                ordered = sorted(times)
                require(record["summary"][arm] ==
                        dict(median_ns=median(times), p95_ns=ordered[106], p99_ns=ordered[110]), "quantile")
            print(name, label, kernel, "ms", {k: round(record["summary"][k]["median_ns"]/1e6, 4)
                                               for k in ("plan128", *targets)})
    return run["releases"]["sse2"]


if __name__ == "__main__":
    zen, ivy = verify("zen5"), verify("ivy")
    for key in ("machine_text_sha256", "object_sha256", "core_sha256"):
        require(zen[key] == ivy[key], "portable SSE2 " + key)
    print("Verified four installed libraries and 9,856 scans")
