# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run the independent ARM64 model in a separate interpreter before the frontend runs."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PINS = {
    "oracle.py": "3d13108819682e11c8863756098dc2f947f61b9319575d00371b691b2f362198",
    "extend.py": "1ae12d1ae283c1111cc74a668687a70de2c2c22a46cd072f39dff7befc9a10a2",
    "anchor.S": "4e027ed8798708360b23d430484f4dd6c13f1b447dc26a14af55be83bbc5dd1a",
}


def verify(root, region, old_source, old_image, new_source, new_image):
    for file, want in PINS.items():
        if sha256((region/file).read_bytes()).hexdigest() != want:
            raise ValueError(file)
    sys.path.insert(0, str(region))
    from oracle import model
    product = model(root)
    result = []
    for src, path in ((old_source, old_image), (new_source, new_image)):
        image, text = product(src.read_bytes())
        if image != path.read_bytes():
            raise ValueError(("independent ARM64 model", path))
        result.append(dict(body=sha256(text).hexdigest(), bytes=len(text)))
    return result


if __name__ == "__main__":
    print(json.dumps(verify(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))))
