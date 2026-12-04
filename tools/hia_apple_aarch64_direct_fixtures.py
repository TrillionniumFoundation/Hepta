"""Frozen Apple ABI cases plus the unchanged Linux business-case inventory.

The target caller reuses exact pinned finite allocator/observer source, with
explicit counted substitutions for process exit, write and entrypoint. Seven
runtime names are prefixed so dyld's allocator is never interposed.
"""
from __future__ import annotations
from hashlib import sha256
from . import hia_aarch64_direct_linux_fixtures as linux

_EXIT_START = "__attribute__((noreturn)) static void hepta_exit(hepta_u32 code) {\n"
_EXIT_END = "    __builtin_unreachable();\n}\n"
_WRITE = """    register long x0 __asm__("x0") = 1;
    register const char *x1 __asm__("x1") = text;
    register hepta_size x2 __asm__("x2") = used;
    register long x8 __asm__("x8") = 64;
    __asm__ volatile("svc 0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x8) : "memory");
    if (x0 != (long)used) hepta_exit(40);
"""
_ENTRY = "__attribute__((noreturn)) void _start(void) { hepta_exit((hepta_u32)smoke()); }"
IMPORT_NAMES = ("abort", "calloc", "malloc", "free", "memset", "memcpy", "memmove")


def driver(scenario):
    text, exports = linux.driver(
        scenario["document"], scenario["rows"], scenario["counters"],
        kind=scenario["runtime"], leak=scenario["leak_control"])
    if text.count(_EXIT_START) != 1 or text.count(_EXIT_END) != 1:
        raise ValueError("retained finite process-exit source changed")
    begin, end = text.index(_EXIT_START), text.index(_EXIT_END) + len(_EXIT_END)
    old_exit = text[begin:end]
    if 'register long x8 __asm__("x8") = 93;' not in old_exit:
        raise ValueError("retained Linux exit is not the frozen boundary")
    text = text[:begin] + _EXIT_START + "    _Exit((int)code);\n}\n" + text[end:]
    if text.count(_WRITE) != 2 or text.count(_ENTRY) != 1:
        raise ValueError("retained write/entry source changed")
    text = text.replace(_WRITE, "    if (write(1, text, used) != (long)used) hepta_exit(40);\n")
    text = text.replace(_ENTRY, "int main(void) { return smoke(); }")
    prefix = "#include <stdlib.h>\n#include <unistd.h>\n"
    prefix += "#if !defined(__APPLE__) || !defined(__aarch64__)\n#error requires Apple arm64\n#endif\n"
    prefix += "".join("#define " + name + " hia_apple_rt_" + name + "\n" for name in IMPORT_NAMES)
    return prefix + text, exports


def apple_abi_scenarios():
    from tools.qualify_hia_program import function, block, ret
    types = ["u64", "i64", "u32", "i32", "u16", "i16", "u8", "i8",
             "i8", "u8", "i16", "u16", "i32", "u32", "i64", "u64", "bool", "u8"]
    boundary = ["u64"] * 8 + ["u64", "u32", "u16", "u8", "u8"]
    inventories = (
        ("apple-mixed-scalar-stack", types,
         [0xffffffffffffffff, -(1 << 63), 0xffffffff, -(1 << 31), 65535, -32768, 255, -128,
          -117, 239, -23456, 54321, -123456789, 0xfedcba98, -(1 << 62), 0xfedcba9876543210, True, 173]),
        ("apple-last-byte-stack-boundary", boundary,
         [11, 22, 33, 44, 55, 66, 77, 88, 0xfedcba9876543210, 0x89abcdef, 0xabcd, 0xef, 0x97]),
    )
    result = []
    for name, types, first in inventories:
        params = [("a" + str(i), typ) for i, typ in enumerate(types)]
        functions = [function("pick_" + str(i), params, [typ], [], [
            block("entry", params, [], ret("a" + str(i)))]) for i, typ in enumerate(types)]
        document = {"schema": "hepta.hia.program.v1", "module": name.replace("-", "_"),
                    "functions": functions,
                    "exports": ["pick_" + str(i) for i in range(len(types))]}
        vectors = [first, [False if t == "bool" else 0 for t in types],
                   [True if t == "bool" else (-1 if t.startswith("i") else 1) for t in types]]
        rows = [linux.row("pick_" + str(index), values, values[index])
                for values in vectors for index in range(len(types))]
        result.append({"name": name, "document": document, "rows": rows, "counters": [0, 0, 0, 0],
                       "runtime": "single", "leak_control": False, "expected_returncode": 0})
    return result


def scenarios():
    original = linux.scenarios()
    return original + apple_abi_scenarios()

