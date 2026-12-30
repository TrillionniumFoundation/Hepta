# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Project previously linked device SDK receipts to a stable per-object identity."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def data(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(path.name)
    return [json.loads(r) for r in raw.splitlines()]


def project(three, typed, android):
    a = data(three, "7408458398c75cc486b07d5a1fb965a4ac8d16c0453fa84fa26ef640fc770004")
    b = data(typed, "74e51b3261ceeafc4ad4ca377d4c3025cdad7a431caf10f3693cf0aea3b80595")
    c = data(android, "eb86f454e16ea02dcfe43eda4c73c3c88c267bbef8b3951ea2fc8286427410e5")
    rows = {}
    for x, y in zip(a+b, c):
        path = x["path"]
        if path in rows or path != y["path"] or x["source"] != y["input"] or x["text"] != y["code"]:
            raise ValueError(path)
        rows[path] = [x["source"], x["linux"], y["object"], x["macos"], x["ios"]]
    if [len(v) for v in (a, b, c, rows)] != [457, 113, 570, 570]:
        raise ValueError("record count")
    return json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()


if __name__ == "__main__":
    print(sha256(project(*(Path(arg) for arg in sys.argv[1:]))).hexdigest())
