# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent assembler cross-check of the two HIA text deltas and layout recipe."""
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
    word = STREAM == "e596f9b4df0bfae82a3a41bf36df6c700962bcaef46e4bc109e27e99f9c2257c"
    cycle = word or STREAM == "6f828a7fbc86f1be3a996ee524e7d46575fac348ead729d33e5398c380124450"
    pieces = split(data)
    asm = (HERE/"entry.S").read_bytes()
    delta = (HERE/"entry.patch").read_bytes()
    need(asm == apply((roundtrip/"entry.S").read_bytes(),delta),"wide entry")
    if cycle:
        asm = apply(asm,(HERE/"cycle-entry.patch").read_bytes())
    words = (HERE/("cycle-words.json" if cycle else "entry.json")).read_bytes()
    previous = split((base/"round.stream").read_bytes())
    edits = [i for i in range(11) if previous[i] != pieces[i]]
    if word:
        need(edits == [6,9],"word profile modules")
        with TemporaryDirectory() as tmp:
            output = Path(tmp)/"deltas"
            subprocess.run([sys.executable,"-ISB",HERE/"generate.py",root,base,output],check=True)
            for i,role in ((6,"front"),(9,"render")):
                need(apply(previous[i],(output/(role+".patch")).read_bytes()) == pieces[i],"profile")
    else:
        need(edits == [8,9],"edited modules")
        cold_limit = b'  v17:u64 = const() {"value":1048576}'
        need(previous[9].splitlines()[23] == cold_limit and previous[9].replace(
             cold_limit,cold_limit.replace(b"1048576",b"2097152"),1) == pieces[9],"driver delta")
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
    proof = (HERE/("Word.lean" if word else "Cycle.lean" if cycle else "Wide.lean")).read_bytes()
    if word:
        tag = b"hepta.hia.program.fp64_words_research.v1"
        for role,values in (("first",list(tag[:20])),("second",list(tag[20:])),
                            ("constants",[int.from_bytes(tag[j:j+8],"little") for j in range(0,40,8)])):
            pattern = rb"def "+role.encode()+rb" : List Nat := (\[.*?\])"
            need(json.loads(re.search(pattern,proof).group(1)) == values,"word table")
        for i,chunk in ((6,20),(9,40)):
            for j in range(0,len(tag),chunk):
                part = tag[j:j+chunk]
                for k in range(0,len(part),8):
                    value = str(int.from_bytes(part[k:k+8],"little")).encode()
                    need(b'{"value":'+value+b'}' in pieces[i],"literal in HIA source")
    table = [tuple(int(v,0) for v in triple) for triple in
             re.findall(rb"\(([0-9]+), (0x[0-9a-f]+), ([0-9]+)\)",proof)]
    need(rows == table and len(rows) == (32 if cycle else 29),"Lean call table")
    return dict(source=STREAM,unsigned=digest(image),entry_words=len(entry),calls=len(rows),
                proof=digest(proof),text_bytes=sum(map(len,parts)),parts=list(map(len,parts)))


if __name__ == "__main__":
    print(json.dumps(verify(*(Path(a).resolve(strict=True) for a in sys.argv[1:])),sort_keys=True,indent=2))
