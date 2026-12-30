# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recheck the archived receipts locally. Does not start a device job."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ARCHIVES = {
    "android_lifecycle":"audit",
    "partition_android":"audit test_evidence",
    "compiler_android":"audit test_evidence repeat",
    "scan_mobile":"audit",
    "v9_arm64":"audit test_evidence",
    "a64_arena":"audit test_evidence",
    "a64_awk":"verify_awk test_evidence",
    "a64_bulk":"verify_bulk",
    "a64_cli":"verify_cli",
    "a64_cold":"audit test_evidence",
    "a64_exec":"verify_exec",
    "a64_live":"verify_live",
    "a64_native":"audit test_evidence",
    "a64_persistence":"verify_persist test_evidence",
    "a64_read":"verify_read",
    "a64_resident":"verify_resident",
    "a64_roles":"verify_roles",
    "a64_rpc":"verify_rpc",
    "a64_self":"audit repeat test_evidence",
    "a64_service":"verify_service test_evidence",
    "a64_static":"audit repeat test_evidence",
    "a64_store":"verify_store",
}


def check(path):
    job = subprocess.run([sys.executable,"-IB",path.name],cwd=path.parent,
                         capture_output=True,timeout=240)
    if job.returncode:
        print(str(path),job.returncode,job.stderr.decode()[-310:],file=sys.stderr)
    return dict(path=path.as_posix(),sha256=sha256(path.read_bytes()).hexdigest(),
                status=job.returncode)


if __name__ == "__main__":
    paths=[Path("experiments")/("hia_"+d)/(module+".py")
           for d,modules in ARCHIVES.items() for module in modules.split()]
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(check,paths))
    passed=sum(row["status"]==0 for row in rows)
    print(json.dumps(dict(archives=len(ARCHIVES),checks=rows,passed=passed,
                          new_hardware_sessions=0),sort_keys=True,indent=2))
    if passed!=len(rows):
        raise SystemExit(1)
