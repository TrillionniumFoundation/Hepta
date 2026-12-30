# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Export only fixed regression inputs. The Mac does not import the Python emitter."""
import hashlib
from itertools import product
import json
import lzma
from pathlib import Path
import sys


def main(root, destination):
    base = root / "experiments/hia_arm64_scalar_command"
    sys.path.insert(0, str(base))
    from audit import TAGS, fixtures, refusals, scalar_document, canonical

    docs = fixtures()
    positive = [row["document"] for row in docs]
    cases = [[row["type"], row["cases"]] for row in docs]
    positive.extend([scalar_document(name="_"), scalar_document(name="_start2"),
                     scalar_document(count=6, operations=64, name="n" * 128)])
    for t, n, k in product(("u8", "u32", "u64"), range(7), (1, 6, 64)):
        positive.append(scalar_document(t, count=n, operations=k, name=f"arm_{t}_{n}_{k}"))
    raw = (base / "result.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != "efdeb6ce72a255078d42aafbeb0df033ff1ad9fbf12e2e6cb0a0bf2dac29ba40":
        raise ValueError("pinned scalar reference")
    report = json.loads(raw)
    if {t: tag.decode() for t, tag in TAGS.items()} != report["wire_tags"]:
        raise ValueError("target mapping")
    batch = dict(documents=[canonical(x).decode() for x in positive], cases=cases,
                 bad=[data.decode() for _, data, _ in refusals()], reference=raw.decode())
    data = json.dumps(batch, sort_keys=True, separators=(",", ":")).encode()
    with destination.open("xb") as out:
        out.write(lzma.compress(data))
    print(hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
