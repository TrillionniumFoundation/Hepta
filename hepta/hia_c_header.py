"""Author hosted C11 declarations for the admitted Linux x86-64 ABI.

describe_abi/generate_header explicitly use the reference emitter.
describe_object_abi/generate_object_header consume supplied object bytes and
their existing build receipt without emitting or executing machine code.
Both routes describe an ABI; neither grants execution or refinement authority.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile

from .artifact_publication import publish_verified
from .hia_agent_assembly import assemble_program
from .hia_native_byte_abi import ABI_ADDRESS, ABI_ALIAS, ABI_EXTENT, ABI_NULL, ABI_OK, LOANS
from .hia_program import VerifiedProgram, verify_program
from .object_symbols import inspect_object_symbols

TARGET = "x86_64-unknown-linux-gnu"
from .hia_program_tools import read_bounded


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
# The public header is consumed as hosted C11/C17. N1570 7.1.3 reserves
# standard external identifiers even before the caller includes their headers.
# Keep these names independent of the compiling host's particular libc.
_C_LIBRARY_NAMES = frozenset("""
    assert errno setlocale localeconv signal raise setjmp longjmp
    offsetof va_arg va_copy va_end va_start NULL
    imaxabs imaxdiv wcstoimax wcstoumax
    feclearexcept fegetexceptflag feraiseexcept fesetexceptflag fetestexcept
    fegetround fesetround fegetenv feholdexcept fesetenv feupdateenv
    atof atoi atol atoll rand srand aligned_alloc calloc free malloc realloc
    abort atexit at_quick_exit exit quick_exit getenv system bsearch qsort
    abs labs llabs div ldiv lldiv mblen mbtowc wctomb mbstowcs wcstombs
    remove rename tmpfile tmpnam fclose fflush fopen freopen setbuf setvbuf
    fprintf fscanf printf scanf snprintf sprintf sscanf vfprintf vfscanf
    vprintf vscanf vsnprintf vsprintf vsscanf fgetc fgets fputc fputs getc
    getchar putc putchar puts ungetc fread fwrite fgetpos fseek fsetpos ftell
    rewind clearerr feof ferror perror
    clock difftime mktime time timespec_get asctime ctime gmtime localtime
    call_once c16rtomb c32rtomb mbrtoc16 mbrtoc32 fwprintf fwscanf swprintf
    swscanf vfwprintf vfwscanf vswprintf vswscanf vwprintf vwscanf wprintf
    wscanf fgetwc fgetws fputwc fputws fwide getwc getwchar putwc putwchar
    ungetwc wmemchr wmemcmp wmemcpy wmemmove wmemset btowc wctob mbsinit
    mbrlen mbrtowc wcrtomb mbsrtowcs wctrans wctype
    fpclassify signbit math_errhandling complex imaginary I
    set_constraint_handler_s abort_handler_s ignore_handler_s
    tmpfile_s tmpnam_s fopen_s freopen_s gets_s fprintf_s fscanf_s printf_s
    scanf_s snprintf_s sprintf_s sscanf_s vfprintf_s vfscanf_s vprintf_s
    vscanf_s vsnprintf_s vsprintf_s vsscanf_s fwprintf_s fwscanf_s swprintf_s
    swscanf_s vfwprintf_s vfwscanf_s vswprintf_s vswscanf_s vwprintf_s
    vwscanf_s wprintf_s wscanf_s snwprintf_s vsnwprintf_s getenv_s bsearch_s
    qsort_s wctomb_s mbstowcs_s wcrtomb_s mbsrtowcs_s asctime_s ctime_s
    gmtime_s localtime_s
    FILE stdin stdout stderr fpos_t sig_atomic_t jmp_buf fenv_t fexcept_t
    div_t ldiv_t lldiv_t imaxdiv_t clock_t time_t size_t ptrdiff_t va_list
    wchar_t wint_t wctrans_t wctype_t mbstate_t char16_t char32_t max_align_t
    float_t double_t once_flag rsize_t errno_t constraint_handler_t
