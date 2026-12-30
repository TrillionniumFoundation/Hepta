# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build and check only the frozen original, candidate and compiler objects on arm64 macOS."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from struct import pack, unpack_from
import subprocess
import sys

HERE = Path(__file__).resolve().parent
NAMES = ("multi", "inline", "plan", "fused", "rust", "cpp")
PINS = dict(multi="250addfce1be99c260ce474df323e121593bcb5c2893a12fbb3653d44c3d0750",
            inline="1ee6962961db72d0cb0871ee4c54ee307c1f1b75defe9dcaa8942c68e4329d9e",
            plan="a5554dc0bbff79ade71e2d283edd66876215daca31d3881c578a394e5a37c4cf",
            fused="9ed562d741be462b05bba00d5d6f843a6011557cec0e7fd553aa4675d5f69c97",
            rust="2b279173ac4d1a5b6cb4cdd143b03746863c2b39fe22de9216a75eaad748eed8",
            cpp="8d2810cb71fe0a926ce1f9446c285bf6f7a0ec7fc65487c1f9bd876939d009fe")
FLAGS = ["-arch", "arm64", "-mmacosx-version-min=13.0", "-O3", "-mcpu=apple-m5", "-fno-lto"]


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, key):
    data = path.read_bytes()
    check(not path.is_symlink() and digest(data) == key, path.name)
    return data


def arm(data, kind):
    check(unpack_from("<4I", data) == (0xfeedfacf, 0x100000c, 0, kind), "arm64")
    pos = 32
    commands = {}
    for _ in range(unpack_from("<I", data, 16)[0]):
        tag, n = unpack_from("<II", data, pos)
        if tag == 25 and data[pos+72:pos+79] == b"__text\0":
            base, size, off = unpack_from("<QQI", data, pos+104)
            code = data[off:off+size]
            if kind == 1:
                check(unpack_from("<I", data, pos+132)[0] == 0, "fixed text")
        commands[tag] = pos
        pos += n
    if kind == 2:
        check(0x1b in commands and 0x1d in commands, "link UUID and signature")
    check(unpack_from("<II", data, commands[50]+8) == (1, 13 << 16), "macOS target")
    at, count, strings, _ = unpack_from("<4I", data, commands[2]+8)
    names = {}
    for i in range(count):
        key, mask, sec, _, addr = unpack_from("<IBBHQ", data, at+16*i)
        if mask in (14, 15) and sec == 1 and base <= addr < base+len(code):
            label = data[strings+key:].split(b"\0", 1)[0].decode()
            if label.startswith("_"):
                names[label[1:]] = addr-base
    return code, names, base


