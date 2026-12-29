"""Link the finite COFF cases into PE32+ and exercise identical text via Linux ms_abi."""
from __future__ import annotations

import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hepta import hia_arm64_scalar, hia_program, object_structure, object_symbols
from hepta.hia_program import verify_program
from tools import qualify_hia_macos_arm64_scalar
from tools.qualify_hia_macos_arm64_scalar import fixtures, _fixture_include
if __package__:
    from .scalar_coff import AMD64, TARGET, emit_windows_scalar
else:
    from scalar_coff import AMD64, TARGET, emit_windows_scalar


def check(condition, cause):
    if not condition:
        raise ValueError(cause)


def digest(data):
    return sha256(data).hexdigest()


def source_pins():
    pins = {f: digest(Path(__file__).with_name(f).read_bytes())
            for f in ("qualify.py", "scalar_coff.py")}
    for module in (hia_arm64_scalar, hia_program, object_structure, object_symbols,
                   qualify_hia_macos_arm64_scalar):
        pins[module.__name__.replace(".", "/") + ".py"] = digest(Path(module.__file__).read_bytes())
    return pins


def caller(workload, texts):
    header = """
typedef unsigned char uint8_t;
typedef unsigned int uint32_t;
typedef unsigned long long uint64_t;
typedef uint64_t size_t;
typedef uint64_t uintptr_t;
#define UINT64_C(x) x##ULL
struct target {
    const uint8_t *code, *expected;
    size_t length;
    uint64_t (*call)(const uint64_t *);
};
struct test_case { size_t target; uint64_t arguments[6], expected; };
"""
    cases = _fixture_include(workload, texts).replace("extern ", "extern __attribute__((ms_abi)) ")
    return header + cases + """
static int check_all(void) {
    for (size_t i = 0; i < sizeof targets / sizeof *targets; ++i) {
        const struct target *t = &targets[i];
        for (size_t j = 0; j < t->length; ++j)
            if (t->code[j] != t->expected[j]) return 1;
    }
    for (size_t i = 0; i < sizeof cases / sizeof *cases; ++i) {
        const struct test_case *c = &cases[i];
        if (targets[c->target].call(c->arguments) != c->expected) return 2;
    }
    return 0;
}
#ifdef _WIN32
int entry(void) { return check_all(); }
#else
int main(void) { return check_all(); }
#endif
"""


def check_pe(image, link_map, leaves):
    """Resolve the linker's VA for every export into the executable .text section."""
    check(image[:2] == b"MZ" and len(image) >= 64, "missing DOS header")
    pe = struct.unpack_from("<I", image, 60)[0]
    check(image[pe:pe + 4] == b"PE\0\0", "missing PE signature")
    machine, count, _, _, _, optional, flags = struct.unpack_from("<HHIIIHH", image, pe + 4)
    check(machine == AMD64 and 0 < count <= 32 and flags & 2 and not flags & 0x2000,
          "expected an AMD64 executable")
    opt = pe + 24
    check(optional >= 128 and struct.unpack_from("<H", image, opt)[0] == 0x20b,
          "expected PE32+")
    base = struct.unpack_from("<Q", image, opt + 24)[0]
    check(image[opt + 120:opt + 128] == bytes(8), "unexpected import directory")
    sections = []
    for i in range(count):
        offset = opt + optional + i * 40
        name, size, rva, raw_size, raw, _, _, _, _, attrs = struct.unpack_from(
            "<8sIIIIIIHHI", image, offset)
        if name.rstrip(b"\0") == b".text":
            check(attrs & 0xe0000020 == 0x60000020, "expected RX code")
            check(size <= raw_size and raw + raw_size <= len(image), "incomplete PE code")
            sections.append((base + rva, image[raw:raw + size]))
    check(len(sections) == 1, "expected one PE .text")
    addr, text = sections[0]
    for leaf in leaves:
        pattern = r"^\s*[0-9a-f]+:[0-9a-f]+\s+" + re.escape(leaf.name) + r"\s+([0-9a-f]+)\s"
        hits = re.findall(pattern, link_map, re.I | re.M)
        check(len(hits) == 1, "missing or ambiguous PE map symbol " + leaf.name)
        start = int(hits[0], 16) - addr
        check(0 <= start and text[start:start + len(leaf.text_bytes)] == leaf.text_bytes,
              "linked instructions changed for " + leaf.name)


