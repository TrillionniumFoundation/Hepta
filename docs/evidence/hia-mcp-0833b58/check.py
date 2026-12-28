"""Check the published 0833b58 evidence. No Worker is launched by this check."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
HEPTA = "0833b58fbced0cbeac2c45b3349ad9474f9aa81d"
RUNTIME = "ea03612e3814a02c0121e68dab66cd26e2eca0d1"
DIGESTS = {
    "matrix": "9ad34bb5ccc29508930825615894c5273ab3409a81e7d6e54a457bebcf2c2d19",
    "controls": "38832a742b892b5518c4bd173da3e9646deb97c9035d2b0bd9f246c0bee4bd3b",
    "mutations": "a3c3240970f00a50152e7d4d0238cd6658af39de6348089cc059f1fe804b0d63",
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
    for leaf, digest in controls["backend"]["source_sha256"].items():
        files["hepta/" + leaf] = digest
    require(len(files) == 10, "expected ten different source files")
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
    q = controls["parallel_json"]
    require(q["object_bytes_equal"] is True and q["checks_per_run"] == 19 and q["processes_per_run"] == 73
            and q["manifest_sha256"] == modules["json"]["manifest_sha256"]
            and q["parallel_worker_report_sha256"] != q["chain_worker_report_sha256"]
            == modules["json"]["worker_report_sha256"], "independent JSON runs")
    backend = controls["backend"]
    bundles = backend["helper_bundles"]
    require(set(bundles) == {"default", "first-default", "extended", "typed", "arm64"}
            and len(set(bundles.values())) == 5
            and bundles["default"] == backend["default_installation"]["native_helpers_sha256"]
            and backend["helper_image_bytes"] == 12796
            and backend["helper_image_sha256"] == "1bd36398eb798e05a10e5314750959cfcc7391bc8229b6fe8137b10db6d27860"
            and controls["first_default"]["report_sha256"] != matrix["default"]["report_sha256"]
            and controls["first_default"]["checks"] == matrix["default"]["checks"], "helper identity")
    held = controls["compiled_cache_rejections"]
    require(controls["root_binding"]["foreign_checkout_status"] == "HOLD"
            and controls["root_binding"]["foreign_checkout_transport_sessions"] == 0
            and set(held) == {"arm64", "typed", "extended"}
            and all(row["status"] == "HOLD" for row in held.values()), "source rejections")
    require({name: row["tests"] for name, row in controls["tests"].items()}
            == {"backend-compat": 90, "source-agent": 1, "source-api": 1, "typed-agent": 5, "typed-installed": 3},
            "test counts")
    require(mutations["original_replays_verified"] == len(mutations["changes_rejected"]) == 9
            and set(mutations["changes_rejected"].values()) == {7}, "mutation controls")
    if source is not None:
        check_sources(source, controls)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Also check the ten source files from the measured Hepta revision")
    args = parser.parse_args()
    verify(args.source)
    print("Verified 14 steps, 287 checks, 512 module jobs and 63 mutation refusals.")
