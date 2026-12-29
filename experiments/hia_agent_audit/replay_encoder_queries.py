"""Re-solve retained SMT-LIB from trusted local release qualification output.

Run 'python -B replay_encoder_queries.py /path/to/release-output' with
z3-solver==4.15.4.0 after tools/qualify_hia_machine_encoding_release.py.
This reads data only. It neither loads an ELF image nor issues a release.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import z3

OBLIGATIONS = (
    "00-caller_contract_nonvacuous.smt2",
    "01-machine_memory_access_bounds.smt2",
    "02-sysv_stack_alignment_and_preservation.smt2",
    "03-all_inputs_reach_a_terminal_model_outcome.smt2",
    "04-core_to_final_image_return_abort_and_caller_bytes.smt2",
)


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def solve(text, expected):
    solver = z3.Solver(ctx=z3.Context())
    solver.set(timeout=5000)
    solver.from_string(text)
    require(str(solver.check()) == expected, "solver result differs")


def verify(folder, expected_case):
    def read(ref):
        pin = ref["sha256"]
        require(re.fullmatch("[0-9a-f]{64}", pin), "invalid artifact digest")
        data = (folder / "state/artifacts" / pin).read_bytes()
        require(sha256(data).hexdigest() == pin, "artifact digest differs")
        return data

    def machines(queries, phases):
        names = [phase + name for phase in phases for name in OBLIGATIONS]
        require([q["name"] for q in queries] == names, "obligation inventory differs")
        for item in queries:
            require(item["artifact"]["sha256"] == item["sha256"], "query reference differs")
            first = item["name"].split("/")[-1] == OBLIGATIONS[0]
            solve(read(item["artifact"]).decode(), "sat" if first else "unsat")
        return len(queries)

    result = json.loads((folder / "report.json").read_bytes())
    require(result["complete"] and result["case"] == expected_case
            and result["acceptance_profile"]["id"] == "hia-checked-release-v1", "case incomplete")
    core = machine = observed = 0
    seen, claims = set(), set()
    for row in json.loads((folder / "tool-records.json").read_bytes()):
        if row["tool"] != "hia_verify":
            continue
        check, = row["response"]["result"]["checks"]
        require(check["status"] == "proved", "unproved claim")
        ref = check["evidence_artifact"]
        if ref["sha256"] in seen:
            continue
        seen.add(ref["sha256"])
        claims.add(check["claim"])
        evidence = json.loads(read(ref))
        if check["claim"] == "behavior_equivalence":
            if expected_case == "inline":
                require(evidence["method"] == "independent_scalar_call_core_equivalence"
                        and evidence["base_sha256"] != evidence["candidate_sha256"]
                        and evidence["deadline_met"], "changed Core relation differs")
                require([q["result"] for q in evidence["queries"]] == ["sat", "unsat", "unsat"],
                        "Core query results differ")
                for query in evidence["queries"]:
                    require(sha256(query["smt2"].encode()).hexdigest() == query["query_sha256"],
                            "Core query digest differs")
                    solve(query["smt2"], query["result"])
                    core += 1
            else:
                require(evidence["method"] == "canonical_core_identity", "expected identical Core")
        elif check["claim"] == "lowering_refinement":
            require(evidence["deadline_met"] and evidence["method"]
                    == "independent_scalar_call_supplied_elf_validation", "image proof differs")
            machine += machines(evidence["queries"], [""])
    require(claims == {"core_admission", "behavior_equivalence", "lowering_refinement"},
            "incomplete checked release")
    measurements = json.loads(read(result["evaluation"]["measurements"]))
    lease = json.loads(read(result["lease"]["execution_receipt"]))
    runs = [measurements["native_runs"][name]["normal"] for name in ("baseline", "candidate")]
    runs.append(lease["outcome"])
    require(len({run["report"]["worker_pid"] for run in runs}) == 3, "child reused")
    for index, run in enumerate(runs):
        report = run["report"]
        require(report["complete"] and report["native_code_executed"]
                and report["fresh_supplied_byte_validation"] and report["original_child_deadline_met"]
                and report["loaded_before"]["ok"] and report["loaded_after"]["ok"], "load evidence differs")
        ref = measurements["baseline_artifact" if index == 0 else "candidate_artifact"]
        require(report["artifact_sha256"] == ref["sha256"], "loaded image differs")
        read(ref)
        observed += machines(run["execution_queries"], ["preload/", "before/", "after/"])
        if expected_case == "inline":
            expected = [[32]] if index == 2 else [[(x - 3) % 256] for x in range(256)]
            require([o["values"] for o in report["observations"]] == expected, "u8 result differs")
    require((core, machine, observed) == (3 if expected_case == "inline" else 0, 5, 45),
            "query coverage differs")
    return dict(scenario=folder.name, core=core, machine=machine, execution=observed)


if __name__ == "__main__":
    require(z3.get_version_string() == "4.15.4", "use pinned solver")
    root = Path(sys.argv[1])
    require(json.loads((root / "report.json").read_bytes())["status"] == "PASS",
            "completed release gate required")
    for folder in sorted(root.glob("stage-*")):
        require(re.fullmatch("stage-[012]-(depth4|inline|repeated)", folder.name), "unknown case")
    for i in range(3):
        for case in ("depth4", "inline", "repeated"):
            print(json.dumps(verify(root / f"stage-{i}-{case}", case), sort_keys=True))
