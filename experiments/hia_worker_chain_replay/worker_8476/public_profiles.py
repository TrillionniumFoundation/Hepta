"""Separate source-qualified ET_REL/f0 and syscall-only ET_EXEC experiments.

No code, offset, symbol or permission from the Worker ET_REL enters this path.
The input is the retained canonical v9 Core, along with the installed M3 slot.
"""
import json
from pathlib import Path
import sys

import scalar_probe

from gate import SLOT, digest, require

FRONT = "d4aadf3c6639cdf9b1d77a314c70b15deb9073b9da3692b2d332157a769792ef"
RENDER = "dc261f17f069b601fc0a4a70db21af641fdc193d8cabbffa571dda5661c88e90"
ELF = "223fbfbb92e1c1f3eabdef1fb3ba9bef935cd046fe269c6787c90ce60fee3daa"
EXE = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
SHARED = "e9ea4a853e558e707a499fda3289cebd940745a85fbf8f5594c6d8e8805f836c"
ECHO = "46d312746aa18955f848f0ad4ff7dd4e309cce5a11d2f7781683ff32e21c9f1a"


def representations(front, renderer, wire, obj):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from tools.qualify_hia_selfhost import SOURCE, profile_source

    require(digest(wire) == obj.CORE, "expected retained Worker Core")
    source = front.render(wire, output_profile="flat")
    require(source == renderer.render(wire) == obj.read(SOURCE, obj.SOURCE), "source restoration")
    original = assemble_program(source)
    require(original.canonical_bytes == wire, "Core round trip")
    texts, identities, refusals = {}, {}, []
    for profile, label in (("flat", "selfhost"), ("elf", "selfhost_elf"), ("exec", "selfhost_exec")):
        document = original.as_dict()
        document["module"] = label
        checked = verify_program(document)
        raw = checked.canonical_bytes
        text = front.render(raw, output_profile=profile)
        require(text == profile_source(source, label) and assemble_program(text).canonical_bytes == raw,
                "profile change must affect only the module label")
        texts[profile] = text
        identities[profile] = {"module": label, "core_sha256": digest(raw), "source_sha256": digest(text)}
        for other in sorted({"flat", "elf", "exec"} - {profile}):
            try:
                front.render(raw, output_profile=other)
            except ValueError as error:
                require(str(error) == "invalid JSON, duplicate key or outside primitive v8/v9 Core representation",
                        "unexpected profile refusal")
                refusals.append([label, other])
            else:
                raise ValueError("mismatched output profile accepted")
    require(len(refusals) == 6, "profile controls")
    return texts, identities, refusals


def scalar_text(wire, front, obj):
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import assemble_program
    doc = json.loads(wire)
    require("exports" not in doc, "unexpected explicit exports")
    doc["exports"] = obj.EXPORTS
    raw = verify_program(doc).canonical_bytes
    text = front.render(raw, output_profile="elf")
    require(digest(raw) == scalar_probe.SCALAR_CORE and digest(text) == scalar_probe.SCALAR_SOURCE
            and assemble_program(text).canonical_bytes == raw, "scalar Core profile")
    return text


