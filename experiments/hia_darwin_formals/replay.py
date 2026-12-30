# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross-check the reviewed Darwin kit and its new fixed arithmetic witnesses."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from struct import unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scalar

KIT = "8d9377b55a412e99159cf73646083bad8e93245adfdeab193a6b98b4a62664b1"
MODULES = "34d6ef84dc5f0ad254116e9599f3e7cb5664f71ebc84b7c55b247ad8f41fb84b"
OBJECT = "b029f202dd65251a46680f1558cd5944f1097964b574893d3cb3aa0feeb6f349"
PROGRAM = "b1b04ca252438d8ae4070da448cbf8cfda443b82a10bf2d47b8ab01225ad7cab"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(blob):
    return sha256(blob).hexdigest()


def read(path, expected):
    data = path.read_bytes()
    check(not path.is_symlink() and digest(data) == expected, path)
    return data


def match_body(elf, obj, image):
    """Compare the full HIA payload across raw ELF, Mach-O and linked binary."""
    end, = unpack_from("<Q", elf, 96)
    length, offset = unpack_from("<QI", obj, 144)
    check(8192 < end <= len(elf) and (length, offset) == (end-8192, 320), "body bounds")
    code = elf[8192:end]
    check(code == obj[offset:offset+length], "ELF versus Mach-O code")
    check(unpack_from("<4I", image) == (0xfeedfacf, 0x100000c, 0, 2), "arm64 executable")
    commands = {}
    pos = 32
    for _ in range(unpack_from("<I", image, 16)[0]):
        kind, n = unpack_from("<II", image, pos)
        commands[kind] = pos
        if kind == 25 and image[pos+8:pos+15] == b"__TEXT\0":
            check(image[pos+72:pos+79] == b"__text\0", "text section")
            va, size, begin = unpack_from("<QQI", image, pos+104)
        pos += n
    check(unpack_from("<II", image, commands[50]+8) == (1, 13 << 16), "deployment")
    check(0x1b in commands and 0x1d in commands, "UUID and linker signature command")
    table, n, strings, _ = unpack_from("<4I", image, commands[2]+8)
    entries = []
    for i in range(n):
        key, kind, sec, _, value = unpack_from("<IBBHQ", image, table+16*i)
        name = image[strings+key:].split(b"\0", 1)[0]
        if name == b"_hia_entry" and (kind, sec) == (15, 1):
            check(va <= value <= va+size-length, "entry range")
            entries.append(value-va+begin)
    check(len(entries) == 1 and image[entries[0]:entries[0]+length] == code, "linked payload")
    return dict(body_bytes=length, body=digest(code), object=digest(obj), elf=digest(elf))


