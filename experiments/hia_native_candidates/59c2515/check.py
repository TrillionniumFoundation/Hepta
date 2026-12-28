"""Verify the public BSWAP comparison without running a candidate."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = {
    "bounds.json": "c14824dcb795b4a03b29e9a46339feb0e8f83cc5a130b2afcf79a41cd1233246",
    "consumers.json": "eb5058c4c8b21304426f2a3619ccfb2e082d38962aa008f0229e01782d2e78e2",
    "controls.json": "2f824a4a599e62ef1264334154c1c97ff8fe7354531eabbc8b6a9683ba0c985a",
    "encoder.json": "c26c8fb9f5dccb49c1ee035020cb5d01878f7616ef3ce812bd4e163d4d27598c",
    "matrix.json": "ba6d01984d2cb3a86f849be21837641094887ec6ff80769b81423039ad3f8a13",
    "tests.json": "8073933c3836a0e5f833fde7fcb84ee46ac329601a2d3ac76b061b98afa264ba"
}


def read(path):
    return json.loads(path.read_bytes())


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def need(ok, name):
    if not ok:
        raise ValueError(name)


def check():
    for filename, expected in PINS.items():
        path = HERE / filename
        need(pin(path) == expected and read(path)["status"] == "PASS", filename)
    tests = read(HERE / "tests.json")
    matrix = read(HERE / "matrix.json")
    groups = tests["groups"]
    source = HERE.parent / "original.json"
    encoder = HERE.parent / "bswap_reference.json"
    need(pin(source) == matrix["reference_sha256"] and pin(encoder) == matrix["encoder_reference_sha256"],
         "reference")
    expect = read(source)
    expect["machine-encoding"] = read(encoder)
    rows = matrix["roles"]
    need(len(rows) == 54 and set(rows) == set(expect) and matrix["verified_native_commands"] == 486
         and matrix["cold_checks"] == 11 and 0 < matrix["cold_elapsed_ns"] < 180_000_000_000
         and not matrix["compile_or_manifest_fallback"] and matrix["hosted_verification_and_publication"]
         and not matrix["production_activated"], "candidate matrix")
    for key, row in rows.items():
        need(row["native_commands"] == 9 and all(row[k] == expect[key][k] for k in
             ("image_sha256", "manifest_sha256")), key)
    need(tests["sha256"] == {k: PINS[k + ".json"] for k in ("consumers", "controls", "matrix")}
         and tests["unique_tests"] == sum(item["tests"] for item in groups.values()) == 171
         and not tests["retained_encoder_entries"], "test set")
    selection = read(HERE / "encoder.json")
    release = tests["checked_release"]
    need(release["head"] == "59c251565f04a7d4ad579485ca6c15f2afb0cd8e"
         and release["worker_cases"] == ["repeated", "depth4"]
         and release["loaded_cases"] == ["scalar_calls_repeated", "scalar_calls_depth4"]
         and not release["runtime_mcp_qualified"] and not selection["production_activated"]
         and selection["same_unique_tests"] == 80
         and selection["native_operations_per_run"] == tests["native_encoding_calls"] == 94877
         and all(release["machine_encoding"][k] == selection[k] == rows["machine-encoding"][k]
                 for k in ("manifest_sha256", "image_sha256")), "encoder selection and release")
    bounds = read(HERE / "bounds.json")
    controls = read(HERE / "controls.json")
    consumers = read(HERE / "consumers.json")
    need(set(consumers["admissions_or_build_consumers"]) == set(rows) and consumers["linked_program_exit"] == 37
         and consumers["malformed_link_exit"] == 2 and len(set(controls["rejected"])) == 34
         and bounds["successes"] == 108 and bounds["silent_refusals"] == 275 and bounds["requests"] == 383,
         "consumer and boundary cases")
    print("PASS 54 roles, 486 commands, 171 distinct tests, two checked releases and 383 boundary requests")


if __name__ == "__main__":
    check()
