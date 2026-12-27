"""Build a fixed HIA pair8 encoder and ET_REL writer with a qualified B3.

Trusted Linux x86-64 checkout. The generated scalar leaf is never loaded.
"""
import argparse
import json
from pathlib import Path
import platform
import shutil
import struct
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import cold_native as n
from hepta.hia_program_native import _read_artifact, _run_logged
from hepta.native_tool_identity import digest_executable
from tools.qualify_hia_pair8_matrix import digest, require

WRITER_SOURCE = HERE / "elf_calculate8.hepta"
SOURCE_SHA = "d0477c382149604b40984d7603ffae7fa0320b2885bc39c0172197afeda0f4f1"
CORE_SHA = "8b245d2263a4e82cb28df50c92e4acf307a762168dd02ef0cb2f26263f7e47ba"
WRITER_SHA = "45cae61371f4b3ffd422cd3e416989d9b3ac1455a803fc957472b30ad76d7341"
WRITER_SIZE = 9187
OBJECT_SIZE = 664


def _image(child, source):
    raw = child.stdout
    start = 24 + len(source)
    require(child.returncode == 0 and child.stderr == b"" and raw[:8] == b"HIAOBR02"
            and len(raw) == start + 2 * n.LIMIT and raw[24:start] == source,
            "writer compiler observation differs")
    size, = struct.unpack_from("<Q", raw, 8)
    require(size == WRITER_SIZE and raw[start + size:start + n.LIMIT] == b"\xa5" * (n.LIMIT - size),
            "writer output extent or sentinel differs")
    image = raw[start:start + size]
    n._pin(image, WRITER_SHA, WRITER_SIZE, "writer ELF")
    n.inspect_executable(image)
    return image


def _build(work, compiler, observer, source, fill):
    n._pin(compiler, n.COMPILER_SHA, 628108, "B3")
    n._pin(observer, n.OBSERVER_SHA, 1107, "observer")
    n._pin(source, SOURCE_SHA, 14129, "writer source")
    require(type(fill) is int and fill in (0, 90), "unexpected workspace fill")
    request = n.frame(compiler, source, n.LIMIT, n.LIMIT, fill)
    return _image(n.execute(observer, request, cwd=work), source)


def _controls(table):
    first = table[0, 0]
    bad = [b"", first[:1], first[:-1], first + b"\0", bytes(8), b"\xff" * 8]
    for pos in range(8):
        bad.append(first[:pos] + bytes([first[pos] ^ 128]) + first[pos + 1:])
    # The MOV and CMOV register choices each exist separately but cannot be mixed.
    bad.extend([first[:1] + b"\xf8" + first[2:], first[:6] + b"\xc6" + first[7:]])
    require(len(set(bad)) == 16 and not set(bad).intersection(table.values()), "control inventory")
    return tuple(bad)


def _emit(work, image, code, table):
    n._pin(image, WRITER_SHA, WRITER_SIZE, "writer ELF")
    valid = code in table.values()
    require(type(code) is bytes and (valid or code in _controls(table)), "unlisted text")
    child = n.execute(image, code, cwd=work)
    if not valid:
        require(child.returncode == 2 and child.stderr == child.stdout == b"", "missing writer refusal")
    else:
        require(child.returncode == 0 and child.stderr == b"" and len(child.stdout) == OBJECT_SIZE
                and child.stdout[64:72] == code, "writer result or text mismatch")
    return child.stdout


def _link_object(work, obj):
    src, dst = work / "pair.o", work / "pair.so"
    with src.open("xb") as stream:
        stream.write(obj)
    linker = Path(shutil.which("ld") or "").resolve(strict=True)
    before = digest_executable(linker)
    cmd = [str(linker), "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
           "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both", str(src), "-o", str(dst)]
    result = _run_logged(cmd, timeout=15, stdout_limit=65536, stderr_limit=65536)
    require(result.returncode == 0 and src.read_bytes() == obj and digest_executable(linker) == before,
            "link failed or linker or input changed")
    return _read_artifact(dst), before