def sparse(mac, old, build, form, out):
    read(form/"compare.py", "f6cd633962fb328ae6b12efcacdbb85cc5457f9428a6be58f2ddec099e5e2856")
    read(form/"regression.py", "ad87cd610a4d996279a320478a97b08e7d701bdda0c24abf880b44052e5773df")
    oracle = json.loads(read(form/"comparison.json",
                             "5883434c901ea4aa9b710c0624dde672740ff4cf1170c80b401e6ec0260a224e"))
    sys.path.insert(0, str(form))
    from compare import sample
    kit = build/"kit"
    hia, bind = kit/"hia", kit/"hia-object"
    merged = read(kit/"scalar.hepta.inc", "24c48bdc35e8ce45f2cb523876dc2e693ed800171a27ee44a46b2c12c0239523")
    mac.invoke(old/"hia", merged, 2)
    elf = mac.invoke(hia, merged)
    check(digest(elf) == oracle["command"] and len(elf) == oracle["command_bytes"], "scalar command")
    obj = read(build/"extra/scalar.o", "20db3ed99ed886c418f97bb556d7e612e7e293822e40772ba24ecd6607c26b05")
    check(obj == mac.invoke(bind, merged), "merged Mach-O")
    command = match_body(elf, obj, read(kit/"hia-scalar", PROGRAM))
    check(command["body_bytes"] == oracle["code_bytes"], "merged payload")
    for name, pin in oracle["objects"].items():
        read(build/"extra"/(name+".o"), pin)
    ids = [([0,1], [0,1,2]), ([1,0], [0,1,2]), ([0,124], [0,1,2]),
           ([3,2,1,0], [2,1,0]), ([1983,1984], [100,110,111]),
           ([0,3519], [3519,3518,3517]), (list(reversed(range(64))), [0,1,2])]
    sources = [sample(*pair) for pair in ids]
    code=b"""hia-asm.v1 hepta.hia.program.v9 buffers
fn f0(v3519:readbuf,v1984:mutbuf,v22:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v3519:readbuf,v1984:mutbuf,v22:mutbuf)
  v0:u32 = call(v1984,v3519) {"function":"f1"}
  ret(v0)
end
fn f1(v34:mutbuf,v3518:readbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v34:mutbuf,v3518:readbuf)
  v0:usize = const() {"value":0}
  v1:usize = buffer.len(v3518)
  _ = buffer.copy_range(v34,v3518,v0,v0,v1)
  v2:u32 = int.cast(v1) {"mode":"wrap"}
  ret(v2)
end
"""
    sources.append(code)
    records = oracle["tests"] + [dict(oracle["buffers"], old=False, elf=oracle["buffers"]["image"])]
    check(len(records) == len(sources) == 8, "fixed cases")
    rows = []
    for i, (src, row) in enumerate(zip(sources, records)):
        check(digest(src) == row["source"], "reviewed HIA sample")
        image = mac.invoke(hia, src)
        check(digest(image) == row["elf"], "Linux reference ELF")
        original = mac.invoke(old/"hia", src, 0 if row["old"] else 2)
        check(original == (image if row["old"] else b""), "old compiler")
        blob = mac.invoke(bind, src)
        path = out/f"sparse{i}.o"
        path.write_bytes(blob)
        executable = out/f"sparse{i}"
        mac.call(mac.FLAGS + [build/"extra/stdio.o", path, "-o", executable])
        item = match_body(image, blob, executable.read_bytes())
        if i < 7:
            check(mac.invoke(executable, b"") == bytes(row["length"]), "arithmetic return length")
            item["arith_bytes"] = row["length"]
        else:
            for n in row["lengths"]:
                data = bytes((j*73+199) & 255 for j in range(n))
                check(mac.invoke(executable, data) == data, ("descriptor copy", n))
            item["copy_lengths"] = row["lengths"]
        rows.append(dict(item, source=digest(src), old_accepted=row["old"]))
    base=sample([0,124],[0,1,2])
    controls=[
        base.replace(b"v124",b"v0"),
        base.replace(b"v124",b"v3520"),
        base.replace(b"v124:u32",b"v7:u32",1),
        base.replace(b"v0:u32,v124:u32",b"v124:u32,v0:u32",1),
        base.replace(b"v124:u32",b"v124:u8",1),
        base.replace(b"v124:u32",b"v124:usize",1).replace(b"v124:u32",b"v124:u64"),
        base.replace(b"v0:readbuf",b"v0:mutbuf",1),
        base.replace(b"v0:u32,v124:u32",b"v0:u32",1),
        base.replace(b"v0:u32,v124:u32",b"v0:u32,v124:u32,v125:u32",1),
        sample(list(range(65)),[0,1,2])]
    check([digest(x) for x in controls] == oracle["rejected"], "reviewed negative controls")
    for raw in controls:
        mac.invoke(hia, raw, 2)
        mac.invoke(bind, raw, 2)
    return dict(command=command, witnesses=rows, refused_per_mode=len(controls),
                modes=["hia", "hia-object"], native_calls=7+len(oracle["buffers"]["lengths"]))


