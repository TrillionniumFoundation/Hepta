"""Verify retained Intel data, CPU-specific controls and equality of both HIA builds."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ARTIFACTS = {
    "results.json": "248e77e73469c6ff86a1b4d986003ac646b8f2ff89c9d38644fea9180f63fc4c",
    "arm_profiles.json": "f4d0a0c10d08b08629ba6c7ad48b89ff0ab96a9423fc6ce45386f773c027b9b8",
    "hardware.json": "6cf194cdb31975d31dd6e48519c663492658e85a95a3ede518d4868451ae428c",
    "vectors.json": "90b3759091ae313918f2087865a15530f68507895f6e954099fda66d1430ab75",
    "../results.json": "7d79e79716e252e2bf2f195f12c63f8c865710eef4836a8956ba5eac2e8b4b20",
}
HIA = ("batch64", "plan64", "batch128", "plan128")
ARMS = (*HIA, "cpp", "rust", "cpp_native", "rust_native")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def receipt(name):
    raw = (HERE / name).read_bytes()
    require(sha256(raw).hexdigest() == ARTIFACTS[name], "digest " + name)
    return json.loads(raw)


def verify(other, intel):
    require(intel["commit"] == "f94386a753e5812a18f73afab68d749010ac271d", "source version")
    for key in ("schema", "tree", "files", "commit", "order", "warmups_per_arm",
                "control_calls", "extra_buffers_per_arm"):
        require(intel[key] == other[key], key)
    for name in ("run_plan.py", "choices.py"):
        raw = (BASE / name).read_bytes()
        require(sha256(raw).hexdigest() == other["sources"][name], "baseline driver")
        port = raw.replace(b"clang++-20", b"clang++-18") if name == "run_plan.py" else raw
        require(sha256(port).hexdigest() == intel["sources"][name], "compiler-only adaptation")
    require(intel["cpu_affinity"] == [2], "measurement affinity")
    require(len(intel["order"]) == 112, "rounds")
    for column in zip(*intel["order"]):
        require(Counter(column) == {arm: 14 for arm in ARMS}, "unbalanced round positions")
    require(set(intel["builds"]) == set(ARMS), "all controls required")
    for arm in ARMS:
        first, second = other["builds"][arm], intel["builds"][arm]
        expected = ["clang++-18" if word == "clang++-20" else word for word in first["command"]]
        require(second["command"] == expected, "compiler flags " + arm)
        if arm in HIA:
            for field in ("source_sha256", "core_sha256", "object_sha256", "plan_sha256",
                          "frame_bytes", "text_bytes"):
                require(first[field] == second[field], f"{arm} {field}")
    require(set(intel["corpora"]) == {"hia", "other_text"}, "corpora")
    for label, data in intel["corpora"].items():
        first = other["corpora"][label]
        for field in ("sha256", "suffixes", "files", "bytes"):
            require(data[field] == first[field], "corpus " + field)
        for task in ("count_lf", "count_starts"):
            row = data[task]
            for field in ("result", "chunks"):
                require(row[field] == first[task][field], field)
            require(set(row["samples_ns"]) == set(ARMS) == set(row["summary"]), "backend set")
            for arm, values in row["samples_ns"].items():
                require(len(values) == 112 and all(type(n) is int and n > 0 for n in values), "times")
                ordered = sorted(values)
                expected = dict(median_ns=median(ordered), p95_ns=ordered[106], p99_ns=ordered[110])
                require(row["summary"][arm] == expected, "quantile " + arm)


if __name__ == "__main__":
    reference = receipt("../results.json")
    measured = receipt("results.json")
    verify(reference, measured)
    require(receipt("vectors.json")["results_sha256"] == ARTIFACTS["results.json"], "vector binding")
    arm = receipt("arm_profiles.json")
    require(arm["commit"] == measured["commit"] and arm["target_execution"] is False and
            arm["core_sha256"] == measured["builds"]["plan128"]["core_sha256"] and
            arm["source_sha256"] == measured["builds"]["plan128"]["source_sha256"], "ARM probe identity")
    cpu = receipt("hardware.json")
    require(cpu["platform"] == measured["platform"] and
            [cpu["logical_cpu"]] == measured["cpu_affinity"], "CPU report")
    print("Matching source, corpora, plans, four HIA objects and 3,584 Intel scan timings")
