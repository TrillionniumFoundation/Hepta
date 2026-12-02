"""Describe the public SysV AMD64 C ABI of a standalone HIA program.

Example: python tools/hia_c_header.py --source bytesum.hepta --borrowed f0=4096
Use the same explicit borrowed exports, extents and target when building the library.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import tempfile

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hepta.artifact_publication import publish_verified
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_native_byte_abi import ABI_ADDRESS, ABI_ALIAS, ABI_EXTENT, ABI_NULL, ABI_OK, LOANS
from hepta.hia_program import VerifiedProgram, verify_program
from hepta.hia_program_native import TARGET, emit_program_machine
from hepta.hia_program_tools import read_bounded


_C_TYPES = {
    **{f"i{bits}": f"int{bits}_t" for bits in (8, 16, 32, 64)},
    **{f"u{bits}": f"uint{bits}_t" for bits in (8, 16, 32, 64)},
    "bool": "uint8_t", "isize": "int64_t", "usize": "uint64_t", "unit": "void",
}
_C_KEYWORDS = frozenset("""
    alignas alignof asm auto bool break case char const constexpr continue default do double
    else enum extern false float for goto if inline int long nullptr register restrict return
    short signed sizeof static static_assert struct switch thread_local true typedef typeof
    typeof_unqual union unsigned void volatile while