def build(kit, g3, register, mobile, two, darwin, typed, earlier, tools, rust, out):
    check(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon")
    os.umask(0o077)
    out.mkdir()
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", TMPDIR=str(out), LC_ALL="C",
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"))
    for path, pin in (
        (kit/"hia", "65236586cf0e937598d8bed0484c1f0e067e6b7428cccfdddf257bf4a35da5ec"),
        (g3/"single", "9e06181849a3b47695d14de5779b05fd89dcad5d1e3eb9c60aad95cc97a87b65"),
        (g3/"frontend", "0c1e845e8fa8ff61ce27ada8f5606ee49702acf5abe8f71163000fd9a054f04a"),
        (g3.parent/"io4.o", "51773ffc76e915fa614d3b0d63c55e86e6780bb7a74b0f3c0f5d38f554b0a1ba"),
        (register/"mobile-reg", "11f3cf39269eac3dd30c2b8bc6288cdaea34fc52ff6925a75103f6c61cb4cca5"),
        (mobile/"mobile_check.py", "addc6977cc9f0679c1ec6b5851922b50c19381ddce781b2d7ccf4276e86cd23a"),
        (darwin/"mac_replay.py", "34d29ddad28e37b68aab31c1a97e3e272cfc5df1da796faf94544c3cafebc87b"),
        (two/"merge.py", "73c57b97cb74fbf2d929d5db60d35b03ad78c4952f27b625d9d7649dbd8bfb57"),
        (two/"verify.py", "a0de3fe934419688b8e277efd4bdcef898c787a3ebcef5571e2caee1fdce757d"),
        (typed/"a64.py", "5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee"),
        (earlier/"model.py", "3e209af54113df216bf70ed128d25ec6e92dece37b38a0a400bb39228e87fea0"),
        (tools/"macos", "d34366c377621ea63324d243463f5aebabe6eea5b25bcca79b15916db23b4e5e"),
    ):
        read(path, pin)
    sys.path[:0] = list(map(str, (mobile, two, darwin, typed, earlier)))
    import mac_replay as mac
    import mobile_check
    import verify
    import model
    import a64

    a64.zip = model.zip_checked
    objects = {}
    for label, key in [("multi", "f96ef24b0baf95ec122190185226d9a908f3eb92af46f5b7007fcc0471fbda82"),
                       ("inline", "e2ea54b63bea400b310d85105a8058c95d962c25489a60cb8e753ecbe84cee48")]:
        core = mac.invoke(g3/"frontend", read(HERE/(label+".hepta.inc"), key))
        obj = mac.invoke(tools/"macos", core)
        row = model.listing(a64, json.loads(core))
        text = model.native_body(mac, [row], out)
        check(obj == model.object_file(text, row[2], "macos"), "independent assembly")
        objects[label] = obj

    raw = read(HERE/"agent.hepta.inc", "9010c49f69f624ec847c1ed18427427a48b552c3a1b06aa51c817906ac4d7833")
    elf = mac.invoke(kit/"hia", raw)
    check(digest(elf) == "948c54191e6fb77b4e1b4918615fbde3c81f0851d59140754f8fe296e50b68be", "agent ELF")
    obj = mac.invoke(g3/"single", raw)
    check(digest(obj) == "604d5d850ff9017abcc6ff3c87d4f0b81a535d1cbbe64f25884b66fc27a5ed9b", "agent tool")
    verify.emit(elf[8192:unpack_from("<Q", elf, 96)[0]], obj, "_hia_entry")
    (out/"agent.o").write_bytes(obj)
    tool = out/"hia-agent"
    mac.call(mac.FLAGS+[g3.parent/"io4.o", out/"agent.o", "-o", tool])
    verify.check_linked(tool, obj, "_hia_entry")
    plan = read(HERE/"step.reg", "9b8eef79281eb38fb07dca36126593fd9af7f41a75d454328a7875653c55093b")
    leaf = mac.invoke(register/"mobile-reg", b"reg arm64-apple-macos13\n"+plan)
    body = verify.payload(leaf)
    mobile_check.leaf(body, 2)
    check(mobile_check.mach("step", body, mobile_check.MAC) == leaf, "register plan")
    for mode, key in enumerate(("plan", "fused")):
        obj = mac.invoke(tool, pack("<Q", mode)+body+bytes(4))
        text = verify.payload(obj)
        at = 44 if mode == 0 else 28
        check(obj == model.object_file(text, [("step", True, 0), ("hot", True, at)], "macos"), "loop object")
        objects[key] = obj
    check(verify.payload(objects["plan"])[:44] == body, "unchanged leaf")
    for test in (b"", pack("<Q", 2)+body+bytes(4), bytes(56), pack("<Q", 1)+body):
        mac.invoke(tool, test, status=2)
    objects["rust"] = read(rust, PINS["rust"])
    read(HERE/"arith.cpp", "347dbe9bf56136a175d9c7bb30c01cef93ae37e7c9390fd294984afdfc849f37")
    mac.call(["clang++"]+FLAGS+["-c", HERE/"arith.cpp", "-o", out/"cpp.o"])
    objects["cpp"] = (out/"cpp.o").read_bytes()
    mac.call(["clang"]+FLAGS+["-std=c11", "-Wall", "-Wextra", "-Werror", "-c", HERE/"bench.c", "-o", out/"bench.o"])
    facts = {}
    for key, raw in objects.items():
        check(digest(raw) == PINS[key], key)
        code, symbols, base = arm(raw, 1)
        path = out/(key+".o")
        path.write_bytes(raw)
        exe = out/key
        mac.call(["clang"]+FLAGS+[out/"bench.o", path, "-o", exe])
        image = exe.read_bytes()
        actual, final, va = arm(image, 2)
        begin = final["step"]-symbols["step"]
        check(actual[begin:begin+len(code)] == code and final["hot"] == begin+symbols["hot"], "linked text")
        dis = mac.call(["otool", "-tvV", exe]).decode()
        for name, op in [("direct", "\tbl\t_step"), ("indirect", "\tblr\t")]:
            chunk = dis.split("_"+name+":\n", 1)[1].split("\n_", 1)[0]
            check(chunk.count(op) == 1, (name, op))
        check("\tbl\t_hot" in dis, "hot loop call")
        facts[key] = dict(object=digest(raw), image=digest(image), text=code.hex(), bytes=len(code),
                          symbols=symbols, mod64={name: (va+final[name])%64 for name in ("step", "hot")})
    report = dict(cpu=mac.call(["sysctl", "-n", "machdep.cpu.brand_string"]).decode().strip(),
                  clang=mac.call(["clang", "--version"]).decode().splitlines()[0], system=platform.mac_ver()[0],
                  bench=digest((HERE/"bench.c").read_bytes()), caller=digest((out/"bench.o").read_bytes()),
                  tool=digest(tool.read_bytes()), rejected=4, objects=facts)
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    build(*(Path(s).resolve() for s in sys.argv[1:]))
