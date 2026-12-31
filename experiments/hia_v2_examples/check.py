"""Read, normalize, diagnose and run only the fixed arithmetic lessons."""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import (
    assemble_program, canonicalize_assembly, diagnose_assembly,
)
from hepta.hia_program_native import compile_program_machine, emit_program_machine
from hepta.hia_program_runtime import execute_program, _Machine, _Owner, _View

BASE = "bbe0079425dadb5cad491042700aba1f0f1d3bd1"
FRONTEND = ROOT / "examples/hia_bootstrap/assembly_v2_frontend.hepta"
FRONTEND_SHA = "ef9a3980d0025299bddd42739472308ac8fea8a5c4cc0a233432a376d0bb09ad"
SOURCES = {
    "inc.v1.hepta": "5624d3231b9c54f917962917beb9f4fae8826ac4cec6124388c4295f7464e3f7",
    "inc.v2.hepta": "8363e003bf760e9b38fc49f16d3dbf844ebdacf120070ac863e312dff411b27d",
    "dec_sat.v1.hepta": "cf8265487b356777587f23fedc3521bb86c4774455a4e106bd9b7fb5aafe373c",
    "dec_sat.v2.hepta": "00a884b0dd1c56f17430109482807e70dddbd8e6e6af9417afb367b690804201",
    "double_plus_one.v1.hepta": "3b248daa07cc5ded84faf3048b6349f814ee1c2917aedb3a45a6e082cde5b7ea",
    "double_plus_one.v2.hepta": "e0e496b3a2ac3e599d829f496b51d14a479e72cd9f59904edf6a3d438ebf9661",
}
# Digests of relocatable ELF objects before the optional host link step.
OBJECTS = {
    "inc": "32182435adf5e4dcb9eeeb82ebeca9fd3509cf1df6943e35c30a17c7e5c765aa",
    "dec_sat": "01327c78d688249717d8a89b8bd26a44b20bd1797d1ffa3302c33a3d793db30a",
    "double_plus_one": "4e0a9ca06ed28a151bed42a62c36712c2d8f342dfea53763a129e5f88a115954",
}
ORACLE = {
    "inc": lambda x: (x + 1) % 256,
    "dec_sat": lambda x: max(0, x - 1),
    "double_plus_one": lambda x: (2 * x + 1) % 256,
}
# Lesson, exact edit, expected error and location, related positions,
# whether the HIA expansion stage alone must already reject the edit.
EDITS = {
    "wrong_header": ("inc", "hia-asm.v2", "hia-asm.v1",
                     "ASSEMBLY", 3, 1, "source_line", [], False),
    "untyped": ("inc", "one:u8 =", "one =",
                "ASSEMBLY", 4, 1, "source_line", [], True),
    "plus": ("inc", "const 1", "const +1",
             "ASSEMBLY", 4, 1, "source_line", [], True),
    "leading_zero": ("inc", "const 1", "const 01",
                     "ASSEMBLY", 4, 1, "source_line", [], True),
    "range": ("inc", "const 1", "const 256",
              "TYPE", 4, 3, "instruction", [], False),
    "spelling": ("inc", "wrap(x,one)", "wrap(x,ones)",
                 "SSA", 5, 3, "instruction", [(2, 8)], False),
    "not_entry": ("dec_sat", "keep(unchanged:u8)", "keep(*)",
                  "ASSEMBLY", 7, 1, "source_line", [], True),
    "duplicate": ("dec_sat", "lower(positive:u8)", "lower(unchanged:u8)",
                  "SSA", 9, 13, "value_definition", [(7, 12)], False),
    "bad_target": ("dec_sat", "lower(x)", "lower()",
                   "CFG", 6, 3, "terminator", [], False),
    "no_end": ("inc", "end\n", "",
               "ASSEMBLY", 7, None, None, [], True),
    "call": ("double_plus_one", "call twice(x)", "call double(x)",
             "CALL", 10, 3, "instruction", [(8, 20)], False),
    "call_type": ("double_plus_one", "doubled:u8", "doubled:u32",
                  "TYPE", 10, 3, "instruction", [(8, 20)], False),
}


def need(ok, what):
    if not ok:
        raise ValueError(what)


def digest(data):
    return sha256(data).hexdigest()


def read_pinned(path, expected):
    raw = path.read_bytes()
    need(digest(raw) == expected, f"Unexpected lesson or frontend bytes in {path.name}")
    return raw