""".split())
# Names introduced by <stdint.h>, including width and limit macros in C23.
_STDINT_NAME = re.compile(
    r"u?int(?:(?:_least|_fast)?(?:8|16|32|64)|max|ptr)_t|"
    r"(?:U?INT(?:(?:_LEAST|_FAST)?(?:8|16|32|64)|MAX|PTR)|PTRDIFF|SIZE|"
    r"SIG_ATOMIC|WCHAR|WINT)_(?:C|MAX|MIN|WIDTH)"
)
_STATUS_CODES = {"ok": ABI_OK, "extent": ABI_EXTENT, "null": ABI_NULL,
                 "address": ABI_ADDRESS, "alias": ABI_ALIAS}


def describe_abi(program: VerifiedProgram, *, foreign_buffer_exports=(), target=TARGET) -> dict:
    """Describe exactly the exports the direct emitter admits for these inputs."""
    if not isinstance(program, VerifiedProgram):
        raise ValueError("expected a verified HIA program")
    checked = verify_program(program)
    functions = {fn["name"]: fn for fn in checked.as_dict()["functions"]}
    try:
        machine = emit_program_machine(checked, foreign_buffer_exports=foreign_buffer_exports, target=target)
    except ValueError as exc:
        if (not foreign_buffer_exports and "requires between 1 and 128 admitted entrypoints" in str(exc)
                and any(p["type"] in LOANS for fn in functions.values() for p in fn["params"])):
            hint = "specify the borrowed export name and its max extent (--borrowed NAME=EXTENT)"
            raise ValueError(f"{exc}; {hint}") from exc
        raise
    bounds = dict(machine.foreign_buffer_exports)
    exports = []
    for name in machine.exports:
        if name.startswith("_") or name in _C_KEYWORDS or _STDINT_NAME.fullmatch(name):
            raise ValueError(f"export {name!r} is reserved in C or conflicts with <stdint.h>")
        fn = functions[name]
        parameters = []
        for i, param in enumerate(fn["params"]):
            source, typ = param["name"], param["type"]
            # Positional prefix separates names such as 'src' and 'src_len',
            # while retaining the Core spelling (which may itself be a C keyword).
            c_name = f"hia_p{i}_{source}"
            if typ in LOANS:
                pointer = "const uint8_t *" if typ == "readbuf" else "uint8_t *"
                fields = ((c_name, pointer), (c_name + "_len", "uint64_t"))
            else:
                fields = ((c_name, _C_TYPES[typ]),)
            for field, c_type in fields:
                parameters.append({"name": field, "type": c_type, "source_name": source, "source_type": typ})
        if name in bounds:
            abi, result = "borrowed-bytes", "uint64_t"
        else:
            abi = "scalar"
            result = _C_TYPES[fn["returns"][0]] if fn["returns"] else "void"
        export = {"name": name, "abi": abi, "return_type": result, "parameters": parameters}
        if name in bounds:
            export["max_extent"] = bounds[name]
        exports.append(export)
    descriptor = {"schema": "hepta.hia.c-header.v1", "target": machine.target,
                  "profile": machine.profile, "core_sha256": machine.core_sha256,
                  "input_sha256": machine.input_sha256, "object_sha256": machine.sha256, "exports": exports}
    if bounds:
        descriptor["borrowed_result"] = {
            "status_shift": 32, "core_result_bits": 32, "status_codes": _STATUS_CODES.copy(),
        }
    return descriptor


def generate_header(program: VerifiedProgram, *, foreign_buffer_exports=(), target=TARGET) -> str:
    """Generate a C header for the exact object ABI, including caller-supplied extent bounds."""
    abi = describe_abi(program, foreign_buffer_exports=foreign_buffer_exports, target=target)
    guard = f"HIA_DIRECT_{abi['object_sha256'].upper()}_H"
    lines = [f"#ifndef {guard}", f"#define {guard}", "", "#include <stdint.h>", "",
             "#if !defined(__linux__) || !defined(__x86_64__) || !defined(__LP64__)",
             '#error "HIA declarations require Linux x86-64 SysV LP64"', "#endif", "",
             f"/* Core SHA-256: {abi['core_sha256']}",
             f" * Object SHA-256: {abi['object_sha256']}",
             " * HIA bool has byte values 0 and 1. */"]
    if "borrowed_result" in abi:
        codes = ", ".join(f"{name}={value}" for name, value in _STATUS_CODES.items())
        lines.extend(["/* Borrowed results: (uint32_t)(word >> 32) is the ABI status;",
                      " * on success, (uint32_t)word is the Core result.",
                      f" * ABI status: {codes}. */"])
    for export in abi["exports"]:
        name = export["name"]
        lines.extend(["", f"#ifdef {name}", f'#error "HIA export {name} conflicts with a C macro"', "#endif"])
        if export["abi"] == "borrowed-bytes":
            lines.append(f"/* Each borrowed range is limited to {export['max_extent']} bytes. */")
        params = ", ".join(f"{p['type']} {p['name']}" for p in export["parameters"])
        lines.append(f"{export['return_type']} {name}({params or 'void'});")
    lines.extend(["", f"#endif /* {guard} */", ""])
    return "\n".join(lines)


def _borrowed_arg(text):
    match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)=([0-9]+)", text)
    if not match:
        raise argparse.ArgumentTypeError("expected NAME=EXTENT with a decimal byte count")
    return match[1], int(match[2])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="HIA assembly or structured Core input")
    parser.add_argument("--borrowed", action="append", type=_borrowed_arg, metavar="NAME=EXTENT",
                        default=[], help="explicit borrowed function and byte limit (repeatable)")
    parser.add_argument("--target", choices=[TARGET], default=TARGET)
    parser.add_argument("--format", choices=["header", "json"], default="header")
    parser.add_argument("--output", type=Path, help="new output file; defaults to stdout")
    args = parser.parse_args(argv)
    try:
        raw = read_bounded(args.source)
        program = verify_program(raw) if raw.lstrip().startswith(b"{") else assemble_program(raw)
        options = {"foreign_buffer_exports": tuple(args.borrowed), "target": args.target}
        if args.format == "json":
            output = json.dumps(describe_abi(program, **options), indent=2, sort_keys=True) + "\n"
        else:
            output = generate_header(program, **options)
        if args.output is None:
            sys.stdout.write(output)
        else:
            payload = output.encode("utf-8")
            with tempfile.TemporaryDirectory(dir=args.output.parent) as directory:
                stage = Path(directory) / "declarations"
                stage.write_bytes(payload)
                publish_verified(stage, args.output, payload)
    except (ValueError, OSError, RuntimeError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
