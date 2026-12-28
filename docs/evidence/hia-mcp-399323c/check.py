"""Check the published 399323c evidence. No Worker is launched by this check."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
HEPTA = "399323c908b81c55857b08ed94bba332d7121a73"
RUNTIME = "ea03612e3814a02c0121e68dab66cd26e2eca0d1"
DIGESTS = {
    "matrix": "89d6263eed4eb09d17ae5790b3e9509e5a24e2052a891917ad4114f7e9e6d0d2",
    "controls": "14815533b8b3f05306b1df37f50fff31a5e104cd8b4c9c7ff95c5dff9e31ff19",
    "mutations": "9074974b273b530a4610531fa775310d5457f3fce25326161d770e5c04e18195",
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read(name):
    raw = (HERE / (name + ".json")).read_bytes()
    require(sha256(raw).hexdigest() == DIGESTS[name], name)
    return json.loads(raw)


def check_sources(source, controls):
    m0 = controls["m0"]
    files = {
        "hepta/hia_module_compiler_v9_producer.py": m0["production_policy"],
        "examples/hia_bootstrap/selfhost.hepta": m0["source_sha256"],
    }
    for owner in m0["owners"].values():
        files[owner["source"]] = owner["sha256"]
    require(len(files) == 6, "expected six production files")
    for filename, expected in files.items():
        require(sha256((source / filename).read_bytes()).hexdigest() == expected, filename)


def verify(source=None):
    matrix, controls, mutations = map(read, ("matrix", "controls", "mutations"))
    require(controls["matrix_sha256"] == mutations["matrix_sha256"] == DIGESTS["matrix"], "matrix binding")
    require(all(matrix[k] == controls[k] for k in
                ("sources", "runtime_binary_sha256", "chain_sha256", "cold_report_sha256"))
            and matrix["sources"]["hepta"]["commit"] == controls["m0"]["head"] == HEPTA
            and matrix["sources"]["hepta"]["tree"] == controls["m0"]["tree"]
            and matrix["sources"]["runtime"]["commit"] == RUNTIME
            and matrix["environment_profile"] == "private-local-ssh-v1", "source pair")
    require(controls["chain_steps"] == 14 and controls["cold_report_sha256"] == controls["m0"]["cold_report_sha256"]
            and 0 < int(controls["cold_elapsed_ns"]) <= 180_000_000_000
            and controls["m0"]["native_calls"] == 38
            and set(controls["m0"]["owners"]) == {"graph", "frontend", "object", "linker"}
            and controls["generations"]["completed_native_calls"] == 175
            and controls["generations"]["completed_transitions"] == 3, "cold and generations")
    modules = matrix["modules"]
    require({k: row["worker_processes"] for k, row in modules.items()}
            == {"m0": 49, "m0core": 51, "m3": 49, "core": 51, "json": 73}, "module selections")
    for name, calls in (("m3", 16), ("core", 1), ("json", 2)):
        item = controls["installations"][name]
        require(item["native_calls"] == calls and item["installation_sha256"] == modules[name]["installation_report_sha256"]
                and item["interruption_sha256"] != item["installation_sha256"], name)
    observations = controls["observations"]
    profiles = [matrix[k] for k in ("default", "execution", "typed", "arm64")]
    require([row["checks"] for row in profiles] == [16, 44, 18, 90]
            and sum(row["calls"] for row in modules.values()) == observations["module_calls"] == 585
            and sum(row["fresh_jobs"] + row["original_jobs"] for row in modules.values())
            == observations["unique_terminal_jobs"] == 512, "module observations")
    profiles.extend(modules.values())
    require(sum(row["transport_sessions"] for row in profiles) == observations["ssh_sessions"] == 56
            and sum(row["checks"] for row in profiles) == observations["checks"] == 287
            and len({row["report_sha256"] for row in profiles}) == 9
            and len({row["cleanup_sha256"] for row in profiles}) == 9, "SSH reports")
    prior = controls["prior_arm64_attempt"]
    require(prior["status"] == "HOLD" and prior["report_sha256"] != matrix["arm64"]["report_sha256"]
            and prior["cleanup_sha256"] != matrix["arm64"]["cleanup_sha256"], "prior ARM64 attempt")
    require(controls["worker_sha256"] == "280a4feecf3a89db15bc768c920c03fc3dd8bb4d2a79ad04765835d16440921d"
            and controls["chain_sha256"] == "0643aba57e73f5880a7bf99d4bd9a8feca3d2d1a6077cae48dc536662141fe28",
            "worker and chain digests")
    require(mutations["original_replays_verified"] == len(mutations["changes_rejected"]) == 9
            and set(mutations["changes_rejected"].values()) == {7}, "mutation controls")
    if source is not None:
        check_sources(source, controls)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Also check the six source files from the measured Hepta revision")
    args = parser.parse_args()
    verify(args.source)
    print("Verified 14 steps, 287 checks, 512 module jobs and 63 mutation refusals.")
