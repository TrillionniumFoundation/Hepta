# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Linux reference for HIA source and two tool images. No corpus code runs."""
from difflib import unified_diff
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def check(ok, label):
    if not ok:
        raise ValueError(label)


def main(root, expanded, region, layout, owned, typed, build):
    sys.path[:0] = [str(root), str(expanded), str(layout), str(HERE)]
    from hepta.hia_agent_assembly import HIAAssemblyRejected, assemble_program
    import layout4
    import proofs

    # The Core type checker independently enforces the public resource boundary.
    assemble_program(proofs.MATH)
    assemble_program(proofs.BORROW.replace(b"exports(sample_write)\n", b""))
    try:
        assemble_program(proofs.BORROW)
    except HIAAssemblyRejected as error:
        check("E_HIA_TYPE: public exports cannot carry resource descriptors" in str(error), "borrow")
    else:
        raise ValueError("unexpected public borrow")
    _, model, cli = layout4.setup(root, region)
    original = (typed/"emit.hepta.inc").read_bytes()
    check(sha256(original).hexdigest() ==
          "e93cb6809b5dd1d753b2f2fa49a9d84bd7fa433556852d3cd10b83004b621866", "source")
    for pin in json.loads((HERE/"identity.json").read_bytes()):
        name = pin["name"]
        source = subprocess.check_output(
            [sys.executable, "-IB", HERE/"generate_mach.py", root, owned, typed, pin["target"]], timeout=120)
        check(sha256(source).hexdigest() == pin["source"] and
              assemble_program(source).sha256 == pin["core"], name)
        delta = "".join(unified_diff(original.decode().splitlines(True), source.decode().splitlines(True),
                                     fromfile="emit.hepta.inc", tofile="emit.hepta.inc", n=0)).encode()
        check(delta == (HERE/(name+".patch")).read_bytes() and
              sha256(delta).hexdigest() == pin["patch"], "source delta")
        original = source
        elf, body = model(source)
        wide = layout4.image4(cli, body)
        for key, raw in [("elf", elf), ("body", body), ("wide", wide)]:
            check(sha256(raw).hexdigest() == pin[key], (name, key))
        got = subprocess.check_output(["qemu-aarch64", build/"builder"], input=source, timeout=90)
        check(got == wide, "tool image")
        print(name, pin["source"], pin["wide"])


if __name__ == "__main__":
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
