"""Drive both HIA pair encoders from B3's HIA assembly parser.

Use only the fixed pair fixtures and a trusted, matching cold report. The
host independently checks the Core, descriptor and emitted bytes. No fallback.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import struct
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "arm64"), str(HERE.parents[1])]

import cold_native as cold
import native12 as arm
import cold_elf as elf
from selector import native_selector as select
from cold_native import digest, require
from hepta.hia_pair8 import Pair8Rejected
from hepta.hia_program import HIAProgramRejected, verify_program

FRONT, SOURCE_SHA, IMAGE_SHA = select.FRONT, select.FRONT_SOURCE, select.FRONT_IMAGE
SYNTAX = 0xffffffff
BUDGET = 0xfffffffe


def response(child, source, capacity, workspace):
    """Ignore the observation clock. Preserve the exact requested byte extents."""
    raw = child.stdout
    start = 24 + len(source)
    require(child.returncode == 0 and child.stderr == b"" and raw[:8] == b"HIAOBR02"
            and len(raw) == start + capacity + workspace and raw[24:start] == source,
            "observer frame differs")
    size, = struct.unpack_from("<Q", raw, 8)
    if size in (SYNTAX, BUDGET):
        # The parser may have already written a prefix. Never publish it.
        return size, None
    require(0 < size <= capacity and raw[start + size:start + capacity] == b"\xa5" * (capacity - size),
            "unexpected output extent")
    return size, raw[start:start + size]


def parse(work, image, observer, source, capacity=8192):
    cold._pin(image, IMAGE_SHA, 303074, "assembly frontend image")
    cold._pin(observer, cold.OBSERVER_SHA, 1107, "observer")
    require(type(source) is bytes and 0 < len(source) < 1024 and capacity in (64, 8192), "outside fixture")
    request = cold.frame(image, source, capacity, 65536, 0)
    return response(cold.execute(observer, request, cwd=work), source, capacity, 65536)


def spellings(base, request):
    relation, reverse = request
    source = base.replace(b"compare.lt", b"compare." + cold.RELATIONS[relation].encode())
    if reverse:
        source = source.replace(b"select(lt,x,y)", b"select(lt,y,x)")
    return {"v2": source,
            "v1": source.replace(b"hia-asm.v2", b"hia-asm.v1")
                        .replace(b"block start(*)", b"block start(x:u32,y:u32)"),
            "v2_comments_crlf": source.replace(b"block start(*)", b"block start(*) # pair")
                                      .replace(b"\n", b"\r\n")}


def admit(work, selector, wire, source, expected, request):
    core, symbol, detected = select.select_checked(work, selector, wire, source)
    require(symbol == "calculate" and detected == request and core.sha256 == expected["core_sha256"]
            and core.input_sha256 == expected["input_sha256"], "unexpected pair subject")
    return core, detected


def controls(work, frontend, observer, base, selector):
    def check(source, capacity=8192):
        return parse(work, frontend, observer, source, capacity)

    for malformed in (base.replace(b"start(*)", b"start(!)"), base[:-5]):
        require(check(malformed) == (SYNTAX, None), "missing syntax refusal")
    require(check(base, 64) == (BUDGET, None), "missing capacity refusal")
    _, bad_type = check(base.replace(b"lt:bool", b"lt:u32"))
    require(bad_type is not None, "type control did not reach Core")
    select._execute(work, selector, bad_type, refused=True)
    try:
        verify_program(bad_type)
    except HIAProgramRejected as exc:
        require(exc.code == "E_HIA_TYPE", "unexpected type refusal")
    else:
        raise ValueError("invalid type passed Core")
    _, wrong_term = check(base.replace(b"ret(result)", b"ret(y)"))
    require(wrong_term is not None, "shape control did not reach Core")
    select._execute(work, selector, wrong_term, refused=True)
    core = verify_program(wrong_term)
    try:
        cold.request_for(core)
    except Pair8Rejected:
        return {"syntax": 2, "capacity": 1, "type": 1, "valid_core_wrong_shape": 1}
    raise ValueError("unrelated return accepted")


def run(path, expected):
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    cold._standalone()
    sources, captures, compiler, observer, files = cold._capture(path, expected)
    prior, arm_source, reference, more = arm._fixtures()
    frontend_source = cold._read(cold.ROOT / FRONT, cold.LIMIT)
    require(digest(frontend_source.raw) == sources[FRONT] == SOURCE_SHA, "frontend support pin differs")
    script = cold._read(Path(__file__), cold.LIMIT)
    table = cold.literals(files[cold.MODEL])
    writer = cold._read(elf.WRITER_SOURCE, cold.LIMIT)
    selector_source = cold._read(HERE / "selector" / "pair_selector.hepta", cold.LIMIT)
    require(cold.assemble_program(writer.raw).sha256 == elf.CORE_SHA
            and cold.assemble_program(selector_source.raw).sha256 == select.SELECTOR_CORE,
            "wrong writer or selector Core")
    drivers = [cold._read(Path(m.__file__), cold.LIMIT) for m in (elf, select)]
    checker = cold._checker_source_identity()
    replay = {row["request"]: row for row in cold._decode(files[cold.REPLAY])["bodies"]}
    rows, proofs, linker, solver = {}, {}, None, None
    with TemporaryDirectory(prefix="hia-native-front-") as directory:
        work = Path(directory)

        def twice(build, source):
            image = build(work, compiler, observer, source, 0)
            require(image == build(work, compiler, observer, source, 90), "compiler workspace dependence")
            return image

        frontend = select.build(work, compiler, observer, frontend_source.raw, frontend=True)
        selector = select.build(work, compiler, observer, selector_source.raw)
        writer_image = twice(elf._build, writer.raw)
        x64 = twice(cold._build, files[cold.ENCODER])
        a64 = twice(arm._build, arm_source)
        base = files[cold.BASE]
        negative = controls(work, frontend, observer, base, selector)
        for request in arm.REQUESTS:
            key = request.hex()
            previous = prior["subjects"][key]["x64"]
            variants, first_object = {}, None
            for variant, source in spellings(base, request).items():
                if variant == "v2":
                    require(digest(source) == previous["source_sha256"], "benchmark source differs")
                _, wire = parse(work, frontend, observer, source)
                require(wire is not None, "unexpected frontend refusal")
                core, derived = admit(work, selector, wire, source, previous, request)
                x = cold._encode(work, x64, derived, table)
                a = arm._emit(work, a64, derived, reference, prior)
                require(x.hex() == previous["body"] and digest(x) == previous["text_sha256"],
                        "x86 instruction identity differs")
                obj = elf._emit(work, writer_image, x, table)
                require(digest(obj) == previous["object_sha256"], "unreviewed ELF object")
                if first_object is None:
                    first_object = obj
                    target = work / key
                    target.mkdir()
                    result, ld, z3 = elf._prove(target, core, x, obj, replay[key], checker)
                    require((linker is None or linker == ld) and (solver is None or solver == z3),
                            "tool drift during replay")
                    linker, solver = ld, z3
                    proofs[key] = result
                else:
                    require(first_object == obj, "equivalent spelling changed object bytes")
                variants[variant] = {"assembly_sha256": digest(source), "wire_sha256": digest(wire),
                                     "core_sha256": core.sha256, "x64": x.hex(), "arm64": a.hex()}
            require(len({v["assembly_sha256"] for v in variants.values()}) == 3
                    and len({v["wire_sha256"] for v in variants.values()}) == 1,
                    "syntax forms do not produce a unique wire")
            rows[key] = variants
    cold._standalone()
    require(set(rows) == arm.KEYS and len(rows) == 12 and set(proofs) == set(rows)
            and cold.current_sources() == sources and cold._checker_source_identity() == checker
            and all(cold._read(x.path, len(x.raw)) == x for x in [*captures, *more, *drivers, script, frontend_source, writer, selector_source]),
            "incomplete inventory or changed inputs")
    return {"schema": "hia.pair.native-front.v1", "status": "PASS", "cold_sha256": expected,
            "source_manifest_sha256": cold._json_sha(sources), "compiler_sha256": cold.COMPILER_SHA,
            "observer_sha256": cold.OBSERVER_SHA, "compiler_workspace_fills": [0, 90],
            "script_sha256": digest(script.raw), "x64_driver_sha256": digest(captures[-1].raw),
            "arm64_driver_sha256": digest(more[-1].raw), "matrix_sha256": arm.MATRIX_SHA,
            "parser_source_sha256": SOURCE_SHA, "parser_image_sha256": IMAGE_SHA,
            "x64_encoder_sha256": cold.ENCODER_SHA, "a64_encoder_sha256": arm.ELF_SHA,
            "host": "Linux x86-64", "parser": "native HIA assembly_core_frontend",
            "descriptor": "native HIA selector", "hosted_core_and_descriptor_checks": True,
            "selector_sha256": select.SELECTOR_IMAGE, "selector_source_sha256": select.SELECTOR_SOURCE,
            "writer_sha256": elf.WRITER_SHA, "writer_source_sha256": elf.SOURCE_SHA,
            "drivers": {x.path.name: digest(x.raw) for x in drivers}, "hosted_parser_cross_check": True,
            "x64_object_writer": "native HIA", "linker_sha256": linker, "solver": solver, "proofs": proofs,
            "checker": checker, "obligations": list(cold.ARTIFACT_OBLIGATIONS),
            "accepted_assemblies": sum(len(v) for v in rows.values()), "controls": negative, "rows": rows,
            "x64_linked_images": len(proofs), "a64_linked_images": 0, "leaf_executions": 0, "deployment_authority": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cold", required=True, type=Path)
    parser.add_argument("--cold-sha256", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.cold, args.cold_sha256), sort_keys=True, indent=2))
