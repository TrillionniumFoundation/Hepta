#!/usr/bin/env python3
"""Check a private, single-process scalar command against four ARM64 target requests."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hepta import hia_ios_arm64_scalar as ios
from hepta import hia_android_arm64_scalar as android
from hepta import hia_arm64_scalar as macos
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_arm64_object_format import Arm64ObjectUnsupported, _elf, bind_standalone_arm64_scalar_object
from hepta.hia_arm64_object_validation import validate_arm64_scalar_object
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_program import verify_program
from tests.test_hia_arm64_scalar import scalar_document
from tools.qualify_hia_macos_arm64_scalar import canonical, fixtures

LINUX = "aarch64-unknown-linux-gnu"
TAGS = {LINUX: b"linux64\n", android.TARGET: b"android\n", macos.TARGET: b"macos13\n",
        ios.TARGET: b"ios16.0\n"}
EMITTERS = {android.TARGET: android.emit_android_arm64_scalar_object,
            macos.TARGET: macos.emit_macos_arm64_scalar_object,
            ios.TARGET: ios.emit_ios_arm64_scalar_object}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def check_build(work):
    for ledger in ("inputs", "sources", "products"):
        for line in (HERE / (ledger + ".sha256")).read_text().splitlines():
            expected, name = line.split("  ")
            path = work / name
            require(path.is_file() and not path.is_symlink(), name)
            require(digest(path.read_bytes()) == expected, name)
    require((work / "command").read_bytes() == (work / "replay").read_bytes(), "compiler agreement")


def invoke(work, request, expected=0):
    result = subprocess.run([work / "command"], input=request, capture_output=True,
                            env={"PATH": "", "LC_ALL": "C"}, timeout=10)
    require(result.returncode == expected and not result.stderr,
            (digest(request), result.returncode, expected))
    require(bool(result.stdout) == (expected == 0), "unexpected object presence")
    return result.stdout


def bind(obj, name, target):
    if target == LINUX:
        # Reuse the closed ELF layout reader without enrolling a new checker target.
        return _elf(obj, name)[0]
    return bind_standalone_arm64_scalar_object(obj, name, target).text


def positive(work, document, checked):
    source = canonical(document)
    objects = {target: invoke(work, tag + source) for target, tag in TAGS.items()}
    program = verify_program(source)
    name = document["functions"][0]["name"]
    text = {target: bind(obj, name, target) for target, obj in objects.items()}
    require(len(set(text.values())) == 1, (name, "same A64 body"))
    require(objects[LINUX] == objects[android.TARGET], "same generic AAPCS64 leaf object")
    require(len(set(objects.values())) == 3, "three object layouts")
    for target, emit in EMITTERS.items():
        hosted = emit(program)
        obj = objects[target]
        require(obj == hosted.object_bytes, (target, name, "hosted object mismatch"))
        if checked:
            report = validate_arm64_scalar_object(source, obj, target=target)
            require(report["ok"] and report["status"] == "smt_validated_not_executed", report.get("error"))
            require(report["object_binding"]["object_sha256"] == digest(obj), "object digest")
            require(report["object_binding"]["target"] == target, "target")
            require([item["result"] for item in report["obligations"]] == ["sat"] + ["unsat"] * 4,
                    "unexpected solver results")
    # Reference only the Linux leaf ABI. The general direct backend uses a different frame.
    body = text[LINUX]
    reference = write_elf_object(body, [{"name": name, "offset": 0, "size": len(body), "global": True}], [])
    require(reference == objects[LINUX], "Linux scalar ELF layout")
    return {"name": name, "source_sha256": digest(source), "text_sha256": digest(body),
            "objects": {target: digest(obj) for target, obj in objects.items()}}


def refusals():
    yield "incomplete JSON", b"{", 2
    yield "missing Core", b"{}", 3
    yield "overlong name", canonical(scalar_document(name="n" * 129)), 3
    yield "seven parameters", canonical(scalar_document(count=7)), 3
    yield "65 operations", canonical(scalar_document(operations=65)), 3
    for name in ("main", "start", "_start", "_init", "_fini", "__", "__public"):
        yield "reserved " + name, canonical(scalar_document(name=name)), 3
    source = canonical(scalar_document())
    for label, old, new in (
        ("u8 overflow", b'"value":255', b'"value":256'),
        ("v7", b"program.v8", b"program.v7"),
        ("v9", b"program.v8", b"program.v9"),
        ("checked arithmetic", b"int.mul.wrap", b"int.mul.checked"),
        ("bitwise operation", b"int.add.wrap", b"bit.or"),
        ("effects", b'"effects":[]', b'"effects":["read"]'),
        ("unknown input", b'"args":["v0"', b'"args":["missing"'),
    ):
        require(old in source, label)
        yield label, source.replace(old, new), 3


def controls(work, source):
    rejected = []
    for label, data, status in refusals():
        for tag in TAGS.values():
            invoke(work, tag + data, status)
        rejected.append([label, status])
    malformed = [b"", source, b"ios16.0\n", b"ios16.0" + source, b"unknown\n" + source,
                 b"android " + source, b"macos14\n" + source, b"ios17.0\n" + source,
                 b"iOS16.0\n" + source, b"simulator\n" + source, b"linux32\n" + source]
    for request in malformed:
        invoke(work, request, 3)
    cross_rejections = 0
    name = json.loads(source)["functions"][0]["name"]
    for target, tag in TAGS.items():
        obj = invoke(work, tag + source)
        require((work / (tag.decode().strip() + ".o")).read_bytes() == obj, "shell sample")
        for other in TAGS:
            same = target == other or {target, other} == {LINUX, android.TARGET}
            try:
                bind(obj, name, other)
            except Arm64ObjectUnsupported:
                require(not same, (target, other, "valid object rejected"))
                cross_rejections += 1
            else:
                require(same, (target, other, "wrong object accepted"))
    require(cross_rejections == 10, "cross-target refusals")
    return {"refusals_per_target": rejected, "invalid_headers_or_empty_requests": len(malformed),
            "process_rejections_without_output": len(rejected) * len(TAGS) + len(malformed),
            "incompatible_object_bindings_refused": cross_rejections}


def audit(work):
    import z3
    check_build(work)
    merged = (work / "merged.hepta").read_bytes()
    program = assemble_program(merged)
    documents = [row["document"] for row in fixtures()]
    require(len(documents) == 11, "portable corpus")
    require(canonical(documents[0]) == (work / "portable.json").read_bytes(), "shell fixture")
    negatives = controls(work, canonical(documents[0]))
    documents.extend((scalar_document(name="_"), scalar_document(name="_start2"),
                      scalar_document(count=6, operations=64, name="n" * 128)))
    objects = [positive(work, doc, True) for doc in documents]
    grid = []
    for typ, count, operations in product(("u8", "u32", "u64"), range(7), (1, 6, 64)):
        name = f"arm_{typ}_{count}_{operations}"
        doc = scalar_document(typ, count=count, operations=operations, name=name)
        grid.append(positive(work, doc, False))
    check_build(work)
    count = len(objects) + len(grid)
    return {"schema": "hepta.hia.experiment.arm64-scalar-command.v1",
            "host": "x86_64-linux", "device_execution": False, "sdk_link": False,
            "installed_route": False, "assumes_trusted_seed": True,
            "wire_tags": {target: tag.decode() for target, tag in TAGS.items()},
            "functions": merged.count(b"\nfn "), "blocks": merged.count(b"\nblock "),
            "merged_core_sha256": program.sha256, "command_sha256": digest((work / "command").read_bytes()),
            "documents": count, "successful_requests": count * len(TAGS),
            "hosted_scalar_object_matches": count * len(EMITTERS), "linux_elf_layout_matches": count,
            "linux_android_object_identity": True, "objects": objects,
            "additional_grid_documents": len(grid), "grid_records_sha256": digest(canonical(grid)),
            "z3_version": z3.get_version_string(), "smt_targets": list(EMITTERS),
            "smt_objects": len(objects) * len(EMITTERS),
            "smt_obligations": 5 * len(objects) * len(EMITTERS), **negatives}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: audit.py BUILD_DIRECTORY")
    print(json.dumps(audit(Path(sys.argv[1]).resolve(strict=True)), indent=2, sort_keys=True))
