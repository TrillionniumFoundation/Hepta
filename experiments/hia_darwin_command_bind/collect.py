# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Collect the previous source-only package and the four reviewed HIA tool sources."""
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from alias import pinned, digest, need

NEXT = "1eaecece8d5f821ccdf3c1e1ad41d6c6d3c75691c882b50774768a4e702efb33"


def collect(root, out):
    e = root/"experiments"
    earlier = e/"hia_darwin_targets_cold"
    pinned(earlier/"prepare.py", "447cce73f80de091adde602fbcaf36153f5234c99ef195ea6754448fe481db4b")
    sys.path.insert(0, str(earlier))
    import prepare
    out.mkdir(mode=0o700)
    prepare.prepare(root, out/"base")
    import source
    raw = (out/"base/stream").read_bytes()
    parts = re.split(rb"(?<=\n)(?=hia-asm\.v1 )", raw)
    patch = pinned(HERE/"driver.patch", "d7e1ed7429d5ab9564f193c377b764f3f16a3255fba6bfd8a6960e8b254e4673")
    parts[9] = source.apply(parts[9], patch)
    stream = b"".join(parts)
    need(digest(stream) == NEXT, "new stream")
    (out/"stream").write_bytes(stream)
    (out/"coff.inc").write_bytes(pinned(e/"hia_win64_coff/assemble.hepta",
        "6dd15f0b0a3d465923af9c6e198b0b64fa907db918430ec0b58de7166782bfca"))
    (out/"bind.inc").write_bytes(pinned(e/"hia_arm64_entry_binding/bind.hepta.inc",
        "2e964a060c968b82d50db7a10ed7a8060ecbe60cfa427cd5548994a70f3214f5"))
    (out/"check.inc").write_bytes(pinned(e/"hia_win64_checked_register/check.hepta",
        "2a301ba35abacf3e4c1405357e55a882c53197ef16cbf6e2af6d1b8b82f37ae3"))


if __name__ == "__main__":
    collect(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]))
