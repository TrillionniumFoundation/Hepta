"""Offline assessment of retained HIA release timing observations.

The pure assessment functions retain the pre-cleanup 3ea2548 registration,
coverage and percentile rules. Input timing rows are numerical observations;
source identity, native execution, correctness and deployment admission are
separate checks. Comparison success preserves the registered 1.1/1.2 limits.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "benchmarks/hia_native_ndu"
RUST_PGO_PROFILE = "verified-reduction-narrowed-rust-pgo-release-v1"
RUST_FLAGS = ("opt-level=3", "lto=fat", "codegen-units=1", "panic=abort",
              "overflow-checks=off", "force-frame-pointers=no")
INITIALIZED_RUST_PGO_PROFILE = "verified-initialized-reduction-rust-pgo-release-v1"
INITIALIZED_PROTOCOL = FIXTURES / "INITIALIZED_RELEASE_TIMING_PROTOCOL.json"


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_NATIVE_ECONOMICS: " + message)


def protocol(controller_profile="full-model-v3"):
    require(controller_profile in {"full-model-v3", "prepared-bank-v1"}, "unknown controller profile")
    name = "PREPARED_GATE_PROTOCOL.json" if controller_profile == "prepared-bank-v1" else "PROTOCOL.json"
    return json.loads((FIXTURES / name).read_bytes())


def percentile(samples, probability):
    require(samples and all(type(n) is int and n >= 0 for n in samples), "missing native samples")
    return sorted(samples)[max(0, math.ceil(probability * len(samples)) - 1)]


def summary(samples):
    return {"count": len(samples), "minimum": min(samples), "median": statistics.median(samples),
            "p95": percentile(samples, .95), "p99": percentile(samples, .99), "maximum": max(samples),
            "relative_mad": statistics.median(abs(x-statistics.median(samples)) for x in samples)
                            / max(1, statistics.median(samples)), "excluded": 0}


def training_registration():
    source = protocol()
    return {"schema": "hepta.hia.rust-pgo-training.v1",
            "sizes": list(source["sizes"]), "seeds": list(source["training_seeds"]),
            "batch_calls": source["batch_calls"],
            "samples": source["training_samples_per_request"],
            "warmup_calls": source["warmup_calls"],
            "rust_flags": list(RUST_FLAGS),
            "rust_source": "benchmarks/hia_native_ndu/kernel.rs",
            "profile_format": "LLVM IR instrumentation; exact Rust LLVM/llvm-profdata version match",
            "warning_policy": "enable pgo-warn-missing-function; reject every profile/build warning",
            "holdout_inputs_used": 0,
            "preparation_cost": "initial baseline build, instrumentation build, all training calls, cleanup, merge and profile-use rebuild are retained and charged"}


def specification(build_profile="optimized-release-v1"):
    if build_profile == INITIALIZED_RUST_PGO_PROFILE:
        # The new prospective cohort has one source-bound registration. Never
        # rewrite the older v1/v2 axes or substitute their negative results.
        spec = json.loads(INITIALIZED_PROTOCOL.read_text())
        if (type(spec) is not dict or spec.get("schema") != "hepta.hia.release-parity.protocol.v3"
                or spec.get("build_profile") != build_profile):
            raise ValueError("E_RELEASE_PROFILE: malformed initialized release registration")
        return spec
    if build_profile not in {"optimized-release-v1", "verified-reduction-release-v1",
                             "verified-reduction-narrowed-release-v1", RUST_PGO_PROFILE}:
        raise ValueError("E_RELEASE_PROFILE: unsupported release comparison")
    base = protocol()
    spec = {"schema": "hepta.hia.release-parity.protocol.v1",
            "workload": base["workload"], "semantics": base["semantics"],
            "build_profile": build_profile, "backends": base["backends"],
            "training_sizes": base["sizes"], "training_seeds": base["training_seeds"],
            "holdout_sizes": [2, 63, 257, 1025, 8193, 32769, 65535],
            "holdout_seeds": [383, 659, 1069],
            "correctness_sizes": base["correctness_sizes"],
            "correctness_seeds": base["correctness_seeds"],
            "batch_calls": base["batch_calls"], "samples": base["training_samples_per_request"],
            "warmup_calls": base["warmup_calls"],
            "performance_gate": base["performance_gate"],
            "order": "rotate backends by seed index, reverse odd rotations; preserve every sample",
            "decision_rule": "No tuning, retries, trimming or best-of selection after measurements.",
            "limits": ["One bounded owned-buffer kernel, not multiple independent applications.",
                       "63 batch samples per backend/size; p99 equals the observed maximum, not per-call p99.",
                       "One shared host; affinity does not imply exclusive CPU or stable frequency.",
                       "Energy, manual engineering and past tool acquisition are unknown."]}
    if build_profile == RUST_PGO_PROFILE:
        spec.update(schema="hepta.hia.release-parity.protocol.v2",
                    rust_pgo=training_registration())
    return spec


def _validate_release_registration(spec):
    """Reject vacuous or nonfinite cohorts before set-based coverage checks.

    A duplicate registration can collapse into one element of the expected
    set; an empty axis can make both all([]) acceptance gates appear green.
    Keep both complete training and independent holdout compulsory.
    """
    if type(spec) is not dict or spec.get("backends") != ["c", "cpp", "rust", "hia"]:
        raise ValueError("E_RELEASE_COHORT: exact four-backend registration required")
    for name, low, high in (("training_sizes", 1, 65536),
                             ("holdout_sizes", 1, 65536),
                             ("training_seeds", 0, (1 << 32) - 1),
                             ("holdout_seeds", 0, (1 << 32) - 1)):
        values = spec.get(name)
        if (type(values) is not list or not values
                or any(type(value) is not int or not low <= value <= high for value in values)
                or len(values) != len(set(values))):
            raise ValueError("E_RELEASE_COHORT: invalid or duplicate " + name)
    # The holdout must be unseen in both the workload length and seed dimensions.
    # Comparing phase-tagged rows alone cannot detect a replayed training cohort.
    if (set(spec["training_sizes"]) & set(spec["holdout_sizes"])
            or set(spec["training_seeds"]) & set(spec["holdout_seeds"])):
        raise ValueError("E_RELEASE_COHORT: training and holdout must be disjoint")
    samples = spec.get("samples")
    if type(samples) is not int or not 1 <= samples <= 65536:
        raise ValueError("E_RELEASE_COHORT: invalid native sample count")
    if "schema" in spec:
        if (spec["schema"] not in {"hepta.hia.release-parity.protocol.v1", "hepta.hia.release-parity.protocol.v2",
                                  "hepta.hia.release-parity.protocol.v3"}
                or type(spec.get("build_profile")) is not str):
            raise ValueError("E_RELEASE_COHORT: unknown formal release registration")
        registered = specification(spec["build_profile"])
        if spec["schema"] != registered["schema"] or spec.get("rust_pgo") != registered.get("rust_pgo"):
            raise ValueError("E_RELEASE_COHORT: changed profile or PGO training registration")
        if (spec.get("initialization_coverage") != registered.get("initialization_coverage")
                or spec.get("timing_cohort") != registered.get("timing_cohort")):
            raise ValueError("E_RELEASE_COHORT: changed initialization or prospective timing registration")
        # Full native registrations bind the amount of measured work as well
        # as its axes. The schema-free miniature synthetic cohorts used by
        # acceptance tests are not native experiment registrations.
        for field in ("backends", "training_sizes", "training_seeds", "holdout_sizes",
                      "holdout_seeds", "batch_calls", "samples", "warmup_calls"):
            if (spec.get(field) != registered[field]
                    or field in {"batch_calls", "samples", "warmup_calls"}
                    and type(spec.get(field)) is not int):
                raise ValueError("E_RELEASE_COHORT: changed frozen native work or axis " + field)
    gate = spec.get("performance_gate")
    required = {"hia_median_ratio_maximum", "hia_tail_ratio_maximum",
                "all_baselines_and_sizes_required"}
    if type(gate) is not dict or set(gate) != required or gate["all_baselines_and_sizes_required"] is not True:
        raise ValueError("E_RELEASE_COHORT: incomplete registered performance gate")
    # A finite number can still silently relax the frozen safety limit.
    # Anchor the admission maxima to the source-bound native protocol; only
    # stricter local limits are permissible, never a wider performance gate.
    frozen = protocol().get("performance_gate")
    if (type(frozen) is not dict or set(frozen) != required
            or frozen["all_baselines_and_sizes_required"] is not True):
        raise ValueError("E_RELEASE_COHORT: invalid frozen performance gate")
    for name in ("hia_median_ratio_maximum", "hia_tail_ratio_maximum"):
        value, cap = gate[name], frozen[name]
        if (type(value) not in (int, float) or not math.isfinite(value) or value <= 0
                or type(cap) not in (int, float) or not math.isfinite(cap) or cap <= 0
                or value > cap):
            raise ValueError("E_RELEASE_COHORT: relaxed, nonfinite or invalid " + name)


def assess(rows, spec):
    _validate_release_registration(spec)
    # Require the actual native JSON receipt shape before Python's bool/int and
    # float/int equality can launder an unregistered request into set coverage.
    if type(rows) is not list:
        raise ValueError("E_RELEASE_COHORT: native rows must be a list")
    for row in rows:
        if (type(row) is not dict
                or type(row.get("phase")) is not str
                or type(row.get("backend")) is not str
                or type(row.get("n")) is not int
                or type(row.get("seed")) is not int
                or type(row.get("times_ns")) is not list):
            raise ValueError("E_RELEASE_COHORT: invalid native request or sample shape")
        if "schema" in spec and any(
                type(row.get(field)) is not int or row[field] != spec[registered]
                for field, registered in (("calls", "batch_calls"), ("samples", "samples"))):
            raise ValueError("E_RELEASE_COHORT: native batch work differs from registration")
        samples = row["times_ns"]
        if (len(samples) != spec["samples"]
                or any(type(sample) is not int or not 0 < sample <= (1 << 63) - 1
                       for sample in samples)):
            raise ValueError("E_RELEASE_COHORT: invalid native timing sample")
    expected = {(phase, backend, n, seed)
                for phase in ("training", "holdout") for backend in spec["backends"]
                for n in spec[phase+"_sizes"] for seed in spec[phase+"_seeds"]}
    keys = [(row["phase"], row["backend"], row["n"], row["seed"]) for row in rows]
    if len(keys) != len(set(keys)) or set(keys) != expected:
        raise ValueError("E_RELEASE_COHORT: missing, duplicated or unexpected native request")
    if any(len(row["times_ns"]) != spec["samples"] for row in rows):
        raise ValueError("E_RELEASE_COHORT: incomplete or padded batch samples")
    cohorts, comparisons = {}, []
    gate = spec["performance_gate"]
    for phase in ("training", "holdout"):
        cohorts[phase] = {}
        for n in spec[phase+"_sizes"]:
            values = {backend: summary([value for row in rows
                      if row["phase"] == phase and row["backend"] == backend and row["n"] == n
                      for value in row["times_ns"]]) for backend in spec["backends"]}
            cohorts[phase][str(n)] = values
            for backend in ("c", "cpp", "rust"):
                reference, hia = values[backend], values["hia"]
                ratios = {stat+"_ratio": hia[stat]/reference[stat] for stat in ("median", "p95", "p99")}
                comparisons.append({"phase": phase, "size": n, "baseline": backend, **ratios,
                    "passed": ratios["median_ratio"] <= gate["hia_median_ratio_maximum"]
                              and ratios["p95_ratio"] <= gate["hia_tail_ratio_maximum"]
                              and ratios["p99_ratio"] <= gate["hia_tail_ratio_maximum"]})
    return {"cohorts": cohorts, "comparisons": comparisons,
            "native_batch_work_identity_checked": "schema" in spec,
            "performance_gate_passed": all(row["passed"] for row in comparisons),
            "holdout_gate_passed": all(row["passed"] for row in comparisons if row["phase"] == "holdout"),
            "rust_comparisons_passed": sum(row["passed"] for row in comparisons if row["baseline"] == "rust"),
            "all_rust_comparisons": sum(row["baseline"] == "rust" for row in comparisons),
            "broad_rust_performance_parity_established": False}
