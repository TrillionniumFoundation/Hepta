"""Cross-check two JSON Worker runs, five SSH profiles and archived controls."""
import json
from hashlib import sha256
from pathlib import Path


HERE = Path(__file__).resolve().parent


def require(ok, label):
    if not ok:
        raise ValueError(label)


def verify():
    raw = (HERE / "matrix.json").read_bytes()
    m = json.loads(raw)
    c, n = [json.loads((HERE / name).read_bytes()) for name in ("controls.json", "mutations.json")]
    require(sha256(raw).hexdigest() == c["matrix_sha256"] == n["matrix_sha256"]
            == "83d45e1576e1105e018540b9db9aa174c9a8d03c42056811726bd9277f982eb1", "matrix")
    require(all(m[k] == c[k] for k in ("sources", "runtime_binary_sha256", "chain_sha256", "cold_report_sha256"))
            and m["environment_profile"] == "private-local-ssh-v1" and c["chain_steps"] == 14
            and m["sources"]["hepta"]["commit"] == "15953e5f4ed37db5d45d226e5aab9745dd303d6c"
            and m["sources"]["runtime"]["commit"] == "ea03612e3814a02c0121e68dab66cd26e2eca0d1", "source pair")
    modules = m["modules"]
    require({k: row["worker_processes"] for k, row in modules.items()}
            == {"m0": 49, "m0core": 51, "m3": 49, "core": 51, "json": 73}
            and sum(row["calls"] for row in modules.values()) == 585
            and sum(row["fresh_jobs"] + row["original_jobs"] for row in modules.values()) == 512
            and sum(row["checks"] for row in modules.values()) == 119
            and [m[k]["checks"] for k in ("default", "execution", "typed", "arm64")] == [16, 44, 18, 90],
            "observations")
    for profile, item in c["installations"].items():
        require(modules[profile]["installation_report_sha256"] == item["installation_sha256"], profile)
    q = c["parallel_json"]
    require(q["object_bytes_equal"] is True and q["checks_per_run"] == 19 and q["processes_per_run"] == 73
            and q["manifest_sha256"] == modules["json"]["manifest_sha256"]
            and modules["json"]["worker_report_sha256"] == q["chain_worker_report_sha256"]
            != q["parallel_worker_report_sha256"], "two JSON runs")
    require(n["original_replays_verified"] == len(n["changes_rejected"]) == 9
            and set(n["changes_rejected"].values()) == {7}, "mutation controls")


if __name__ == "__main__":
    verify()
    print("Verified the paired 14-step chain, 287 checks, five module runs and 63 refusals.")
