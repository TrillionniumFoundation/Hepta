"""Summarize the original Lean qualification reports without host paths."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def summarize(root, directory):
    head = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip() == head
            and not subprocess.check_output(["git", "status", "--porcelain"], cwd=root), "pinned checkout")
    lock = json.loads((root / "formal/toolchain-lock.json").read_bytes())
    result = {"hepta": head, "driver_sha256": digest(Path(__file__)),
              "lean_binary_sha256": lock["lean_binary_sha256"], "gates": {}}
    for name in ("linear_callee_memory_events", "branch_callee_memory_events", "nested_memory_events",
                 "call_return_composition"):
        file = directory / name / "report.json"
        data = json.loads(file.read_bytes())
        require(data["expected_head"] == head and data["lean"]["binary_sha256"] == lock["lean_binary_sha256"]
                and data["status"] == ("passed" if data["ok"] else "failed"), name)
        row = {"passed": data["ok"], "report_sha256": digest(file), "cases": [],
               "profile": data["profile"], "schema": data["schema"]}
        if name == "call_return_composition":
            require(data["ok"] and len(data["cases"]) == 3 and data["lean"]["original_timeout_seconds"] == 60
                    and not data["claims"]["receipt_authorizes_execution"]
                    and not data["claims"]["whole_language_soundness_proved"], "composition claim")
            row["claims"] = data["claims"]
            for case in data["cases"]:
                proof = case["production_expansion_verification"]
                source = Path(case["source_path"]).resolve(strict=True)
                require(proof["status"] == "verified" and proof["effect_order_preserved"]
                        and case["kernel_checked"] and case["process"]["returncode"] == 0
                        and not case["process"]["timed_out"], "composition")
                item = {k: case[k] for k in ("call_count", "returned_loan_count", "kernel_checked",
                        "model_sha256", "generated_lean_sha256", "trace_sha256", "process", "actual_theorems")}
                item.update(source=source.relative_to(root).as_posix(), source_sha256=digest(source))
                row["cases"].append(item)
        else:
            require(data["per_complete_case_seconds"] == 60, "unchanged qualification deadline")
            row.update(case_deadline_seconds=60, elapsed_seconds=data["elapsed_seconds"],
                       negative_controls=len(data["negative_controls"]))
            for index, case in enumerate(data["cases"]):
                case_dir = directory / name / ("case_" + str(index))
                process = json.loads((case_dir / "process.json").read_bytes())
                witness, = case_dir.glob("same-run-*.lean")
                require(digest(witness) == process["source_sha256"] and process["status"] == "PASS"
                        and not process["timed_out"] and process["returncode"] == 0,
                        "complete timed witness")
                require(case["kernel_checked"] and case["kernel_seconds"] <= 60.0, "kernel status")
                row["cases"].append({"kernel_seconds": case["kernel_seconds"],
                                     "witness_sha256": digest(witness),
                                     "process_sha256": digest(case_dir / "process.json"),
                                     "queries": len(case["axioms"]), "kernel_checked": True})
            if data["ok"]:
                controls = data["negative_controls"]
                require(len(controls) == len({item["label"] for item in controls})
                        and all(item["kernel_rejected_at_changed_boundary"] for item in controls),
                        "rejection controls")
                row["control_labels"] = sorted(item["label"] for item in controls)
            if not data["ok"]:
                trial = directory / name / ("case_" + str(len(data["cases"]))) / "process.json"
                if trial.exists():
                    failure = json.loads(trial.read_bytes())
                    row.update(first_failed_case=len(data["cases"]), failed_process_sha256=digest(trial),
                               failure_kind=failure.get("failure_kind"), failed_unit=failure.get("failed_unit"),
                               timed_out=failure.get("timed_out"), source_sha256=failure.get("source_sha256"))
        result["gates"][name] = row
    return result


if __name__ == "__main__":
    root, directory, out = (Path(x).resolve() for x in sys.argv[1:])
    report = summarize(root, directory)
    with out.open("x") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print({k: (r["passed"], len(r["cases"])) for k, r in report["gates"].items()}, digest(out))