""".split())
# <math.h> and <complex.h> each declare double, float (f) and long double
# (l) versions. New complex families here also cover 7.31.1.
_MATH_STEMS = """
    acos asin atan atan2 cos sin tan acosh asinh atanh cosh sinh tanh exp
    exp2 expm1 frexp ilogb ldexp log log10 log1p log2 logb modf scalbn
    scalbln cbrt fabs hypot pow sqrt erf erfc lgamma tgamma ceil floor
    nearbyint rint lrint llrint round lround llround trunc fmod remainder
    remquo copysign nan nextafter nexttoward fdim fmax fmin fma
    cacos casin catan ccos csin ctan cacosh casinh catanh ccosh csinh ctanh
    cexp clog cabs cpow csqrt carg cimag conj cproj creal
    cerf cerfc cexp2 cexpm1 clog10 clog1p clog2 clgamma ctgamma
""".split()
_C_MATH_NAMES = frozenset(stem + suffix for stem in _MATH_STEMS for suffix in ("", "f", "l"))
# C11 7.31 reserves entire families, e.g. "str" followed by a lowercase
# letter. "str_score" and "log_score" remain ordinary external identifiers.
_C_LIBRARY_PATTERN = re.compile(
    r"(?:is|to|str|mem|wcs|atomic_|memory_|cnd_|mtx_|thrd_|tss_)[a-z].*|"
    r"(?:E[A-Z0-9]|(?:FE_|LC_|SIG_?|ATOMIC_|TIME_)[A-Z]|(?:PRI|SCN)[a-zX]).*|"
    r"u?int\w*_t|U?INT\w*_(?:C|MAX|MIN|WIDTH)|(?:PTRDIFF|SIZE|WCHAR|WINT)_(?:MAX|MIN|WIDTH)"
)
_STATUS_CODES = {"ok": ABI_OK, "extent": ABI_EXTENT, "null": ABI_NULL,
                 "address": ABI_ADDRESS, "alias": ABI_ALIAS}


def _describe_exports(checked, names, bounds, *, target, profile, object_sha256):
    functions = {fn["name"]: fn for fn in checked.as_dict()["functions"]}
    exports = []
    for name in names:
        if name == "main":
            raise ValueError("export 'main' conflicts with the hosted C program entry point")
        if (name.startswith("_") or name in _C_KEYWORDS or name in _C_LIBRARY_NAMES
                or name in _C_MATH_NAMES or _C_LIBRARY_PATTERN.fullmatch(name)):
            raise ValueError(f"export {name!r} conflicts with the hosted C language or standard library namespace")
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
    descriptor = {"schema": "hepta.hia.c-header.v1", "target": target,
                  "profile": profile, "core_sha256": checked.sha256,
                  "input_sha256": checked.input_sha256, "object_sha256": object_sha256, "exports": exports}
    if bounds:
        descriptor["borrowed_result"] = {
            "status_shift": 32, "core_result_bits": 32, "status_codes": _STATUS_CODES.copy(),
        }
    return descriptor


def describe_abi(program: VerifiedProgram, *, foreign_buffer_exports=(), target=TARGET) -> dict:
    """Describe the explicitly selected reference-emitter object's public ABI."""
    if not isinstance(program, VerifiedProgram):
        raise ValueError("expected a verified HIA program")
    checked = verify_program(program)
    from .hia_program_native import emit_program_machine
    try:
        machine = emit_program_machine(checked, foreign_buffer_exports=foreign_buffer_exports, target=target)
    except ValueError as exc:
        if (not foreign_buffer_exports and "requires between 1 and 128 admitted entrypoints" in str(exc)
                and any(p["type"] in LOANS for fn in checked.as_dict()["functions"] for p in fn["params"])):
            hint = "specify the borrowed export name and its max extent (--borrowed NAME=EXTENT)"
            raise ValueError(f"{exc}; {hint}") from exc
        raise
    return _describe_exports(checked, machine.exports, dict(machine.foreign_buffer_exports),
                             target=machine.target, profile=machine.profile, object_sha256=machine.sha256)


