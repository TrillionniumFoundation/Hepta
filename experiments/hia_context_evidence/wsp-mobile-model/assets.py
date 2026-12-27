"""Extract and bind only the frozen five mobile functions. No code from the archives is imported."""

from hashlib import sha256
from io import BytesIO
import json
import plistlib
import re
import struct
from zipfile import ZipFile

KIT = "9e65875700ce8e817f44ce6dcff8557cc93825e1f561711bbdb5fc609dd40e32"
AAR = "a877995f9eee44c678a42a8d05174634b98b97fdc25764a6d95c595d4289df33"
XC = "4522fdbceae5f52b0bc616d267a560b5a0316a111389889b2b0b4c80f34ac46e"
SO = "99e37884aefa5e299be5c9471781098df88f7e24905d0c6fd35fe3a8fcdaa8ed"
DATA = "7f599516ae10cdc627199b4b3c9558a4eb6c2d3c1f591038c7b721a520fc3330"
NAMES = (
    "wsp_quality_gate",
    "wsp_clock_select",
    "wsp_local_fosd_select",
    "weighted",
    "merge_bits",
)
JNI = tuple(
    "Java_org_hepta_wsp_HiaWsp_" + n
    for n in ("qualityGate", "clockSelect", "localFosdSelect", "weighted", "mergeBits")
)
ARITY = (6, 4, 5, 4, 3)
COUNT = (320, 255, 309, 4, 4)
INS = (33, 4, 18, 3, 3)
ROW = struct.Struct(">IIQ6Q")
SLICES = {"ios-arm64": 2, "ios-arm64-simulator": 7}
LIB = "libHIAWSP.a"
RELATIVE = "HIAWSP.xcframework/"
FULL = (1 << 64) - 1


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return sha256(data).hexdigest()


def unpack(blob, pin):
    need(sha(blob) == pin, "payload identity")
    with ZipFile(BytesIO(blob)) as z:
        need(len(set(z.namelist())) == len(z.namelist()), "duplicate entry")
        return {k: z.read(k) for k in z.namelist()}


def expectation(i, args):
    # A separate integer-only oracle over binary64 encodings.
    sign = 1 << 63
    inf = 2047 << 52
    if i == 0:
        x, y, z, j, m, scope = args
        return (
            int(any((v & (sign - 1)) >= inf for v in args[:5]))
            | 2 * (x > sign)
            | 4 * (y > sign)
            | 8 * (z > sign)
            | 16 * (not m < j < sign)
            | 32 * (m >= sign)
            | 64 * (scope != 2)
        )
    if i == 1:
        a, b, t, w = args
        return b if t == w and w in range(7) else a
    if i == 2:
        a, b, f, g, k = args
        return (
            b
            if 1 <= a <= 3
            and b in (0, 4, 5)
            and (f < inf or f == sign)
            and 0 < g < inf
            and k == 1
            else a
        )
    if i == 3:
        a, g, b, c = args
        return (a * g + b - c) & FULL
    a, b, m = args
    return b | (m & a)


def vectors(raw, c, records):
    need(len(raw) == 892 * 64 and sha(raw) == DATA, "fixture identity")
    grouped = [[] for _ in NAMES]
    for line, (i, n, want, *args) in zip(
        c.decode("ascii").splitlines(), ROW.iter_unpack(raw), strict=True
    ):
        fields = [int(v, 16) for v in re.findall(r"0x([0-9a-f]+)ULL", line)]
        need(
            fields == [i, want, *args] and ARITY[i] == n and not any(args[n:]),
            "C/Java fixture",
        )
        need(expectation(i, args[:n]) == want, "word oracle")
        grouped[i].append((args[:n], want))
    for k, rows, length in zip(NAMES, grouped, COUNT, strict=True):
        body = json.dumps(rows, separators=(",", ":")).encode()
        need(
            len(rows) == length and sha(body) == records[k]["cases_sha256"],
            "original group order",
        )
    return grouped


