"""Android observers around unchanged word cases and original integer cases.

The word documents, rows, caller assertions and allocation counters come from
the existing AArch64 word gate. Arithmetic uses the original qualification
functions and requests, with independent Core VM results/traps before emission.
Only finite caller entry/exit and public-call observation hooks are added.
"""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import json
import re

from tools.hia_aarch64_main_fixtures import ADAPTER, OBSERVER, TYPES, driver, literal, runtime_prefix
from tools.hia_aarch64_word_memory_fixtures import (
    borrowed_case, borrowed_rows, bounds_case, bounds_rows, owned_case,
)

# The five original scalar failures from qualify_hia_program.py. Its owned byte
# bounds failure is separately covered by the unchanged 40 word-bounds cases.
ARITHMETIC_TRAPS = (
    ("overflow_trap", (255,), "overflow"),
    ("int_div_checked_i32", (7, 0), "division_by_zero"),
    ("int_rem_checked_i64", (-(1 << 63), -1), "overflow"),
    ("int_shl_checked_u8", (1, 8), "overflow"),
    ("scalar_mix", (1 << 31, 0, True), "overflow"),
)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def arithmetic_specs():
    from hepta.hia_program import verify_program
    from hepta.hia_program_runtime import execute_program, HIAProgramTrap
    from tools.qualify_hia_program import qualification_cases, qualification_program
    original = qualification_program()
    requests = [(name, arguments) for name, arguments in qualification_cases()
                if name.startswith(("int_", "bit_", "cast_"))
                or name in ("sum_to", "invoke_sum", "scalar_mix", "bool_gate")]
    selected = {name for name, _ in requests} | {name for name, _, _ in ARITHMETIC_TRAPS}
    document = deepcopy(original)
    document["functions"] = [fn for fn in document["functions"] if fn["name"] in selected]
    document["exports"] = sorted(selected)
    checked = verify_program(document)
    rows = []
    for name, arguments in requests:
        answer = execute_program(checked, name, arguments)
        if answer["status"] != "returned" or answer["resources"]["allocations"] != 0:
            raise ValueError("original arithmetic must return without an allocation")
        rows.append({"name": name, "arguments": arguments, "expected": answer["result"]})
    caller, _ = driver(document, rows, (0, 0, 0, 0), kind="multi")
    expected = ["HIA_DIRECT_AARCH64 case " + str(i) + " " + str(row["expected"] & ((1 << 64) - 1))
                for i, row in enumerate(rows)] + ["HIA_AARCH64 resources 0 0 0 0"]
    specs = [{"name": "checked-arithmetic", "document": document, "rows": rows,
              "caller": caller, "expected_lines": expected, "foreign": (), "trap": False}]
    functions = {fn["name"]: fn for fn in document["functions"]}
    for index, (name, arguments, code) in enumerate(ARITHMETIC_TRAPS):
        try:
            execute_program(checked, name, list(arguments))
        except HIAProgramTrap as error:
            if error.code != code:
                raise ValueError("original arithmetic trap kind differs") from error
        else:
            raise ValueError("required original arithmetic trap returned")
        fn = functions[name]
        prefix = runtime_prefix("multi")
        abort = "__attribute__((noreturn)) void abort(void) { hepta_exit(134); }"
        if prefix.count(abort) != 1:
            raise ValueError("exact reviewed runtime abort required")
        prefix = prefix.replace(abort, "__attribute__((noreturn)) void checked_abort(void);\n"
                               "__attribute__((noreturn)) void abort(void) { checked_abort(); }")
        call = name + "(" + ", ".join(literal(value, param["type"])
                for value, param in zip(arguments, fn["params"])) + ")"
        declaration = "extern " + TYPES[fn["returns"][0]] + " " + name + "(" + ", ".join(
            TYPES[p["type"]] for p in fn["params"]) + ");\n"
        caller = prefix + ADAPTER + OBSERVER + declaration + """
static volatile hepta_u32 requested;
__attribute__((noreturn)) void checked_abort(void) {
    if (requested != 1 || successful_allocations || releases || outstanding || denied_allocations)
        hepta_exit(50);
    trace_case(0, 134);
    write_counters();
    hepta_exit(0);
}
__attribute__((noreturn)) void _start(void) {
    if (!memory_primitives_ok()) hepta_exit(39);
    requested = 1;
""" + "    (void)" + call + ";\n    hepta_exit(55);\n}\n"
        specs.append({"name": "checked-trap-" + str(index), "document": document,
            "caller": caller, "foreign": (), "trap": True, "trap_kind": code,
            "rows": [{"name": name, "arguments": list(arguments), "expected": 134}],
            "expected_lines": ["HIA_DIRECT_AARCH64 case 0 134", "HIA_AARCH64 resources 0 0 0 0"]})
    return specs


