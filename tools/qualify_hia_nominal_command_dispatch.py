"""Positive native controls for nominal command dispatch and retained header ABI."""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import traceback

from tools import generate_hia_nominal_command_dispatch as current
from tools import qualify_hia_nominal_request_admission as retained
from tools.build_hia_sqlite_pager import STATIC_OBJECT_RECORD, _read_static_object_part
from tools.qualify_hia_selfhost import compile_stage

pin, identity, image = retained.pin, retained.identity, retained.image
GUARD, COMPILER = retained.GUARD, retained.COMPILER


def controls():
    rows = [
        ("hia-publish-program", ("ordinary-output",), 1),
        ("hia-render-assembly", (), 2),
        ("hia-render-assembly", ("ordinary-output",), 2),
        ("hia-report-input-refusal", ("ordinary-refusal",), 3),
        ("hia-verify-core-json", (), 4),
        ("hia-inspect-core-json", (), 5),
        ("hia-normalize-core", (), 6),
        ("hia-admit-agent-json", (), 7),
        ("hia-constructor-packet", (), 0),
        ("", (), 0),
        ("hia-verify-core-jsonx", (), 0),
        ("hia-report-input-refusal-extra", (), 0),
    ]
    for command, arguments, code in rows:
        wire = (command.encode("ascii") + b"\0")[:current.CAPACITY]
        yield command, arguments, code, wire


def build_command_control(folder, source, owner):
    folder.mkdir()
    text = source.decode("ascii")
    for code, (_, label) in enumerate(current.COMMANDS, 1):
        old = label + ":\n"
        if text.count(old) != 1:
            raise ValueError("complete nominal command handler differs")
        text = text.replace(old, old + f" mov QWORD PTR [rip+nominal_command_control_selected],{code}\n", 1)
    packet = " lea rsi,[rip+request]\n mov edx,64\n call read_exact\n"
    begin = " mov [rip+handoff_role],rdi\n mov QWORD PTR [rip+request+8],4300\n mov QWORD PTR [rip+stdio_mode],1\n"
    if text.count(packet) != 1 or text.count(begin) != 1:
        raise ValueError("ordinary command continuation boundary differs")
    text = text.replace(packet, " jmp nominal_command_control_done\n" + packet, 1)
    text = text.replace(begin, begin + " jmp nominal_command_control_done\n", 1)
    harness = """
.text
.global nominal_command_control_start
.type nominal_command_control_start,@function
nominal_command_control_start:
 mov r12d,0x333
 mov r13d,0x444
 mov r14d,0x555
 mov r15d,0x666
 call _start
 ud2
nominal_command_control_done:
 mov rax,[rip+nominal_command_control_selected]
 mov [rip+nominal_command_control_result],rax
 mov rax,[rsp+8]
 mov [rip+nominal_command_control_result+8],rax
 mov [rip+nominal_command_control_result+16],rbp
 mov [rip+nominal_command_control_result+24],r12
 mov [rip+nominal_command_control_result+32],r13
 mov [rip+nominal_command_control_result+40],r14
 mov [rip+nominal_command_control_result+48],r15
 xor eax,eax
 cmp rbx,[rsp+16]
 sete al
 mov [rip+nominal_command_control_result+56],rax
 mov rax,[rip+handoff_role]
 mov [rip+nominal_command_control_result+64],rax
 mov rax,[rip+stdio_mode]
 mov [rip+nominal_command_control_result+72],rax
 mov rax,[rip+request+8]
 mov [rip+nominal_command_control_result+80],rax
 mov rax,[rip+publication_path]
 test rax,rax
 je nominal_command_path_ready
 cmp rax,[rsp+24]
 mov eax,2
 jne nominal_command_path_ready
 mov eax,1
nominal_command_path_ready:
 mov [rip+nominal_command_control_result+88],rax
 mov rax,[rip+input_refusal_bytes]
 mov [rip+nominal_command_control_result+96],rax
 mov rax,[rip+input_refusal_arg]
 test rax,rax
 je nominal_command_refusal_ready
 cmp rax,[rsp+24]
 mov eax,2
 jne nominal_command_refusal_ready
 mov eax,1
nominal_command_refusal_ready:
 mov [rip+nominal_command_control_result+104],rax
 mov rax,[rip+input_refusal_query]
 mov [rip+nominal_command_control_result+112],rax
 mov rax,[rip+input_refusal_base_bytes]
 mov [rip+nominal_command_control_result+120],rax
 mov rsi,[rsp+16]
 lea rdi,[rip+nominal_command_control_result+128]
 call nominal_command_copy_argument
 cmp QWORD PTR [rsp+8],2
 jne nominal_command_observation_ready
 mov rsi,[rsp+24]
 lea rdi,[rip+nominal_command_control_result+224]
 call nominal_command_copy_argument
nominal_command_observation_ready:
 mov edi,1
 lea rsi,[rip+nominal_command_control_result]
 mov edx,320
 call write_exact
 xor edi,edi
 jmp exit
nominal_command_copy_argument:
 xor ecx,ecx
nominal_command_copy_byte:
 mov al,[rsi+rcx]
 mov [rdi+rcx],al
 test al,al
 je nominal_command_copy_done
 inc ecx
 cmp ecx,96
 jb nominal_command_copy_byte
nominal_command_copy_done:
 ret
.bss
.balign 8
nominal_command_control_selected: .skip 8
nominal_command_control_result: .skip 320
.section .note.GNU-stack,"",@progbits
"""
    controlled = b".set HIA_NOMINAL_EXTERNAL_OBJECTS,1\n" + text.encode() + harness.encode()
    obj = current.previous.assemble(folder, "nominal_command_control.S", controlled)
    object_path = folder / "nominal_command_control.S.o"
    undefined = subprocess.check_output(["/usr/bin/nm", "-u", str(object_path)], text=True)
    names = [line.split()[-1] for line in undefined.splitlines() if line.strip()]
    if "core_nominal_owner_start" not in names or not all(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name) for name in names):
        raise ValueError("unexpected constructor image symbol")
    stubs = [".intel_syntax noprefix\n.text\n"]
    for name in sorted(set(names) - {"core_nominal_owner_start"}):
        stubs.append(".global " + name + "\n" + name + ": ret\n")
    stubs.append('.section .note.GNU-stack,"",@progbits\n')
    current.previous.assemble(folder, "unused_constructor_images.S", "".join(stubs).encode())
    (folder / "nominal_owner.image.bin").write_bytes(owner)
    owner_source = b'.text\n.balign 16\n.global core_nominal_owner_start\ncore_nominal_owner_start:\n.incbin "nominal_owner.image.bin"\n.section .note.GNU-stack,"",@progbits\n'
    current.previous.assemble(folder, "nominal_owner_image.S", owner_source)
    executable = folder / "nominal-command-control"
    result = subprocess.run(["/usr/bin/ld", "--build-id=none", "-z", "noexecstack",
        "-e", "nominal_command_control_start", "-o", str(executable), str(object_path),
        str(folder / "unused_constructor_images.S.o"), str(folder / "nominal_owner_image.S.o")],
        capture_output=True, check=True)
    (folder / "link.stderr").write_bytes(result.stderr)
    executable.chmod(0o500)
    return executable, {"source": pin(controlled), "object": pin(obj),
        "executable": pin(executable.read_bytes()), "uncalled_images": sorted(set(names) - {"core_nominal_owner_start"})}


