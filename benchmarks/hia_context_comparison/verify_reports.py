"""Reconcile published summaries and recompute the table. Does not rerun tests."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import zipfile

ROOT = Path(__file__).resolve().parent
HEPTA = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
RUNTIME = "a49934aa59a7fc5a34ca39473e5a326a0d05ec67"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def file_hash(path):
    return sha256((ROOT / path).read_bytes()).hexdigest()


def read(name):
    return json.loads((ROOT / "evidence" / (name + ".json")).read_bytes())


def performance():
    controls = read("returns")
    require(controls["benchmark_sha256"] == file_hash("evidence/baseline.json")
            and controls["checker_sha256"] == file_hash("prove.py"), "baseline")
    runs = [read("leaf-" + str(i)) for i in (2, 3, 4)]
    arms = {"canonical", "v5", "specialized", "leaf", "cpp", "rust"}
    for run in [read("baseline"), read("leaf-1"), *runs]:
        for filename, digest in run["sources"].items():
            require(Path(filename).name == filename and file_hash(filename) == digest, filename)
    table = {}
    for name in ("add7", "quadratic", "iterate"):
        rows = [r["workloads"][name] for r in runs]
        count = rows[0]["calls_per_sample"]
        require(all(r["calls_per_sample"] == count and len(r["samples"]) == 24
                    and r["leaf_body_equal_before_after"] for r in rows), name)
        samples = [s for r in rows for s in r["samples"]]
        for s in samples:
            require(set(s["ns"]) == set(s["outputs"]) == set(s["order"]) == arms
                    and len(s["order"]) == len(arms) and len(set(s["outputs"].values())) == 1, name)
        table[name] = {
            "samples": len(samples),
            "median_ns": {arm: round(median(s["ns"][arm] for s in samples) / count, 3) for arm in arms},
            "leaf_faster": {arm: sum(s["ns"]["leaf"] < s["ns"][arm] for s in samples)
                            for arm in ("cpp", "rust")}}
    return table


def check():
    for name, key, script in (
            ("affine", "driver_sha256", "affine_check"), ("short-view", "driver", "short_view"),
            ("stdio", "driver_sha256", "stdio_chain"), ("portable-jni", "driver_sha256", "portable_jni"),
            ("aar-execution", "harness_sha256", "aar_execution"), ("arm-emulated", "driver_sha256", "arm_execution"),
            ("add7-objects", "driver_sha256", "portable_objects"), ("linked-word", "driver_sha256", "linked_word_check")):
        require(read(name)[key] == file_hash(script + ".py"), name)
    old, new = [[(r["path"], r["blob"], r["core"]) for r in read(name)["rows"]]
                for name in ("sources-main", "sources-word")]
    require(sorted(old) == sorted(new) and len(new) == 391, "original source inventory")
    cores = {path: core for path, _, core in new}
    short = read("short-view")
    require(len(short["rows"]) == 338 and short["hepta"] == HEPTA and all(
        cores[k] == v["core"] and v["short_v2"] < v["canonical_v1"] for k, v in short["rows"].items()),
        "syntax census")
    require(all(sum(v[k] for v in short["rows"].values()) == x
                for k, x in short["totals"].items()), "syntax totals")
    native, scalar, affine, bootstrap = map(read, ("mcp-word", "mcp-scalar-word", "affine", "stdio"))
    require(all(r["hepta"] == HEPTA and r["runtime"] == RUNTIME for r in (native, scalar, affine))
            and native["runtime_binary_sha256"] == scalar["runtime_binary_sha256"] == affine["binary_sha256"]
            and bootstrap["hepta"] == HEPTA and bootstrap["cold_sha256"] == native["cold_report_sha256"],
            "unmatched Runtime or cold reports")
    require(sum(scalar["calls_by_tool"].values()) == scalar["calls"] == 443
            and len(scalar["checks"]) == 12 and len(native["checks"]) == 18
            and all(v is True for r in (scalar, native) for v in r["checks"].values()), "MCP")
    a, b = [r["images"] for r in bootstrap["generations"]]
    require(a[0] == a[1] == a[2] and b[0] != b[1] == b[2] and a[2] != b[2], "ET_EXEC generations")
    require(affine["negative"]["behavior_equivalence"] == "refuted" and
            affine["candidate"]["behavior_equivalence"] == "proved" and
            affine["outcome"] == "unchanged" and not affine["adoption_requested"], "affine control")
    objects = read("portable-objects")["fixtures"]
    mapping = {(p["name"], row["target"]): row["sha256"] for p in objects for row in p["objects"]}
    require(len(objects) == 11 and len(mapping) == 44 and all(
        p["hepta"] == HEPTA and p["driver_sha256"] == file_hash("portable_objects.py")
        for p in objects), "portable object bindings")
    proofs = [o["supplied_object_validation"] for p in objects for o in p["objects"]
              if o["supplied_object_validation"] is not None]
    require(len(proofs) == 22 and all(len(p["queries"]) == 5 and all(
        q["result"] == q["expected"] for q in p["queries"]) for p in proofs), "ARM scalar obligations")
    emulated, jni, aar = map(read, ("arm-emulated", "portable-jni", "aar-execution"))
    require(len(emulated["rows"]) == 22 and all(
        mapping[r["fixture"], r["target"]] == r["object_sha256"] for r in emulated["rows"]),
        "emulation objects")
    require(jni["fixture_map_sha256"] == emulated["fixture_map_sha256"]
            and jni["hepta"] == aar["hepta"] == HEPTA
            and jni["aar_sha256"] == aar["aar_sha256"] == file_hash("hia-scalars-arm64.aar"), "AAR")
    with zipfile.ZipFile(ROOT / "hia-scalars-arm64.aar") as archive:
        shared = archive.read("jni/arm64-v8a/libhia_scalars.so")
    require(sha256(shared).hexdigest() == jni["android_arm64"]["sha256"] == aar["so_sha256"], "JNI")
    for p, j, e in zip(objects, jni["entries"], aar["entries"], strict=True):
        android, = [o for o in p["objects"] if o["target"] == "aarch64-linux-android"]
        require(p["core_sha256"] == j["core"] and p["name"] == j["symbol"] == e["symbol"]
                and android["text_sha256"] == j["arm_text"] and j["method"] == e["method"], "JNI binding")
    word = read("linked-word")
    observed = json.loads((ROOT.parent / "hia_aarch64_word/observations.json").read_bytes())
    require(len(word["records"]) == 8 and word["linker"] == observed["linker"], "A64 input")
    for a, b in zip(word["records"], observed["observations"], strict=True):
        require(all(a[k] == b[k] for k in ("core", "object", "linked_text", "kind", "read", "write"))
                and a["opposite_endian_control"] == "sat" and len(a["counterexample_queries"]) == 4
                and set(a["counterexample_queries"].values()) == {"unsat"}, "linked A64 results")
    return {"consistency_only": True, "performance": performance(), "syntax_bytes": short["totals"],
            "source_files": len(new), "portable_objects": len(mapping), "runtime": RUNTIME, "hepta": HEPTA}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True, indent=2))
