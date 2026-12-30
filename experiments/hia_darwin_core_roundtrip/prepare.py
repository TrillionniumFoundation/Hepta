# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compose a four-text-file offline kit from the preceding compiler's raw source stream."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cold import need,read,digest,split,STREAM
from reroute import join


def make(previous, base, renderer, out):
    sys.path.insert(0,str(previous))
    import source
    stream = read(base/"maker.stream","e6406e83629a6302402968ba1edead77ff4345d7636876112c85bb6ac723e30b")
    parts = split(stream)
    need(len(parts) == 11,"module count")
    patch = read(HERE/"writer.patch","1b3136a23c315c6eed8c2ebe92a42cde4be99a8687e0aed56871119d8fef5dcb")
    parts[8] = source.apply(parts[8],patch)
    parts[9] = join(parts[9],renderer.read_bytes())
    full = b"".join(parts)
    need(digest(full) == STREAM,"combined source")
    out.mkdir(mode=0o700)
    (out/"round.stream").write_bytes(full)
    for path in (base/"offline/seed.py",base/"offline/bootstrap.py",HERE/"cold.py"):
        (out/path.name).write_bytes(path.read_bytes())


if __name__ == "__main__":
    make(*(Path(s).absolute() for s in sys.argv[1:]))
