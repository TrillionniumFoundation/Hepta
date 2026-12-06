"""Independent finite C callers for direct Linux AArch64 qualification.

Original 17 ABI cases and reviewed one-/eight-slot runtime bytes are retained.
C implements the finite caller and allocator only; it never implements the HIA
business program. All inputs, expected answers and failures are authored before
the direct object emitter runs.
"""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_PINS = {
    "single": ("examples/hia_program/finite_aarch64_runtime.c",
               "5caa9cbc33df5734626ff17045159add08b850abceb021b038ddb110db6f402c"),
    "multi": ("examples/hia_program/finite_aarch64_multi_runtime.c",
              "c0fa3bbee8f3d792908854bd3cde4428fb3876beff55f729278739b2341fc4a3"),
}
MARKER = b"/* Exact selected Hepta export; unlike the synthetic stub, invoked for real. */"
TYPES = {**{f"{sign}{bits}": f"__{prefix}{bits}_TYPE__"
           for sign, prefix in (("i", "INT"), ("u", "UINT"))
           for bits in (8, 16, 32, 64)},
         "usize": "__SIZE_TYPE__", "isize": "__PTRDIFF_TYPE__", "bool": "_Bool"}
MATRIX_CASES = (
    ("fill_sum", (16, 7), 112),
    ("fill_sum", (0, 255), 0),
    ("fill_sum", (128, 3), 384),
    ("fill_sum", (4096, 1), 4096),
    ("try_capacity", (16,), 16),
    ("try_capacity", (5000,), 99),
    ("try_capacity", (0,), 0),
    ("try_capacity", ((1 << 64) - 1,), 99),
    ("scalar_mix", (12, 3, True), 26),
    ("scalar_mix", (-8, 7, False), -8),
    ("tuple_call", (8, 23), 15),
    ("bool_gate", (False, True), True),
    ("bool_gate", (False, False), False),
    ("int_add_wrap_u32", ((1 << 32) - 1, 1), 0),
    ("int_div_checked_i64", (-1024, 7), -146),
    ("int_shr_checked_i64", (-1024, 3), -128),
    ("cast_i8_u64", (255,), -1),
)
ADAPTER = r"""
/* The standalone Core requests zero-filled bytes through this exact adapter. */
__attribute__((noinline)) void *calloc(hepta_size count, hepta_size width) {
    if (width && count > ((hepta_size)-1) / width) {
        ++denied_allocations;
        return (void *)0;
    }
    hepta_size bytes = count * width;
    void *result = malloc(bytes);
    if (result) memset(result, 0, bytes);
    return result;
}

static void write_counters(void) {
    char text[96];
    hepta_size used = 0;
    const char prefix[] = "HIA_AARCH64 resources ";
    for (hepta_size i = 0; i < sizeof(prefix) - 1; ++i) text[used++] = prefix[i];
    hepta_u32 values[4] = {successful_allocations, releases, outstanding, denied_allocations};
    for (hepta_size i = 0; i < 4; ++i) {
        char digits[10];
        hepta_size n = 0;
        hepta_u32 v = values[i];
        do { digits[n++] = (char)('0' + v % 10); v /= 10; } while (v);
        while (n) text[used++] = digits[--n];
        text[used++] = i == 3 ? '\n' : ' ';
    }
    register long x0 __asm__("x0") = 1;
    register const char *x1 __asm__("x1") = text;
    register hepta_size x2 __asm__("x2") = used;
    register long x8 __asm__("x8") = 64;
    __asm__ volatile("svc 0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x8) : "memory");
    if (x0 != (long)used) hepta_exit(40);
}
"""
OBSERVER = r"""
static void trace_case(hepta_u32 index, hepta_u64 value) {
    char text[128]; hepta_size used = 0;
    const char prefix[] = "HIA_DIRECT_AARCH64 case ";
    for (hepta_size i = 0; i < sizeof(prefix)-1; ++i) text[used++] = prefix[i];
    hepta_u64 values[2] = {index, value};
    for (hepta_size i = 0; i < 2; ++i) {
        char digits[20]; hepta_size n = 0; hepta_u64 v = values[i];
        do { digits[n++] = (char)('0' + v % 10); v /= 10; } while (v);
        while (n) text[used++] = digits[--n];
        text[used++] = i == 1 ? '\n' : ' ';
    }
    register long x0 __asm__("x0") = 1;
    register const char *x1 __asm__("x1") = text;
    register hepta_size x2 __asm__("x2") = used;
    register long x8 __asm__("x8") = 64;
    __asm__ volatile("svc 0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x8) : "memory");
    if (x0 != (long)used) hepta_exit(40);
}
"""
LINKER_SCRIPT = """ENTRY(_start)
PHDRS {
  text PT_LOAD FILEHDR PHDRS FLAGS(5);
  data PT_LOAD FLAGS(6);
  stack PT_GNU_STACK FLAGS(6);
}
SECTIONS {
  . = 0x400000 + SIZEOF_HEADERS;
  .text : { *(.text .text.*) } :text
  .rodata : { *(.rodata .rodata.*) } :text
  . = ALIGN(0x10000);
  .data : { *(.data .data.*) } :data
  .bss : { *(.bss .bss.*) *(COMMON) } :data
  /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
"""


