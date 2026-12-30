# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild four trusted products. Only execute images matching known commands."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

D = Path(__file__).resolve().parent
NAMES = ("entry prefix normalize.flat shared.flat frontend.flat gate.flat admit.flat version.flat "
         "render.flat render-flat.flat enum lower pack linker fp64 wide legacy prior cross").split()
TARGETS = ("entry route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide "
           "rollback wbuf wmut wback").split()
SELF = "3c42ef1cbe7065941bef0e3d1c395686ee6dec2ed2c640f4b111f509203e8c4f"
CROSS = "0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60"
BASE = "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e"
OLD = "4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2"
EXPECTED = {
    "HIABLD01":"89232257cc0c6c0e4834a0c2ecb748f73ff930f527255a9942ed7ac75d772f6d",
    "HIABLD02":"7047904c6a9949b602e5376f0bc515f2175e8161ee7ac2d48017ec2499f2c3ca",
    "HIABLD03":"74cde11c274c534895f8c1a79f1c90eb198d899f9977b52746d9bc18e931e19c",
    "HIACRS04":"56399727f86668ba30a54416ae3684156c793dbca5e60f7ec7c9f1283df286cd",
}


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def word(value):
    return struct.pack("<Q", value)


def blob(data):
    return word(len(data))+data


def pinned(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, path.name)
    return raw


def frame(tag, folder, names):
    raw = tag.encode()+b"".join(blob((folder/(n+".hepta")).read_bytes()) for n in names)
    need(digest(raw) == EXPECTED[tag], tag)
    return raw


def verify(root, base, work, build, separate, tmp):
    sys.path.insert(0, str(root/"experiments/hia_x64_allocator"))
    import check_link
    seed = base/"hia"
    pinned(seed, BASE)
    machine = pinned(build/"hia-dual", SELF)
    cross = pinned(separate/"hia-cross", CROSS)
    pinned(build/"pack","17af88c4a98fde7b0058d128392fac4d9986f6a3c2d35c12b59a37a614b34581")
    pinned(separate/"pack","41d5f3d9cc98a1850e6d833e28ded7ebe1468f8a0069f1336bb8cd78562328cb")
    new_source = subprocess.check_output([sys.executable,"-IBS",D/"generate.py",root], timeout=90)
    need(new_source == (D/"pack.hepta").read_bytes() ==
         (work/"src/pack.hepta").read_bytes(), "regenerate")
    streams = {
        "HIABLD01": frame("HIABLD01",base/"src",NAMES[1:12]+["legacy","linker"]),
        "HIABLD02": frame("HIABLD02",base/"src",NAMES[1:17]),
        "HIABLD03": frame("HIABLD03",work/"src",NAMES[1:]),
        "HIACRS04": frame("HIACRS04",work/"targets",TARGETS[1:]),
    }
    for file, key in (("self.bundle","HIABLD03"),("cross.bundle","HIACRS04")):
        need((work/file).read_bytes()==streams[key], file)

    def invoke(command, raw, status=0):
        result = subprocess.run(["/usr/bin/prlimit","--as=134217728","--stack=8388608","--cpu=100",
                                 "--core=0","--fsize=8388608",command], input=raw, cwd=tmp,
                                capture_output=True, timeout=120, env={"PATH":"","LC_ALL":"C"})
        need(result.returncode == status and not result.stderr and bool(result.stdout) == (not status),
             (command.name, raw[:16], status, result.returncode, len(result.stdout)))
        return result.stdout

    def layout(folder, names, image, number):
        objects = [(folder/"objects"/(n+".o")).read_bytes() for n in names]
        need(check_link.verify(objects,image) == number,"relocations")
        for n, obj in zip(names[1:],objects[1:]):
            need(check_link.parts(obj)[0] == (folder/"objects"/(n+".raw")).read_bytes(),n)
        return objects

    own = layout(build,NAMES,machine,24)
    other = layout(separate,TARGETS,cross,16)
    generations = []
    active = build/"hia-dual"
    for generation in range(1,4):
        produced = invoke(active,streams["HIABLD03"])
        need(produced == machine, "self rebuild")
        active = tmp/("g"+str(generation))
        active.write_bytes(produced)
        pinned(active,SELF)
        active.chmod(0o500)
        product = invoke(active,streams["HIACRS04"])
        need(product == cross,"cross rebuild")
        generations.append(dict(index=generation, self=digest(produced), cross=digest(product)))
    for tag, pin in (("HIABLD01",OLD),("HIABLD02",BASE)):
        need(digest(invoke(active,streams[tag])) == pin, tag)

    def change(tag, folder, sources, names, objects, number, key, start, replacement, previous, count):
        module = (sources/(names[number]+".hepta")).read_bytes()
        stream = streams[tag]
        old = str(int.from_bytes(start,"little")).encode()
        new = str(int.from_bytes(replacement,"little")).encode()
        need(module.count(old)==1 and stream.count(blob(module))==1, "edit site")
        actual = module.replace(old,new)
        bundle = stream.replace(blob(module),blob(actual))
        body = invoke(seed,actual)
        part = invoke(folder/"pack",key+word(number)+body)
        need(check_link.parts(part)[0] == body and part != objects[number], "new object")
        changed = list(objects)
        changed[number] = part
        output = invoke(active,bundle)
        need(check_link.verify(changed,output) == count, "modified layout")
        need(len(output) == len(previous) and output != previous, "constant change")
        offsets = [i for i,(x,y) in enumerate(zip(previous,output)) if x!=y]
        need(len(offsets)<=8, "unexpected differences")
        return dict(module=names[number], source=digest(actual), modified=digest(output), offsets=offsets)

    changes = [
        change("HIABLD03",build,work/"src",NAMES,own,12,b"HIAXKL07",b"HBF1",b"HBF2",machine,24),
        change("HIACRS04",separate,work/"targets",TARGETS,other,1,b"HIACRS01",b"targ",b"tArg",cross,16)]
    # No bytes on refusal. The only new images we execute match the pinned assembler.
    bad = []
    for tag in streams:
        for code, suffix in ((2,b""),(2,word(0)),(2,word(1)+b"?"),(2,word(6)+b"short"),
                             (3,word(1048577)+bytes(1048577))):
            invoke(active,tag.encode()+suffix,code)
            bad.append(code)
    for n in (1048577,8388609):
        invoke(active,b"unknown"+bytes(n-7),3)
        bad.append(3)
    for tag in ("HIABLD03","HIACRS04"):
        invoke(active,streams[tag]+b"\0",2)
        bad.append(2)
    return dict(generations=generations, bundles={k:len(v) for k,v in streams.items()},
                identities=EXPECTED, self_bytes=len(machine), cross_bytes=len(cross),
                previous=[OLD,BASE], changes=changes, status2=bad.count(2), status3=bad.count(3),
                layout={"objects":[len(own),len(other)],"calls":[24,16]}, executes_variants=False)


if __name__=="__main__":
    args = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
    with tempfile.TemporaryDirectory() as tmp:
        result = verify(*args,Path(tmp))
    print(json.dumps(result, sort_keys=True, indent=2))
