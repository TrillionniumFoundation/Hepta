"""Validate a partition package against immutable input, object and answer bindings."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from struct import pack, pack_into, unpack_from
from zipfile import ZipFile

BINDING = "3e39194d4ffcc8ff139f3dcb5dfcf9a8e4018afd9ed49787e42b949226501c8f"
LIB = "lib/arm64-v8a/libhia_partition.so"
SOURCES = ("build.sh", "Check.java", "jni.c", "AndroidManifest.xml", "prepare.py", "pack.py", "verify.py")


def need(ok, reason):
    if not ok:
        raise ValueError("partition APK: " + reason)


def sha(data):
    return sha256(data).hexdigest()


def verify_inputs(folder):
    raw = (folder / "binding.json").read_bytes()
    need(sha(raw) == BINDING, "unrecognized build inputs")
    binding = json.loads(raw)
    for name, expected in binding["files"].items():
        need(sha((folder / name).read_bytes()) == expected, name)
    return binding


def linked(raw, obj, image):
    """Rebuild A64 direct calls and the two Bionic procedure linkage entries."""
    need(raw[:6] == b"\x7fELF\x02\x01" and unpack_from("<HH", raw, 16) == (3, 183), "AArch64 shared library")
    start, = unpack_from("<Q", raw, 40)
    stride, n, labels = unpack_from("<3H", raw, 58)
    need(stride == 64 and 1 <= n <= 512 and start + 64*n <= len(raw), "sections")
    sections = [unpack_from("<IIQQQQIIQQ", raw, start+i*64) for i in range(n)]

    def content(sec):
        need(sec[4]+sec[5] <= len(raw), "complete section")
        return raw[sec[4]:sec[4]+sec[5]]

    def key(tab, offset):
        return tab[offset:tab.index(0, offset)].decode("ascii")

    names = content(sections[labels])
    indexes = {key(names, s[0]): i for i, s in enumerate(sections)}
    text = sections[indexes[".text"]]
    need(text[2] & 7 == 6, "RX .text")

    def symbols(name):
        sec = sections[indexes[name]]
        data, strings = content(sec), content(sections[sec[6]])
        need(sec[9] == 24 and len(data) % 24 == 0, "symbol size")
        result = []
        for at in range(0, len(data), 24):
            loc, info, _, idx, addr, size = unpack_from("<IBBHQQ", data, at)
            result.append((key(strings, loc), info, idx, addr, size))
        return result

    table = symbols(".symtab")
    public = symbols(".dynsym")
    targets = {}
    for item in image["symbols"]:
        name = item["name"]
        info, index, addr, size = [r[1:] for r in table if r[0] == name][0]
        need(info == (18 if item["global"] else 2) and size == item["size"] and
             index == indexes[".text"] and text[3] <= addr <= text[3]+text[5]-size, "symbol "+name)
        targets[name] = addr
    base = targets["__hia_aarch64_fn_0"]
    need(all(targets[s["name"]] == base + s["offset"] for s in image["symbols"]), "complete HIA layout")
    # AArch64 PLT slots are 16 bytes after the initial 32-byte resolver stub.
    plt = sections[indexes[".plt"]]
    entries = content(sections[indexes[".rela.plt"]])
    for i in range(len(entries)//24):
        dest, info, addend = unpack_from("<QQq", entries, 24*i)
        name = public[info >> 32][0]
        if name not in image["imports"]:
            continue
        pos = 32+16*i
        addr = plt[3]+pos
        adrp, ldr, add, br = unpack_from("<4I", content(plt), pos)
        pages = ((adrp >> 5 & 0x7ffff) << 2) | ((adrp >> 29) & 3)
        if pages & 0x100000:
            pages -= 0x200000
        page = (addr & ~4095) + pages*4096
        need(info & 0xffffffff == 1026 and not addend and adrp & 0x9f00001f == 0x90000010
             and ldr & 0xffc003ff == 0xf9400211 and add & 0xffc003ff == 0x91000210 and br == 0xd61f0220
             and page+((ldr >> 10) & 4095)*8 == dest == page+((add >> 10) & 4095), "PLT slot "+name)
        targets[name] = addr
    need(sha(obj) == image["object_sha256"], "direct HIA object")
    off = unpack_from("<Q", obj, 40)[0]
    count = unpack_from("<H", obj, 60)[0]
    candidates = [unpack_from("<IIQQQQIIQQ", obj, off+64*i) for i in range(count)]
    code, = [obj[s[4]:s[4]+s[5]] for s in candidates if s[1] == 1 and s[2] & 7 == 6]
    need(sha(code) == image["text_sha256"] and len(code) == image["text_bytes"], "emitted HIA text")
    expected = bytearray(code)
    for site in image["calls"]:
        here = site["offset"]
        delta = targets[site["symbol"]] - base - here
        need(expected[here:here+4] == b"\0\0\0\x94" and site["type"] == 283
             and not site["addend"] and not delta % 4 and -(1 << 27) <= delta < (1 << 27), "BL")
        pack_into("<I", expected, here, 0x94000000 | ((delta >> 2) & 0x3ffffff))
    at = base-text[3]
    need(content(text)[at:at+len(expected)] == expected, "complete linked code")
    return sha(expected)


def verify_apk(apk, folder):
    binding = verify_inputs(folder)
    roster = binding["roster"]
    records = json.loads((folder / "records.json").read_bytes())
    need(len(roster) == 62 and set(roster) == set(records), "full corpus")
    with ZipFile(BytesIO(apk)) as z:
        names = z.namelist()
        need(len(set(names)) == len(names) == 6 and len(z.read("resources.arsc")) == 40 and
             set(names) == {"AndroidManifest.xml", "resources.arsc", "classes.dex", LIB, "assets/requests.bin", "assets/answers.bin"},
             "APK members")
        manifest = z.read("AndroidManifest.xml")
        for key in ("uses-permission", "sharedUserId"):
            need(all(key.encode(codec) not in manifest for codec in ("utf-16le", "utf-8")), key)
        m = re.search(rb"org\.hepta\.partition\.run[0-9a-f]{20}", manifest.replace(b"\0", b""))
        need(m is not None, "package name")
        package = m.group().decode()
        code = linked(z.read(LIB), (folder / "planner.o").read_bytes(), binding["image"])
        members = {k: sha(z.read(k)) for k in names}
        for source, name in ((True, "assets/requests.bin"), (False, "assets/answers.bin")):
            data = z.read(name)
            need(sha(data) == (binding["inputs_sha256"] if source else binding["files"]["answers.bin"]) and
                 unpack_from(">I", data)[0] == 62, "asset")
            at = 4
            for item in roster:
                n, = unpack_from(">I", data, at)
                at += 4
                frame = data[at:at+n]
                at += n
                row = records[item]
                if source:
                    need(frame[0] == 4 and n == row["bytes"]+1 and sha(frame[1:]) == row["source"], "input")
                else:
                    need(sha(frame) == row["native"] and unpack_from("<3Q", frame) ==
                         (row["functions"], row["components"], 4), "output")
            need(at == len(data), "EOF")
    return package, dict(apk_sha256=sha(apk), apk_bytes=len(apk), members=members, text_sha256=code,
                         binding_sha256=BINDING, package_sha256=sha(package.encode()))
