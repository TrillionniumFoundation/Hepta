# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent assembler cross-check of the HIA writer delta and layout recipe."""
import json
from pathlib import Path
import re
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def verify(root,source,base,kit):
    e = root/"experiments"
    roundtrip = e/"hia_darwin_core_roundtrip"
    old = e/"hia_darwin_targets_cold"
    prior = e/"hia_darwin_cross_source"
    sys.path[:0] = [str(kit),str(old),str(prior),str(e/"hia_arm64_cold_start")]
    from cold import read,digest,split,need,seed_build,STREAM
    import layout
    import reference
    from source import apply
    data = read(kit/"round.stream",STREAM)
    pieces = split(data)
    asm = (HERE/"entry.S").read_bytes()
    words = (HERE/"entry.json").read_bytes()
    previous = split(read(base/"round.stream",
        "e596f9b4df0bfae82a3a41bf36df6c700962bcaef46e4bc109e27e99f9c2257c"))
    need([i for i in range(11) if previous[i] != pieces[i]] == [8],"writer only")
    need(apply(previous[8],(HERE/"writer.patch").read_bytes()) == pieces[8],"writer delta")
    code = (roundtrip/"writer.py").read_text()
    need(code.count("172 << 20") == 1,"old writer setting")
    with TemporaryDirectory() as name:
        script = Path(name)/"writer.py"
        script.write_text(code.replace("172 << 20","206 << 20"))
        (script.parent/"entry.json").write_bytes(words)
        patch = subprocess.check_output([sys.executable,"-ISB",script,root,old,
                                         e/"hia_darwin_core",prior,source])
        oldwriter = split((source/"maker.stream").read_bytes())[8]
        need(apply(oldwriter,patch) == pieces[8],"independent writer")
    mach = layout.layout(old,0x3c0000,206<<20)
    with TemporaryDirectory() as name:
        reference.HERE = Path(name)
        (reference.HERE/"entry.S").write_bytes(asm)
        reference.STUBS = mach.STUBS
        entry = reference.reference()
        need(entry == json.loads(words),"assembled entry")
        image,parts = seed_build(kit,data)
        obj = reference.assembly(list(map(len,parts)))
    size = len(entry)*4
    need(image[16384:16384+size] == obj[:size],"linked branch destinations")
    need(image == mach.image(entry,parts),"independent Mach-O")
    rows = []
    for pc in range(16384,16384+size,4):
        w, = unpack_from("<I",image,pc)
        if w >> 26 == 37:
            rows.append((pc,w,pc+4*(w&0x3ffffff)))
    proof = (HERE/"Lift.lean").read_bytes()
    controls = [tuple(int(v,0) for v in row) for row in
                re.findall(rb"\(([0-9]+), (0x[0-9a-f]+), (0x[0-9a-f]+), ([0-9]+)\)",proof)]
    indices = [84,91,215,254,260,262,264,266,267,269,271,273,275,277,285,289,291,302,
               313,316,319,329,331,333,334,464,466,474]
    need(indices == [row[0] for row in controls],"branch inventory")
    for index,word,base,target in controls:
        observed, = unpack_from("<I",image,16384+index*4)
        need(observed == word and base == word & 0xff00001f,"branch word")
        delta = (word >> 5) & 0x7ffff
        need(target == index+(delta if delta < 1<<18 else delta-(1<<19)),"branch offset")
    table = [tuple(int(v,0) for v in triple) for triple in
             re.findall(rb"\(([0-9]+), (0x[0-9a-f]+), ([0-9]+)\)",proof)]
    need(rows == table and len(rows) == 34,"Lean call table")
    return dict(source=STREAM,unsigned=digest(image),entry_words=len(entry),calls=len(rows),
                branch_words=len(controls),
                proof=digest(proof),text_bytes=sum(map(len,parts)),parts=list(map(len,parts)))


if __name__ == "__main__":
    print(json.dumps(verify(*(Path(a).resolve(strict=True) for a in sys.argv[1:])),sort_keys=True,indent=2))