def runtime_prefix(kind, *, leak=False):
    name, digest = RUNTIME_PINS[kind]
    path = ROOT / name
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= 16384:
            raise ValueError("runtime is not a bounded ordinary file")
        raw = os.read(descriptor, 16385)
        after = os.fstat(descriptor)
        fields = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")
        if any(getattr(before, k) != getattr(after, k) or
               getattr(before, k) != getattr(path.lstat(), k) for k in fields):
            raise ValueError("runtime source changed during read")
    finally:
        os.close(descriptor)
    if len(raw) != before.st_size or sha256(raw).hexdigest() != digest:
        raise ValueError("runtime source differs from its reviewed byte identity")
    if kind == "single":
        if raw.count(MARKER) != 1: raise ValueError("finite source marker changed")
        raw = raw.split(MARKER)[0]
    prefix = raw.decode("ascii")
    if leak:
        if kind != "multi": raise ValueError("leak control needs the retained eight slots")
        start = prefix.index("__attribute__((noinline)) void free(void *p) {")
        end = prefix.index("__attribute__((noinline)) void *memset", start)
        prefix = prefix[:start] + "__attribute__((noinline)) void free(void *p) { (void)p; }\n" + prefix[end:]
    return prefix


def literal(value, typ):
    if typ not in TYPES or type(value) not in (int, bool):
        raise ValueError("unreviewed scalar C literal")
    if typ == "bool":
        if type(value) is not bool: raise ValueError("boolean literal must be exact")
        raw = "1" if value else "0"
    elif value >= 0:
        raw = str(value) + "ULL"
    else:
        raw = "(-" + str(-value - 1) + "LL - 1LL)"
    return "((" + TYPES[typ] + ")" + raw + ")"


def driver(document, rows, counters, *, kind="single", leak=False):
    functions = {fn["name"]: fn for fn in document["functions"]}
    required = sorted({row["name"] for row in rows})
    declarations = []
    for name in required:
        fn = functions[name]
        if len(fn["returns"]) != 1 or fn["returns"][0] not in TYPES:
            raise ValueError("finite caller requires one primitive scalar result")
        declarations.append("extern " + TYPES[fn["returns"][0]] + " " + name + "(" +
                            ", ".join(TYPES[p["type"]] for p in fn["params"]) + ");")
    lines = ["static int smoke(void) {", "    if (!memory_primitives_ok()) return 39;"]
    for index, row in enumerate(rows):
        fn = functions[row["name"]]
        params, result_type = [p["type"] for p in fn["params"]], fn["returns"][0]
        if len(params) != len(row["arguments"]): raise ValueError("ABI arity changed")
        if kind == "multi":
            lines.append("    failure_countdown = " + str(row.get("failure") or 0) + ";")
        call = row["name"] + "(" + ", ".join(literal(v, t) for v, t in zip(row["arguments"], params)) + ")"
        name = "value_" + str(index)
        lines += ["    " + TYPES[result_type] + " " + name + " = " + call + ";",
                  "    trace_case(" + str(index) + ", (hepta_u64)" + name + ");"]
        if row.get("trap"):
            if len(rows) != 1: raise ValueError("a terminal trap needs its own process")
            lines.append("    return 41;")
        else:
            # 11 is the original first matrix failure. Other groups use the
            # same bounded nonzero result code; recorded trace identifies row.
            lines.append("    if (" + name + " != " + literal(row["expected"], result_type) +
                         ") return " + str(11 + min(index, 26)) + ";")
    lines.append("    write_counters();")
    if counters is not None:
        if len(counters) != 4: raise ValueError("counter denominator changed")
        fields = ("successful_allocations", "releases", "outstanding", "denied_allocations")
        lines.append("    if (" + " || ".join(name + " != " + str(value)
                     for name, value in zip(fields, counters)) + ") return 38;")
    lines += ["    return 0;", "}",
              "__attribute__((noreturn)) void _start(void) { hepta_exit((hepta_u32)smoke()); }"]
    return runtime_prefix(kind, leak=leak) + ADAPTER + OBSERVER + "\n".join(declarations + lines) + "\n", required


