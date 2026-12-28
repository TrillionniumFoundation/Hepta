"""Summarize existing chain timing evidence without executing any cold step."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


def load(path):
    return json.loads(path.read_bytes())


def summarize(folder):
    raw = (folder / "cold.json").read_bytes()
    cold = json.loads(raw)
    owner = cold["process_owner"]
    evidence = folder / "cold.cold" / "qualification.evidence"
    start = (folder / "cold.cold" / "request.json").stat().st_mtime_ns

    def offset(path):
        return path.stat().st_mtime_ns - start

    controls = [load(p) for p in evidence.glob("*.receipt.json")]
    b0 = offset(evidence / "B0.receipt.json")
    last = offset(evidence / "short-workspace.receipt.json")
    phases = sorted(evidence.glob("phase-*.process.json"))
    workers = [load(p) for p in phases]
    source = cold["source_manifest"]
    return {
        "cold_sha256": sha256(raw).hexdigest(),
        "status": cold["status"],
        "qualification_limit_s": owner["qualification_seconds"],
        "cleanup_limit_s": owner["cleanup_seconds"],
        "timed_out": owner["timed_out"],
        "cleanup_confirmed": owner["cleanup"]["complete"],
        "cold_total_ns": cold["wall_elapsed_ns"],
        "qualification_sha256": source["tools/qualify_hia_selfhost.py"],
        "observer_sha256": source["tools/hia_selfhost_native_observer.py"],
        "source_manifest_sha256": sha256(json.dumps(source, sort_keys=True).encode()).hexdigest(),
        "last_reference_offset_ns": max(offset(p) for p in evidence.glob("reference-*.worker.json")),
        "b0_receipt_offset_ns": b0,
        "last_control_offset_ns": last,
        "control_elapsed_sum_ns": sum(r.get("wall_elapsed_ns", 0) for r in controls),
        "phase_requests": len(list(evidence.glob("phase-*.request.json"))),
        "phase_process_receipts": len(workers),
        "sealed_receipts": sum("archive_completed_monotonic_ns" in r for r in workers),
        "worker_wall_ns": {r["family"] + "-" + r["compiler_label"]: r["wall_elapsed_ns"] for r in workers},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chain", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps([summarize(p) for p in args.chain], indent=2, sort_keys=True))
