# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check the HIA programs and the native generation of the opt-in ARM64 emitter."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main(root, expanded, region, layout):
    sys.path[:0] = [str(root), str(expanded), str(layout)]
    from hepta.hia_agent_assembly import assemble_program
    import layout4
    _, model, _ = layout4.setup(root, region)
    for name, core in [
        ("multi", "2369bd4401e3ddab8281d0f27fdfa2d7f56ff2a7852b53c6cb2af446f6aab590"),
        ("inline", "5d9755f5c14dcb085a459fde5a09eb2912d87b7e9c1d14441bbf00531bcea5cd"),
        ("agent", "c92a792253a4326afd03ac1c3ad97ab1430946b870f537fbbc513a1d6b602006"),
    ]:
        source = (HERE/(name+".hepta.inc")).read_bytes()
        if name == "agent":
            fixed = source
        if assemble_program(source).sha256 != core:
            raise ValueError("Core "+name)
    emitted = subprocess.check_output([sys.executable, "-IB", HERE/"agent.py", root], timeout=60)
    elf, _ = model(emitted)
    if emitted != fixed or sha256(elf).hexdigest() != "948c54191e6fb77b4e1b4918615fbde3c81f0851d59140754f8fe296e50b68be":
        raise ValueError("emitter rebuild")
    if subprocess.check_output(["qemu-aarch64", region/"g3"], input=emitted, timeout=90) != elf:
        raise ValueError("native image")
    print(sha256(elf).hexdigest())


if __name__ == "__main__":
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