def generations(mac, a, pins, old, build):
    kit = build/"kit"
    identities = dict(pins.OBJECT, **{"modules.o": MODULES})
    records = []
    packets = {name: read(old/name, pin) for name, pin in pins.PACKETS.items()}
    sources = {role: read(kit/(role+".hepta.inc"), pins.SOURCE[role]) for role in pins.TAGS}
    for i in (1, 2, 3):
        gen = build/str(i)
        hia, cross = gen/"hia", gen/"hia-cross"
        objects = {name: read(gen/name, pin) for name, pin in identities.items()}
        result = {}
        for role, exe, module in (("host", hia, "modules.o"), ("cross", cross, "targets.o")):
            check(exe.read_bytes() == (kit/exe.name).read_bytes(), "three linked generations")
            result[exe.name] = a.linked(exe.read_bytes(), role, objects[role+".o"], objects[module])
            check(digest(mac.invoke(hia, sources[role])) == pins.RAW[role], "controller ELF")
            check(mac.invoke(hia, pins.TAGS[role]+sources[role]) == objects[role+".o"], "controller")
        for name, data in packets.items():
            check(digest(mac.invoke(hia, data)) == pins.PRODUCTION[name], ("old", name))
        for suffix, label in (("self", "modules.o"), ("cross", "targets.o")):
            check(mac.invoke(hia, (kit/("mac."+suffix)).read_bytes()) == objects[label], label)
        for suffix, pin in (("self", "df794b047f0be7d62317cc089fb35f05d631e9025fdf7d3c921764edf1929217"),
                            ("cross", pins.PRODUCTION["linux.cross"])):
            check(digest(mac.invoke(hia, (kit/("linux."+suffix)).read_bytes())) == pin, suffix)
        records.append(result)
    single = read(build/"extra/single.o", "0ef0d5d3f9037a7a2e80d86233c8b3d83a75c11eae27c469ecfa751e0ce6cd1c")
    check(mac.invoke(hia, b"HIARUN01"+(kit/"single.hepta.inc").read_bytes()) == single, "bridge")
    launcher = a.linked(read(kit/"hia-object", OBJECT), "host", single, objects["modules.o"])
    return dict(generations=records, launcher=launcher, original_products=pins.PRODUCTION, objects=identities)


def main(old, build, core, darwin, form, regions, previous, region, inputs, requests, bulk, vectors, out):
    check(platform.system() == "Darwin" and platform.machine() == "arm64", "native Apple Silicon")
    out.mkdir(mode=0o700)
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LC_ALL="C", TMPDIR=str(out),
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"))
    read(darwin/"mac_replay.py", "34d29ddad28e37b68aab31c1a97e3e272cfc5df1da796faf94544c3cafebc87b")
    read(darwin/"sample.c", "d1a07c10083e91e883b1c6f5eddfab1cbbd490bf90b913f7d7b4a4a18764f1ad")
    sys.path[:0] = [str(core), str(darwin)]
    import apple_replay as a
    import mac_replay as mac
    import identities as pins
    kit = build/"kit"
    for root, key in ((old, "d94578305a3b66cf999943364d23c1c6ffe428256924329544bda8cd5691bc44"), (kit, KIT)):
        for line in read(root/"SHA256SUMS", key).decode().splitlines():
            stamp, name = line.split("  ")
            read(root/name, stamp)
    read(build/"extra/stdio.o", "ca71e75275e0d97a5a321b8750ad51e552b031bc18fed46de13cfd29c0878d0e")
    report = dict(arch=platform.machine(), platform=platform.mac_ver()[0], kit=KIT,
                  clang=mac.call(["clang", "--version"]).splitlines()[0].decode(),
                  sdk=mac.call(["xcrun", "--sdk", "macosx", "--show-sdk-version"]).decode().strip())
    report["rebuild"] = generations(mac, a, pins, old, build)
    report["sparse"] = sparse(mac, old, build, form, out)
    report["compiler"] = a.replay_modules(mac.invoke, kit/"hia", region/"result.jsonl", bulk)
    report["requests"] = mac.replay(kit/"hia-cross", requests, out)
    report["compatibility"] = json.loads(mac.call([sys.executable, "-IBS", core/"compatibility.py",
                                                    darwin, regions, previous, region, inputs,
                                                    kit/"hia", out/"memory"]))
    report["scalar"] = scalar.compare(mac, kit/"hia-scalar", vectors, out)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
