"""Apple Silicon HIA leaf check. Runs only pinned inputs, no external paths or networking."""

from hashlib import sha256
from pathlib import Path
from statistics import median
import base64
import gzip
import json
import os
import platform
import random
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib

LOCK = "LOCK_PLACEHOLDER"
TARGETS = ("arm64-apple-macos13", "arm64-apple-ios16", "arm64-apple-ios16-simulator")
NAMES = (
    "wsp_quality_gate",
    "wsp_clock_select",
    "wsp_local_fosd_select",
    "weighted",
    "merge_bits",
)
EXTRA = "wsp_clock_select_ccmp"
ROUNDS = 12
TRIALS = (
    (0, 0, 0),
    (0, 1, 1),
    (0, 0, 1),
    (0, 1, 0),
    (1, 1, 0),
    (1, 0, 1),
    (1, 1, 1),
    (1, 0, 0),
)
# Trial tuple: input seed, clock plan, layout. Layout 0 places HIA first.
STREAMS = (
    "b79eecb630a9ce3b44cb2987c0d41613472cc7ace2b72ac6ee50ed218025a035",
    "043dc2f82569957d489f3166dc29deb1b18b82d0f8ddab0d54c767a3e6392a01",
)
RECORD = struct.Struct("<4BI3Q")


class Rejected(Exception):
    pass


def need(valid, message):
    if not valid:
        raise Rejected(message)


def sha(data):
    return sha256(data).hexdigest()


