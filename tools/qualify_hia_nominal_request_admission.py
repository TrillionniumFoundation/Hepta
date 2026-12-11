"""Positive native controls for the complete nominal header admission."""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import traceback

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_nominal_request_admission as admission
from tools.generate_hia_core_register_bindings import wrappers
from tools.build_hia_sqlite_pager import STATIC_OBJECT_RECORD, _read_static_object_part
from tools.qualify_hia_selfhost import compile_stage

COMPILER = {"bytes": 646696, "sha256": "cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"}
GUARD = bytes.fromhex("ac1357eca25468bd")
CALLEE_VALUES = (0x111, 0x222, 0x333, 0x444, 0x555)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def identity(path):
    s = path.lstat()
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
            s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def image(raw):
    return NativeHiaJsonImage(raw, sha256(raw).hexdigest())


def controls():
    for role in range(10):
        for profile in (0, 1):
            for extent in (0, 1, 17, admission.RAW_LIMIT):
                magic = admission.INPUT_MAGIC if role == 0 else admission.HANDOFF_MAGIC
                wire = struct.pack("<8s7Q", magic, 4300 + role, profile, extent, role, 0, 0, 0)
                yield {"role": role, "profile": profile, "extent": extent}, wire


def pin_control(source):
    text = source.decode("ascii")
    if text.count("fn core_edit_link(") != 1 or "fn f0(" in text:
        raise ValueError("complete link policy entry differs")
    header, body = text.split("\n", 1)
    header = header.rsplit(" ", 1)[0] + " nominal_request_pin_control"
    policy = """def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 8 or length(o) != 0 or length(w) != 32:
        return 0
    return pin_3(w, 0, 15, word_load(s, 0))
"""
    addition = wrappers(header + "\n" + body, policy, "nominal_request_pin_control")
    return (header + "\n" + addition + body).encode("ascii")


def build_header_control(folder, source, owner_image, *, successor):
    """Execute the full original/current predicate between its real boundaries.

    The normal transport read_exact and write_exact functions perform the
    bounded input and result I/O. The control stops before payload allocation.
    Other constructor images are explicit uncalled return stubs.
    """
    folder.mkdir()
    text = source.decode("ascii")
    selected = admission.BRIDGE if successor else admission.HEADER
    if text.count(selected) != 1:
        raise ValueError("complete admission span is absent from control source")
    text = text.replace(selected,
        ".global nominal_header_control_entry\nnominal_header_control_entry:\n"
        + selected + " jmp nominal_header_control_done\n", 1)
    harness = """
.text
.global nominal_header_control_start
.type nominal_header_control_start,@function
nominal_header_control_start:
 sub rsp,8
 lea rsi,[rip+request]
 mov edx,64
 call read_exact
 mov ebx,0x111
 mov ebp,0x222
 mov r12d,0x333
 mov r13d,0x444
 mov r14d,0x555
 mov r15d,0x666
 jmp nominal_header_control_entry
nominal_header_control_done:
 mov QWORD PTR [rip+nominal_header_control_result],1
 mov [rip+nominal_header_control_result+8],rbx
 mov [rip+nominal_header_control_result+16],rbp
 mov [rip+nominal_header_control_result+24],r12
 mov [rip+nominal_header_control_result+32],r13
 mov [rip+nominal_header_control_result+40],r14
 mov [rip+nominal_header_control_result+48],r15
 mov rax,[rip+handoff_role]
 mov [rip+nominal_header_control_result+56],rax
 lea rsi,[rip+request]
 lea rdi,[rip+nominal_header_control_result+64]
 mov ecx,8
 cld
 rep movsq
 mov edi,1
 lea rsi,[rip+nominal_header_control_result]
 mov edx,128
 call write_exact
 xor edi,edi
 jmp exit
.bss
.balign 8
nominal_header_control_result: .skip 128
.section .note.GNU-stack,"",@progbits
"""
    controlled = b".set HIA_NOMINAL_EXTERNAL_OBJECTS,1\n" + text.encode() + harness.encode()
    obj = admission.assemble(folder, "nominal_header_control.S", controlled)
    object_path = folder / "nominal_header_control.S.o"
    undefined = subprocess.check_output(["/usr/bin/nm", "-u", str(object_path)], text=True)
    names = [line.split()[-1] for line in undefined.splitlines() if line.strip()]
    if "core_nominal_owner_start" not in names or not all(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name) for name in names):
        raise ValueError("unexpected ordinary constructor image symbol")
    stubs = [".intel_syntax noprefix\n.text\n"]
    for name in sorted(set(names) - {"core_nominal_owner_start"}):
        stubs.append(".global " + name + "\n" + name + ": ret\n")
    stubs.append('.section .note.GNU-stack,"",@progbits\n')
    admission.assemble(folder, "unused_constructor_images.S", "".join(stubs).encode())
    (folder / "nominal_owner.image.bin").write_bytes(owner_image)
    owner_source = b'.text\n.balign 16\n.global core_nominal_owner_start\ncore_nominal_owner_start:\n.incbin "nominal_owner.image.bin"\n.section .note.GNU-stack,"",@progbits\n'
    admission.assemble(folder, "nominal_owner_image.S", owner_source)
    executable = folder / "nominal-header-control"
    command = ["/usr/bin/ld", "--build-id=none", "-z", "noexecstack",
               "-e", "nominal_header_control_start", "-o", str(executable),
               str(object_path), str(folder / "unused_constructor_images.S.o"),
               str(folder / "nominal_owner_image.S.o")]
    result = subprocess.run(command, capture_output=True, check=True)
    (folder / "link.stderr").write_bytes(result.stderr)
    executable.chmod(0o500)
    return executable, {"source": pin(controlled), "object": pin(obj),
                        "executable": pin(executable.read_bytes()), "uncalled_images": sorted(set(names) - {"core_nominal_owner_start"})}


