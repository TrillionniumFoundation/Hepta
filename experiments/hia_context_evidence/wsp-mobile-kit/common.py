"""Checked arm64 mobile inputs and original WSP vectors. No target execution."""

from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import struct
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

HERE = Path(__file__).resolve().parent
SOURCE = "0785eef9cebb818efdf88cfb31617acaeb839466"
EVIDENCE = "2ecf54cf6239991a8481847d7e9b1d4be4244bd0"
INPUTS = {
    "v5-arm-ccmp/arm-leaf-reg.zip": "f52a1739dcea823fcb5d1d900520fa57a604c79f5d0ab73bfad9848e24f43bcd",
    "v5-arm-ccmp/observed.json": "27ca5bbcc59b230a967cc52e66929a8a243ef7bd6412cc4085134593796d5ee1",
    "v5-arm-leaf/observed.json": "35b5653b14729a910000e759d77140f987d5c4b8ea8f26ce4b13351a6a9d42b0",
}
NAMES = (
    "wsp_quality_gate",
    "wsp_clock_select",
    "wsp_local_fosd_select",
    "weighted",
    "merge_bits",
)
SHORT = ("quality", "clock", "fosd", "weighted", "merge")
ARITY = (6, 4, 5, 4, 3)
LENGTH = (132, 16, 72, 12, 12)
COUNTS = (320, 255, 309, 4, 4)
ANDROID = "aarch64-linux-android"
APPLE = (
    ("ios-arm64", 2, "arm64-apple-ios16"),
    ("ios-arm64-simulator", 7, "arm64-apple-ios16-simulator"),
)
MASK = (1 << 64) - 1
SIGN = 1 << 63
ROW = struct.Struct(">IIQ6Q")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return sha256(raw).hexdigest()


def wire(q):
    return json.dumps(
        q, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode()


def zip_bytes(files, *, store=False, align=None):
    stream = BytesIO()
    with ZipFile(stream, "w") as z:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            info.create_system = 3
            if name == align:
                # Android alignment extra field with two-byte LE page alignment.
                pad = (-(stream.tell() + 30 + len(name.encode()) + 6)) % 16384
                info.extra = struct.pack("<HHH", 0xD935, pad + 2, 16384) + bytes(pad)
            z.writestr(
                info,
                data,
                compress_type=ZIP_STORED if store or name == align else ZIP_DEFLATED,
                compresslevel=9,
            )
    return stream.getvalue()


def unzip(raw):
    with ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        need(
            len(names) == len(set(names))
            and not z.comment
            and all(not n.startswith("/") and ".." not in n.split("/") for n in names),
            "ZIP names",
        )
        return {k: z.read(k) for k in names}


def result(idx, args):
    # Integer observations of binary64 encodings, including negative zero.
    def finite(v):
        return (v >> 52) & 2047 != 2047

    if idx == 0:
        m, r, c, j, limit, scope = args
        flags = (
            not all(map(finite, args[:5])),
            m > SIGN,
            r > SIGN,
            c > SIGN,
            j >= SIGN or j <= limit,
            limit >= SIGN,
            scope != 2,
        )
        return sum(int(f) << i for i, f in enumerate(flags))
    if idx == 1:
        a, b, now, target = args
        return b if now == target and now <= 6 else a
    if idx == 2:
        a, b, cdf, gain, scope = args
        take = (
            a in (1, 2, 3)
            and b in (0, 4, 5)
            and finite(cdf)
            and cdf <= SIGN
            and finite(gain)
            and 0 < gain < SIGN
            and scope == 1
        )
        return b if take else a
    if idx == 3:
        x, g, b, c = args
        return (x * g + b - c) & MASK
    x, y, mask = args
    return (x & mask) | y


def inputs():
    data = []
    for name, pin in INPUTS.items():
        raw = (HERE.parent / name).read_bytes()
        need(sha(raw) == pin, "archive " + name)
        data.append(raw)
    files = unzip(data[0])
    pins = json.loads(files["manifest.json"])
    changes = json.loads(data[1])
    prior = json.loads(data[2])
    need(
        changes["archive_sha256"] == sha(data[0])
        and changes["hepta"] == pins["hepta"] == SOURCE,
        "input ancestry",
    )
    for name, pin in pins["files"].items():
        need(sha(files[name]) == pin, "member " + name)
    cases = json.loads(gzip.decompress(files["cases.json.gz"]))
    members = {}
    identities = {}
    mobile_sources = {}
    output = bytearray()
    for i, name in enumerate(NAMES):
        plan = name + "_ccmp" if i == 1 else name
        row = pins["plans"][plan]
        src = files["samples/" + name + ".hepta"]
        schedule = files["samples/" + plan + ".plan"]
        mobile_sources["sources/" + name + ".hepta"] = src
        mobile_sources["sources/" + plan + ".plan"] = schedule
        need(
            row["name"] == name
            and sha(src) == row["source_sha256"]
            and sha(schedule) == row["plan_sha256"],
            "source and plan",
        )
        need(
            ("core " + row["core_sha256"]) == schedule.decode().splitlines()[2], "core"
        )
        need(
            row["proof"]["z3"] == row["proof"]["cvc5"] == "unsat"
            and row["text_bytes"] == LENGTH[i],
            "proof or body",
        )
        if i in (0, 2):
            change = changes["changes"][name]
            need(row == change["candidate"], "new face")
            android = change["objects"][ANDROID]
        else:
            old = prior["rules"][plan]
            for key in (
                "name",
                "proof",
                "core_sha256",
                "source_sha256",
                "text_sha256",
                "plan_sha256",
            ):
                need(row[key] == old[key], "prior " + key)
            android = old["object_bindings"][ANDROID]["object_sha256"]
        bodies = []
        objects = {ANDROID: android}
        for j, (slice_name, platform, target) in enumerate(APPLE, 1):
            obj = files[f"objects/{j}/{plan}.o"]
            need(sha(obj) == row["objects"][j], "Apple object")
            members[slice_name, name] = obj
            objects[target] = sha(obj)
            body = obj[320 : 320 + LENGTH[i]]
            need(
                sha(body) == row["text_sha256"] and body.endswith(b"\xc0\x03\x5f\xd6"),
                "object body",
            )
            bodies.append(body)
        need(bodies[0] == bodies[1], "common body")
        if i <= 2:
            records = cases[name]
            need(
                sha(wire(records)) == row["concrete_model"]["input_output_sha256"],
                "frozen vector order",
            )
        else:
            rows = (
                [(7, 6, 9, 2), (MASK, 2, 4, 3), (0, 0, 0, 1), (SIGN, 2, 0, 0)]
                if i == 3
                else [(0xAB, 0x10, 0x0F), (MASK, 0, SIGN), (0, MASK, 0), (1, 2, 4)]
            )
            records = [[list(a), result(i, a)] for a in rows]
        need(len(records) == COUNTS[i], "row count")
        for args, expected in records:
            need(
                len(args) == ARITY[i] and result(i, args) == expected,
                "original expectations",
            )
            output.extend(
                ROW.pack(i, len(args), expected, *args, *([0] * (6 - len(args))))
            )
        identities[name] = dict(
            plan=plan,
            arity=ARITY[i],
            text_bytes=LENGTH[i],
            instructions=LENGTH[i] // 4,
            source_sha256=sha(src),
            plan_sha256=sha(schedule),
            core_sha256=row["core_sha256"],
            text_sha256=sha(bodies[0]),
            objects=objects,
            prior_proof=row["proof"],
            cases=len(records),
            cases_sha256=sha(wire(records)),
        )
    return members, identities, bytes(output), mobile_sources