def wire(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def plans(alt):
    return tuple(EXTRA if i == 1 and alt else name for i, name in enumerate(NAMES))


def packed(nums):
    return struct.pack("<%dQ" % len(nums), *nums)


PROFILES = ("original", "ordinary", "edge")
SEEDS = (0x510E527FADE682D1, 0x9B05688C2B3E6C1F)
WIDTHS = (6, 4, 5)
FULL = (1 << 64) - 1
SIGN = 1 << 63
INF = 0x7FF0000000000000


def reference(idx, args):
    def sign(x):
        return x >= SIGN

    def finite(x):
        return ((x >> 52) & 2047) != 2047

    def negative(x):
        return sign(x) and x != SIGN

    if idx == 0:
        m, r, c, j, floor, scope = args
        flags = [
            not all(map(finite, args[:5])),
            negative(m),
            negative(r),
            negative(c),
            sign(j) or j <= floor,
            sign(floor),
            scope != 2,
        ]
        return sum((1 << bit) for bit, failed in enumerate(flags) if failed)
    if idx == 1:
        parent, candidate, tick, want = args
        return candidate if tick == want and 0 <= tick < 7 else parent
    a, b, cdf, mean, scope = args
    ok = (
        a in (1, 2, 3)
        and b in (0, 4, 5)
        and finite(cdf)
        and not negative(cdf)
        and finite(mean)
        and not sign(mean)
        and mean != 0
        and scope == 1
    )
    return b if ok else a


TABLE = 8192
BLOCK = 1 << 19
FLOATS = (
    0,
    SIGN,
    1,
    SIGN + 1,
    (1 << 52) - 1,
    SIGN + (1 << 52) - 1,
    1 << 52,
    SIGN + (1 << 52),
    INF - 1,
    SIGN + INF - 1,
    INF,
    SIGN + INF,
    INF + 1,
    SIGN + INF + 1,
    INF + (1 << 51),
    SIGN + INF + (1 << 51),
)
IDS = (0, 1, 2, 3, 4, 5, 6, 7, 8, 2**32, 2**63 - 1, 2**63, FULL - 1, FULL)


def generated(idx, edge, seed):
    state = seed

    def rnd(n):
        nonlocal state
        state = (state + 0x9E3779B97F4A7C15) & FULL
        z = ((state ^ (state >> 30)) * 0xBF58476D1CE4E5B9) & FULL
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & FULL
        return (z ^ (z >> 31)) % n

    def normal():
        return (1010 + rnd(16)) << 52 | rnd(1 << 52)

    for i in range(TABLE):
        if idx == 0:
            points = sorted([normal(), normal()])
            args = [normal(), normal(), normal(), points[1], points[0], 2]
            if edge:
                which = i % 8
                if which < 5:
                    args[which] = FLOATS[(i // 8) % len(FLOATS)]
                elif which == 5:
                    args[5] = IDS[rnd(len(IDS))]
                elif which == 6:
                    args[3] = args[4] + rnd(3) - 1
                else:
                    args[:5] = [FLOATS[rnd(len(FLOATS))] for _ in range(5)]
            elif rnd(4) == 0:
                args[3], args[4] = args[4], args[3]
        elif idx == 1:
            if edge:
                tick = IDS[(i // 2) % len(IDS)]
                args = [
                    rnd(1 << 64),
                    rnd(1 << 64),
                    tick,
                    tick if i % 2 else IDS[rnd(len(IDS))],
                ]
            else:
                tick = rnd(7)
                args = [
                    1 + rnd(3),
                    [0, 4, 5][rnd(3)],
                    tick,
                    tick if rnd(2) else (tick + 1 + rnd(6)) % 7,
                ]
        else:
            args = [1 + rnd(3), [0, 4, 5][rnd(3)], normal(), normal(), 1]
            if edge:
                slot = i % 5
                domain = FLOATS if slot in (2, 3) else IDS
                args[slot] = domain[(i // 5) % len(domain)]
            elif rnd(2):
                args[2 + rnd(2)] |= SIGN
        yield args


def extra_rows(idx):
    width = 4 if idx == 3 else 3
    gen = random.Random(0x4865707461 + width)
    words = [0, 1, 2, SIGN - 1, SIGN, FULL]
    args = [[gen.getrandbits(64) for _ in range(width)] for _ in range(4096)]
    args.extend([[words[(i + j) % len(words)] for j in range(width)] for i in range(6)])
    return [
        [a, ((a[0] * a[1] + a[2] - a[3]) & FULL if idx == 3 else (a[0] & a[2]) | a[1])]
        for a in args
    ]


def stream(pins, files, trial):
    archive = json.loads(gzip.decompress(files["cases.json.gz"]))
    seed = SEEDS[trial]
    buf = bytearray()
    initial = bytearray()
    tasks = []
    for idx, name in enumerate(NAMES):
        orig = archive[name] if idx < 3 else extra_rows(idx)
        expected = pins["plans"][name]["concrete_model"]
        need(
            len(orig) == expected["matched"]
            and sha(wire(orig)) == expected["input_output_sha256"],
            "frozen rows",
        )
        for profile, label in enumerate(PROFILES if idx < 3 else ("model",)):
            rows = (
                orig
                if not profile
                else [
                    [x, reference(idx, x)]
                    for x in generated(
                        idx, profile == 2, seed ^ (0x1000 * idx + profile)
                    )
                ]
            )
            reps = BLOCK // len(rows)
            buf += struct.pack("<II", len(rows), reps)
            answers = []
            for x, want in rows:
                if idx < 3:
                    need(reference(idx, x) == want, "independent WSP oracle")
                need(len(x) == (6, 4, 5, 4, 3)[idx], "arity")
                buf += struct.pack("<7Q", *(x + [0] * (6 - len(x)) + [want]))
                answers.append(want)
            results = packed(answers)
            initial += results * 2
            tasks.append(
                dict(
                    rule=name,
                    profile=label,
                    rows=len(rows),
                    calls=len(rows) * reps,
                    outputs_sha256=sha(results),
                    expected_sum="%016x" % (sum(answers) * reps & FULL),
                )
            )
        if idx == 2:
            need(sha(buf) == STREAMS[trial], "WSP stream mismatch")
    return (
        bytes(buf),
        bytes(initial),
        dict(
            tasks=tasks,
            wsp_sha256=STREAMS[trial],
            stream_sha256=sha(buf),
            checked_results_sha256=sha(initial),
            preflight_per_method=len(initial) // 16,
        ),
    )


def macho(raw, kind, target):
    """Only accept a thin arm64 image, a single text section and the requested platform."""

    def read(fmt, pos):
        return struct.unpack_from("<" + fmt, raw, pos)

    magic, cpu, sub, filetype, ncmd, total = read("6I", 0)
    need(
        (magic, cpu, sub, filetype) == (0xFEEDFACF, 0x100000C, 0, kind)
        and 1 <= ncmd <= 128,
        "Mach header",
    )
    need(total <= len(raw) - 32, "command span")
    version = []
    text = []
    tables = []
    pos = 32
    ordinal = 0
    for _ in range(ncmd):
        cmd, size = read("2I", pos)
        need(size >= 8 and size % 8 == 0 and pos + size <= 32 + total, "command size")
        if cmd == 0x19:
            seg, base, vm, start, length, maxprot, prot, num = read("16s4Q3I", pos + 8)
            need(
                size == 72 + 80 * num
                and start + length <= len(raw)
                and (kind == 1 or prot & 6 != 6),
                "segment or W+X",
            )
            for j in range(num):
                ordinal += 1
                name, owner, addr, extent, off, align, rel, nrel, flags = read(
                    "16s16sQQ5I", pos + 72 + j * 80
                )
                if name.rstrip(b"\0") == b"__text":
                    need(
                        owner.rstrip(b"\0") == b"__TEXT"
                        and off + extent <= start + length
                        and addr - base == off - start >= 0
                        and extent % 4 == 0,
                        "text bounds",
                    )
                    if kind != 1:
                        need(
                            seg == owner and prot == 5 and addr + extent <= base + vm,
                            "RX text",
                        )
                    text.append((ordinal, addr, extent, off, nrel))
        elif cmd == 2:
            tables.append(read("4I", pos + 8))
        elif cmd == 0x32:
            version.append(read("2I", pos + 8))
        pos += size
    need(
        pos == 32 + total
        and len(text) == len(tables) == 1
        and version == [[(1, 13 << 16), (2, 16 << 16), (7, 16 << 16)][target]],
        "version/sections",
    )
    sec, addr, extent, off, nrel = text[0]
    tab, count, strings, length = tables[0]
    need(tab + count * 16 <= len(raw) and strings + length <= len(raw), "symbol bounds")
    labels = {}
    for i in range(count):
        label, ty, ix, desc, va = read("IBBHQ", tab + 16 * i)
        if ix != sec or (ty & 0x0F) != 15:
            continue
        need(label < length, "symbol name")
        end = raw.find(b"\0", strings + label, strings + length)
        need(end >= 0, "unterminated symbol")
        name = raw[strings + label : end].decode("ascii")
        if not name.startswith("_") or name == "__mh_execute_header":
            continue
        need(name not in labels and addr <= va < addr + extent, "symbol extent")
        labels[name] = off + va - addr
    return labels, off, extent, addr, nrel


def body(raw, name, target):
    labels, off, size, addr, rel = macho(raw, 1, target)
    need(
        labels == {"_" + name: off} and size > 0 and size <= 2048 and rel == 0,
        "standalone leaf",
    )
    return raw[off : off + size]


def release(pins, files, target, alt):
    result = {}
    for name, plan in zip(NAMES, plans(alt)):
        raw = files["objects/%d/%s.o" % (target, plan)]
        record = pins["plans"][plan]
        code = body(raw, name, target)
        need(
            sha(raw) == record["objects"][target]
            and sha(code) == record["text_sha256"]
            and len(code) == record["text_bytes"]
            and code[-4:] == b"\xc0\x03\x5f\xd6",
            "pinned HIA object",
        )
        result[name] = (raw, code)
    return result


def inspect_link(image, target, objects, order=None):
    labels, off, size, addr, nrel = macho(image, 6 if target else 2, target)
    need(nrel == 0, "linked text relocation")
    expected = {}
    intervals = []
    for name, (_, code) in objects.items():
        p = labels["_" + name]
        need(off <= p <= off + size - len(code), "extent: " + name)
        need(image[p:p + len(code)] == code, "linked bytes: " + name)
        need((addr + p - off) % 16 == 0,
             "alignment: " + name + " offset mod 16=" + str((addr+p-off)%16))
        intervals.append((p, p + len(code), name))
        expected[name] = p
    intervals.sort()
    for prev, nxt in zip(intervals, intervals[1:]):
        need(prev[1] <= nxt[0], "overlapping entries")
    if order is not None:
        need([v[2] for v in intervals] == order, "layout order")

    def words(name):
        start = labels["_" + name]
        stop = min([x for x in labels.values() if x > start] + [off + size])
        need(start % 4 == stop % 4 == 0, "caller size")
        return [
            (p, struct.unpack_from("<I", image, p)[0]) for p in range(start, stop, 4)
        ]

    if target:
        for name in NAMES:
            calls = []
            for pc, w in words("probe_" + name):
                if w >> 26 == 0x25:
                    delta = w & 0x3FFFFFF
                    if delta >= 1 << 25:
                        delta -= 1 << 26
                    calls.append(pc + 4 * delta)
            need(calls == [expected[name]], "direct iOS caller branch")
    else:
        for i in range(3, 7):
            need(
                any(w & 0xFFFFFC1F == 0xD63F0000 for _, w in words("run%d" % i)),
                "missing indirect call",
            )
    return dict(file_sha256=sha(image), file_size=len(image), offsets=expected, rx=True)


def observations(raw, tasklist, order):
    need(len(raw) == ROUNDS * len(tasklist) * 2 * RECORD.size, "raw length")
    result = []
    for slot, (r, tid, rank, m, n, wall, cpu, total) in enumerate(
        RECORD.iter_unpack(raw)
    ):
        row, position = divmod(slot // 2, len(tasklist))
        need(
            (r, tid, rank, m)
            == (
                row,
                (position + 3 * row + order) % len(tasklist),
                slot % 2,
                (r + tid + rank + order) % 2,
            ),
            "schedule",
        )
        task = tasklist[tid]
        need(
            n == task["calls"]
            and total == int(task["expected_sum"], 16)
            and wall > 0
            and cpu > 0,
            "block result",
        )
        result.append((tid, m, wall / n, cpu / n))
    return result


def parse_process(out, live, preflight, tasks, order):
    n = len(live)
    need(n > 0 and out[:n] == out[-n:] == live, "live function bytes")
    need(out[n : n + len(preflight)] == preflight, "live preflight results")
    raw = out[n + len(preflight) : -n]
    observations(raw, tasks, order)
    return raw


def summarize(raw, streams):
    tasks = streams[0][2]["tasks"]
    per = len(tasks) * ROUNDS * 2 * RECORD.size
    need(len(raw) == len(TRIALS) * per, "all trials")
    pairs = {}
    for seq, (trial, alt, layout) in enumerate(TRIALS):
        rows = observations(
            raw[seq * per : (seq + 1) * per], streams[trial][2]["tasks"], seq
        )
        for a, b in zip(rows[::2], rows[1::2]):
            need(a[0] == b[0] and a[1] != b[1], "unpaired methods")
            h, c = (a, b) if a[1] == 0 else (b, a)
            task = tasks[a[0]]
            name = EXTRA if alt and task["rule"] == NAMES[1] else task["rule"]
            pairs.setdefault((name, task["profile"]), []).append(
                (h[2], c[2], h[2] / c[2], h[3] / c[3], layout, a[1])
            )
    report = []
    for (name, profile), p in sorted(pairs.items()):

        def med(column, subset=p):
            return round(median(t[column] for t in subset), 6)

        def groups(index):
            return [med(2, [q for q in p if q[index] == v]) for v in range(2)]

        need(len(p) == (48 if name in (EXTRA, NAMES[1]) else 96), "sample count")
        ratios = sorted(q[2] for q in p)
        report.append(
            dict(
                rule=name,
                profile=profile,
                pairs=len(p),
                hia_ns=med(0),
                rust_ns=med(1),
                ratio=med(2),
                iqr=[round(ratios[i * len(p) // 4], 6) for i in (1, 3)],
                cpu_ratio=med(3),
                layout_ratios=groups(4),
                first_method_ratios=groups(5),
            )
        )
    return report


def read_package(raw):
    from io import BytesIO

    with zipfile.ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        need(
            len(set(names)) == len(names)
            and sum(x.file_size for x in z.infolist()) < 256 * 1024,
            "archive inventory",
        )
        manifest = z.read("manifest.json")
        need(sha(manifest) == LOCK, "manifest")
        pins = json.loads(manifest)
        need(
            set(names) == set(pins["files"]) | {"manifest.json", "__main__.py"},
            "member names",
        )
        files = {name: z.read(name) for name in pins["files"]}
    need(
        all(sha(b) == pins["files"][name] for name, b in files.items()),
        "archive member",
    )
    for target in range(3):
        for alt in range(2):
            release(pins, files, target, alt)
    streams = [stream(pins, files, n) for n in range(2)]
    need([s[2] for s in streams] == pins["inputs"], "workload")
    return pins, files, streams


def symbol_order(layout):
    all_names = list(NAMES) + ["rust_" + name for name in NAMES]
    return all_names[::-1] if layout else all_names


def links_and_calls(root, pins, files, streams, ios):
    need(
        sys.platform == "darwin" and os.uname().machine == "arm64",
        "requires native arm64 macOS",
    )
    env = {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "TMPDIR": str(root),
        "HOME": str(root),
        "LC_ALL": "C",
    }
    warnings = 0

    def call(args, stage, inp=b""):
        nonlocal warnings
        p = subprocess.run(
            args, input=inp, env=env, cwd=str(root), capture_output=True, timeout=120
        )
        need(p.returncode == 0, stage + " exit " + str(p.returncode))
        warnings += len(p.stderr)
        return p.stdout

    cc = "/usr/bin/clang"
    version = call([cc, "--version"], "version").splitlines()[0].split()
    need(version[:3] == [b"Apple", b"clang", b"version"], "requires Apple clang")
    metadata = dict(
        apple_clang=version[3].decode("ascii"),
        macos=platform.mac_ver()[0],
        python=platform.python_version(),
        images=[],
    )

    def sdk(name):
        path = (
            call(["/usr/bin/xcrun", "--sdk", name, "--show-sdk-path"], "SDK " + name)
            .decode()
            .strip()
        )
        need(os.path.isabs(path) and os.path.isdir(path), "SDK directory")
        return path

    def stage(name):
        (root / name).write_bytes(files[name])

    if ios:
        stage("ios_probe.c")
        for target, tag, triple in (
            (1, "iphoneos", "arm64-apple-ios16.0"),
            (2, "iphonesimulator", "arm64-apple-ios16.0-simulator"),
        ):
            common = ["-target", triple, "-isysroot", sdk(tag), "-O3", "-fno-lto"]
            call(
                [
                    cc,
                    *common,
                    "-fno-optimize-sibling-calls",
                    "-std=c11",
                    "-c",
                    "ios_probe.c",
                    "-o",
                    "probe.o",
                ],
                "probe " + tag,
            )
            for alt in (0, 1):
                members = release(pins, files, target, alt)
                for name, (obj, _) in members.items():
                    (root / (name + ".o")).write_bytes(obj)
                call(
                    [
                        cc,
                        *common,
                        "-dynamiclib",
                        "-Wl,-no_adhoc_codesign",
                        "probe.o",
                        *[n + ".o" for n in NAMES],
                        "-o",
                        "proof.dylib",
                    ],
                    "iOS link " + tag,
                )
                image = (root / "proof.dylib").read_bytes()
                record = inspect_link(image, target, members)
                record.update(target=TARGETS[target], alt=alt, direct_caller_edges=5)
                metadata["images"].append(record)
        metadata["stderr_bytes"] = warnings
        return metadata

    stage("driver.c")
    stage("reference.rs")
    common = [
        "-arch",
        "arm64",
        "-mmacosx-version-min=13.0",
        "-isysroot",
        sdk("macosx"),
        "-O3",
        "-fno-lto",
        "-g0",
    ]
    call([cc, *common, "-std=c11", "-c", "driver.c", "-o", "driver.o"], "driver")
    rust = {}
    compiler = Path(os.environ.get("RUSTC", ""))
    pin = "b829b733131d4e1673eeebd1f34d06ae1e9ff4977b051313cf42e2a9e79ecf1c"
    need(compiler.is_absolute() and compiler.is_file() and sha(compiler.read_bytes()) == pin, "Rust compiler")
    version = call([str(compiler), "-Vv"], "rustc version").decode().splitlines()
    need("host: aarch64-apple-darwin" in version and "release: 1.95.0" in version, "Rust version")
    metadata.update(rustc=pin, rust_release="1.95.0")
    env["MACOSX_DEPLOYMENT_TARGET"] = "13.0"
    for part, name in enumerate(NAMES):
        leaf = "rust_" + name
        call([str(compiler), "--target", "aarch64-apple-darwin", "--edition=2021",
              "--crate-type=lib", "--emit=obj", "-Cpanic=abort", "-Copt-level=3",
              "-Clto=off", "-Cllvm-args=--align-all-functions=4", "-Ccodegen-units=1", "-Cdebuginfo=0", "--cfg", "part%d"%part,
              "reference.rs", "-o", leaf+".o"], "Rust " + name)
        blob = (root / (leaf + ".o")).read_bytes()
        rust[leaf] = (blob, body(blob, leaf, 0))
    metadata["rust"] = {
        n: dict(bytes=len(b), text_sha256=sha(b), object_sha256=sha(o))
        for n, (o, b) in rust.items()
    }
    bins = {}
    for alt in (0, 1):
        members = release(pins, files, 0, alt)
        for name, (obj, _) in members.items():
            (root / (name + ".o")).write_bytes(obj)
        members.update(rust)
        methods = [members[name][1] for name in symbol_order(0)]
        header = struct.pack("<10I", *[len(x) for x in methods])
        live = b"".join(methods)
        for layout in (0, 1):
            order = symbol_order(layout)
            (root / "order.txt").write_text("".join("_" + v + "\n" for v in order))
            ex = "bench%d%d" % (alt, layout)
            call(
                [
                    cc,
                    *common,
                    "-Wl,-no_deduplicate",
                    "-Wl,-order_file,order.txt",
                    *[n + ".o" for n in order],
                    "driver.o",
                    "-o",
                    ex,
                ],
                "macOS link " + ex,
            )
            image = (root / ex).read_bytes()
            record = inspect_link(image, 0, members, order)
            record.update(
                alt=alt,
                layout=layout,
                indirect_drivers=4,
                live_expected_sha256=sha(live),
            )
            metadata["images"].append(record)
            bins[alt, layout] = (ex, header, live, sha(image))
    timings = bytearray()
    checks = []
    for seq, (trial, alt, layout) in enumerate(TRIALS):
        ex, header, live, digest = bins[alt, layout]
        buf, pre, info = streams[trial]
        need(sha((root / ex).read_bytes()) == digest, "image before")
        out = call(["./" + ex, str(seq)], "preflight/timing " + str(seq), header + buf)
        need(sha((root / ex).read_bytes()) == digest, "image after")
        timings += parse_process(out, live, pre, info["tasks"], seq)
        checks.append(
            [
                sha(out[: len(live)]),
                sha(out[len(live) : len(live) + len(pre)]),
                sha(out[-len(live) :]),
            ]
        )
    metadata.update(
        stderr_bytes=warnings,
        order=TRIALS,
        checks=checks,
        records=len(timings) // RECORD.size,
        raw_sha256=sha(timings),
        raw_b64_zlib=base64.b64encode(zlib.compress(timings, 9)).decode(),
        results=summarize(timings, streams),
    )
    return metadata


def verify_receipt(receipt, pins, streams, archive_sha):
    need(
        receipt.get("ok") is True
        and receipt["mode"] == "--run"
        and receipt["native_execution"] is True,
        "not native receipt",
    )
    need(
        receipt["archive_sha256"] == archive_sha and receipt["manifest_sha256"] == LOCK,
        "archive identity",
    )
    r = receipt["execution"]
    need(wire(r["order"]) == wire(TRIALS) and len(r["checks"]) == len(TRIALS), "trials")
    by = {}
    for image in r["images"]:
        key = image["alt"], image["layout"]
        need(
            key not in by
            and key in ((0, 0), (0, 1), (1, 0), (1, 1))
            and image["rx"] is True
            and image["indirect_drivers"] == 4,
            "image",
        )
        by[key] = image
        offs = image["offsets"]
        need(
            sorted(offs, key=offs.get) == symbol_order(key[1])
            and len(set(offs.values())) == 10,
            "layout",
        )
        for i, name in enumerate(NAMES):
            a = pins["plans"][plans(key[0])[i]]
            for n, length in (
                (name, a["text_bytes"]),
                ("rust_" + name, r["rust"]["rust_" + name]["bytes"]),
            ):
                need(
                    offs[n] % 16 == 0
                    and 0 < length <= 2048
                    and 0 <= offs[n] <= image["file_size"] - length,
                    "entry range",
                )
    for i, (trial, alt, layout) in enumerate(TRIALS):
        expected = by[alt, layout]["live_expected_sha256"]
        need(
            r["checks"][i]
            == [expected, streams[trial][2]["checked_results_sha256"], expected],
            "live check",
        )
    blob = base64.b64decode(r["raw_b64_zlib"], validate=True)
    inflater = zlib.decompressobj()
    raw = inflater.decompress(blob, 128 * 1024)
    need(
        inflater.eof
        and not inflater.unused_data
        and sha(raw) == r["raw_sha256"]
        and r["records"] * RECORD.size == len(raw),
        "raw receipt",
    )
    summary = summarize(raw, streams)
    need(summary == r["results"], "summary mismatch")
    return summary


def main():
    need(
        sys.flags.isolated and sys.dont_write_bytecode and len(sys.argv) <= 2,
        "use python3 -I -B",
    )
    mode = sys.argv[1] if len(sys.argv) == 2 else "--check"
    need(mode in ("--check", "--run", "--ios-link", "--verify"), "mode")
    archive = Path(sys.argv[0]).read_bytes()
    pins, files, streams = read_package(archive)
    output = dict(
        ok=True,
        schema="hia.a64.apple-leaf.v1",
        mode=mode,
        archive_sha256=sha(archive),
        manifest_sha256=LOCK,
        hepta=pins["hepta"],
        native_execution=mode == "--run",
    )
    if mode == "--check":
        output.update(
            checked_objects=18,
            checked_workloads=[x[2]["stream_sha256"] for x in streams],
            cases_per_method=streams[0][2]["preflight_per_method"],
        )
    elif mode == "--verify":
        data = sys.stdin.buffer.read(131073)
        need(0 < len(data) <= 131072, "receipt size")
        output["results"] = verify_receipt(
            json.loads(data), pins, streams, sha(archive)
        )
        output["receipt_sha256"] = sha(data)
    else:
        with tempfile.TemporaryDirectory(prefix="leaf-") as tmp:
            output["execution"] = links_and_calls(
                Path(tmp), pins, files, streams, mode == "--ios-link"
            )
        if mode == "--run":
            verify_receipt(output, pins, streams, sha(archive))
    return output


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(wire(main()) + b"\n")
    except Exception as e:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": str(e) if isinstance(e, Rejected) else type(e).__name__,
                }
            )
        )
        sys.exit(1)