def generate_header(program: VerifiedProgram, *, foreign_buffer_exports=(), target=TARGET) -> str:
    """Generate declarations for the explicit reference-emitter object ABI."""
    abi = describe_abi(program, foreign_buffer_exports=foreign_buffer_exports, target=target)
    return _render_header(abi)


def _render_header(abi):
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


_DIRECT_PROFILE = "hepta.hia.program.direct-linux-x86_64.v1"
_BORROWED_PROFILE = "hepta.hia.program.direct-linux-x86_64-borrowed-bytes.v1"
_SELFHOST_PROFILE = "hepta.hia.program.selfhost-elf-linux-x86_64.v1"
_DIRECT_IMPORTS = frozenset({"abort", "calloc", "malloc", "free", "memset", "memcpy", "memmove"})
_MAX_OBJECT_BYTES = 64 * 1024 * 1024
_MAX_RECEIPT_BYTES = 1024 * 1024
_SCALAR_PARAMETERS = frozenset(_C_TYPES) - {"unit"}


def _inventory(value):
    if type(value) is not dict or set(value) != {"defined", "undefined"}:
        raise ValueError("a complete defined/undefined object export inventory is required")
    result = {}
    for key, limit in (("defined", 128), ("undefined", len(_DIRECT_IMPORTS))):
        names = value[key]
        if (type(names) not in (list, tuple, frozenset) or len(names) > limit
                or any(type(name) is not str or not 1 <= len(name) <= 192 for name in names)
                or len(set(names)) != len(names)):
            raise ValueError("invalid or duplicate object inventory names")
        result[key] = sorted(names)
    if not result["defined"]:
        raise ValueError("object inventory contains no public functions")
    return result


def _explicit_bounds(value, checked):
    from .hia_native_byte_abi import MAX_EXTENT, MAX_RANGES
    if type(value) is not tuple or len(value) > 128:
        raise ValueError("borrowed exports require an explicit bounded immutable tuple")
    document = checked.as_dict()
    if value and (checked.structured_bytes is not None or "exports" in document):
        raise ValueError("borrowed exports cannot extend a nominal or scalar export contract")
    functions = {fn["name"]: fn for fn in document["functions"]}
    bounds = {}
    for pair in value:
        if (type(pair) is not tuple or len(pair) != 2 or type(pair[0]) is not str
                or type(pair[1]) is not int or not 1 <= pair[1] <= MAX_EXTENT
                or pair[0] in bounds):
            raise ValueError("invalid or duplicate explicit borrowed export")
        name, extent = pair
        fn = functions.get(name)
        if fn is None:
            raise ValueError("borrowed export names a missing Core function")
        loans = [p for p in fn["params"] if p["type"] in LOANS]
        if (not 1 <= len(loans) <= MAX_RANGES or fn["returns"] != ["u32"]
                or any(p["type"] not in _SCALAR_PARAMETERS | LOANS for p in fn["params"])):
            raise ValueError("borrowed export requires loans, scalar parameters and one u32 result")
        bounds[name] = extent
    return dict(sorted(bounds.items()))


