"""Independent finite borrowed-buffer inputs for both physical ARM64 observers.

Expected bytes/statuses are fixed arithmetic on caller-owned buffers. They are
not obtained from the HIA emitter. The same immutable Core/case bytes are used
for Mach-O and ELF; operating-system mapping and execution evidence stays apart.
"""
from __future__ import annotations
from hashlib import sha256
import json

EXTENT = 4096
GUARD = 16
CAPACITY = EXTENT + 2 * GUARD
BUFFERS = 2


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def parameter(name, typ):
    return {"name": name, "type": typ}


def operation(op, args=(), out=(), **attrs):
    return {"op": op, "args": list(args), "out": [parameter(*x) for x in out], "attrs": attrs}


def constant(name, typ, value):
    return operation("const", out=[(name, typ)], value=value)


def block(name, params, ops, term):
    return {"id": name, "params": [parameter(*p) for p in params], "ops": ops, "term": term}


def branch(condition, left, right):
    return {"op": "branch", "cond": condition,
            "then": {"target": left[0], "args": list(left[1:])},
            "else": {"target": right[0], "args": list(right[1:])}}


def returned(*values):
    return {"op": "ret", "values": list(values)}


def document(name, params, effects, blocks):
    return {"schema": "hepta.hia.program.v8", "module": "portable_borrowed_" + name,
            "functions": [{"name": name, "params": [parameter(*p) for p in params],
                           "returns": ["u32"], "effects": effects,
                           "entry": "entry", "blocks": blocks}]}


def byte(buffer, index):
    return (index * 137 + 23 + 67 * buffer) & 255


def initial(buffer):
    return bytes([0xA0 + buffer] * GUARD) + bytes(
        byte(buffer, index) for index in range(EXTENT)) + bytes([0xD0 + buffer] * GUARD)


def pointer(buffer, offset=0):
    return {"buffer": buffer, "offset": offset}


def case(name, arguments, expected, *, writes=(), scope):
    return {"name": name, "arguments": arguments, "expected": expected,
            "writes": [{"buffer": b, "index": at, "value": value} for b, at, value in writes],
            "scope": scope}