def scenarios():
    owned = owned_case()
    owned.update(trap=False)
    borrowed = borrowed_case(borrowed_rows())
    borrowed.update(trap=False, rows=[{"name": "f0", "expected": 8} for _ in borrowed_rows()])
    specs = [owned, borrowed]
    for index, row in enumerate(bounds_rows()):
        spec = bounds_case(index, row)
        spec.update(trap=True, rows=[{"name": "f0", "expected": 134}], bounds_input=row)
        specs.append(spec)
    specs.extend(arithmetic_specs())
    if len(specs) != 48 or sum(len(s["rows"]) for s in specs) != 720:
        raise ValueError("retained finite Android denominator changed")
    return specs


def observed_caller(spec):
    original = spec["caller"]
    marker = "__attribute__((noreturn)) static void hepta_exit(hepta_u32 code) {"
    if original.count(marker) != 1 or original.count("void _start(void)") != 1:
        raise ValueError("one original finite caller exit and entry required")
    result = "extern void hia_observer_finish(__UINT32_TYPE__);\n" + original.replace(
        marker, marker + "\n    hia_observer_finish(code);", 1)
    # A CPP rename changes only this independent caller's references. The HIA
    # objects and original fixture documents/expected values remain untouched.
    names = sorted({row["name"] for row in spec["rows"]})
    if any(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name) is None for name in names):
        raise ValueError("ordinary finite public symbol names required")
    return result, ["-D_start=hia_case_start", *["-D" + name + "=hia_observe_" + name for name in names]]


def wrappers(document, foreign):
    selected = dict(foreign) if foreign else {name: None for name in document["exports"]}
    lines = ["typedef __UINT64_TYPE__ word;", "typedef __UINTPTR_TYPE__ pointer;",
             "extern word hia_observer_call(word, const word *);"]
    for fn in document["functions"]:
        if fn["name"] not in selected:
            continue
        params = []
        for param in fn["params"]:
            typ = param["type"]
            params.extend((["const unsigned char *", "__SIZE_TYPE__"] if typ == "readbuf" else
                           ["unsigned char *", "__SIZE_TYPE__"]) if typ in ("readbuf", "mutbuf")
                          else [TYPES[typ]])
        if len(params) > 6:
            raise ValueError("this observer covers at most six integer argument words")
        result = "word" if foreign else TYPES[fn["returns"][0]]
        declaration = ", ".join(typ + " a" + str(i) for i, typ in enumerate(params)) or "void"
        name = fn["name"]
        values = ["(word)(pointer)a" + str(i) if "*" in typ else "(word)a" + str(i)
                  for i, typ in enumerate(params)] + ["0"] * (6 - len(params))
        lines += ["extern " + result + " " + name + "(" + declaration + ");",
            result + " hia_observe_" + name + "(" + declaration + ") {",
            "    const word arguments[6] = {" + ",".join(values) + "};",
            "    return (" + result + ")hia_observer_call((word)(pointer)&" + name + ", arguments);", "}"]
    return "\n".join(lines) + "\n"


def fixture_files(specs):
    files = {}
    for spec in specs:
        name = spec["name"]
        files[name + ".core.json"] = canonical(spec["document"])
        files[name + ".caller.c"] = spec["caller"].encode()
        files[name + ".cases.json"] = canonical({key: value for key, value in spec.items()
            if key not in ("document", "caller")})
    files["word-inputs.json"] = canonical({"borrowed": borrowed_rows(), "bounds": bounds_rows()})
    return files


def fixture_hashes(specs):
    return {name: sha256(raw).hexdigest() for name, raw in fixture_files(specs).items()}
