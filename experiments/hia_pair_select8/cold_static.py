"""Pair8 native ET_REL through the HIA static linker into audited ET_EXEC cases."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import platform
import struct
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import cold_elf as e
from selector import native_selector as select
from tools.build_hia_elf_linker import build as build_linker
from tools.qualify_hia_pair8_matrix import digest, require, vm

n = e.n
ENTRY_SOURCE = HERE / "entry_calculate8.hepta"
ENTRY_SOURCE_SHA = "0b241fc657983b336145fd163f9e3f8be63066b2530cfdff7dccf060f909f228"
ENTRY_CORE_SHA = "2eda13e753d62211a6c0ff72890629f27c934a04899a5b7893fb64d455d64e94"
ENTRY_SHA = "39a74988c42d5c1874b589304f1e0096481fc8d1ba6e0b8f9529ab705bf4c16f"
LINKER_SHA = "9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4"
APPLICATIONS = {
    "elf-linker": ("examples/hia_bootstrap/elf_static_linker.hepta",
                   "39ce26a2f3e0e1c00f7cd1ffb99bb86c874ea58ea56ae58c8a779258b9ce905f",
                   "86b554f693c3d04092b5940529d2be2bd3d2f2b24e30b8085ac96476955d7dca"),
    "native-filter": ("examples/hia_bootstrap/native_filter_packer.hepta",
                      "63ec799f8b427e089c2a66bc345c1ca1ed6b022c12e6af5bfebd6953d66b4c2d",
                      "7339de36771677f5bfc30309a147ca95ca81590184a898938c4a17d3127c81f7"),
}
FLAGS = tuple(bytes(flags) for flags in product((0, 1), repeat=3))
INVALID = (b"", b"\0", b"\0\0", bytes(4), b"\x02\0\0", b"\0\x02\0", b"\0\0\x02", b"\xff" * 3)
ENTRY_PINS = dict(zip(FLAGS, (
    "c245a8475c69d777c2e2602df1e8d79fc21597044abf350017825a7371fbe661",
    "f53edbc65046251c97e8978acbea222dd755e0dfa7c662b3fe6c4a7077e0430e",
    "af1884f1d95c4a9c366491b96a191baf443ca901edbd4b1d395a765ecc52a9e8",
    "ae69a1d236737b9f416c8668f92ddeeb1a5b463d053f196f68b9022fd8379ae8",
    "f59381a30d6e768f03ad204544b5c435721915e09be8b8e0d4b10ea97052bab3",
    "2e4452b8129c43ff78833b2d2244dcb0ac24e72c5ba42245cfe6a9c8107bedd4",
    "1ec4ff23b29f8d95b0182b3a7a11009aa146e9fe4688c94ffdd10b662c928a08",
    "4699fbab8a86b893336bcf281f88cc22c0049462919aae3125f7e298d40127c7",
), strict=True))
VALUES = (45, 0x8000002d)
ORDERS = ((0, 1), (1, 0), (0, 0), (1, 1))


def _entry_image(work, compiler, observer, source, fill):
    n._pin(compiler, n.COMPILER_SHA, 628108, "B3")
    n._pin(observer, n.OBSERVER_SHA, 1107, "observer")
    n._pin(source, ENTRY_SOURCE_SHA, 17761, "entry source")
    require(type(fill) is int and fill in (0, 90), "unexpected scratch fill")
    child = n.execute(observer, n.frame(compiler, source, n.LIMIT, n.LIMIT, fill), cwd=work)
    raw = child.stdout
    offset = 24 + len(source)
    require(child.returncode == 0 and child.stderr == b"" and len(raw) == offset + 2 * n.LIMIT
            and raw[:8] == b"HIAOBR02" and raw[24:offset] == source, "entry compiler observation")
    size, = struct.unpack_from("<Q", raw, 8)
    require(size == 11037 and raw[offset + size:offset + n.LIMIT] == b"\xa5" * (n.LIMIT - size),
            "entry compiler output extent")
    image = raw[offset:offset + size]
    n._pin(image, ENTRY_SHA, 11037, "entry writer")
    n.inspect_executable(image)
    return image


def _linker(work, compiler, path, expected, sources):
    n._pin(compiler, n.COMPILER_SHA, 628108, "B3")
    for name, source_sha, _ in APPLICATIONS.values():
        require(sources[name] == source_sha, "unreviewed linker or packer source")
    copy = work / "B3.image.bin"
    copy.write_bytes(compiler)
    cli = build_linker(work / "linker", copy, path)
    record = n._decode((cli.parent / "build.json").read_bytes())
    require(record["status"] == "NATIVE_ELF_LINKER_BUILT"
            and record["compiler_sha256"] == n.COMPILER_SHA
            and record["cold_report_sha256"] == expected and copy.read_bytes() == compiler,
            "linker build receipt")
    for role, (_, source_sha, image_sha) in APPLICATIONS.items():
        app = record["applications"][role]
        require(app["source_sha256"] == source_sha and app["image_sha256"] == image_sha
                and app["compiler_sha256"] == n.COMPILER_SHA, "linker component identity")
    image = cli.read_bytes()
    n._pin(image, LINKER_SHA, 149965, "HIA linker")
    require(n.inspect_executable(image) == record["executable"], "linker executable inspection")
    return image


def _caller_text(raw, flags):
    """Check every instruction except the four bytes of the rel32 immediate."""
    require(type(flags) is bytes and flags in FLAGS and type(raw) is bytes and len(raw) == 38,
            "unknown argument probe")
    x, y, expected = (VALUES[f] for f in flags)
    require(raw[:5] == bytes.fromhex("48 83 ec 08 bf") and raw[9] == 0xbe and raw[14] == 0xe8
            and raw[19:24] == bytes.fromhex("48 83 c4 08 3d")
            and raw[28:] == bytes.fromhex("0f 94 c0 0f b6 c0 83 c0 40 c3")
            and tuple(struct.unpack_from("<I", raw, i)[0] for i in (5, 10, 24)) == (x, y, expected),
            "unexpected entry instruction or immediate")


def _entry(work, image, flags):
    n._pin(image, ENTRY_SHA, 11037, "entry writer")
    require(type(flags) is bytes and flags in FLAGS + INVALID, "unlisted caller descriptor")
    child = n.execute(image, flags, cwd=work)
    obj = child.stdout
    if flags in INVALID:
        require(child.returncode == 2 and child.stderr == obj == b"", "missing caller refusal")
    else:
        require(child.returncode == 0 and child.stderr == b"", "entry writer failed")
        n._pin(obj, ENTRY_PINS[flags], 752, "caller ET_REL")
        _caller_text(obj[64:102], flags)
        require(obj[79:83] == bytes(4) and struct.unpack_from("<QIIq", obj, 104) == (15, 4, 3, -4)
                and obj[224:241] == b"\0calculate\0entry\0", "entry relocation differs")
    return obj


def _frame(objects, entry=b"entry"):
    return (b"HIALNK01" + struct.pack("<3Q", len(objects), len(entry), 0) + entry
            + b"".join(struct.pack("<Q", len(obj)) + obj for obj in objects))


def _controls(caller, obj):
    wire = _frame((caller, obj))
    rows = {
        "empty": b"", "bad_magic": b"\0" + wire[1:], "trailing": wire + b"\0", "short": wire[:-1],
        "unresolved": _frame((caller,)), "absent_entry": _frame((caller, obj), b"absent"),
        "duplicate": _frame((caller, obj, obj)),
    }
    for label, at, fmt, value in (
            ("wrong_machine", 18, "H", 3), ("target_extent", 104, "Q", 38), ("relocation", 112, "I", 42),
            ("symbol_index", 116, "I", 4), ("signed_overflow", 120, "q", 1 << 62),
            ("writable_text", 376, "Q", 7), ("alignment", 416, "Q", 3)):
        changed = bytearray(caller)
        struct.pack_into("<" + fmt, changed, at, value)
        rows[label] = _frame((bytes(changed), obj))
    return rows


def _link(work, linker, wire, *, refuse=False):
    n._pin(linker, LINKER_SHA, 149965, "HIA linker")
    child = n.execute(linker, wire, cwd=work)
    if refuse:
        require(child.returncode == 2 and child.stdout == child.stderr == b"", "missing linker refusal")
    else:
        require(child.returncode == 0 and child.stderr == b"", "link failed")
    return child.stdout


def _target(raw, at):
    require(raw[at] == 0xe8, "expected near call")
    return at + 5 + struct.unpack_from("<i", raw, at + 1)[0]


def bind(raw, flags, text, reverse):
    """Exact standalone ET_EXEC profile. Decode all bytes before the first exec."""
    require(type(raw) is bytes and len(raw) == 4096 and type(reverse) is bool, "unexpected ELF extent")
    require(type(text) is bytes and len(text) == 8 and text[0] == 0x89 and text[2:5] == b"\x39\xf7\x0f"
            and 0x42 <= text[5] <= 0x47 and (text[1], text[6]) in ((0xf0, 0xc7), (0xf8, 0xc6))
            and text[7] == 0xc3, "outside the reviewed leaf set")
    caller, leaf, end = (272, 256, 310) if reverse else (256, 304, 312)
    require(raw[:16] == b"\x7fELF\x02\x01\x01" + bytes(9)
            and struct.unpack_from("<HHIQQQIHHHHHH", raw, 16)
            == (2, 62, 1, 0x4000e8, 64, 0, 0, 64, 56, 3, 0, 0, 0), "unexpected ELF header")
    require(list(struct.iter_unpack("<IIQQQQQQ", raw[64:232])) == [
        (1, 5, 0, 0x400000, 0x400000, end, end, 4096),
        (1, 6, 4096, 0x401000, 0x401000, 0, 0, 4096),
        (0x6474e551, 6, 0, 0, 0, 0, 0, 16),
    ], "unexpected segment, permission or stack")
    require(raw[232:238] == bytes.fromhex("31 ed 48 83 e4 f0") and _target(raw, 238) == caller
            and raw[243:256] == bytes.fromhex("48 89 c7 b8 3c 00 00 00 0f 05 0f 0b 00"), "startup ABI")
    _caller_text(raw[caller:caller + 38], flags)
    require(_target(raw, caller + 14) == leaf and raw[leaf:leaf + 8] == text, "relocation or callee mismatch")
    gap = raw[264:272] if reverse else raw[294:304]
    require(not any(gap) and not any(raw[end:]), "nonzero alignment or tail")
    return {"entry_offset": caller, "call_offset": caller + 14, "calculate_offset": leaf,
            "displacement": leaf - caller - 19}


def _execute(work, raw, flags, text, reverse, expected):
    layout = bind(raw, flags, text, reverse)
    child = n.execute(raw, b"", cwd=work)
    require(child.returncode == expected and child.stdout == child.stderr == b"", "incorrect scalar check")
    return layout, digest(raw), child.returncode


def _answer(core, r, d, left, right):
    x, y = VALUES[left], VALUES[right]
    take = (x == y, x != y, x < y, x <= y, x > y, x >= y)[r]
    result = x if take != bool(d) else y
    require(vm(core, [x, y]) == result, "VM and unsigned reference differ")
    return VALUES.index(result)


def check_frontend_inventory(rows):
    """Bind the exact v2 source, native parser output, Core and leaf to each request."""
    # Pinned independently from native-front.json, not from the static replay.
    inventory = {key: [row["assembly_sha256"], row["native_wire_sha256"],
                       row["core_sha256"], row["text"]] for key, row in rows.items()}
    raw = json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()
    require(digest(raw) == "0a9b89ee8e7d9b1f5a15e21dfee164ea4e0dee92eee5b7c0965004fe88889f48",
            "native frontend inventory mismatch")


def run(path, expected):
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    n._standalone()
    path = Path(path).absolute()
    sources, captures, compiler, observer, files = n._capture(path, expected)
    extras = [n._read(p, n.LIMIT) for p in (ENTRY_SOURCE, e.WRITER_SOURCE, Path(e.__file__), Path(__file__),
                                            n.ROOT / "tools/build_hia_elf_linker.py",
                                            n.ROOT / "tools/build_hia_json_preflight.py",
                                            Path(select.__file__), n.ROOT / select.FRONT,
                                            HERE / "selector" / "pair_selector.hepta")]
    frontend_source, selector_source = extras[-2].raw, extras[-1].raw
    require(sources[select.FRONT] == select.FRONT_SOURCE == digest(frontend_source)
            and digest(selector_source) == select.SELECTOR_SOURCE
            and n.assemble_program(selector_source).sha256 == select.SELECTOR_CORE, "frontend drift")
    entry_source, writer = extras[0].raw, extras[1].raw
    n._pin(entry_source, ENTRY_SOURCE_SHA, 17761, "entry source")
    n._pin(writer, e.SOURCE_SHA, 14129, "writer source")
    require(n.assemble_program(entry_source).sha256 == ENTRY_CORE_SHA
            and n.assemble_program(writer).sha256 == e.CORE_SHA, "writer Core differs")
    table = n.literals(files[n.MODEL])
    history = json.loads(files[n.REPLAY])
    replay = {row["request"]: row for row in history["bodies"]}
    require(len(replay) == len(history["bodies"]) == 12 and history["status"] == "PASS"
            and history["encoder_sha256"] == n.ENCODER_SHA, "pinned history differs")
    rows, layouts, seen, codes = {}, {}, set(), Counter()
    with TemporaryDirectory(prefix="hia-static-pair8-") as base:
        work = Path(base)
        frontend = select.build(work, compiler, observer, frontend_source, frontend=True)
        selector = select.build(work, compiler, observer, selector_source)
        linker = _linker(work, compiler, path, expected, sources)
        images = [(n._build(work, compiler, observer, files[n.ENCODER], fill),
                   e._build(work, compiler, observer, writer, fill),
                   _entry_image(work, compiler, observer, entry_source, fill)) for fill in (0, 90)]
        require(images[0] == images[1], "scratch dependence")
        encoder, object_writer, entry_writer = images[0]
        for flags in INVALID:
            _entry(work, entry_writer, flags)
        callers = {f: _entry(work, entry_writer, f) for f in FLAGS}
        for r, d in sorted(table):
            source = files[n.BASE].replace(b"compare.lt", b"compare." + n.RELATIONS[r].encode())
            if d:
                source = source.replace(b"select(lt,x,y)", b"select(lt,y,x)")
            frontend_wire = select.frontend_json(work, observer, frontend, source)
            core, name, request = select.select_checked(work, selector, frontend_wire, source)
            require(request == bytes((r, d)) and name == "calculate", "source descriptor differs")
            text = n._encode(work, encoder, request, table)
            obj = e._emit(work, object_writer, text, table)
            old = replay[request.hex()]
            require(old["body"] == text.hex() and old["subject"]["core_sha256"] == core.sha256
                    and old["subject"]["object_sha256"] == digest(obj), "unreviewed leaf object")
            if not rows:
                refusals = _controls(callers[FLAGS[0]], obj)
                for refusal_wire in refusals.values():
                    _link(work, linker, refusal_wire, refuse=True)
            runs, results, exits = [], [], []
            for left, right in ORDERS:
                answer = _answer(core, r, d, left, right)
                results.append(VALUES[answer])
                for wrong in (False, True):
                    flags = bytes([left, right, answer ^ wrong])
                    for reverse in (False, True):
                        pair = (obj, callers[flags]) if reverse else (callers[flags], obj)
                        raw = _link(work, linker, _frame(pair))
                        layout, identity, status = _execute(work, raw, flags, text, reverse, 64 if wrong else 65)
                        layouts["leaf_first" if reverse else "entry_first"] = layout
                        codes[status] += 1
                        runs.append(identity)
                        exits.append(status)
                        seen.add(identity)
            rows[request.hex()] = {"assembly_sha256": digest(source),
                                   "native_wire_sha256": digest(frontend_wire),
                                   "core_sha256": core.sha256, "object_sha256": digest(obj),
                                   "text": text.hex(), "expected_u32": results, "executables": runs,
                                   "exit_codes": exits}
    check_frontend_inventory(rows)
    n._standalone()
    require(len(rows) == 12 and len(seen) == 192 and len(layouts) == 2 and codes == {64: 96, 65: 96}
            and n.current_sources() == sources and all(n._read(x.path, len(x.raw)) == x for x in [*captures, *extras]),
            "missing executions or stale evidence")
    return {"schema": "hia.pair8.cold-static.v1", "status": "PASS", "cold_sha256": expected,
            "nested_sha256": digest(captures[1].raw), "source_manifest_sha256": n._json_sha(sources),
            "drivers": {x.path.name: digest(x.raw) for x in (captures[-1], *extras[2:])},
            "compiler_sha256": n.COMPILER_SHA, "observer_sha256": n.OBSERVER_SHA,
            "native_frontend_sha256": select.FRONT_IMAGE, "native_selector_sha256": select.SELECTOR_IMAGE,
            "hosted_core_cross_check": True, "descriptor_source": "native HIA selector",
            "encoder_sha256": n.ENCODER_SHA, "object_writer_sha256": e.WRITER_SHA,
            "object_writer_source_sha256": e.SOURCE_SHA, "entry_writer_sha256": ENTRY_SHA,
            "entry_writer_source_sha256": ENTRY_SOURCE_SHA, "linker_sha256": LINKER_SHA,
            "linker_components": APPLICATIONS, "caller_objects": {k.hex(): v for k, v in ENTRY_PINS.items()},
            "caller_refusals": [f.hex() for f in INVALID], "linker_refusals": sorted(refusals),
            "values": VALUES, "input_order_flags": ORDERS, "layouts": layouts, "valid": rows,
            "executions": len(seen), "exit_65_matches": codes[65], "exit_64_mismatches": codes[64],
            "gnu_ld_used": False, "vm_used_for_source_oracle": True, "static_image_smt_proof": False,
            "published": False, "deployment_authority": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cold", type=Path, required=True)
    parser.add_argument("--cold-sha256", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.cold, args.cold_sha256), sort_keys=True, indent=2))
