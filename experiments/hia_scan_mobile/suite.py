"""Construct the two independently checked programs and the native caller tables."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
BENCH = PROJECT / "benchmarks"
LIFE = BENCH / "hia_source_scan_android"
ARM = BENCH / "hia_source_scan_arm64"
INPUT = BENCH / "hia_source_scan_plan/scan128.hepta"
sys.path[:0] = [str(PROJECT), str(LIFE)]
import run as lifecycle
from a64 import KERNELS, LIMIT, PROFILES, ROOT, build, digest, require
from measure import program as historical
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_scan_aarch64 import ANDROID, MACOS, emit_scan_object, publish_scan_object

ARMS = ("batch128", "neon128", "cpp", "rust", "cpp_neon", "rust_neon")
EXTRA = ((0, 1), (13, 127), (9, 128), (32, 129), (65, 4193), (95, 32639),
         (127, 32640), (128, 32641), (129, 65535), (191, 65536), (192, 65537),
         (193, 131071), (224, LIMIT-2), (240, LIMIT-1), (254, LIMIT), (255, LIMIT))


def base_driver(root):
    sys.path.insert(1, str(root))
    from benchmarks.hia_source_scan import run as base
    require(base.HERE == root / "benchmarks/hia_source_scan" and base.EXTENT == LIMIT, "snapshot driver")
    return base


def sources():
    files = ([HERE / n for n in ("suite.py", "build_mobile.py", "guards.h", "mac.c", "qualify.py")] +
             [ARM / n for n in ("a64.py", "measure.py", "simd.cpp", "simd.rs")] +
             [LIFE / n for n in ("observe.c", "reopen.c", "HiaRun.java", "run.py", "redact.py")] +
             [INPUT] + [PROJECT / "hepta" / n for n in ("hia_scan_neon.py", "hia_scan_shape.py",
                                                         "hia_scan_aarch64.py")])
    return {str(p.relative_to(PROJECT)): digest(p.read_bytes()) for p in files}


def programs():
    source = INPUT.read_text()
    header, body = source.split("fn count_starts")[0].split("\n", 1)
    text = header + "\n"
    for byte, _ in EXTRA:
        fn = body.replace("count_lf", f"count_b{byte}")
        fn = fn.replace("723401728380766730}", str(byte * 0x0101010101010101) + "}")
        text += fn.replace('lf:u8 = const() {"value":10}', 'lf:u8 = const() {"value":' + str(byte) + "}")
    return (("neon128", assemble_program(source, source_name="scan.hepta"), tuple((k, LIMIT) for k in KERNELS)),
            ("varied", assemble_program(text, source_name="varied.hepta"),
             tuple((f"count_b{b}", extent) for b, extent in EXTRA)))


def produce(root, work, target):
    objects, rows, cases, header, receipts = {}, [], [], [], {}

    def literal(name, raw):
        header.append(f"extern uint64_t {name}(const uint8_t *, uint64_t);")
        header.append(f"static const uint8_t {name}_text[] = {{" + ",".join(map(str, raw)) + "};")

    for label, core, exports in programs():
        opts = dict(target=target, foreign_buffer_exports=exports)
        image = emit_scan_object(core, **opts)
        out = work / (label + ".o")
        receipt = publish_scan_object(image, output=out, program=core, **opts)
        receipts[label] = receipt
        require(out.read_bytes() == image.data, "read back published scan")
        for row, (name, raw) in zip(receipt["functions"], image.functions, strict=True):
            literal(name, raw)
            if label == "varied":
                cases.append(f'{{{name},{name}_text,{len(raw)},{row["extent"]},{row["equal_byte"]}}}')
        if label == "neon128":
            objects[label] = dict(source_sha256=digest(INPUT.read_bytes()), core_sha256=core.sha256,
                                  object_sha256=digest(image.data),
                                  text={n: dict(sha256=digest(v), bytes=len(v)) for n, v in image.functions})
            rows.extend(f"{{{n},{n}_text,{len(v)}}}" for n, v in image.functions)

    table = []
    if target == ANDROID:
        older = []
        for profile in list(PROFILES)[:-1]:
            obj, bodies, info = build(historical(root, profile), profile, "elf")
            objects[profile] = info
            (work / (profile + ".o")).write_bytes(obj)
            for kernel, raw in bodies.items():
                name = "hia_" + profile + "_" + kernel
                literal(name, raw)
                older.append(f"{{{name},{name}_text,{len(raw)}}}")
        rows = older + rows
        table.append(["hia_batch128_" + k for k in KERNELS])
    table.append(list(KERNELS))
    if target == ANDROID:
        for arm in ARMS[2:]:
            names = [arm + "_" + k for k in KERNELS]
            header.extend(f"extern uint64_t {n}(const uint8_t *, uint64_t);" for n in names)
            table.append(names)
    header.append("static const Function functions[] = {" + ",".join(rows) + "};")
    header.append("static const Counter calls[][2] = {" +
                  ",".join("{" + ",".join(pair) + "}" for pair in table) + "};")
    header.append("typedef struct { Counter fn; const uint8_t *text; unsigned size, limit, byte; } Extra;")
    header.append("static const Extra extra[] = {" + ",".join(cases) + "};")
    header.append('#include "guards.h"')
    (work / "subjects.inc").write_text("\n".join(header) + "\n")
    return dict(objects=objects, receipts=receipts, header=digest((work / "subjects.inc").read_bytes()))