def expected(command, arguments, code):
    public = code != 0
    role = {0: 0, 1: 10, 2: 11, 3: 7, 4: 7, 5: 8, 6: 9, 7: 6}[code]
    path = int(code in (1, 2) and bool(arguments))
    refusal = int(code == 3)
    fields = (code, 1 + len(arguments), 0, 0x333, 0x444, 0x555, 0x666, 1,
              role, int(public), 4300 if public else 0, path,
              len(arguments[0]) if refusal else 0, refusal, 0, 0)
    first = command.encode("ascii") + b"\0"
    second = arguments[0].encode("ascii") + b"\0" if arguments else b""
    if len(first) > 96 or len(second) > 96:
        raise ValueError("ordinary command observation exceeds its declared bound")
    return struct.pack("<16Q", *fields) + first.ljust(96, b"\0") + second.ljust(96, b"\0")


def qualify(root, compiler, output):
    root, compiler = Path(root).resolve(strict=True), Path(compiler).resolve(strict=True)
    output = Path(output).absolute()
    if output.exists():
        raise ValueError("a fresh create-only evidence directory is required")
    paths = (*current.NATIVE_PATHS, current.FIXTURE, current.previous.FIXTURE,
        "tools/generate_hia_nominal_request_admission.py",
        "tools/generate_hia_nominal_command_dispatch.py",
        "tools/qualify_hia_nominal_request_admission.py",
        "tools/qualify_hia_nominal_command_dispatch.py",
        "tests/test_hia_nominal_command_dispatch.py")
    before = {p: ((root / p).read_bytes(), identity(root / p)) for p in paths}
    compiler_before = compiler.read_bytes(), identity(compiler)
    if pin(compiler_before[0]) != COMPILER:
        raise ValueError("current retained native compiler identity differs")
    output.mkdir(parents=True, mode=0o700)
    report = {
        "schema": "hepta.hia.nominal-command-dispatch-component.v1", "passed": False,
        "compiler": pin(compiler_before[0]),
        "sources": {p: {"content": pin(raw), "identity": list(stat)} for p, (raw, stat) in before.items()},
        "native_compiles": [], "command_policy_observations": [], "command_abi_observations": [],
        "header_policy_observations": [], "header_abi_observations": [],
        "template_observations": [], "pin_observations": [], "command_controls": {},
        "native_limits_changed": False, "new_native_roles": [],
        "command_scope": "real standalone entry and signal operation through original command handlers; stop before payload allocation or packet read",
        "header_scope": "retained full header boundary with the current owner, including exact I/O and callee-saved values",
        "complete_nominal_semantics_qualified": False,
        "whole_native_release_qualified": False, "installed_worker_qualified": False,
    }
    images = []
    try:
        selected = current.generated(root)
        if any(before[p][0] != selected[p] for p in current.NATIVE_PATHS):
            raise ValueError("physical current endpoints do not equal the complete successor")
        old = current.fixture(root)
        products = {}
        for label, path in (("owner", current.OWNER), ("head", current.HEAD), ("tail", current.TAIL),
                            ("core", current.CORE), ("link", current.LINK)):
            pair = []
            for run in (1, 2):
                product, receipt = compile_stage(output, label + "-" + str(run), compiler, selected[path])
                raw = product.read_bytes(); pair.append(raw)
                report["native_compiles"].append({"label": label, "run": run, "source": pin(selected[path]),
                    "image": pin(raw), "stats": current.previous.check_program(selected[path]), "receipt": receipt})
            if pair[0] != pair[1]:
                raise AssertionError("double native compilation differs: " + label)
            products[label] = pair[0]
        owner = image(products["owner"]); images.append(owner)
        for command, arguments, code, wire in controls():
            source = ctypes.create_string_buffer(GUARD + wire + GUARD, len(wire) + 16)
            target = ctypes.create_string_buffer(GUARD + bytes(8) + GUARD, 24)
            metadata_bytes = current.MAGIC + struct.pack("<QQ", 1 + len(arguments), 1)
            metadata = ctypes.create_string_buffer(GUARD + metadata_bytes + GUARD, 40)
            snapshot = bytes(source), bytes(target), bytes(metadata)
            result = owner._entry(ctypes.byref(source, 8), len(wire), ctypes.byref(target, 8), 0,
                                  ctypes.byref(metadata, 8), 24)
            if result != code or snapshot != (bytes(source), bytes(target), bytes(metadata)):
                raise AssertionError("ordinary command decision or immutable view differs")
            report["command_policy_observations"].append({"command": command, "count": 1 + len(arguments),
                "result": result, "captured_prefix": pin(wire), "all_buffers_and_guards_unchanged": True})

        standalone = current.previous.object_bytes(selected[current.ADAPTER], embedded=False)
        embedded = current.previous.object_bytes(selected[current.ADAPTER], embedded=True)
        records = {}
        for name, raw in (("standalone", standalone), ("core", embedded)):
            records[name] = STATIC_OBJECT_RECORD.pack(sha256(selected[current.ADAPTER]).digest(),
                sha256(raw).digest(), len(raw)) + raw
            (output / (name + ".expected.o")).write_bytes(raw)
        for label, role, wanted in (("head", 0, records["standalone"][:14 * 1024]),
                                   ("tail", 0, records["standalone"][14 * 1024:]),
                                   ("core", 15, records["core"])):
            template = image(products[label]); images.append(template)
            actual = _read_static_object_part(template, struct.pack("<Q", role))
            if actual != wanted:
                raise AssertionError("current exact object record differs: " + label)
            report["template_observations"].append({"label": label, "role": role, "exact_record": pin(actual),
                "request_and_output_tail_unchanged": True})
        if embedded == current.previous.object_bytes(old[current.ADAPTER], embedded=True):
            raise AssertionError("the removed unused comparator did not change the complete embedded object")

        control_source = retained.pin_control(selected[current.LINK])
        current.previous.check_program(control_source)
        (output / "pin-control.hepta").write_bytes(control_source)
        product, receipt = compile_stage(output, "pin-control", compiler, control_source)
        pin_image = image(product.read_bytes()); images.append(pin_image)
        report["native_compiles"].append({"label": "pin-control", "run": 1, "source": pin(control_source),
            "image": pin(product.read_bytes()), "receipt": receipt})
        for kind, raw in ((0, selected[current.ADAPTER]), (1, embedded)):
            request = ctypes.create_string_buffer(struct.pack("<Q", kind), 8)
            digest = ctypes.create_string_buffer(sha256(raw).digest(), 32)
            scratch = ctypes.create_string_buffer(8)
            snapshot = bytes(request), bytes(digest), bytes(scratch)
            result = pin_image._entry(request, 8, scratch, 0, digest, 32)
            if result != 1 or snapshot != (bytes(request), bytes(digest), bytes(scratch)):
                raise AssertionError("current complete role-15 source/object binding differs")
            report["pin_observations"].append({"role": 15, "kind": kind, "result": 1,
                "admitted_content": pin(raw), "all_buffers_unchanged": True})

        binaries = {}
        for generation, raw in (("before", old[current.ADAPTER]), ("after", selected[current.ADAPTER])):
            binary, receipt = build_command_control(output / (generation + "-command"), raw, products["owner"])
            binaries[generation] = binary
            report["command_controls"][generation] = receipt
        for command, arguments, code, wire in controls():
            wanted = expected(command, arguments, code)
            for generation, binary in binaries.items():
                result = subprocess.run([command, *arguments], executable=str(binary), input=b"",
                    capture_output=True, timeout=5)
                if result.returncode != 0 or result.stdout != wanted or result.stderr:
                    raise AssertionError("complete ordinary command/handler ABI differs: " + generation + " " + repr(command))
                report["command_abi_observations"].append({"command": command, "count": 1 + len(arguments),
                    "generation": generation, "result": code, "exact_observation": pin(result.stdout),
                    "argv_and_callee_saved_values_preserved": True, "handler_state_matches_reference": True})

        header_binary, header_receipt = retained.build_header_control(output / "current-header",
            selected[current.ADAPTER], products["owner"], successor=True)
        report["retained_header_control"] = header_receipt
        for values, wire in retained.controls():
            if values["role"] not in (0, 9) or values["extent"] not in (0, current.previous.RAW_LIMIT):
                continue
            request = ctypes.create_string_buffer(wire, 64)
            target = ctypes.create_string_buffer(8)
            meta_bytes = current.previous.MAGIC + struct.pack("<Q", 1)
            metadata = ctypes.create_string_buffer(meta_bytes, 16)
            result = owner._entry(request, 64, target, 8, metadata, 16)
            if result != 1 or bytes(target) != struct.pack("<Q", values["role"]) or bytes(request) != wire or bytes(metadata) != meta_bytes:
                raise AssertionError("current owner changed retained header admission")
            report["header_policy_observations"].append({**values, "result": 1, "source_and_metadata_unchanged": True})
            wanted = struct.pack("<8Q", 1, *retained.CALLEE_VALUES, values["extent"], values["role"]) + wire
            result = subprocess.run([str(header_binary)], input=wire, capture_output=True, timeout=5)
            if result.returncode != 0 or result.stdout != wanted or result.stderr:
                raise AssertionError("current complete retained header ABI differs")
            report["header_abi_observations"].append({**values, "exit_status": 0,
                "exact_observation": pin(result.stdout), "source_and_callee_saved_values_preserved": True})

        if before != {p: ((root / p).read_bytes(), identity(root / p)) for p in paths}:
            raise AssertionError("current command inputs changed during qualification")
        if compiler_before != (compiler.read_bytes(), identity(compiler)):
            raise AssertionError("retained compiler changed")
        count_keys = ("command_policy", "command_abi", "header_policy", "header_abi", "template", "pin")
        report.update({"passed": True, "actual_native_compiles": len(report["native_compiles"]),
            "double_product_compilation_identical": True, "source_and_compiler_unchanged": True,
            "positive_counts": {name: len(report[name + "_observations"]) for name in count_keys},
            "total_positive_observations": sum(len(report[name + "_observations"]) for name in count_keys)})
    except BaseException as exc:
        report["error"] = repr(exc)
        report["traceback"] = traceback.format_exc()
        raise
    finally:
        for selected_image in images:
            selected_image._mapping.close()
        (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.root, args.compiler, args.output)
    print(json.dumps({key: report[key] for key in
        ("passed", "actual_native_compiles", "positive_counts", "total_positive_observations")}, sort_keys=True))


if __name__ == "__main__":
    main()