def diagnose(raw, name):
    row = diagnose_assembly(raw, source_name=name, include_source_map=True)
    need(row["source_sha256"] == digest(raw) and row["source_bytes"] == len(raw), name)
    for flag in ("deployment_authority", "safety_certificate", "native_artifact_created"):
        need(row[flag] is False, flag)
    return row


def expand(frontend, raw):
    # The repository's own HIA f0(readbuf, mutbuf, mutbuf) runs in the
    # bounded VM. These are private VM APIs, tied to BASE.
    machine = _Machine(frontend, 2_000_000, 1 << 20, None, 128)
    buffers = [bytearray(raw), bytearray(4096), bytearray(128)]
    args = [_View(_Owner(-i - 1, buf), i != 0) for i, buf in enumerate(buffers)]
    n, = machine.invoke(machine.functions["f0"], args)
    stats = machine.resources()
    need(stats.pop("loans_started") == stats.pop("loans_ended") and not any(stats.values()),
         "unexpected frontend VM resource counters")
    need(buffers[0] == raw, "input modified")
    if n == 0xFFFFFFFF:
        return None
    need(0 < n <= len(buffers[1]), f"unexpected frontend status {n}")
    return bytes(buffers[1][:n])


def check_mistake(label, sources, frontend):
    lesson, old, new, code, line, col, kind, related, rejects = EDITS[label]
    name = lesson + ".v2.hepta"
    original = sources[name]
    need(original.count(old.encode()) == 1, label)
    bad = original.replace(old.encode(), new.encode(), 1)
    result = diagnose(bad, name)
    need(not result["accepted"], label)
    error = result["diagnostic"]
    span = error.get("span")
    positions = [(s["line"], s["column"]) for s in error.get("related", [])]
    phase = "syntax" if code == "ASSEMBLY" else "core_verification"
    observed = (error["code"], error["phase"], error["line"], error.get("column"),
                span and span["kind"], positions)
    need(observed == ("E_HIA_" + code, phase, line, col, kind, related), (label, observed))
    need(error["source_name"] == name and error["source_sha256"] == digest(bad), label)
    if span is not None:
        start, end = span["byte_start"], span["byte_end"]
        need(0 <= start < end <= len(bad), label)
        piece = bad[start:end].decode()
        need(piece == bad.decode().splitlines()[line - 1][col - 1:span["end_column"] - 1],
             (label, piece))
    expanded = expand(frontend, bad)
    need((expanded is None) == rejects, label)
    if expanded is not None:
        again = diagnose(expanded, name)
        need(not again["accepted"] and again["diagnostic"]["code"] == error["code"], label)
    # A non-ASCII comment on the preceding line shifts byte offsets by
    # its UTF-8 size. Exercise both span and source mapping after a shift.
    if label == "duplicate":
        prefix = "# 注释\r\n".encode()
        shifted = diagnose(prefix + bad, name)["diagnostic"]
        other = shifted["span"]
        need(shifted["code"] == error["code"] and shifted["line"] == line + 1
             and shifted["column"] == col
             and other["byte_start"] == start + len(prefix)
             and other["byte_end"] == end + len(prefix), label)
    # Repair only this known edit on this exact buffer. Never trust a
    # diagnostic span as an unconditional replacement instruction.
    pos = original.index(old.encode())
    repaired = bad[:pos] + old.encode() + bad[pos + len(new.encode()):]
    need(repaired == original and diagnose(repaired, name)["accepted"], label)
    detail = {"source": bad.decode(), "diagnosis": result, "restored_source": repaired.decode(),
              "restored_sha256": digest(repaired)}
    return {"code": error["code"], "phase": phase, "line": line, "column": col,
            "span_kind": kind, "related": positions, "hia_expansion_rejected": rejects,
            "repaired_sha256": digest(repaired)}, detail


