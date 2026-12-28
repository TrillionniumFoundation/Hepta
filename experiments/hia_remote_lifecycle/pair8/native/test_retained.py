# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Offline controls for the retained fixture. No test loads a shared image."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import observe as check


def run(directory, pins):
    records = check.originals(directory, pins)
    key = "0200/0300"
    payload, evidence, receipts = records[key]
    check.verify(key, payload, evidence, receipts)
    count = 0
    with patch.object(check, "sealed", side_effect=AssertionError("early loading")):
        for target in range(2):
            wrong = list(pins)
            wrong[target] = "0"*64
            check.reject(lambda: check.originals(directory, wrong), "run identity")
            count += 1
        for changed in [{}, dict(list(records.items())[1:]), dict(records, extra=records[key])]:
            check.reject(lambda: check.observe(changed), "incomplete inventory")
            count += 1
        altered = dict(records)
        altered[key] = records["0200/0200"]
        check.reject(lambda: check.observe(altered), "exchanged equivalent image")
        count += 1
        for index in (0, 1):
            wrong = list(receipts)
            wrong[index] = "0"*64
            check.reject(lambda: check.verify(key, payload, evidence, wrong), "receipt pin")
            count += 1
        for field, value in (
                ("deployment_authority", True), ("execution_authority", True),
                ("loaded_bytes_bound", True), ("slot_adopted", True), ("release_qualified", True),
                ("checked_release_available", 0), ("native_build_receipt_checked", 1),
                ("outstanding", []), ("machine_query_sha256", ["0"*64]*5),
                ("subject_sha256", {}), ("required_claims_checked", [])):
            changed = copy.deepcopy(evidence)
            changed["native_build_refinement"][field] = value
            check.reject(lambda: check.verify(key, payload, changed, receipts), field)
            count += 1
        changed = copy.deepcopy(evidence)
        changed["worker_release_evidence"]["review_sha256"] = "0"*64
        check.reject(lambda: check.verify(key, payload, changed, receipts), "worker review")
        count += 1
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "case"
            dest.mkdir()
            for i in range(2):
                shutil.copyfile(directory / f"part-{i}.json", dest / f"part-{i}.json")
                shutil.copytree(directory / f"keep-{i}", dest / f"keep-{i}")
            sample = dest / "keep-0/0200-0300.json"
            row = json.loads(sample.read_bytes())
            row["evidence"]["native_build_refinement"]["core_receipt_sha256"] = "0"*64
            sample.write_bytes(check.wire(row))
            check.reject(lambda: check.originals(dest, pins), "private snapshot drift")
            count += 1
    return dict(refusals=count, status="PASS", image_loaded=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--part-sha256", nargs=2, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.directory, args.part_sha256), sort_keys=True))