def probe(directory, rel, obj):
    from tools import qualify_hia_selfhost as q
    from tools.hia_selfhost_process_owner import run_owned
    linked = directory / "scalar.so"
    require(digest(rel.read_bytes()) == obj.OBJECT, "unlisted scalar object")
    linker = q.observe_native_tool(directory, "scalar-link", "ld", [
        "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
        "-z", "relro", "-z", "now", "--build-id=none", rel, "-o", linked])
    require(digest(linked.read_bytes()) == scalar_probe.SHARED, "unlisted scalar shared object")
    child = Path(scalar_probe.__file__).resolve()
    receipt = run_owned([sys.executable, "-I", "-S", "-B", str(child), str(q.ROOT)],
        cwd=str(directory), env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "TZ": "UTC"},
        stdout_path=directory / "scalar.out", stderr_path=directory / "scalar.err",
        receipt_path=directory / "scalar-owner.json", qualification_seconds=20)
    require(receipt["returncode"] == 0 and receipt["status"] == "OWNED_PROCESS_COMPLETED"
            and receipt["cleanup"]["observed_echild"] is receipt["cleanup"]["complete"] is True
            and not (directory / "scalar.err").read_bytes(), "scalar child")
    result = json.loads((directory / "scalar.out").read_bytes())
    require(result["native_calls"] == 8 * len(scalar_probe.VALUES) and result["vm_disagreements"] == 0
            and result["input_object_sha256"] == digest(rel.read_bytes()) == obj.OBJECT
            and result["shared_sha256"] == digest(linked.read_bytes()) == scalar_probe.SHARED, "scalar report")
    return dict(result, producer="installed M3 slot, separate explicit scalar source",
                linker_sha256=linker["tool_sha256"], observed_echild=True)


