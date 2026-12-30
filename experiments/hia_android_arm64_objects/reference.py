# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independently regenerate both HIA emitters and their Linux tool images."""
from difflib import unified_diff
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent

PINS = {
    "typed": ("8a7aaf2407a94bd5b977cd5a2e03d66648ac9a55dca934b99acb26d18562420e",
              "0315c0fc043f1d80921f27d38a8b8f11b5b2d8fb4589908b4cf1d547b701e76b",
              "58240c70039844807547d36e8a47a0384e630a2d72cb9ce11542d8d96ed3c3a5"),
    "three": ("6b53b3ace4e4ed92309796b34a58f39d9f15f94cc31b16b4b75e5e72f44fdc88",
              "284fc280b63ca475e14c7d23564ad18b7e6ef59c96c6359fb044a7d3df06b192",
              "495036e5ff5bd529837a31d4f7c26e14059f97c30bb382e8cd2a7d1f94827455"),
}


def main(root, expanded, region, layout, darwin, single, owned, typed):
    sys.path[:0] = [str(root), str(expanded), str(layout)]
    from hepta.hia_agent_assembly import assemble_program
    import layout4
    _, model, _ = layout4.setup(root, region)
    for key, paths in (("three", (darwin, single)), ("typed", (owned, typed))):
        raw = subprocess.check_output([sys.executable, "-IB", HERE/"author_android.py", key, root, *paths],
                                      timeout=90)
        if key == "three":
            compare = (HERE/"three.hepta.inc").read_bytes() == raw
        else:
            original = (typed/"emit.hepta.inc").read_text()
            patch = unified_diff(original.splitlines(True), raw.decode().splitlines(True),
                                 fromfile="emit.hepta.inc", tofile="emit.hepta.inc", n=0)
            compare = (HERE/"typed.patch").read_bytes() == "".join(patch).encode()
        elf, _ = model(raw)
        facts = sha256(raw).hexdigest(), assemble_program(raw).sha256, sha256(elf).hexdigest()
        if not compare or facts != PINS[key]:
            raise ValueError(key)
        if subprocess.check_output(["qemu-aarch64", region/"g3"], input=raw, timeout=90) != elf:
            raise ValueError("Linux native construction")
        print(key, *facts)


if __name__ == "__main__":
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