def row(name, arguments, expected, *, failure=None):
    return {"name": name, "arguments": list(arguments), "expected": expected, "failure": failure}


def selected_document(document, rows):
    copied = deepcopy(document)
    copied["exports"] = sorted({value["name"] for value in rows})
    return copied


def scenarios():
    from hepta.hia_program import verify_program
    from hepta.hia_program_runtime import execute_program
    from tests.test_hia_program_native import scalar_document
    from tests.test_hia_returned_loans import (
        loan_program, multiple_shared, swapped_mutable, fallible_return_program)
    from tests.test_hia_core_workspace_pipeline import sha256_project
    from tools.hia_word_memory_cases import owned_program, ORDERS, expected
    values = []
    def add(name, document, rows, counters, *, kind="single", leak=False, returncode=0):
        selected = selected_document(document, rows)
        verify_program(selected)
        values.append({"name": name, "document": selected, "rows": rows,
                       "counters": counters, "runtime": kind, "leak_control": leak,
                       "expected_returncode": returncode})

    base = scalar_document()
    # The old finite AArch64 case table names this capacity probe, while the
    # shared scalar fixture has no such function. Author its complete primitive
    # body explicitly; never replace the independently fixed expected answers.
    from tools.qualify_hia_program import function, block, operation, constant, ret
    params = [("size", "usize")]
    base["functions"].append(function("try_capacity", params, ["u64"], ["alloc"], [
        block("entry", params, [
            operation("buffer.try_new", ["size"], [("owner","buffer"),("ok","bool")]),
            operation("buffer.len", ["owner"], [("length","usize")]),
            operation("owner.drop", ["owner"]),
            operation("int.cast", ["length"], [("wide","u64")], mode="wrap"),
            constant("failure_value", "u64", 99),
            operation("select", ["ok","wide","failure_value"], [("answer","u64")]),
        ], ret("answer"))]))
    matrix = [row(name, arguments, answer) for name, arguments, answer in MATRIX_CASES]
    for arguments in ((-128,65535,-(1<<31),(1<<64)-1,255,-32768,-(1<<63),(1<<32)-1,True),
                      (127,0,(1<<31)-1,9,0,32767,(1<<63)-1,0,False),
                      (0,1,-1,2,3,-4,5,6,True)):
        answer = (sum(arguments[:8]) + 99 * arguments[8]) & ((1<<64)-1)
        for name in ("nine_arguments", "call_nine"):
            matrix.append(row(name, arguments, answer))
    for count in (0,1,2,17):
        matrix.append(row("edge_swap", [7,11,count], 11007 if count % 2 else 7011))
    add("abi-matrix-single", base, matrix, [4,4,0,1])
    add("abi-matrix-multi", base, matrix, [4,4,0,1], kind="multi")
    wrong = deepcopy(base)
    fill = next(fn for fn in wrong["functions"] if fn["name"] == "fill_sum")
    target, = [op for block in fill["blocks"] for op in block["ops"]
               if op["op"] == "const" and op["out"] == [{"name":"zero_sum","type":"u64"}]]
    target["attrs"]["value"] = 1
    add("wrong-sum-rejected", wrong, matrix, [4,4,0,1], returncode=11)
    add("unreleased-runtime-rejected", base, matrix, [4,4,0,1],
        kind="multi", leak=True, returncode=38)
    trap = {"name":"bounds_trap","arguments":[1],"trap":True}
    add("bounds-trap", base, [trap], None, returncode=134)

    words = owned_program()
    word_rows = []
    for order in ORDERS:
        for size in (8,9,17,32):
            for offset in sorted({0,min(1,size-8),size-8}):
                for value in (0,0x0123456789abcdef,(1<<64)-1):
                    for mode, probe in (("load",0),("store",offset),("store",offset+7)):
                        arguments = [size,offset,value,probe]
                        word_rows.append(row(mode+"_"+order, arguments, expected(mode,order,*arguments)))
    add("word-memory-values", words, word_rows, [len(word_rows),len(word_rows),0,0])
    for order in ORDERS:
        for index,(size,offset) in enumerate(((0,0),(7,0),(8,1),(17,10),(32,1<<32),(32,(1<<64)-1))):
            for mode in ("load","store"):
                add("word-trap-"+order+"-"+mode+"-"+str(index), words,
                    [{"name":mode+"_"+order,"arguments":[size,offset,91,0],"trap":True}],
                    None, returncode=134)

    def vm_rows(document, requests):
        checked = verify_program(document)
        rows = []; allocations = denied = 0
        for name,arguments,failure in requests:
            answer = execute_program(checked,name,arguments,allocation_fail_at=failure)
            resources = answer["resources"]
            if any(resources.get(key,0) for key in ("live_owners","live_local_loans","live_chains","live_chain_nodes")):
                raise ValueError("VM oracle did not close its resources")
            allocations += resources["allocations"]
            denied += resources["allocation_attempts"] - resources["allocations"]
            rows.append(row(name,arguments,answer["result"],failure=failure))
        return rows, [allocations,allocations,0,denied]

    chain = json.loads((ROOT/"examples/hia_recursive_chain/core_v7.hepta").read_text())
    requests = [(name,[count],None) for count in (0,1,2,3)
                for name in ("chain_checksum","chain_cancel","chain_head_update","chain_empty_payloads")]
    requests += [("chain_empty_pop",[],None)]
    requests += [(name,[3],failure) for failure in range(1,7)
                 for name in ("chain_checksum","chain_cancel")]
    requests += [("chain_recover",[count],failure) for count in (0,1,2)
                 for failure in (None,2*count+2)]
    requests += [("chain_empty_payloads",[3],failure) for failure in range(1,4)]
    rows,counters = vm_rows(chain,requests)
    add("recursive-chain-eight-slot",chain,rows,counters,kind="multi")

    loans = {"schema":"hepta.hia.program.v8","module":"aarch64_returned_loans","functions":[]}
    requests = []
    for mode in ("read","mut"):
        for construction in ("forward","child","cfg","recursive"):
            source = loan_program(mode,construction)
            loans["functions"] += source["functions"]
            requests += [(source["exports"][0],[byte and 17 or 1,byte],None) for byte in (0,127,255)]
    for source,args,failures in ((multiple_shared(),[127],(None,)),
                                 (swapped_mutable(),[],(None,)),
                                 (fallible_return_program(),[],(None,2))):
        loans["functions"] += source["functions"]
        requests += [(source["exports"][0],args,failure) for failure in failures]
    rows,counters = vm_rows(loans,requests)
    add("returned-loans-eight-slot",loans,rows,counters,kind="multi")

    cases = ((0,0),(0,1),(0xa5,55),(0xa5,56),(0xff,63),(0x61,64),(0x61,65),(0x7f,127),(0x31,128))
    for word_memory in (False,True):
        workspace,checked = sha256_project(word_memory=word_memory)
        if len(workspace["modules"]) != 3: raise ValueError("shipping business module denominator changed")
        rows=[]; allocations=0
        for byte,length in cases:
            digest=sha256(bytes([byte])*length).digest()
            for word in range(4):
                rows.append(row("digest",[byte,length,word],int.from_bytes(digest[word*8:word*8+8],"little")))
                allocations += 2 + (length != 0)
        add("shipping-sha256-"+("word" if word_memory else "byte"),checked.as_dict(),
            rows,[allocations,allocations,0,0],kind="multi")
    return values