def _prove(work, core, text, obj, previous, checker):
    # Check the prior pinned identity before handing a new object to the linker.
    subject = previous["subject"]
    require(previous["body"] == text.hex() and subject["entry_symbol"] == "calculate"
            and subject["core_sha256"] == core.sha256 and subject["object_sha256"] == digest(obj),
            "unexpected object or source")
    final, linker = _link_object(work, obj)
    require(subject["final_image_sha256"] == digest(final), "unexpected linked bytes")
    bound = n.bind_pair8_artifact(obj, final, "calculate")
    proof = n.validate_safe_core_artifact(core, obj, final, profile_version=3, artifact_layout=n.PAIR8_LAYOUT)
    require(bound["text"] == text and proof["image_binding"] == bound["binding"]
            and proof["subject"] == dict(subject, input_sha256=core.input_sha256,
                                         foreign_buffer_exports=[], artifact_layout=n.PAIR8_LAYOUT)
            and proof["complete"] is proof["ok"] is True and proof["status"] == "smt_validated"
            and proof["profile"] == n.PAIR8_ARTIFACT_PROFILE and proof["source_identity"] == checker
            and proof["checker"]["producer_reemission_used"] is False
            and proof["validation_mode"] == "independent_supplied_bytes"
            and [(x["name"], x["result"]) for x in proof["obligations"]] == list(n.ARTIFACT_OBLIGATIONS),
            "incomplete or mismatched final-image proof")

    # Separate hosted control after the actual HIA object has been linked and proved.
    reference = work / "control"
    reference.mkdir()
    host_obj, _, host_final, host_ld = n._link(reference, "calculate", text)
    require(host_obj == obj and host_final == final and host_ld == linker, "hosted control differs")
    return {"subject": proof["subject"], "text": text.hex(),
            "query_sha256": [x["query_sha256"] for x in proof["obligations"]]}, linker, proof["solver"]


def run(path, expected):
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    n._standalone()
    sources, captures, compiler, observer, files = n._capture(path, expected)
    script = n._read(Path(__file__), n.LIMIT)
    writer = n._read(WRITER_SOURCE, n.LIMIT)
    n._pin(writer.raw, SOURCE_SHA, 14129, "writer source")
    require(n.assemble_program(writer.raw).sha256 == CORE_SHA, "writer Core differs")
    table = n.literals(files[n.MODEL])
    fixture = json.loads(files[n.REPLAY])
    require(fixture["encoder_sha256"] == n.ENCODER_SHA and fixture["lean_source_sha256"] == n.PINS[n.MODEL]
            and fixture["status"] == "PASS" and len(fixture["bodies"]) == 12, "encoder record differs")
    replay = {row["request"]: row for row in fixture["bodies"]}
    checker = n._checker_source_identity()
    controls = _controls(table)
    rows, linker, solver = {}, None, None
    with TemporaryDirectory(prefix="hia-pair8-object-") as base:
        work = Path(base)
        encoder = n._build(work, compiler, observer, files[n.ENCODER], 0)
        image = _build(work, compiler, observer, writer.raw, 0)
        require(encoder == n._build(work, compiler, observer, files[n.ENCODER], 90)
                and image == _build(work, compiler, observer, writer.raw, 90), "workspace dependence")
        for code in controls:
            _emit(work, image, code, table)
        for r, d in sorted(table):
            source = files[n.BASE].replace(b"compare.lt", b"compare." + n.RELATIONS[r].encode())
            if d:
                source = source.replace(b"select(lt,x,y)", b"select(lt,y,x)")
            core, name, request = n.request_for(n.assemble_program(source))
            require(name == "calculate" and request == bytes([r, d]), "unexpected Core request")
            text = n._encode(work, encoder, request, table)
            obj = _emit(work, image, text, table)
            directory = work / request.hex()
            directory.mkdir()
            row, ld, z3 = _prove(directory, core, text, obj, replay[request.hex()], checker)
            require((linker is None or ld == linker) and (solver is None or z3 == solver), "tool drift")
            row["assembly_sha256"] = digest(source)
            rows[request.hex()] = row
            linker, solver = ld, z3
    n._standalone()
    require(len(rows) == len(replay) == 12 and n.current_sources() == sources
            and n._checker_source_identity() == checker
            and all(n._read(x.path, len(x.raw)) == x for x in [*captures, writer, script]),
            "incomplete inventory or stale inputs")
    return {"schema": "hia.pair8.cold-elf.v1", "status": "PASS", "cold_sha256": expected,
            "nested_sha256": digest(captures[1].raw), "script_sha256": digest(script.raw),
            "cold_native_script_sha256": digest(captures[-1].raw),
            "source_manifest_sha256": n._json_sha(sources), "compiler_sha256": n.COMPILER_SHA,
            "observer_sha256": n.OBSERVER_SHA, "compiler_workspace_fills": [0, 90],
            "fixture_sha256": n.PINS, "encoder_sha256": n.ENCODER_SHA,
            "writer_source_sha256": SOURCE_SHA, "writer_core_sha256": CORE_SHA, "writer_sha256": WRITER_SHA,
            "writer_bytes": WRITER_SIZE, "object_bytes": OBJECT_SIZE, "linker_sha256": linker,
            "solver": solver, "checker": checker, "obligations": list(n.ARTIFACT_OBLIGATIONS),
            "valid": rows, "writer_refused": [x.hex() for x in controls],
            "hosted_control_pairs": len(rows), "encoder": "native HIA", "object_writer": "native HIA",
            "linker": "GNU ld", "generated_leaf_executions": 0, "published": False, "deployment_authority": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cold", type=Path, required=True)
    parser.add_argument("--cold-sha256", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.cold, args.cold_sha256), sort_keys=True, indent=2))