def run(directory, slot, wire, obj):
    from hepta.elf_shared_abi import ELFSharedABIRejected, inspect_owned_shared_elf
    from hepta.hia_assembly_renderer_native import NativeAssemblyRenderer
    from hepta.hia_core_json_frontend_native import NativeCoreJsonFrontend
    from tools import qualify_hia_selfhost as q, qualify_hia_selfhost_cli as cli

    require(digest(slot) == obj.FLAT and digest(wire) == obj.CORE, "unlisted input")
    directory.mkdir(mode=0o700)
    compiler = directory / SLOT
    compiler.write_bytes(slot)
    compiler_calls, cli_calls = [], []

    def build(name, image, text, pin, *, linked=False, suffix=".bin"):
        kind = "linked-selfhost" if linked else "flat-x86-64"
        require(digest(image.read_bytes()) == (SHARED if linked else obj.FLAT), "unknown compiler")
        out, receipt = q.compile_stage(directory, name, image, text, image_format=kind,
                                      workspace_fill=90 if linked else 0, output_extension=suffix)
        require(receipt["produced_sha256"] == digest(out.read_bytes()) == pin, name)
        compiler_calls.append({k: receipt[k] for k in ("case", "artifact_sha256", "format",
                               "input_sha256", "input_bytes", "produced_bytes", "produced_sha256",
                               "source_unchanged", "abi_status", "forbidden_compiler_modules_loaded")})
        return out

    images = []
    for name, factory, pin in (("core_json_frontend", NativeCoreJsonFrontend, FRONT),
                               ("assembly_renderer", NativeAssemblyRenderer, RENDER)):
        source = (q.SOURCE.parent / (name + ".hepta")).read_bytes()
        image = build(name, compiler, source, pin)
        images.append(factory(image.read_bytes(), pin))
    texts, sources, refusals = representations(*images, wire, obj)
    rel = build("slot-to-elf", compiler, texts["elf"], ELF, suffix=".o")
    exe = build("slot-to-exec", compiler, texts["exec"], EXE, suffix=".elf")
    inventory = q.inspect_selfhost_object(rel.read_bytes())
    start = inventory["text_offset"]
    require(inventory["exports"] == ["f0"] and inventory["entry_wrapper_bytes"] == 78 and
            rel.read_bytes()[start:start+inventory["text_bytes"]] == slot, "wrong public compiler object")
    executable = cli.inspect_executable(exe.read_bytes())
    require(exe.read_bytes()[542:] == slot, "executable body")
    exe.chmod(0o700)

    def execute(name, image, data, expected, code=0):
        pin = ECHO if image.name == "echo.elf" else EXE
        require(digest(image.read_bytes()) == pin, "unknown standalone compiler or application")
        receipt, out = cli.execute(directory, name, image, data, empty_path=True)
        require(receipt["returncode"] == code and receipt["status"] ==
                ("QUALIFICATION_FAILED" if code else "OWNED_PROCESS_COMPLETED")
                and receipt["cleanup"]["observed_echild"] is receipt["cleanup"]["complete"] is True
                and receipt["stderr_hex"] == receipt["runtime_path"] == ""
                and receipt["executable_sha256"] == pin and digest(out) == expected, name)
        cli_calls.append({"case": name, **{k: receipt[k] for k in
                          ("returncode", "input_sha256", "executable_sha256", "output_bytes", "output_sha256")}})
        return out

    # Execute the just-generated second-generation file, preserving each parent.
    for generation in (2, 3):
        product = execute("exec-to-E" + str(generation), exe, texts["exec"], EXE)
        require(product == exe.read_bytes(), "unstable executable")
        exe = directory / ("E%d.elf" % generation)
        exe.write_bytes(product)
        exe.chmod(0o700)
    require(execute("E3-to-flat", exe, texts["flat"], obj.FLAT) == slot, "E3 flat output")
    require(execute("E3-to-object", exe, texts["elf"], ELF) == rel.read_bytes(), "E3 ELF output")
    explicit = scalar_text(wire, images[0], obj)
    scalar = build("slot-to-scalar", compiler, explicit, obj.OBJECT, suffix=".o")
    require(execute("E3-to-scalar", exe, explicit, obj.OBJECT) == scalar.read_bytes(), "E3 scalar output")
    echo_source = q.profile_source(cli.echo_source(), "selfhost_exec")
    echo = directory / "echo.elf"
    echo.write_bytes(execute("E3-to-echo", exe, echo_source, ECHO))
    cli.inspect_executable(echo.read_bytes())
    echo.chmod(0o700)
    for value in (0, 73, 255):
        data = bytes([value])
        require(execute("echo-" + str(value), echo, data, digest(data)) == data, "echo")
    for name, source in (("empty", b""), ("header", b"bad"), ("malformed", b"\xff")):
        require(execute("reject-" + name, exe, source, digest(b""), 2) == b"", "unexpected output")

    shared = directory / "public-compiler.so"
    linker = q.observe_native_tool(directory, "link", "ld", [
        "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
        "-z", "relro", "-z", "now", "--build-id=none", rel, "-o", shared])
    require(digest(rel.read_bytes()) == ELF and digest(shared.read_bytes()) == SHARED
            and shared.read_bytes().count(slot) == 1, "link output is outside this fixture")
    shared_abi = inspect_owned_shared_elf(shared.read_bytes(), ("f0",))
    require(shared_abi["dynamic_exports"] == ["f0"] and not shared_abi["unresolved_imports"],
            "linked public compiler ABI")
    try:
        inspect_owned_shared_elf(shared.read_bytes(), tuple(obj.EXPORTS))
    except ELFSharedABIRejected as error:
        require("symbols differ from source" in str(error), "unexpected ABI refusal")
    else:
        raise ValueError("compiler accepted as scalar library")
    for profile, expected in (("flat", slot), ("elf", rel.read_bytes()), ("exec", exe.read_bytes())):
        rebuilt = build("shared-to-" + profile, shared, texts[profile], digest(expected), linked=True)
        require(rebuilt.read_bytes() == expected, "linked f0 changed the output")
    repeated = build("shared-to-scalar", shared, explicit, obj.OBJECT, linked=True)
    require(repeated.read_bytes() == scalar.read_bytes(), "linked scalar output")
    scalar_result = probe(directory, scalar, obj)
    return {"compiler_input": SLOT, "scalar_rebuild": scalar_result, "core_inputs": sources, "rejected_profile_pairs": refusals,
            "rejected_swapped_abis": 2, "public_elf": inventory, "standalone_elf": executable, "shared_sha256": SHARED,
            "linker_sha256": linker["tool_sha256"], "standalone_runtime_path": "",
            "all_cli_children_reaped": True, "native_compiler_calls": compiler_calls,
            "cli_calls": cli_calls, "worker_object_linked": False,
            "worker_permission_changed": False, "independent_semantic_proof": False}
