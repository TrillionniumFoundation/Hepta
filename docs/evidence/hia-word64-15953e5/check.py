"""Check projected source, product and target identities from both Linux runs."""
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parents[2] / "experiments"
HEAD = "15953e5f4ed37db5d45d226e5aab9745dd303d6c"
TREE = "6ff26137c02e554b2b3ea42755e97eb95d60aca7"
B3 = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(d):
    require((d["source_commit"], d["source_tree"]) == (HEAD, TREE), "source snapshot")
    cold, m, g, f = (d[k] for k in ("cold", "modular", "generations", "fixed_point"))
    require(cold["status"] == "COLD_SELFHOST_REPLAY_PASS" and cold["generation_sha256"] == [B3] * 3
            and cold["modified_generation_sha256"] != [B3] * 3 and 0 < cold["wall_elapsed_ns"] <= 180_000_000_000
            and d["cold_sha256"] == m["cold_report_sha256"] and m["compiler_sha256"] == B3,
            "fixed Core")
    for item, count in ((m, 124), (g, 160)):
        require(item["completed_native_calls"] == item["completed_admitted_native_calls"] == count
                and item["all_successor_products_equal"] is True, "modular generations")
    require(g["fixed_point_generations"] == [1, 2, 3] and m["source_map_sha256"] == g["source_map_sha256"]
            and m["report_sha256"] == g["baseline_chain_report_sha256"] == f["baseline_chain_report_sha256"]
            and g["report_sha256"] == f["generations_report_sha256"], "chain binding")
    raw = EXPERIMENTS / "hia_word64_consumers/word64_sources/object_precise_word64.hepta"
    inputs = f["products"]
    require(f["status"] == "CURRENT_G3_WORD64_COMPLETE_SELFHOST_FIXED_POINT_PASS"
            and f["original_native_calls_admitted"] == 20 and f["new_native_calls"] == 0
            and f["only_object_owner_replaced"] is True and f["complete_function_bodies_preserved"] is True
            and f["source_sha256"] == pin(raw) == inputs["input.hepta"]["sha256"] == d["source_sha256"]
            and f["source_bytes"] == raw.stat().st_size == 351139 and len(inputs) == 19,
            "fixed point")
    for stage, receipt in (("word64", "first_report_sha256"), ("word-self", "selfhost_report_sha256")):
        row = d[stage]
        require(row["report_sha256"] == f[receipt] and row["completed_native_calls"] == 10
                and row["all_160_predecessor_calls_admitted"] is True and row["source_sha256"] == pin(raw)
                and row["linked_image_sha256"] == inputs["compiled.elf"]["sha256"]
                and row["linked_payload_sha256"] == inputs["compiled.linked"]["sha256"], stage)
    require(d["slot"]["source_sha256"] == pin(EXPERIMENTS / "hia_compiler_owners_modular/slot_bridge.hepta")
            and d["slot"]["completed_native_calls"] == 10
            and d["driver_sha256"] == pin(EXPERIMENTS / "hia_word64_behavior/run_word64_behavior.py"),
            "bridge and behavior source")
    rows = d["fixtures"]
    expected = {"word64"} | {x + "-" + t for x in ("self", "mutual") for t in ("u32", "u64", "bool")}
    require(set(rows) == expected, "fixture set")
    for name, r in rows.items():
        observed = tuple(r[k] for k in ("groups", "compile_native_calls", "bridge_native_calls", "entries", "returns"))
        require(observed == ((76, 8, 25, 1027, 959) if name == "word64" else (2, 10, 25, 26, 25)), name)
    totals = d["behavior"]
    for src, dst, count in (("compile_native_calls", "source_compile_native_calls", 68),
                            ("bridge_native_calls", "classic_bridge_native_calls", 175),
                            ("entries", "target_native_entries", 1183), ("returns", "target_native_returns", 1109)):
        require(sum(r[src] for r in rows.values()) == totals[dst] == count, src)
    require(totals["expected_target_signals"] == 74 and d["target_image_executed"] is True
            and totals["finite_behavior_only"] is True and totals["full_cold_qualification_passed"] is False
            and totals["whole_product_native_complete"] is False, "scope")


def compare(a, b):
    verify(a)
    verify(b)
    require(a["checkout"] == "git-detached" and b["checkout"] == "verified-index-tree"
            and a["cold_sha256"] != b["cold_sha256"] and a["fixed_point_sha256"] != b["fixed_point_sha256"]
            and a["behavior"]["report_sha256"] != b["behavior"]["report_sha256"]
            and a["fixed_point"]["products"] == b["fixed_point"]["products"], "independent receipts")
    for role, row in a["fixtures"].items():
        peer = b["fixtures"][role]
        require(row["source_sha256"] == peer["source_sha256"] and row["image_sha256"] == peer["image_sha256"]
                and row["consumer_report_sha256"] != peer["consumer_report_sha256"]
                and row["bridge_report_sha256"] != peer["bridge_report_sha256"], role)


if __name__ == "__main__":
    compare(*(json.loads((HERE / name).read_bytes()) for name in ("first.json", "second.json")))
    print("Two independent runs agree on 19 compiler products and seven classic target images.")