def native_values(lesson, image, core):
    need(sys.platform == "linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    need(digest(image.object_bytes) == OBJECTS[lesson] and image.exports == (lesson,), lesson)
    with tempfile.TemporaryDirectory(prefix="hia-v2-") as temp:
        output = Path(temp) / "fixed.so"
        compile_program_machine(image, program=core, output=output, timeout_seconds=30)
        lib = ctypes.CDLL(str(output))
        call = getattr(lib, lesson)
        call.argtypes = [ctypes.c_uint8]
        call.restype = ctypes.c_uint8
        return bytes(call(x) for x in range(256))


def lesson_report(lesson, sources, frontend, native, x):
    v1, v2 = (sources[f"{lesson}.{v}.hepta"] for v in ("v1", "v2"))
    ref = assemble_program(v1)
    raw_forms = {
        "v1": v1, "v2": v2, "crlf": v2.replace(b"\n", b"\r\n"),
        "tab": v2.replace(b"  ", b"\t"), "no_final_lf": v2[:-1],
        "utf8_comment": "# 注释\n".encode() + v2,
    }
    for tag, raw in raw_forms.items():
        expanded = expand(frontend, raw)
        need(expanded and expanded.startswith(b"hia-asm.v1 "), tag)
        if tag == "v1":
            need(expanded == v1, "v1 must pass through unchanged")
        for candidate in (raw, expanded):
            need(assemble_program(candidate).canonical_bytes == ref.canonical_bytes, tag)

    migration = canonicalize_assembly(v2, include_provenance=True)
    provenance = migration["normalization_provenance"]
    need(provenance["complete"] and not provenance["mapping_grants_admission"], lesson)
    need(migration["source"].encode() == v1 and migration["canonical_core_bytes_equal"]
         and not migration["implicit_core_version_upgrade"], lesson)

    expected = bytes(ORACLE[lesson](i) for i in range(256))
    objects = []
    for version, raw in (("v1", v1), ("v2", v2)):
        name = f"{lesson}.{version}.hepta"
        info = diagnose(raw, name)
        need(info["accepted"] and info["core_sha256"] == ref.sha256, name)
        mapping = info["source_map"]
        need(not mapping["mapping_grants_admission"], name)
        if version == "v2":
            nodes = {node["path"]: node for node in mapping["nodes"]}
            stars = [n for n in nodes.values() if n["kind"] == "expanded_value_definition"]
            need(len(stars) == raw.count(b"(*)"), name)
            for n in stars:
                need(raw[n["byte_start"]:n["byte_end"]] == b"*", name)
                need(nodes[n["origin_path"]]["value"] == n["value"], name)
        core = assemble_program(raw)
        values = bytes(execute_program(core, lesson, [i])["result"] for i in range(256))
        need(values == expected, f"{name} VM")
        image = emit_program_machine(core)
        need(image.exports == (lesson,) and digest(image.object_bytes) == OBJECTS[lesson], name)
        objects.append(image.object_bytes)
    need(objects[0] == objects[1], lesson)
    if native:
        need(native_values(lesson, image, core) == expected, f"{lesson} native")
    return {"core_sha256": ref.sha256, "elf_sha256": digest(objects[0]),
            "text_bytes": len(image.text_bytes), "elf_bytes": len(objects[0]),
            "forms": list(raw_forms), "origin_count": len(stars),
            "output_sha256": digest(expected), "vm_calls": 512,
            "native_calls": 256 if native else 0, "x": x, "result": values[x]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--x", type=int, default=255, help="display one input in 0..255")
    parser.add_argument("--brief", action="store_true", help="print only the three arithmetic results")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--native", action="store_true", help="link the three pinned ELF objects and run")
    group.add_argument("--mistake", choices=EDITS, help="show one real diagnostic and restoration")
    args = parser.parse_args()
    if args.mistake and args.brief:
        parser.error("--brief is for arithmetic runs")
    if not 0 <= args.x < 256:
        parser.error("--x must be in 0..255")
    need(not any(k.startswith("HEPTA_HIA_") for k in os.environ),
         "Use a clean environment without HEPTA_HIA_* overrides")
    sources = {name: read_pinned(HERE / name, pin) for name, pin in SOURCES.items()}
    frontend = assemble_program(read_pinned(FRONTEND, FRONTEND_SHA))
    if args.mistake:
        _, report = check_mistake(args.mistake, sources, frontend)
    else:
        report = {
            "reference_commit": BASE, "source_sha256": SOURCES, "frontend_sha256": FRONTEND_SHA,
            "lessons": {k: lesson_report(k, sources, frontend, args.native, args.x) for k in ORACLE},
            "mistakes": {k: check_mistake(k, sources, frontend)[0] for k in EDITS},
        }
    if args.brief:
        report = {"x": args.x, "native": args.native,
                  "results": {k: row["result"] for k, row in report["lessons"].items()}}
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
