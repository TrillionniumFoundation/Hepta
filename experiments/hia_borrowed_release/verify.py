"""Check the retained summaries. Use replay.py for a fresh solver pass over the original store."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PINS = {
    "checked_gate.py":"e37afb1feb7d51d5b1d28adc0bc3b355cb261313140372c74ef1e22809299d05",
    "dynamic.jsonl":"d95b089435935ed99f1981c59b23bfd5010f3acfaf549b9214a08e0c48c9fa36",
    "dynamic.py":"7a0219de9dd3b77036167f433ee275bf387a5ef2050d8ef3908dce3588fb5102",
    "replay.json":"809474f13a8e1a6941362ae7bfe49a438262335b4f0d4ec591639dd76402d351",
    "replay.py":"3a7d48eb6cc3d2c9b46ba2ef470a22c4411b03f7de4993c6551aae2b346f3100",
}


def check(value, field):
    if not value:
        raise ValueError(field)


for key, digest in PINS.items():
    check(sha256((ROOT/key).read_bytes()).hexdigest() == digest, key)
d = json.loads((ROOT/"replay.json").read_bytes())
check(d["head"] == "e61e6136b1751c7b596dfb9021fe8b3c0c75f43e" and
      d["tree"] == "e328d8229e0cfeb39a149c1518c5c253786b29f2" and d["solver"] == "4.15.4", "checkout")
check(d["encoder_manifest"] == "ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e"
      and d["encoder_image"] == "b684aaa4de74f6f2661b2454807f1601fb6156a1880c86d5d35e5220512c0445", "encoder")
before = {"generation":"1", "epoch":"1"}
after = {"generation":"0", "epoch":"2"}
expected = ["borrowed-" + k + "-loaded-execution-v1" for k in ("word","ranges")]
check([r["execution_profile"] for r in d["results"]] == expected, "profiles")
for k in ("native_artifact_sha256","target_buffer_sha256"):
    check(len({r[k] for r in d["results"]}) == 2, k)
check(len({r["acceptance_profile"]["sha256"] for r in d["results"]}) == 2, "profile pins")
for row in d["results"]:
    check(row["complete"] and not row["runtime_mcp_qualified"] and row["worker_requests"] == 27
          and row["actual_owned_children"] == len(row["child_wall_ns"]) == 3
          and all(0 < int(x) <= 10_000_000_000 for x in row["child_wall_ns"])
          and row["original_native_cap_ms"] == 10000 and row["original_memory_cap_bytes"] == 536870912
          and row["acceptance_profile"]["id"] == "hia-checked-release-v1"
          and row["retained_execution_queries"] == 45 and row["fresh_solver_replays"] == 50, "execution")
    check(row["adopted"] == before and row["restored"] == after and row["durable_lease_reopened"]
          and row["missing_proof_rejected"] == "E_HIA_CLAIM_REQUIRED"
          and row["released_lease_rejected"] == "E_HIA_LEASE"
          and row["replayed"] == ["hia_emit","hia_verify","hia_evaluate","hia_adopt","hia_rollback"], "state")
samples = [json.loads(line) for line in (ROOT/"dynamic.jsonl").read_bytes().splitlines()]
src = "aafe0123456789abcdbb"
for row, (suffix, index, result, buffers) in zip(samples, (
        ("load",0,1,[src]), ("store",0,0,["1234fe0123456789abcd56"]),
        ("copy",1,0,[src,"1234cdab8967452301fe56"])), strict=True):
    check(row["case"] == "unaligned-" + suffix and row["status"] == "proved" and row["encoder_bswap"] == 2
          and row["profile"] == expected[index] and row["lease_buffers"] == buffers and row["full_rax"] == result
          and row["adopted"] == before and row["rollback"] == after, "memory")
print("Two release profiles, 54 Worker requests, six children, 100 solver replays and three unaligned trials")
