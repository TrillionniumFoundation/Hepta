"""Recheck the full M3 Worker lineage and run separate, pinned public profiles."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gate import checkout, digest, evidence, readers, require
from public_profiles import run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("checkout", "work", "cold", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("cold", "worker"):
        parser.add_argument("--" + name + "-sha256", required=True)
    args = parser.parse_args()
    os.umask(0o077)
    dest = args.output
    require(dest.resolve() == dest and not dest.exists() and not dest.is_symlink() and
            not any(dest.is_relative_to(root) for root in
                    (args.checkout, args.work, args.cold.with_suffix(".cold"))), "new private output required")
    chain, obj = readers(args.checkout)
    before = evidence(args, chain, obj)
    summary, slot, wire, worker_object = before
    results = run(dest, slot, wire, obj)
    require((dest / "slot-to-scalar.o").read_bytes() == worker_object
            == (dest / "E3-to-scalar/stdout.raw").read_bytes()
            == (dest / "shared-to-scalar.bin").read_bytes(), "different objects")
    require(evidence(args, chain, obj) == before, "input changed")
    checkout(args.checkout)
    report = {
        "schema": "hia.experiment.worker-public-profiles.8476a26.v1",
        "status": "PASS", "worker_source_sha256": obj.SOURCE, "worker_core_sha256": obj.CORE,
        "inputs_rechecked": True, **summary, "public_profiles": results,
        "scope": {"worker_object_only": True, "worker_object_native_invocations": 0,
                  "worker_object_exports_f0": False, "matching_public_scalar_rebuilds": 3,
                  "public_compiler_elf_is_a_different_artifact": True, "release_qualified": False,
                  "native_host": "Linux x86-64", "all_platforms": False},
        "driver_sha256": {name: digest((HERE / name).read_bytes()) for name in
                          ("gate.py", "replay.py", "public_profiles.py", "scalar_probe.py", "compose.sh")},
    }
    raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with (dest / "replay.json").open("xb") as file:
        file.write(raw)
    print(digest(raw))


if __name__ == "__main__":
    main()
