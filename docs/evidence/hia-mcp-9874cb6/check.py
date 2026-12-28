"""Check the published 9874cb6 evidence. No Worker is launched by this check."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
HEPTA = "9874cb6a039f133e9d097cf693174d933ec14c7b"
RUNTIME = "ea03612e3814a02c0121e68dab66cd26e2eca0d1"
DIGESTS = {
    "controls": "bd5f6ac40fc6fa14d07cbe3fba1ec167a7fb5d1377cef797c10c5a6a1f03361e",
    "holds": "386466a7a7426d77e6ab5c0cb98fb24c78bc60e878bc6d8daa899d49f33e8e42",
    "matrix": "9dc0c560911643e2589e0906007215835e998d1eb5c069fec365bb1c1413a4c8",
    "mutations": "f3b24218aa8b9f46a8f455852357673635268edf69a565a809559a8bafda1699",
    "native-timeout": "e98bb33e414a4c5116f191f543030bd8e2794b481c01222210cbd7b9717a13d9",
    "probe-holds": "4ece152c613fc448a9ec2757abb3a357a453c2ce386c93271266cb6b43241156"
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
    files["hepta/hia_agent_store.py"] = "3b009fff3c6dda6884ced18ad7fb090dd664d01d909ecb73e693749077c55d83"
    for filename, expected in files.items():
        require(sha256((source / filename).read_bytes()).hexdigest() == expected, filename)


def verify(source=None):
    matrix, controls, mutations = map(read, ("matrix", "controls", "mutations"))
    require(controls["matrix_sha256"] == mutations["matrix_sha256"] == DIGESTS["matrix"], "matrix binding")
    require(all(matrix[k] == controls[k] for k in
                ("sources", "runtime_binary_sha256", "chain_sha256", "cold_report_sha256"))
            and matrix["sources"]["hepta"]["commit"] == controls["m0"]["head"] == HEPTA
            and matrix["sources"]["hepta"]["tree"] == controls["m0"]["tree"] == "3382b175d5f5fe905643f84a40b2377caf66b2a4"
            and matrix["sources"]["runtime"]["commit"] == RUNTIME
            and matrix["sources"]["runtime"]["tree"] == "c0bfe32124a30e38a9cbb4c72066a2f0774e5f41"
            and matrix["runtime_binary_sha256"] == "93e3a2b93181f7ecfbb97867c9b47abeca1bbce42bd510198e44e829a5a2bd95"
            and matrix["cold_report_sha256"] == "21733e7a1c62e25f4aeb5765abfa00d6b0dd967c43decf864ca08ae38fd60271"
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
    holds, probes, timeout = map(read, ("holds","probe-holds","native-timeout"))
    require(set(holds) == {"default","typed","arm64"} and set(probes) == {"extended","typed","arm64"}
            and all(row["sessions"] == 0 and row["reason"] == "shared_parent_rejected"
                    for row in holds.values()), "prior roots")
    require({k:v["identical_rechecks"] for k,v in probes.items()} ==
            {"extended":261,"typed":209,"arm64":421} and
            all(v["final_status"] == 0 and v["final_stdout_bytes"] == 0
                and v["reason"] == "empty_policy_output" for v in probes.values()), "policy holds")
    held = [*holds.values(),*probes.values()]
    require(all(r["status"] == "HOLD" and r["clean"] is True for r in held) and
            all(len({row[k] for row in profiles+held}) == 15 for k in ("report_sha256","cleanup_sha256")),
            "distinct attempts")
    require(timeout["status"] == "FAIL" and timeout["timed_out"] is True
            and timeout["returncode"] == -9 and timeout["clean"] is True and
            timeout["report_sha256"] != modules["m0"]["worker_report_sha256"], "local timeout")
    require(controls["worker_sha256"] == "2a7699c3417006cfe2498711e17577222ada8b1331b60cc3b8084ba436faae7a"
            and controls["chain_sha256"] == "5e2defe641e7ee514c91bec7c9c21fccff80a86efc7bebc6dc56c2d37b2adb98",
            "worker and chain digests")
    require(mutations["original_replays_verified"] == len(mutations["changes_rejected"]) == 9
            and set(mutations["changes_rejected"].values()) == {7}, "mutation controls")
    if source is not None:
        check_sources(source, controls)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Also check seven source files from the measured Hepta revision")
    args = parser.parse_args()
    verify(args.source)
    print("Verified 14 steps, 287 checks, 512 module jobs and 63 mutation refusals.")
