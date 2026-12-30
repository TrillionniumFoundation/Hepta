# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bind the proof constants to the independently rederived entry and all 16 adapters."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent


def compare(observed):
    proof = (HERE/"AgentImage.lean").read_bytes()
    sample = (HERE/"verification.json").read_bytes()
    if observed.read_bytes() != sample:
        raise ValueError("compiler receipt")
    record = json.loads(sample)
    rows = [[int(pc),word.decode(),int(dst)] for pc,word,dst in
            re.findall(rb"\((\d+), (0x[0-9a-f]+), (\d+)\)",proof)]
    sizes = json.loads(re.search(rb"def sizes : List Nat := (\[.*?\])",proof)[1])
    if sizes != record["lengths"] or rows != record["entry_calls"]+record["dispatch_calls"]:
        raise ValueError("physical binding")
    return dict(lean=sha256(proof).hexdigest(),receipt=sha256(sample).hexdigest(),
                calls=len(rows),modules=len(sizes))


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])),sort_keys=True,indent=2))