def fixtures():
    p = [("input", "readbuf"), ("index", "usize")]
    read = document("hia_borrowed_read", p, ["read", "trap"], [
        block("entry", p, [operation("buffer.len", ["input"], [("n", "usize")]),
            operation("compare.lt", ["index", "n"], [("fits", "bool")])],
            branch("fits", ("read", "input", "index"), ("error",))),
        block("read", [("buf", "readbuf"), ("at", "usize")], [
            operation("buffer.load", ["buf", "at"], [("value", "u8")]),
            operation("int.cast", ["value"], [("answer", "u32")], mode="wrap")], returned("answer")),
        block("error", [], [constant("bad", "u32", 7)], returned("bad")),
    ])
    p = [("output", "mutbuf"), ("index", "usize"), ("delta", "u8"), ("active", "bool")]
    update = document("hia_borrowed_update", p, ["read", "write", "trap"], [
        block("entry", p, [operation("buffer.len", ["output"], [("n", "usize")]),
            operation("compare.lt", ["index", "n"], [("fits", "bool")]),
            operation("bool.and", ["active", "fits"], [("go", "bool")])],
            branch("go", ("write", "output", "index", "delta"), ("error",))),
        block("write", [("buf", "mutbuf"), ("at", "usize"), ("d", "u8")], [
            operation("buffer.load", ["buf", "at"], [("old", "u8")]),
            operation("int.add.wrap", ["old", "d"], [("new", "u8")]),
            operation("buffer.store", ["buf", "at", "new"]),
            operation("int.cast", ["new"], [("answer", "u32")], mode="wrap")], returned("answer")),
        block("error", [], [constant("bad", "u32", 7)], returned("bad")),
    ])
    p = [("source", "readbuf"), ("destination", "mutbuf"), ("index", "usize")]
    copy = document("hia_borrowed_copy_one", p, ["read", "write", "trap"], [
        block("entry", p, [operation("buffer.len", ["source"], [("n", "usize")]),
            operation("buffer.len", ["destination"], [("m", "usize")]),
            operation("compare.lt", ["index", "n"], [("readable", "bool")]),
            operation("compare.lt", ["index", "m"], [("writable", "bool")]),
            operation("bool.and", ["readable", "writable"], [("go", "bool")])],
            branch("go", ("copy", "source", "destination", "index"), ("error",))),
        block("copy", [("s", "readbuf"), ("d", "mutbuf"), ("at", "usize")], [
            operation("buffer.load", ["s", "at"], [("value", "u8")]),
            operation("buffer.store", ["d", "at", "value"]),
            operation("int.cast", ["value"], [("answer", "u32")], mode="wrap")], returned("answer")),
        block("error", [], [constant("bad", "u32", 7)], returned("bad")),
    ])
    p = [("left", "readbuf"), ("right", "readbuf")]
    shared = document("hia_borrowed_shared", p, ["read", "trap"], [
        block("entry", p, [operation("buffer.len", ["left"], [("n", "usize")]),
            operation("buffer.len", ["right"], [("m", "usize")]), constant("zero", "usize", 0),
            operation("compare.gt", ["n", "zero"], [("left_nonempty", "bool")]),
            operation("compare.gt", ["m", "zero"], [("right_nonempty", "bool")]),
            operation("bool.and", ["left_nonempty", "right_nonempty"], [("go", "bool")])],
            branch("go", ("read", "left", "right"), ("error",))),
        block("read", [("a", "readbuf"), ("b", "readbuf")], [
            constant("at", "usize", 0), operation("buffer.load", ["a", "at"], [("x", "u8")]),
            operation("buffer.load", ["b", "at"], [("y", "u8")]),
            operation("int.cast", ["x"], [("xx", "u32")], mode="wrap"),
            operation("int.cast", ["y"], [("yy", "u32")], mode="wrap"),
            operation("int.add.wrap", ["xx", "yy"], [("answer", "u32")])], returned("answer")),
        block("error", [], [constant("bad", "u32", 7)], returned("bad")),
    ])
    p = [("input", "readbuf"), ("status", "u32")]
    status = document("hia_borrowed_status", p, [], [block("entry", p, [], returned("status"))])
    read_cases = [
        case("read-first", [pointer(0), EXTENT, 0], byte(0, 0), scope="shared-read"),
        case("read-last", [pointer(0), EXTENT, EXTENT-1], byte(0, EXTENT-1), scope="shared-read"),
        case("read-out-of-range", [pointer(0), 16, 16], 7, scope="core-error-no-write"),
        case("read-empty-null", [0, 0, 0], 7, scope="empty-loan-no-access"),
    ]
    update_cases = [
        case("update-wrap", [pointer(1), EXTENT, 0, 255, 1], (byte(1,0)+255)&255,
             writes=[(1,0,(byte(1,0)+255)&255)], scope="exclusive-update"),
        case("update-last", [pointer(1), EXTENT, EXTENT-1, 129, 1], (byte(1,EXTENT-1)+129)&255,
             writes=[(1,EXTENT-1,(byte(1,EXTENT-1)+129)&255)], scope="exclusive-update"),
        case("update-inactive", [pointer(1), 16, 1, 9, 0], 7, scope="core-error-no-write"),
        case("update-out-of-range", [pointer(1), 16, (1<<64)-1, 9, 1], 7, scope="core-error-no-write"),
        case("update-dirty-upper-bits", [pointer(1), 16, 2, 0x100000001, 0x100000001],
             (byte(1,2)+1)&255, writes=[(1,2,(byte(1,2)+1)&255)], scope="normalized-register-input"),
    ]
    copy_cases = [
        case("copy-disjoint", [pointer(0), EXTENT, pointer(1), EXTENT, EXTENT-1], byte(0,EXTENT-1),
             writes=[(1,EXTENT-1,byte(0,EXTENT-1))], scope="shared-read-exclusive-write"),
        case("copy-short-destination", [pointer(0), 16, pointer(1), 1, 1], 7, scope="core-error-no-write"),
        case("extent-rejection", [pointer(0), EXTENT+1, pointer(1), 16, 0], 1<<32, scope="abi-extent"),
        case("null-rejection", [0, 1, pointer(1), 16, 0], 2<<32, scope="abi-null"),
        case("address-rejection", [(1<<64)-4, 8, pointer(1), 16, 0], 3<<32, scope="abi-address"),
        case("exact-alias-rejection", [pointer(0), 16, pointer(0), 16, 0], 4<<32, scope="abi-mutable-alias"),
        case("partial-alias-rejection", [pointer(0), 16, pointer(0,8), 16, 0], 4<<32, scope="abi-mutable-alias"),
        case("adjacent-ranges", [pointer(0), 16, pointer(0,16), 16, 2], byte(0,2),
             writes=[(0,18,byte(0,2))], scope="disjoint-adjacent-borrows"),
    ]
    shared_cases = [
        case("shared-exact-alias", [pointer(0), 16, pointer(0), 16], 2*byte(0,0), scope="shared-overlap"),
        case("shared-partial-alias", [pointer(0), 16, pointer(0,8), 16], byte(0,0)+byte(0,8), scope="shared-overlap"),
        case("shared-empty", [0, 0, pointer(0), 16], 7, scope="empty-loan-no-access"),
    ]
    status_cases = [
        case("full-core-status", [pointer(0), 1, (1<<32)-1], (1<<32)-1, scope="core-u32-status"),
        case("status-upper-bit-normalization", [0, 0, (1<<64)-1], (1<<32)-1, scope="core-u32-status"),
        case("status-invalid-extent", [pointer(0), EXTENT+1, (1<<32)-1], 1<<32, scope="abi-status-separate"),
    ]
    docs = [(read, read_cases), (update, update_cases), (copy, copy_cases),
            (shared, shared_cases), (status, status_cases)]
    return [{"name": doc["functions"][0]["name"], "document": doc, "extent": EXTENT, "cases": cases}
            for doc, cases in docs]


