# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recreate only the HIA source of a pinned fused entry."""
from pathlib import Path
from types import SimpleNamespace
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from verify_fused import PINS,PREVIOUS


def materialize(root,tag):
    e = root/"experiments"
    lib = e/"hia_arm64_module_fusion"
    module = e/"hia_arm64_link_calls"
    sys.path[:0] = [str(lib),str(module),str(e/"hia_arm64_cold_start")]
    import verify as c
    c.pin(lib/"wrapper.py",PREVIOUS["wrapper.py"])
    c.pin(module/"native.py","7554d06be1fa4d0d30c0ad2ed2ad58ddf4915963478af4dc52c4c1e88b4bdead")
    import fuse
    source = fuse.source(SimpleNamespace(c=c,root=root),tag)
    c.need(c.digest(source) == PINS[tag][0],"fused source")
    return source


if __name__ == "__main__":
    root,tag = sys.argv[1:]
    sys.stdout.buffer.write(materialize(Path(root).resolve(strict=True),int(tag)))