def android(raw, records):
    need(sha(raw) == SO, "shared object identity")
    h = struct.unpack_from("<16sHHIQQQIHHHHHH", raw)
    need(
        h[0][:7] == b"\x7fELF\2\1\1"
        and h[1:3] == (3, 183)
        and h[9:] == (56, 7, 64, 12, 10),
        "Android ELF",
    )
    ph = [struct.unpack_from("<II6Q", raw, h[5] + 56 * i) for i in range(7)]
    loads = [(p[2], p[3], p[5], p[6], p[1]) for p in ph if p[0] == 1]
    need(
        [p[4] for p in loads] == [4, 5, 6]
        and ph[5][0] == 0x6474E552
        and ph[5][2:7] == ph[3][2:7],
        "permissions and RELRO",
    )
    sections = [
        struct.unpack_from("<IIQQQQIIQQ", raw, h[6] + 64 * i) for i in range(12)
    ]

    def section(i):
        off, n = sections[i][4:6]
        return raw[off : off + n]

    def symbols(kind):
        (i,) = [i for i, s in enumerate(sections) if s[1] == kind]
        names = section(sections[i][6])
        found = {}
        for off, typ, vis, ix, addr, n in struct.iter_unpack("<IBBHQQ", section(i)):
            if typ & 15 == 2:
                name = names[off : names.index(0, off)].decode()
                need(ix == 5 and not vis and name not in found, "ELF symbol")
                found[name] = (addr, n)
        return found

    public = symbols(11)
    internal = symbols(2)
    need(
        set(public) == set(JNI) and set(internal) == set(JNI) | set(NAMES),
        "JNI exports",
    )
    offset, start, size, mem, _ = loads[1]
    need((start, offset, size) == sections[5][3:6] and size == mem == 460, "ELF .text")
    entries = []
    for i, name in enumerate(NAMES):
        a, n = public[JNI[i]]
        b, k = internal[name]
        need(
            (a, n) == internal[JNI[i]] and n == 4 * (ARITY[i] + 5) and k == INS[i] * 4,
            "bridge arity",
        )
        p = offset + b - start
        need(sha(raw[p : p + k]) == records[name]["text_sha256"], "ELF HIA body")
        entries.append((a, n, b, k))
    return loads, entries


def ios(archive, platform, records):
    need(archive.startswith(b"!<arch>\n"), "BSD library")

    def member(p):
        header = archive[p : p + 60]
        need(header.startswith(b"#1/") and header.endswith(b"\x60\n"), "member header")
        n = int(header[3:16])
        start = p + 60
        end = start + int(header[48:58])
        return (
            archive[start : start + n].strip(b"\0"),
            archive[start + n : end],
            end + (end % 2),
        )

    name, index, _ = member(8)
    need(
        name == b"__.SYMDEF" and int.from_bytes(index[:4], "little") == 40,
        "ranlib index",
    )
    tables = {}
    for slot, at in struct.iter_unpack("<II", index[4:44]):
        label = index[48 + slot : index.index(0, 48 + slot)].decode()
        tables[label] = member(at)[1]
    bodies = []
    for i, name in enumerate(NAMES):
        obj = tables["_" + name]
        need(
            struct.unpack_from("<6I", obj) == (0xFEEDFACF, 0x100000C, 0, 1, 4, 280),
            "arm64 object",
        )
        need(
            struct.unpack_from("<4I", obj, 184) == (0x32, 24, platform, 16 << 16),
            "iOS platform",
        )
        target = "arm64-apple-ios16" + ("-simulator" if platform == 7 else "")
        need(sha(obj) == records[name]["objects"][target], "Mach-O member")
        addr, size, off, alignment, rel, nrel = struct.unpack_from("<QQIIII", obj, 136)
        need(
            (addr, size, off, alignment, nrel) == (0, INS[i] * 4, 320, 4, 0),
            "section extent",
        )
        table, count, strings, length = struct.unpack_from("<4I", obj, 216)
        need(
            count == 1
            and struct.unpack_from("<IBBHQ", obj, table) == (1, 15, 1, 0, 0)
            and obj[strings : strings + length] == b"\0_" + name.encode() + b"\0",
            "iOS export",
        )
        body = obj[off : off + size]
        need(sha(body) == records[name]["text_sha256"], "Mach-O code")
        bodies.append(body)
    return bodies


def read(path):
    need(
        path.is_file() and not path.is_symlink() and path.stat().st_size == 44845,
        "release file",
    )
    kit = unpack(path.read_bytes(), KIT)
    records = json.loads(kit["provenance.json"])["records"]
    aar = unpack(kit["android/hia-wsp.aar"], AAR)
    xc = unpack(kit["apple/HIAWSP.xcframework.zip"], XC)
    raw = aar["jni/arm64-v8a/libhia_wsp.so"]
    groups = vectors(
        aar["assets/org/hepta/wsp/cases.bin"], kit["apple/WSPCases.inc"], records
    )
    variants = plistlib.loads(xc[RELATIVE + "Info.plist"])["AvailableLibraries"]
    all_libs = {}
    for variant in variants:
        key = variant["LibraryIdentifier"]
        need(
            variant["SupportedPlatform"] == "ios"
            and variant["SupportedArchitectures"] == ["arm64"]
            and variant["LibraryPath"] == LIB
            and (variant.get("SupportedPlatformVariant") == "simulator")
            == (SLICES[key] == 7),
            "XCFramework slice",
        )
        all_libs[key] = xc[RELATIVE + key + "/" + LIB]
    need(set(all_libs) == set(SLICES), "slice set")
    return groups, raw, all_libs, records
