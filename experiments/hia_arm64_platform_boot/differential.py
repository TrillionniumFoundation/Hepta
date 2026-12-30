# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent startup calls and per-module rebuild controls. Never run the variant images."""
import json
from pathlib import Path
from struct import unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bridge
import start as boot
from start import need,digest


def decode(image,bodies,root):
    stop = 9056+sum(map(len,bodies))
    need(image[9056:stop] == b"".join(bodies) and not any(image[stop:]),"all bodies")
    need(len(image) == ((stop+65535)&-65536) and unpack_from("<Q",image,24) == (0x2000f0,),"entry")
    need(unpack_from("<QQ",image,96) == (stop,stop) and unpack_from("<Q",image,128) == (len(image),)
         and unpack_from("<Q",image,160) == (0x4c00000,),"load lengths")
    actual = image[8192:9056]
    need(actual == bridge.reference(root,bodies),"startup call displacements")
    return digest(actual)


def differences(root,exe,stream,original):
    import seed
    import verify as cold
    LABELS = tuple(cold.LABELS)+("driver","windows")
    CHANGES = cold.CHANGES+[("v5","u64",8,"add"),("v5","u64",400,"add")]
    parts = boot.pieces(root)
    parsed = [seed.parse(p) for p in parts]
    bodies = [seed.encode(u) for u in parsed]
    start = unpack_from("<Q",original,96)[0]-sum(map(len,bodies))
    need(start == 9056 and original[start:start+sum(map(len,bodies))] == b"".join(bodies),"body layout")
    changes = {}
    for i,(label,(var,typ,number,op)) in enumerate(zip(LABELS,CHANGES,strict=True)):
        before = f'  {var}:{typ} = const() {{"value":{number}}}\n'
        after = (f'  savedword:{typ} = const() {{"value":{number}}}\n'
                 f'  changedby:{typ} = const() {{"value":1}}\n'
                 f'  {var}:{typ} = int.{op}.wrap(savedword,changedby)\n')
        trial = parts.copy()
        trial[i] = trial[i].replace(before.encode(),after.encode(),1)
        need(trial[i] != parts[i],"live binding")
        new = b"".join(trial)
        want,expected = boot.build(trial)
        reference = decode(want,expected,root)
        actual = cold.guest(exe,new)
        need(actual == want and want != original,("cold/native variant",label))
        growth = unpack_from("<Q",actual,96)[0]-unpack_from("<Q",original,96)[0]
        need(0 < growth < 512,"expression growth")
        begin = start+sum(map(len,bodies[:i]))
        end = begin+len(bodies[i])
        need(actual[start:begin] == original[start:begin] and
             actual[end+growth:] == original[end:-growth],"sibling bodies")
        moved = []
        for pos in range(8192,start,4):
            a,b = [unpack_from("<I",s,pos)[0] for s in (original,actual)]
            if a != b:
                need(a>>26 == b>>26 == 37 and 4*(b-a) == growth,"BL displacement")
                moved.append(pos)
        need(bool(moved) == (i != 10),"later modules")
        changes[label] = dict(stream=digest(new),image=digest(actual),growth=growth,relocations=moved,bridge=reference)
    need(len({d["image"] for d in changes.values()}) == len(parts),"distinct")
    rejected = {}
    for kind,data in {"nine":b"".join(parts[:9]),"short":b"".join(parts[:-1]),"extra":stream+parts[0],
                      "no_lf":stream[:-1],"unknown_op":stream.replace(b"buffer.len(",b"buffer.na(",1),
                      "dialect":stream.replace(b"hia-asm.v1",b"hia-asm.v2",1),
                      "large":parts[0].ljust(1048577)+b"\n"+b"".join(parts[1:])}.items():
        cold.guest(exe,data,75)
        rejected[kind] = digest(data)
    return dict(variants=changes,rejected=rejected,
                modules={k:dict(input=digest(raw),functions=len(unit),bytes=len(body),text=digest(body))
                         for k,raw,unit,body in zip(LABELS,parts,parsed,bodies,strict=True)})


def inspect(root):
    parts = boot.pieces(root)
    import verify as cold
    raw = b"".join(parts)
    baseline,bodies = boot.build(parts)
    need(digest(baseline) == boot.IMAGE,"first image")
    reference = decode(baseline,bodies,root)
    with TemporaryDirectory() as name:
        generations = []
        image = baseline
        for i in range(5):
            path = Path(name)/f"g{i}"
            with path.open("xb") as f:
                f.write(image)
            path.chmod(0o500)
            need(boot.pin(path,boot.IMAGE) == baseline,"image")
            generations.append(digest(image))
            if i < 4:
                image = cold.guest(path,raw)
        return dict(generations=generations,source=digest(raw),source_bytes=len(raw),bytes=len(baseline),
                    bridge=reference,variants_executed=False,**differences(root,path,raw,baseline))


if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