def describe_object_abi(program: VerifiedProgram, object_bytes: bytes, build_receipt: dict, *,
                        export_inventory: dict, foreign_buffer_exports=(), target=TARGET) -> dict:
    """Check supplied object/receipt/Core bindings and describe their closed ABI.

    The object inventory is recomputed independently. Receipt fields and the
    caller's explicit extent selection must agree exactly. Missing ABI facts
    reject; no reference emitter, linker, solver or native execution is used.
    These checks do not prove that the supplied instructions implement Core.
    """
    if not isinstance(program, VerifiedProgram):
        raise ValueError("expected a verified HIA program")
    checked = verify_program(program)
    if target != TARGET:
        raise ValueError("C declarations require Linux x86-64 SysV LP64")
    if type(object_bytes) is not bytes or not 0 < len(object_bytes) <= _MAX_OBJECT_BYTES:
        raise ValueError("object must be bounded immutable nonempty bytes")
    if type(build_receipt) is not dict:
        raise ValueError("a complete object build receipt is required")
    try:
        receipt_bytes = json.dumps(build_receipt, sort_keys=True, separators=(",", ":"),
                                   ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError("build receipt must be bounded JSON data") from exc
    if len(receipt_bytes) > _MAX_RECEIPT_BYTES:
        raise ValueError("build receipt exceeds its byte limit")
    receipt = json.loads(receipt_bytes)
    schema = receipt.get("schema")
    bounds = _explicit_bounds(foreign_buffer_exports, checked)
    if schema == "hepta.hia.program.direct-native.v1":
        expected_profile = _BORROWED_PROFILE if bounds else _DIRECT_PROFILE
        imports = _DIRECT_IMPORTS
        expected_bounds = [[name, extent] for name, extent in bounds.items()]
        if (type(receipt.get("foreign_buffer_exports")) is not list
                or receipt["foreign_buffer_exports"] != expected_bounds
                or any(type(pair) is not list or len(pair) != 2
                       or type(pair[0]) is not str or type(pair[1]) is not int
                       for pair in receipt["foreign_buffer_exports"])):
            raise ValueError("receipt lacks the exact explicit borrowed export/extent selection")
    elif schema == "hepta.hia.program.selfhost-native.v1":
        expected_profile = _SELFHOST_PROFILE
        imports = frozenset({"calloc", "free"})
        if bounds or receipt.get("foreign_buffer_exports", []) != []:
            raise ValueError("selfhost scalar receipt does not admit a borrowed ABI")
    else:
        raise ValueError("unreviewed object receipt schema; exact public ABI facts are required")
    if (receipt.get("ok") is not True or receipt.get("status") != "native_emitted_not_executed"
            or receipt.get("kind") != "object" or receipt.get("target") != target
            or receipt.get("profile") != expected_profile):
        raise ValueError("object receipt status, target, kind or ABI profile differs")
    digest = sha256(object_bytes).hexdigest()
    if (receipt.get("object_sha256") != digest or receipt.get("artifact_sha256") != digest
            or type(receipt.get("artifact_bytes")) is not int
            or receipt["artifact_bytes"] != len(object_bytes)):
        raise ValueError("receipt is not bound to these exact object bytes")
    if (receipt.get("core_sha256") != checked.sha256
            or receipt.get("input_sha256") != checked.input_sha256):
        raise ValueError("receipt is not bound to this reverified Core and input")
    observed = _inventory(inspect_object_symbols(object_bytes, "ELF64", 62))
    supplied = _inventory(export_inventory)
    declared = _inventory(receipt.get("binary_inventory"))
    if observed != supplied or observed != declared:
        raise ValueError("actual, supplied and receipt object inventories differ")
    if not set(observed["undefined"]) <= imports:
        raise ValueError("object imports exceed the declared closed ABI")
    exports = receipt.get("exports")
    if (type(exports) is not list or any(type(name) is not str for name in exports)
            or len(exports) != len(set(exports)) or sorted(exports) != observed["defined"]):
        raise ValueError("receipt export names differ from the actual object")
    functions = {fn["name"]: fn for fn in checked.as_dict()["functions"]}
    scalar = {name for name in checked.scalar_entrypoints
              if all(p["type"] in _SCALAR_PARAMETERS for p in functions[name]["params"])
              and len(functions[name]["returns"]) <= 1
              and all(t in _C_TYPES for t in functions[name]["returns"])}
    if set(exports) != scalar | set(bounds):
        raise ValueError("object exports differ from the admitted scalar and explicit borrowed Core entries")
    descriptor = _describe_exports(checked, observed["defined"], bounds, target=target,
                                   profile=expected_profile, object_sha256=digest)
    descriptor.update(
        schema="hepta.hia.c-header.supplied-object.v1",
        binding_mode="supplied_object",
        build_receipt_canonical_sha256=sha256(receipt_bytes).hexdigest(),
        object_inventory=observed,
        claims={"core_reverified": True, "object_inventory_rechecked": True,
                "receipt_bindings_checked": True, "reference_emitter_used": False,
                "lowering_refinement_proved": False, "native_execution_qualified": False,
                "execution_authority_granted": False},
    )
    return descriptor


def generate_object_header(program: VerifiedProgram, object_bytes: bytes, build_receipt: dict, *,
                           export_inventory: dict, foreign_buffer_exports=(), target=TARGET) -> str:
    """Generate declarations for supplied bytes without invoking an emitter."""
    return _render_header(describe_object_abi(
        program, object_bytes, build_receipt, export_inventory=export_inventory,
        foreign_buffer_exports=foreign_buffer_exports, target=target))


def _borrowed_arg(text):
    match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)=([0-9]+)", text)
    if not match:
        raise argparse.ArgumentTypeError("expected NAME=EXTENT with a decimal byte count")
    return match[1], int(match[2])


