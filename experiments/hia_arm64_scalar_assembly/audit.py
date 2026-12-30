#!/usr/bin/env python3
"""Exercise the native HIA text pipeline and compare with the retained Core corpus."""
from itertools import product
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from experiments.hia_arm64_scalar_command.audit import (
    TAGS, bind, canonical, check_build, digest, fixtures, invoke, require, scalar_document,
)
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program


def check(work):
    check_build(work)
    for name in ("inputs", "frontend", "commands", "frames"):
        for line in (HERE / (name + ".sha256")).read_text().splitlines():
            expected, file = line.split("  ")
            path = work / file
            require(path.is_file() and not path.is_symlink() and digest(path.read_bytes()) == expected, file)


def front(work, request, status=0):
    result = subprocess.run([work / "assembly"], input=request, capture_output=True,
                            env={"PATH": "", "LC_ALL": "C"}, timeout=20)
    require(result.returncode == status and not result.stderr, (digest(request), result.returncode))
    require(bool(result.stdout) == (status == 0), "unexpected frontend bytes")
    return result.stdout


def assemble(work, tag, source, valid=True):
    result = subprocess.run(["/bin/bash", HERE / "assemble.sh", work, tag.decode().removesuffix("\n")],
                            input=source, capture_output=True, timeout=45, env={"LC_ALL": "C"})
    require((result.returncode == 0 if valid else result.returncode in (2, 3)) and not result.stderr,
            (digest(source), tag, result.returncode, result.stderr[:120]))
    require(bool(result.stdout) == valid, "unexpected object presence")
    return result.stdout


def spellings(document):
    # Fixture authoring only. The shell entry accepts real text, never a hosted translation.
    v1 = render_assembly(verify_program(canonical(document)))
    v2 = v1.replace("hia-asm.v1", "hia-asm.v2")
    v2 = re.sub(r"block entry\([^)]*\)", "block entry(*)", v2)
    v2 = re.sub(r'const\(\) \{"value":([0-9]+)\}', r'const \1', v2)
    return v1.encode(), v2.encode()


def positive(work, document, texts=None):
    raw = canonical(document)
    checked = verify_program(raw)
    name = document["functions"][0]["name"]
    v1, v2 = texts or spellings(document)
    for source in (v1, v2):
        require(assemble_program(source).canonical_bytes == checked.canonical_bytes, name)
    objects = {}
    frames = set()
    bodies = set()
    for target, tag in TAGS.items():
        first = assemble(work, tag, v1)
        second = assemble(work, tag, v2)
        require(first == second == invoke(work, tag + raw), (name, target, "object mismatch"))
        frame = front(work, tag + v1)
        require(frame.startswith(tag) and frame == front(work, tag + v2), (name, target, "frame"))
        frames.add(frame[8:])
        bodies.add(bind(first, name, target))
        objects[target] = digest(first)
    require(len(frames) == 1 and len(bodies) == 1, (name, "different Core or body"))
    native = frames.pop()
    require(verify_program(native).canonical_bytes == checked.canonical_bytes, (name, "native Core"))
    row = {"name": name, "source_sha256": digest(raw), "text_sha256": digest(bodies.pop()),
           "objects": objects}
    evidence = {"name": name, "v1": digest(v1), "v2": digest(v2), "native_core": digest(native)}
    return row, evidence


def controls(work, v1, v2):
    cases = [
        ("empty", b"", 3),
        ("invalid UTF-8", b"# \xff\n" + v2, 2),
        ("BOM", b"\xef\xbb\xbf" + v1, 2),
        ("incomplete function", v1[:-4], 2),
        ("Core instead of text", (work / "portable.json").read_bytes(), 2),
        ("v2 conveniences in v1", v2.replace(b"hia-asm.v2", b"hia-asm.v1"), 2),
        ("leading zero", v2.replace(b"const 255", b"const 0255"), 2),
        ("unsupported Core", v1.replace(b"program.v8", b"program.v9"), 0),
        ("u8 overflow", v2.replace(b"const 255", b"const 256"), 0),
        ("type mismatch", v1.replace(b"added:u8", b"added:u64"), 0),
        ("missing SSA name", v2.replace(b"ret(added)", b"ret(unknown)"), 0),
        ("unsupported opcode", v1.replace(b"int.add.wrap", b"bit.or"), 0),
        ("reserved export", v1.replace(b"hia_portable_u8_added", b"main"), 0),
        ("duplicate function", v1 + v1.split(b"\n", 1)[1], 0),
        ("seven parameters", spellings(scalar_document(count=7))[0], 0),
        ("65 operations", spellings(scalar_document(operations=65))[1], 0),
    ]
    for label, source, status in cases:
        require(source not in (v1, v2), label)
        for tag in TAGS.values():
            frame = front(work, tag + source, status)
            if status == 0:
                invoke(work, frame, 3)
            assemble(work, tag, source, False)
    invalid = (b"unknown\n", b"macos14\n", b"ios17.0\n", b"linux32\n", b"android ")
    for tag in invalid:
        front(work, tag + v1, 3)
        assemble(work, tag, v1, False)
    return {"frontend_refusals_per_target": [label for label, _, rc in cases if rc],
            "backend_refusals_per_target": [label for label, _, rc in cases if not rc],
            "invalid_targets": len(invalid), "no_object": len(cases) * len(TAGS) + len(invalid)}


def audit(work):
    check(work)
    frontend = assemble_program((work / "frontend.hepta").read_bytes())
    first = tuple((HERE / f"portable-v{v}.hepta").read_bytes() for v in (1, 2))
    negatives = controls(work, *first)
    expected = json.loads((HERE.parent / "hia_arm64_scalar_command/result.json").read_bytes())
    documents = [row["document"] for row in fixtures()]
    require(len(documents) == 11, "portable fixtures")
    documents.extend((scalar_document(name="_"), scalar_document(name="_start2"),
                      scalar_document(count=6, operations=64, name="n" * 128)))
    records, evidence = [], []
    for i, document in enumerate(documents):
        row, proof = positive(work, document, first if i == 0 else None)
        records.append(row)
        evidence.append(proof)
    require(records == expected["objects"], "14 retained reference records")
    grid = []
    for typ, count, operations in product(("u8", "u32", "u64"), range(7), (1, 6, 64)):
        doc = scalar_document(typ, count=count, operations=operations, name=f"arm_{typ}_{count}_{operations}")
        row, proof = positive(work, doc)
        grid.append(row)
        evidence.append(proof)
    require(digest(canonical(grid)) == expected["grid_records_sha256"], "retained grid")
    check(work)
    return {"schema": "hepta.hia.experiment.arm64-scalar-assembly.v1",
            "host": "x86_64-linux", "targets": list(TAGS), "device_execution": False,
            "installed_route": False, "sdk_link": False, "assumes_trusted_seed": True,
            "frontend_core_sha256": frontend.sha256, "frontend_sha256": digest((work / "assembly").read_bytes()),
            "backend_sha256": digest((work / "command").read_bytes()),
            "documents": len(evidence), "text_sources": 2 * len(evidence),
            "text_to_object_matches": 2 * len(evidence) * len(TAGS),
            "all_text_and_core_records_sha256": digest(canonical(evidence)),
            "first": evidence[0], "grid_records_sha256": digest(canonical(grid)), **negatives}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: audit.py BUILD_DIRECTORY")
    print(json.dumps(audit(Path(sys.argv[1]).resolve(strict=True)), indent=2, sort_keys=True))
