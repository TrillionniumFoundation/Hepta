# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Prepare four offline text files from the adjacent source kit. No old native executable."""
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import writer
from build import digest,need,pack_frame,FRAME,BOOTSTRAP


def read(file,key):
    data = file.read_bytes()
    need(digest(data) == key,file.name)
    return data


def prepare(source,out):
    front = read(source/"maker.stream","e6406e83629a6302402968ba1edead77ff4345d7636876112c85bb6ac723e30b")
    cross = read(source/"cross.stream","7f5fb6a21bfcffb618e54492df62b02872f7ec4151c522ec4aa02610b1ae0d75")
    bridge = json.loads(read(HERE/"entry.json","f8007488d498c2dd105189c6a41a1bae08dd76f6b19f48f9f42e94d41c92cfcb"))
    split = re.compile(rb"(?<=\n)(?=hia-asm\.v1 )").split
    components = split(front)
    output = writer.program(components[8],bridge)
    parts = split(cross)+[components[7],output]
    need(digest(pack_frame(parts)) == FRAME,"all 19 HIA sources")
    out.mkdir(mode=0o700)
    (out/"six.stream").write_bytes(b"".join(parts))
    (out/"build.py").write_bytes((HERE/"build.py").read_bytes())
    (out/"bootstrap.py").write_bytes(read(source/"bootstrap.py",BOOTSTRAP))
    (out/"seed.py").write_bytes(read(source/"seed.py",
        "1803f8c4f58de534baa7380369a55f3c7ed494dd5f0e8a560e8c85d9dd100ebf"))


if __name__ == "__main__":
    prepare(*(Path(s).resolve() for s in sys.argv[1:]))
