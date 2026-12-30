# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional SDK pass on the Mac. Link checked objects in private temporary directories only."""
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from assemble import checked, need, run, digest
from replay import main as replay
from pack import TARGETS


def string(data, pos):
    return data[pos:data.index(b"\0", pos)].decode("ascii")


def apple(obj):
    size, pos = unpack_from("<QI", obj, 144)
    table, n, strings = unpack_from("<III", obj, 216)
    names = []
    for i in range(n):
        key, kind, section, flags, off = unpack_from("<IBBHQ", obj, table+16*i)
        label = string(obj, strings+key)
        need(label.startswith("_") and flags == 0 and section == 1 and kind in (14, 15), "Mach label")
        names.append((label[1:], kind == 15, off))
    return obj[pos:pos+size], names


def android(obj):
    table, = unpack_from("<Q", obj, 40)
    start, size = unpack_from("<QQ", obj, table+88)
    symbols, count = unpack_from("<QQ", obj, table+152)
    strings, = unpack_from("<Q", obj, table+216)
    names = []
    for pos in range(symbols+24, symbols+count, 24):
        label, kind, flags, section, off, length = unpack_from("<IBBHQQ", obj, pos)
        need(flags == 0 and section == 1 and kind in (2, 18), "ELF label")
        names.append((string(obj, strings+label), kind == 18, off, length))
    return obj[start:start+size], names


class Apple:
    call = staticmethod(run)


def configure(typed, three, ndk_model, ndk, dest):
    for obj, pin in (
            (typed/"sdk.py", "11604644d08d01871db153869b0224cf1294d7dc1f056e23ed6af383456f40c8"),
            (typed/"model.py", "3e209af54113df216bf70ed128d25ec6e92dece37b38a0a400bb39228e87fea0"),
            (three/"inspect_three.py", "401639969003f4775415b395be195a2f10106d4dfe18c2c4bc07cd6084ba500c"),
            (ndk_model/"android_elf.py", "9d32c27d9bd2bb118a9471195feada3877bdc9f834ab52150ef4ca8e726df852")):
        checked(obj, pin)
    sys.path[:0] = [str(typed), str(three), str(ndk_model)]
    import android_elf
    import sdk
    os.umask(0o077)
    dest.mkdir()
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LC_ALL="C", TMPDIR=str(dest),
                      CLANG_MODULE_CACHE_PATH=str(dest/"cache"))
    nm = run(["xcrun", "--find", "llvm-nm"]).decode().strip()
    clang = run(["xcrun", "--find", "clang"]).decode().strip()
    cross = ndk/"toolchains/llvm/prebuilt/darwin-x86_64/bin/aarch64-linux-android24-clang"
    roots = {}
    versions = {}
    for key, (_, tool, _, _) in sdk.TARGETS.items():
        roots[key] = run(["xcrun", "--sdk", tool, "--show-sdk-path"]).decode().strip()
        versions[key] = run(["xcrun", "--sdk", tool, "--show-sdk-version"]).decode().strip()
    records = {}

    def check(i, objects):
        result = []
        with TemporaryDirectory(dir=dest) as work:
            path = Path(work)/"input.o"
            for k, key in ((1, "android"), (2, "macos"), (3, "ios")):
                obj = objects[k]
                path.write_bytes(obj)
                if k == 1:
                    code, names = android(obj)
                    out = Path(work)/"libhia.so"
                    run([cross, "-shared", android_elf.FLAGS, path, "-o", out])
                    data = out.read_bytes()
                    info = android_elf.checked_image(data, [(code, names)])
                    need(info == dict(alignment=16384, api=24, loads=3, ndk="r28b"), "Android API")
                    exported = sorted(n for n, b, _, _ in names if b)
                else:
                    code, names = apple(obj)
                    out = Path(work)/(key+".dylib")
                    target = sdk.TARGETS[key]
                    need(target[0].encode() == TARGETS[k], "target selection")
                    run([clang, "-target", target[0], "-isysroot", roots[key], "-dynamiclib",
                         path, "-o", out])
                    data = out.read_bytes()
                    base = sdk.image(data, code, target)
                    sdk.names(Apple, nm, out, names, base)
                    need(exported == sorted(n for n, b, _ in names if b), "matching exports")
                result.append((digest(obj), digest(code), len(data), len(names), len(exported)))
        records[i] = result

    def save():
        need(len(records) == 1364, "all SDK links")
        result = dict(versions=versions, ndk="r28b", api=24, alignment=16384, loaded=0, links=4092)
        for name, ids in (("runtime", range(794)), ("hepta", range(794, 1364))):
            result[name] = {}
            for k, target in enumerate(TARGETS[1:4]):
                items = [records[i][k] for i in ids]
                report = dict(links=len(items), bytes=sum(row[2] for row in items),
                              symbols=sum(row[3] for row in items), exports=sum(row[4] for row in items))
                for j, label in enumerate(("objects", "linked_text")):
                    report[label] = sha256(b"".join(bytes.fromhex(r[j]) for r in items)).hexdigest()
                result[name][target.decode()] = report
        (dest/"links.json").write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")

    return check, save


if __name__ == "__main__":
    args = [Path(s).resolve() for s in sys.argv[1:]]
    callback, finish = configure(*args[4:])
    replay(*args[:4], on_checked=callback)
    finish()
