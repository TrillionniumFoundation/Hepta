"""Audit current workload records with the original complete observation checks.

The command requires a clean exact source checkout and independently regenerates
both complete data oracles. Historical observations and their auditor stay fixed.
"""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import FunctionType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit as historical
import measure_current as current
from cases import STRIDES, datasets, digest, require


def audit(report, identity, expected_datasets):
    current.original_protocol()
    require(historical.sources is current.sources and historical.HERE == HERE == current.HERE,
            "original audit and workload ownership")
    require(report["schema"] == "hepta.workloads.direct-current.v1"
            and report["status"] == "PASS" and report["source_checkout"] == identity
            and report["entry"] == current.entry_identity()
            and report["artifact_directory"] == "artifacts", "current observation identity")

    def check_data(data):
        require(data == expected_datasets, "complete current data oracle receipts")

    # The original complete audit body is executed unchanged. Only its historical
    # source and data inputs are selected; the native ABI, all six rejection
    # controls, 150 observed processes, 144 measured records, claims and resource
    # checks are the same original code object.
    namespace = dict(vars(historical), COMMIT=identity["commit"], TREE=identity["tree"],
                     check_data=check_data)
    selected = FunctionType(historical.audit.__code__, namespace, historical.audit.__name__,
                            historical.audit.__defaults__, historical.audit.__closure__)
    return selected(report)


def replay(root, commit, report_path):
    identity = current.source_identity(root, commit)
    files = current.snapshot(root, commit, identity["tree"])
    require(not report_path.is_relative_to(root), "external original observations")
    output = report_path.parent
    destination = output / "audit-current.json"
    require(not destination.exists(), "fresh current audit output")
    raw = report_path.read_bytes()
    report = json.loads(raw)
    receipt = {"schema": "hepta.workloads.current-audit.v1", "status": "STARTED",
               "source_checkout": identity, "results_sha256": digest(raw),
               "original_audit_sha256": digest((HERE / "audit.py").read_bytes()),
               "current_audit_sha256": digest(Path(__file__).read_bytes())}
    try:
        artifacts = output / "artifacts"
        require(current.artifacts(artifacts) == report["artifacts"], "retained measured binaries")
        require((artifacts / "repeat.so").read_bytes() == (artifacts / "hia.so").read_bytes(),
                "retained repeated direct build")
        with TemporaryDirectory(prefix="current-oracle-replay-", dir=output) as folder:
            expected = datasets(root, files, Path(folder))
            records = audit(report, identity, expected)
        for task in STRIDES:
            for suffix, key in ((".in", "sha256"), (".ref", "reference_sha256")):
                require(digest((artifacts / (task + suffix)).read_bytes()) == expected[task][key],
                        "retained complete inputs and outputs")
        require(current.source_identity(root, commit) == identity
                and current.snapshot(root, commit, identity["tree"]) == files
                and current.artifacts(artifacts) == report["artifacts"]
                and report_path.read_bytes() == raw, "source, binaries or observations changed during audit")
        receipt.update(status="PASS", complete_oracle_replay=True,
                       observed_processes=len(report["runs"]),
                       measured_processes=sum(len(rows) for rows in records.values()),
                       datasets=expected)
        historical.summarize(records)
    except BaseException as error:
        receipt.update(status="FAIL", error={"type": type(error).__name__, "message": str(error)})
        raise
    finally:
        destination.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--commit", type=current.exact_commit, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    replay(args.source.resolve(), args.commit, args.report.resolve())