def qualify(root, compiler, output):
    root, compiler = Path(root).resolve(strict=True), Path(compiler).resolve(strict=True)
    output = Path(output).absolute()
    if output.exists():
        raise ValueError("a fresh create-only evidence directory is required")
    relative = (*admission.NATIVE_PATHS, admission.FIXTURE,
                "tools/generate_hia_nominal_request_admission.py",
                "tools/qualify_hia_nominal_request_admission.py",
                "tests/test_hia_nominal_request_admission.py")
    before = {p: ((root / p).read_bytes(), identity(root / p)) for p in relative}
    compiler_before = compiler.read_bytes(), identity(compiler)
    if pin(compiler_before[0]) != COMPILER:
        raise ValueError("current retained compiler identity differs")
    output.mkdir(parents=True, mode=0o700)
    report = {
        "schema": "hepta.hia.nominal-request-admission-component.v1",
        "passed": False, "compiler": pin(compiler_before[0]),
        "sources": {p: {"content": pin(raw), "identity": list(stat)} for p, (raw, stat) in before.items()},
        "native_compiles": [], "policy_observations": [], "abi_observations": [],
        "template_observations": [], "pin_observations": [], "header_controls": {},
        "native_limits_changed": False, "new_native_roles": [],
        "abi_scope": "complete original/current header predicate and original exact I/O; stop before payload allocation",
        "ordinary_owner_functions_preserved": 75,
        "complete_nominal_semantics_qualified": False,
        "whole_native_release_qualified": False, "installed_worker_qualified": False,
    }
    images = []
    try:
        current = admission.generated(root)
        if any(before[p][0] != current[p] for p in admission.NATIVE_PATHS):
            raise ValueError("physical current endpoints are not the selected complete successor")
        old = admission.fixture(root)
        products = {}
        for label, path in (("owner", admission.OWNER), ("head", admission.HEAD),
                            ("tail", admission.TAIL), ("core", admission.CORE), ("link", admission.LINK)):
            pair = []
            for run in (1, 2):
                product, receipt = compile_stage(output, label + "-" + str(run), compiler, current[path])
                raw = product.read_bytes()
                pair.append(raw)
                report["native_compiles"].append({"label": label, "run": run,
                    "source": pin(current[path]), "image": pin(raw),
                    "stats": admission.check_program(current[path]), "receipt": receipt})
            if pair[0] != pair[1]:
                raise AssertionError("double native compilation differs: " + label)
            products[label] = pair[0]

        owner = image(products["owner"]); images.append(owner)
        for values, wire in controls():
            source = ctypes.create_string_buffer(GUARD + wire + GUARD, 80)
            output_buffer = ctypes.create_string_buffer(GUARD + bytes(8) + GUARD, 24)
            metadata_bytes = admission.MAGIC + struct.pack("<Q", 1)
            metadata = ctypes.create_string_buffer(GUARD + metadata_bytes + GUARD, 32)
            result = owner._entry(ctypes.byref(source, 8), 64, ctypes.byref(output_buffer, 8), 8,
                                  ctypes.byref(metadata, 8), 16)
            expected = GUARD + struct.pack("<Q", values["role"]) + GUARD
            if result != 1 or bytes(output_buffer) != expected:
                raise AssertionError("ordinary nominal header policy differs")
            if bytes(source) != GUARD + wire + GUARD or bytes(metadata) != GUARD + metadata_bytes + GUARD:
                raise AssertionError("ordinary nominal header inputs or guards changed")
            report["policy_observations"].append({**values, "result": result,
                "exact_role_write": True, "source_metadata_and_guards_unchanged": True})

        standalone = admission.object_bytes(current[admission.ADAPTER], embedded=False)
        embedded = admission.object_bytes(current[admission.ADAPTER], embedded=True)
        expected_records = {}
        for label, raw in (("standalone", standalone), ("core", embedded)):
            expected_records[label] = STATIC_OBJECT_RECORD.pack(
                sha256(current[admission.ADAPTER]).digest(), sha256(raw).digest(), len(raw)) + raw
            (output / (label + ".expected.o")).write_bytes(raw)
        for label, role, expected in (
                ("head", 0, expected_records["standalone"][:14 * 1024]),
                ("tail", 0, expected_records["standalone"][14 * 1024:]),
                ("core", 15, expected_records["core"])):
            selected = image(products[label]); images.append(selected)
            received = _read_static_object_part(selected, struct.pack("<Q", role))
            if received != expected:
                raise AssertionError("native exact object template differs: " + label)
            report["template_observations"].append({"label": label, "role": role,
                "exact_record": pin(received), "request_and_output_tail_unchanged": True})
        if embedded != admission.object_bytes(old[admission.ADAPTER], embedded=True):
            raise AssertionError("the embedded constructor machine object changed")

        control_source = pin_control(current[admission.LINK])
        admission.check_program(control_source)
        (output / "pin-control.hepta").write_bytes(control_source)
        product, receipt = compile_stage(output, "pin-control", compiler, control_source)
        pin_image = image(product.read_bytes()); images.append(pin_image)
        report["native_compiles"].append({"label": "pin-control", "run": 1,
            "source": pin(control_source), "image": pin(product.read_bytes()), "receipt": receipt})
        for kind, raw in ((0, current[admission.ADAPTER]), (1, embedded)):
            source = ctypes.create_string_buffer(struct.pack("<Q", kind), 8)
            digest_buffer = ctypes.create_string_buffer(sha256(raw).digest(), 32)
            scratch = ctypes.create_string_buffer(8)
            snapshot = bytes(source), bytes(digest_buffer), bytes(scratch)
            result = pin_image._entry(source, 8, scratch, 0, digest_buffer, 32)
            if result != 1 or snapshot != (bytes(source), bytes(digest_buffer), bytes(scratch)):
                raise AssertionError("complete current source/object binding differs")
            report["pin_observations"].append({"role": 15, "kind": kind, "result": 1,
                "admitted_content": pin(raw), "all_buffers_unchanged": True})

        executables = {}
        for generation, source in (("before", old[admission.ADAPTER]), ("after", current[admission.ADAPTER])):
            executable, receipt = build_header_control(output / (generation + "-header"),
                source, products["owner"], successor=generation == "after")
            executables[generation] = executable
            report["header_controls"][generation] = receipt
        for values, wire in controls():
            wanted = struct.pack("<8Q", 1, *CALLEE_VALUES, values["extent"], values["role"]) + wire
            for generation, executable in executables.items():
                command = ["/usr/bin/prlimit", "--cpu=2:2", "--as=67108864:67108864",
                           "--core=0:0", "--", str(executable)]
                result = subprocess.run(command, input=wire, capture_output=True, timeout=5)
                if result.returncode != 0 or result.stdout != wanted or result.stderr:
                    raise AssertionError("ordinary complete header ABI differs: " + generation + " " + repr(values))
                report["abi_observations"].append({**values, "generation": generation,
                    "exit_status": result.returncode, "exact_observation": pin(result.stdout),
                    "callee_saved_registers_preserved": True, "source_unchanged": True})
        if before != {p: ((root / p).read_bytes(), identity(root / p)) for p in relative}:
            raise AssertionError("physical nominal component inputs changed")
        if compiler_before != (compiler.read_bytes(), identity(compiler)):
            raise AssertionError("retained native compiler changed")
        report.update({"passed": True, "actual_native_compiles": len(report["native_compiles"]),
            "double_product_compilation_identical": True, "source_and_compiler_unchanged": True,
            "positive_policy_count": len(report["policy_observations"]),
            "positive_abi_count": len(report["abi_observations"]),
            "positive_template_count": len(report["template_observations"]),
            "positive_pin_count": len(report["pin_observations"])})
    except BaseException as exc:
        report["error"] = repr(exc)
        report["traceback"] = traceback.format_exc()
        raise
    finally:
        for selected in images:
            selected._mapping.close()
        (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.root, args.compiler, args.output)
    print(json.dumps({key: report[key] for key in (
        "passed", "actual_native_compiles", "positive_policy_count", "positive_abi_count",
        "positive_template_count", "positive_pin_count")}, sort_keys=True))


if __name__ == "__main__":
    main()
