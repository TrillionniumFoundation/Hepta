"""Check the public projections only. Use audit.py on an original private run."""
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
PINS = {
    "4a93725": "581b5c414089fcf2c3e95691feb84793a000415239551577d8c8e021e238cfca",
    "b348e7a": "14d5dd0cbe97e94ae0675800393fde45d9ca7deb51622bd58048b08b38916e17",
    "6234595": "1926ea6984299d98a2e54d7627b6ee2dd97c3ef0c8ca28eebc217d4cb39057ac",
    "cli": "cf81b8e7d0be1d93eed24241c11dc9cc41b66f4168bb7f1b4d7272e9be84496e",
}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def read(name):
    raw = (HERE / (name + ".json")).read_bytes()
    need(sha256(raw).hexdigest() == PINS[name], name)
    return json.loads(raw)


def verify():
    select, bad = read("cli")["observations"]
    need(sha256((HERE / "sample.hepta").read_bytes()).hexdigest() == select["input_sha256"]
         and select["exit_code"] == 0 and bad["exit_code"] == 2 and not bad["output_bytes"], "control")
    runs = []
    for name in ("4a93725", "b348e7a", "6234595"):
        record = read(name)
        runs.append(record)
        need(record["commit"][:7] == name and record["qualification"] == "PASS_SCOPED_NONPRODUCTION_LIFECYCLE"
             and not record["production_adoption"] and not record["remote_mcp_endpoint_qualified"]
             and record["claims"]["lowering_refinement"] == "unsupported", "scope")
        need(record["context"] == "hepta.hia.agent.workload.v2" and record["foreign_buffer_exports"] ==
             [{"function": "f0", "max_buffer_bytes": 1 << 20}]
             and record["worker_calls"] == sum(record["tool_counts"].values()) == 25
             and record["consumer_processes"] == 6 and record["request_replay_identical"]
             and record["states"] == [{"epoch": str(i), "generation": str(g)}
                                       for i, g in enumerate((0, 1, 0))]
             and record["retained_lease_generation"] == "1" and record["fresh_lease_generation"] == "0"
             and record["released_lease"] == {"status": "rejected", "code": "E_HIA_LEASE"}, "lifecycle")
        observations = record["vm_native_agreement"]
        need([r["returned_u32"] for r in observations] == [361, 2**32 - 1, 2**32 - 2] and
             [r["buffers"][0]["sha256"] for r in observations] ==
             [c["input_sha256"] for c in (select, bad, select)] and
             record["compiled_image_sha256"] == select["output_sha256"] and
             record["compiled_image_bytes"] == select["output_bytes"] == 361 and
             all(r["buffers"][1]["sha256"] == sha256(bytes([165]) * 8192).hexdigest()
                 for r in observations[1:]), "compiler observations")
    varying = {"commit", "installation", "qualification_sha256", "tree", "wall_ns"}
    for key in ("commit", "tree", "qualification_sha256"):
        need(len({item[key] for item in runs}) == len(runs), key)
    for run in runs[1:]:
        need({k for k in run.keys() | runs[0].keys() if run.get(k) != runs[0].get(k)} <= varying,
             "unexpected drift")
    print("Three scoped f0 lifecycle reports and the separate CLI control agree.")


if __name__ == "__main__":
    verify()
