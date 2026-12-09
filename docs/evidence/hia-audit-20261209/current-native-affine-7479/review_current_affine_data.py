"""Independently inspect the retained timing observations; never rerun timing."""
import csv
import hashlib
import json
from pathlib import Path
import random
import statistics

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "audit-evidence/verifier/performance-current"
DATA = BASE / "desktop-result-01/measurement-01"
OUT = ROOT / "audit-evidence/root/current-affine-independent-review.json"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def expect(condition, reason):
    if not condition:
        raise AssertionError(reason)


def cycle_result(start, count):
    # Independently use the finite state cycle, not the driver's exponentiation.
    seen, values, x = {}, [], start
    while x not in seen:
        seen[x] = len(values)
        values.append(x)
        x = (3 * x + 1) % 256
    if count < len(values):
        return values[count]
    first = seen[x]
    return values[first + (count - first) % (len(values) - first)]


manifest_raw = (DATA / "MANIFEST.json").read_bytes()
observed_raw = (DATA / "OBSERVED.json").read_bytes()
manifest = json.loads(manifest_raw)
observed = json.loads(observed_raw)
expect(pin(manifest_raw) == observed["evidence_manifest"], "manifest pin")
local_inputs = {
    "affine.cpp": BASE / "affine.cpp",
    "affine.rs": BASE / "affine.rs",
    "affine_abi_driver.c": BASE / "affine_abi_driver.c",
    "measurement-driver.py": BASE / "measure_affine_abis.py",
    "commands.json": DATA / "commands.json",
    "measurement.stdout": DATA / "measurement.stdout",
    "measurement.stderr": DATA / "measurement.stderr",
}
verified_inputs = {}
for name, path in local_inputs.items():
    verified_inputs[name] = pin(path.read_bytes())
    expect(verified_inputs[name] == manifest[name], "reviewed input pin: " + name)

commands = json.loads((DATA / "commands.json").read_bytes())
expect(len(commands) == 18, "complete 18 command records")
expect(all(c["status"] == "completed" and c["returncode"] == 0 for c in commands), "command failure")
by_label = {c["label"]: c for c in commands}
expect(len(by_label) == 18, "duplicate command label")
protocol = observed["protocol"]
expect(protocol["rounds"] == 31 and protocol["calls_per_variant_round"] == 2_000_000
       and protocol["warmup_calls_per_variant_round"] == 200_000, "original timing domain")
expect(protocol["order_seed"] == 764391 and protocol["bootstrap_seed"] == 729412
       and protocol["bootstrap_samples"] == 10_000 and not protocol["outlier_removal"], "protocol changed")
labels = [v["label"] for v in observed["variants"]]
expect(labels == ["hia_scalar_add", "hia_scalar_mul", "hia_buffer_add", "hia_buffer_mul",
                  "cpp_scalar", "cpp_buffer", "rust_scalar", "rust_buffer"], "variant domain")
rows = list(csv.DictReader((DATA / "measurement.stdout").read_text().splitlines()))
expect(len(rows) == 248 == observed["actual_rows"], "complete 31 x 8 timing matrix")
matrix, row_sequences = {}, []
for row in rows:
    r, p, v, calls, ns, result = (int(row[k]) for k in
                                 ("round", "position", "variant", "calls", "elapsed_ns", "result"))
    expect(0 <= r < 31 and 0 <= p < 8 and 0 <= v < 8 and calls == 2_000_000 and ns > 0, "row bounds")
    expect(row["abi"] == observed["variants"][v]["abi"], "ABI relabelled")
    expect(result == cycle_result((r * 7 + 5) % 256, calls), "dependent computation result")
    expect((r, v) not in matrix, "duplicate round/variant")
    matrix[r, v] = ns / calls
    row_sequences.append((r, p, v))
state, expected_sequence = 764391, []
mask = (1 << 64) - 1
for r in range(31):
    order = list(range(8))
    for i in range(7, 0, -1):
        state ^= (state << 13) & mask
        state ^= state >> 7
        state ^= (state << 17) & mask
        j = state % (i + 1)
        order[i], order[j] = order[j], order[i]
    expected_sequence.extend((r, p, v) for p, v in enumerate(order))
expect(row_sequences == expected_sequence, "actual interleaving sequence")

rng, results = random.Random(729412), []
for i, original in enumerate(observed["variants"]):
    values = [matrix[r, i] for r in range(31)]
    record = {"label": original["label"], "abi": original["abi"],
              "median_ns_per_call": statistics.median(values),
              "minimum_ns_per_call": min(values), "maximum_ns_per_call": max(values)}
    for key in ("median_ns_per_call", "minimum_ns_per_call", "maximum_ns_per_call"):
        expect(record[key] == original[key], "timing summary: " + original["label"])
    for baseline in ("cpp", "rust"):
        j = labels.index(baseline + "_" + original["abi"])
        ratios = [matrix[r, i] / matrix[r, j] for r in range(31)]
        samples = sorted(statistics.median(rng.choices(ratios, k=31)) for _ in range(10_000))
        key = "paired_ratio_to_" + baseline
        record[key] = {"median": statistics.median(ratios),
                       "bootstrap_95_percent": [samples[249], samples[9749]]}
        expect(record[key] == original[key], "paired median/bootstrap: " + original["label"])
    results.append(record)

report = {
    "schema": "hia-audit.independent-affine-observation-review.v1",
    "passed": True, "timing_reexecuted": False,
    "observed_report": pin(observed_raw), "evidence_manifest": pin(manifest_raw),
    "manifest_members": len(manifest), "verified_local_inputs": verified_inputs,
    "all_remote_binary_members_collected_by_this_review": False,
    "original_native_source": observed["native_source"],
    "all_248_rows_independently_checked": True, "shuffle_reproduced": True,
    "iteration_results_checked_by_finite_state_cycles": True,
    "all_medians_and_16_bootstrap_intervals_reproduced": True,
    "executed_source_protocol_manually_reviewed": True,
    "baseline_source_semantics_manually_reviewed": True,
    "command_return_codes_all_zero": True,
    "variants": results,
    "scope": "One u8 affine computation, same ABI comparisons, one pinned CPU, 31 dependent-call rounds.",
    "ratio_direction": "HIA elapsed time divided by baseline elapsed time; greater than one means slower.",
    "machine_plan_optimization_measured": False, "NDU_effect_measured": False,
    "independent_machine_proof_claimed": False, "language_wide_ranking_claimed": False,
    "whole_cost_or_installed_product_qualification_claimed": False,
}
OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
print(json.dumps({"passed": True, "report": str(OUT), "pin": pin(OUT.read_bytes()),
                  "hia_results": results[:4]}, indent=2))
