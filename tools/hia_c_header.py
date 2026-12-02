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