def qualify(directory):
    check(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)

    def run(*args):
        return subprocess.run(args, cwd=directory, check=True, timeout=60, stdout=subprocess.PIPE,
                              text=True).stdout.strip()

    before = source_pins()
    workload = fixtures()
    leaves = [emit_windows_scalar(verify_program(f["document"])) for f in workload]
    count = sum(len(f["cases"]) for f in workload)
    check(len(leaves) == 11 and count == 868, "unexpected workload")
    code = caller(workload, [leaf.text_bytes for leaf in leaves])
    (directory / "caller.c").write_text(code)
    objects, wrappers, rows = [], [], []
    for leaf in leaves:
        obj, wrapper = leaf.name + ".obj", leaf.name + ".o"
        objects.append(obj)
        wrappers.append(wrapper)
        (directory / obj).write_bytes(leaf.object_bytes)
        run("objcopy", "-I", "pe-x86-64", "-O", "elf64-x86-64", obj, wrapper)
        raw = leaf.name + ".text"
        run("objcopy", "-O", "binary", "--only-section=.text", wrapper, raw)
        check((directory / raw).read_bytes() == leaf.text_bytes, "ELF conversion changed code")
        rows.append({"name": leaf.name, "core_sha256": leaf.core_sha256,
                     "object_sha256": digest(leaf.object_bytes), "text_bytes": len(leaf.text_bytes),
                     "text_sha256": digest(leaf.text_bytes)})
    flags = ("-std=c11", "-O2", "-Wall", "-Wextra", "-Werror")
    run("clang", "--target=" + TARGET, *flags, "-ffreestanding", "-fno-stack-protector",
        "-c", "caller.c", "-o", "caller.obj")
    run("lld-link", "/machine:x64", "/entry:entry", "/subsystem:console", "/nodefaultlib",
        "/dynamicbase", "/nxcompat", "/Brepro", "/map:caller.map", "/out:caller.exe",
        "caller.obj", *objects)
    pe = (directory / "caller.exe").read_bytes()
    link_map = (directory / "caller.map").read_text()
    check_pe(pe, link_map, leaves)
    first = leaves[0].text_bytes
    wrong = replace(leaves[0], text_bytes=bytes([first[0] ^ 1]) + first[1:])
    try:
        check_pe(pe, link_map, [wrong, *leaves[1:]])
    except ValueError as error:
        check(str(error) == "linked instructions changed for " + wrong.name, "wrong failure cause")
    else:
        raise ValueError("changed instruction claim accepted")
    for compiler, extra in (("gcc", ("-maccumulate-outgoing-args",)), ("clang", ())):
        run(compiler, *flags, *extra, "-Wl,-z,noexecstack",
            "caller.c", *wrappers, "-o", "caller-" + compiler)
        run("./caller-" + compiler)
    for leaf in leaves:
        check((directory / (leaf.name + ".obj")).read_bytes() == leaf.object_bytes,
              "producer object changed")
    check(source_pins() == before, "selected source files changed")
    report = {
        "schema": "hia.experimental.windows-x64-scalar.v1", "target": TARGET,
        "profile": "primitive v8 unsigned scalar, at most four live intermediates",
        "emission": "direct hosted AMD64 instructions and COFF", "emitter_used_external_assembler": False,
        "toolchain": {x: run(x, "--version").splitlines()[0] for x in ("clang", "lld-link", "gcc", "objcopy")},
        "selected_source_sha256": before, "full_source_closure_pinned": False,
        "cases": rows, "pe32_plus_sha256": digest(pe), "pe32_plus_bytes": len(pe),
        "linked_functions_byte_identical": len(leaves), "mismatched_instruction_claim_rejected": True,
        "linux_ms_abi_calls_passed": {"gcc": count, "clang": count}, "fixture_cases": count,
        "linux_loaded_function_bytes_checked": len(leaves), "windows_execution": False,
        "public_backend": False, "self_hosted": False, "backend_refinement_proved": False,
    }
    (directory / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = qualify(args.output.resolve())
    print(json.dumps({k: result[k] for k in ("target", "linked_functions_byte_identical",
                                             "linux_ms_abi_calls_passed", "windows_execution")}))