def _decode_metadata(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate receipt or inventory field: " + key)
            result[key] = value
        return result
    def invalid_constant(value):
        raise ValueError("nonfinite receipt or inventory value: " + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid_constant)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="HIA assembly or structured Core input")
    parser.add_argument("--borrowed", action="append", type=_borrowed_arg, metavar="NAME=EXTENT",
                        default=[], help="explicit borrowed function and byte limit (repeatable)")
    parser.add_argument("--target", choices=[TARGET], default=TARGET)
    parser.add_argument("--object", type=Path, help="existing ELF object; selects supplied-object mode")
    parser.add_argument("--build-receipt", type=Path, help="that object's complete build receipt")
    parser.add_argument("--export-inventory", type=Path, help="independently observed object symbol inventory")
    parser.add_argument("--expected-object-sha256", help="pin of the existing object")
    parser.add_argument("--expected-build-receipt-sha256", help="pin of the original receipt bytes")
    parser.add_argument("--format", choices=["header", "json"], default="header")
    parser.add_argument("--output", type=Path, help="new output file; defaults to stdout")
    args = parser.parse_args(argv)
    try:
        raw = read_bounded(args.source)
        program = verify_program(raw) if raw.lstrip().startswith(b"{") else assemble_program(raw)
        options = {"foreign_buffer_exports": tuple(args.borrowed), "target": args.target}
        selected = (args.object, args.build_receipt, args.export_inventory,
                    args.expected_object_sha256, args.expected_build_receipt_sha256)
        if any(value is not None for value in selected):
            if any(value is None for value in selected):
                raise ValueError("supplied-object mode requires object, receipt, inventory and both SHA-256 pins")
            obj = read_bounded(args.object, _MAX_OBJECT_BYTES)
            receipt_raw = read_bounded(args.build_receipt, _MAX_RECEIPT_BYTES)
            for raw, expected in ((obj, args.expected_object_sha256),
                                  (receipt_raw, args.expected_build_receipt_sha256)):
                if (not re.fullmatch(r"[0-9a-f]{64}", expected)
                        or sha256(raw).hexdigest() != expected):
                    raise ValueError("supplied object or receipt differs from its SHA-256 pin")
            receipt = _decode_metadata(receipt_raw)
            inventory = _decode_metadata(read_bounded(args.export_inventory, 65536))
            abi = describe_object_abi(program, obj, receipt, export_inventory=inventory, **options)
        else:
            abi = describe_abi(program, **options)
        output = (json.dumps(abi, indent=2, sort_keys=True) + "\n"
                  if args.format == "json" else _render_header(abi))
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