def fixture_files():
    return {name: raw for item in fixtures() for name, raw in (
        (item["name"]+".core.json", canonical(item["document"])),
        (item["name"]+".cases.json", canonical(item["cases"])))}


def expected_buffers(case):
    result = [bytearray(initial(i)) for i in range(BUFFERS)]
    for row in case["writes"]:
        assert 0 <= row["buffer"] < BUFFERS and 0 <= row["index"] < EXTENT and 0 <= row["value"] <= 255
        result[row["buffer"]][GUARD+row["index"]] = row["value"]
    return [bytes(x) for x in result]


def fixture_include(workload, texts):
    lines = [f"#define BORROWED_EXTENT {EXTENT}", f"#define BORROWED_GUARD {GUARD}",
             f"#define BORROWED_CAPACITY {CAPACITY}", f"#define BORROWED_BUFFERS {BUFFERS}"]
    targets, cases = [], []
    for index, (item, code) in enumerate(zip(workload, texts)):
        name = item["name"]
        # Only the address is passed to the original register observer; C never
        # invokes this intentionally unprototyped wire signature itself.
        lines.append("extern void "+name+"(void);")
        lines.append("static const unsigned char text_"+str(index)+"[] = {"
                     + ",".join(map(str, code)) + "};")
        targets.append("{(const unsigned char *)(uintptr_t)&"+name+",text_"+str(index)+","
                       +str(len(code))+",0}")
        for case in item["cases"]:
            words = []
            for arg in case["arguments"]+[0]*(6-len(case["arguments"])):
                if type(arg) is dict:
                    words.append("{"+str(arg["buffer"]+1)+",UINT64_C("+str(arg["offset"])+")}")
                else:
                    words.append("{0,UINT64_C("+str(arg)+")}")
            writes = case["writes"]
            assert len(writes) <= 1
            mutation = writes[0] if writes else {"buffer":0,"index":0,"value":0}
            cases.append("{"+str(index)+",{"+",".join(words)+"},UINT64_C("+str(case["expected"])
                +"),"+str(len(writes))+",{"+",".join(str(mutation[k]) for k in ("buffer","index","value"))+"}}")
    lines.extend(["static const struct target targets[] = {"+",".join(targets)+"};",
                  "static const struct borrowed_case cases[] = {"+",".join(cases)+"};"])
    return "\n".join(lines)+"\n"
