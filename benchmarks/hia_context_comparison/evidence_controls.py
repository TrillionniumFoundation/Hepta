"""Reproduce rejection tests without writing to any measured inputs."""
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_reports as v
CASES = [
    ("shared-scalar-profile", ("backend_sha256",),
     "b657c65daaf6932af8847853e0952514b5ea973421d827917ef54504b2f52e98"),
    ("shared-mcp", ("active_leases_at_exit",), 1),
    ("shared-mcp", ("installation", "worker_sha256"), "0" * 64),
    ("sealed-replay", ("rows", "examples/hia_recursive_chain/core_v7.hepta", "after"), "0" * 64),
    ("sealed-replay", ("rows", "examples/hia_recursive_chain/core_v7.hepta", "called"), ["chain_empty_head"]),
    ("import-loop", ("max_default_iterations",), 90908),
    ("import-execution", ("rows", "formal/cfg_borrow_trace_cases/loop_reborrow.hepta",
                          "not_executed_reference_step_limit"), []),
    ("shared-guards", ("relaxed_guard_controls", "prior_param"), "unsat"),
    ("shared-cold", ("generation_sha256", 2), "0" * 64),
    ("shared-raw", ("rows", 0, "input_sha256"), "0" * 64),
    ("shared-pair", ("production_activated",), True),
    ("native-compat", ("rows", 0, "emitted"), "0" * 64),
    ("shared-execution", ("rows", "examples/hia_program/returned_loans_cross_target_v8.hepta", "bounds_sigill"), 89),
    ("shared-census", ("rows", "examples/hia_program/returned_loans_cross_target_v8.hepta", "sha256"), "0" * 64),
    ("mcp-m3", ("subjects", "word", "fresh_worker", "same_owner"), True),
    ("mcp-m3", ("subjects", "complete", "controller_restart", "new_codegen_claimed"), True),
    ("mcp-m3", ("subjects", "word", "generated_object_invocations"), 1),
    ("mcp-m3", ("refusal_phases", "fresh_worker", "context_elapsed_ns"), "600000000000"),
    ("mcp-m3", ("scope", "production_deployed"), True),
    ("mcp-m3", ("calls",), 390),
    ("mcp-m3", ("manifest_sha256",), "0" * 64),
    ("android-apk", ("android_execution_observed",), True),
    ("android-apk", ("image_offset",), 0),
    ("android-apk-rebuild", ("aligned_unsigned_sha256",), "0" * 64),
    ("timed-proofs-second", ("gates", "branch_callee_memory_events", "cases", 0, "witness_sha256"), "0" * 64),
    ("package-readmission", ("roles",), 63),
    ("parallel-modules", ("packer_executed",), True),
    ("discovery", ("cases", 3, "code"), 0),
    ("agent-poly48", ("adopted",), True),
    ("layout-depths", ("depths", 5, "default", "shared"), 13720),
    ("rewrite", ("coefficients", 0), 89),
    ("poly-4701", ("samples", 0, "last"), 999),
]


def main():
    read = v.read
    v.check()
    for name, path, wrong in CASES:
        def substitute(key):
            data = read(key)
            if key == name:
                target = data
                for part in path[:-1]:
                    target = target[part]
                if target[path[-1]] == wrong:
                    raise AssertionError("ineffective test " + name)
                target[path[-1]] = wrong
            return data

        with patch.object(v, "read", substitute):
            try:
                v.check()
            except ValueError as exc:
                print("refused", name, path, exc)
            else:
                raise ValueError("accepted altered input " + name)
    v.check()
    print("Unchanged reports passed before and after", len(CASES), "refusals")


if __name__ == "__main__":
    main()
