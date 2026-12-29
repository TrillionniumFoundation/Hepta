# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reconcile the disjoint source inventory, native preview coverage and backend receipts."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rename import COMPILER, LIMIT, digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory


def reconcile(refs, files):
    checks = {}
    def receipt(name):
        raw = (files/name).read_bytes()
        checks[name] = digest(raw)
        doc = json.loads(raw)
        require(doc["revision"] == BASE and doc["pinned_matrix"] == INDEX, name)
        if "compiler" in doc:
            require(doc["compiler"] == COMPILER, "ordinary compiler identity")
        for driver, pin in doc["drivers"].items():
            pinned(HERE/driver, pin)
        return doc

    hoist = receipt("hoist-586d7e1.json")
    moves = receipt("moves-586d7e1.json")
    scalar = receipt("order-compare-586d7e1.json")
    special = receipt("routed-orders-586d7e1.json")
    direct = receipt("payload-586d7e1.json")
    pair = receipt("payload-overflow-586d7e1.json")
    wide = receipt("payload-wide-586d7e1.json")
    startup = receipt("payload-startup-586d7e1.json")
    extended = receipt("payload-extended-586d7e1.json")
    records = {row[0]: row for row in inventory(refs)}
    for doc in (scalar, special, direct, pair, wide, startup, extended):
        require(doc["mover"] == hoist["image"] and doc["indexer"] == moves["image"] and
                not doc["inputs_executed"] and not doc["objects_loaded" if doc is scalar else "products_loaded"] and
                not doc["speedup_claimed"], "measurement scope")

    scalar_paths = {r["path"] for r in scalar["measured_by_source"]}
    custom = {path for path, row in records.items() if row[4] != "plain"}
    others = set(records)-scalar_paths-custom
    groups = {"explicit_scalar": scalar_paths, "routed": custom, "direct": others}
    require(scalar_paths <= records.keys() and scalar_paths.isdisjoint(custom) and
            len(scalar_paths) == len(scalar["measured_by_source"]) and
            sum(map(len, groups.values())) == len(records), "source partition")
    require(Counter(records[p][4] for p in custom) == special["sources"] and
            Counter(records[p][4] for p in custom for _ in records[p][5]) == special["original_products"],
            "routed inventory")
    require(scalar["programs"]["measured"] == len(scalar_paths) and
            scalar["programs"]["explicit_exports"] == len(custom)+len(others) and
            direct["programs"]["scalar_object"] == len(scalar_paths), "scalar inventory")
    require(sum(len(records[p][5]) for p in records) == 564, "product inventory")
    require(pair["checked_plain"] == len(others)+len(scalar_paths), "plain coverage")
    oversized = {r["source"]: r for r in pair["records"]}
    enlarged = {r["source"]: r for r in wide["records"]}
    require(oversized.keys() == enlarged.keys() and oversized.keys() <= others and
            len(oversized) == pair["oversized_core_packets"] == wide["oversized_sources"] and
            len(oversized) == len(pair["records"]) == len(wide["records"]), "wide source identity")
    require(sorted(direct["refusals"]) == sorted([p, "refused_backend_packet_bytes"] for p in oversized),
            "three-input coverage gap")
    ordinary = others-oversized.keys()
    require(direct["programs"]["measured"] == len(ordinary), "ordinary direct count")
    stationary = set(hoist["without_permitted_move"])
    require(stationary <= records.keys() and len(records)-len(stationary) == hoist["native_previews_checked"],
            "source preview coverage")
    require(scalar_paths-stationary == {r["path"] for r in scalar["measured_by_source"] if r["candidates"]},
            "scalar candidates")
    require(len(custom-stationary) == special["moved_sources"] and
            sum(len(records[p][5]) for p in custom-stationary) == special["compared_products"] and
            len(ordinary-stationary) == direct["previews"] and
            len(oversized.keys()-stationary) == pair["previews"], "candidate coverage")
    require(wide["ordinary_threshold"] == LIMIT and wide["ordinary_control"]["backend"] == "compiler" and
            wide["ordinary_control"]["equal"] and not pair["backend_core_submitted"], "compiler selection")
    large_results = []
    for path, short in oversized.items():
        item = enlarged[path]
        require(short["original_sha256"] == records[path][5][0][1] == item["original"]["ordinary_product_sha256"]
                and short["core_bytes"] == item["original"]["core_bytes"] and
                ("candidate" in item) == (path not in stationary), "oversized product identity")
        for key in ("original", "candidate"):
            if key in item:
                order = item[key]
                require(order["backend"] == "wide" and order["core_bytes"] > LIMIT,
                        "unexpected wide route")
                large_results.append(order)
    require(len(large_results) == wide["wide_calls"] == wide["oversized_orders"] and
            sum(r["equal"] for r in large_results) == wide["exact_matches"], "wide totals")
    for comparison in (startup, extended):
        require(comparison["prior_receipt_sha256"] == checks["payload-wide-586d7e1.json"] and
                comparison["ordered_checks"] == digest(wire(comparison["records"])) and
                [r["source"] for r in comparison["records"]] == list(enlarged), "follow-up inventory")
    require(startup["wide"] == wide["wide"] and
            startup["ordinary_canonical_matches"] == startup["orders"] == len(large_results) and
            extended["matched_three_input_orders"] == len(large_results) and
            extended["matched_ordinary_originals"] == len(oversized) and
            extended["previews"] == pair["previews"] and extended["wide_calls"] == 0 and
            extended["generated_core_limit"] == 8*LIMIT and extended["supplied_assembly_limit"] == LIMIT and
            extended["payload_byte_deltas"] == pair["payload_byte_deltas"] and
            extended["payload_changed"] == pair["payload_changed"], "ordinary canonical replay")
    for repeat, shift in zip(startup["records"], extended["records"]):
        name = repeat["source"]
        require(shift["delta"] == oversized[name]["delta"] and
                shift["payload_changed"] == oversized[name]["payload_changed"], "same move measurement")
        for key in ("original", "candidate"):
            item, prior = repeat[key], enlarged[name][key]
            require(item["ordinary_matches_both_assembly_products"] and
                    item["core_sha256"] == prior["core_sha256"] and item["core_bytes"] == prior["core_bytes"] and
                    item["ordinary_sha256"] == prior["ordinary_product_sha256"] and
                    item["wide_sha256"] == prior["core_product_sha256"] and
                    (item["different_bytes"] == 0) == prior["equal"], "product comparison")
    totals = {key: dict(sources=len(group), original_products=sum(len(records[p][5]) for p in group),
                        moved_sources=len(group-stationary), stationary=len(group & stationary),
                        paths_sha256=digest(wire(sorted(group)))) for key, group in groups.items()}
    totals["explicit_scalar"]["compared_products"] = scalar["candidate_count"]
    totals["routed"]["compared_products"] = special["compared_products"]
    totals["direct"]["compared_products"] = direct["previews"] + pair["previews"]
    deltas = Counter(direct["payload_byte_deltas"]) + Counter(extended["payload_byte_deltas"])
    require(sum(deltas.values()) == totals["direct"]["compared_products"] and
            direct["successful_compiler_calls"] == 3*(len(ordinary)+direct["previews"]) and
            extended["compiler_calls"] == 3*len(large_results), "direct orders")
    return dict(schema="hepta.experimental.hia.order-coverage.v1", revision=BASE, pinned_matrix=INDEX,
                groups=totals, sources=len(records), moved_sources=len(records)-len(stationary),
                stationary=len(stationary), original_products=sum(g["original_products"] for g in totals.values()),
                compared_products=sum(g["compared_products"] for g in totals.values()),
                direct_breakdown=dict(within_original_tool_limit=len(ordinary),
                                      oversized_core_sources=len(oversized),
                                      ordinary_three_input_sources=len(others),
                                      ordinary_three_input_orders=len(others)+totals["direct"]["compared_products"],
                                      ordinary_compiler_calls=direct["successful_compiler_calls"]+extended["compiler_calls"],
                                      direct_payload_byte_deltas=deltas,
                                      direct_payload_changed=direct["payload_changed"]+extended["payload_changed"],
                                      cross_compiler_byte_differences=startup["differences"],
                                      wide_backend_calls=len(large_results),
                                      exact_wide_matches=wide["exact_matches"],
                                      wide_backend_statuses=wide["statuses"]),
                routed_breakdown=dict(three_input_orders=special["three_input_matches"],
                                      alternative_input_refusals=len(special["alternate_input_refusals"]),
                                      matched_hbr_flat_object_pairs=special["matched_hbr_flat_object_pairs"]),
                receipts=checks, compiler=COMPILER, wide=wide["wide"],
                driver_sha256=digest(Path(__file__).read_bytes()), input_execution=False,
                products_loaded=False, performance_measured=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--receipts", type=Path, default=HERE)
    args = cli.parse_args()
    data = reconcile(args.references.resolve(strict=True), args.receipts.resolve(strict=True))
    print(json.dumps(data, sort_keys=True, indent=2))
