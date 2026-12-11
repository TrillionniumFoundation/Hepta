"""Valid nominal scalar examples for legacy proof input observations."""
from tests.test_hia_program import b, branch, c, f, i, jump, ret
from tests.test_hia_program_composite import module, record


def leaf_program():
    scale = f("scale", [("x", "u32")], ["u8"], [], [
        b("entry", [("x", "u32")], [
            c("three", "u32", 3), i("int.mul.wrap", ["x", "three"], [("wide", "u32")]),
            i("int.cast", ["wide"], [("byte", "u8")], mode="wrap"),
        ], ret("byte")),
    ])
    calculate = f("calculate", [("x", "u32")], ["u8"], [], [
        b("entry", [("x", "u32")], [
            i("record.make", ["x"], [("box", "Box")]),
            i("record.unpack", ["box"], [("value", "u32")]),
            i("call", ["value"], [("answer", "u8")], function="scale"),
        ], ret("answer")),
    ])
    return module([record("Box", [("value", "u32")])], scale, calculate)


def counted_program(*, call=False):
    helper = f("byte_of", [("index", "usize")], ["u8"], [], [
        b("entry", [("index", "usize")], [
            c("three", "usize", 3),
            i("int.mul.wrap", ["index", "three"], [("wide", "usize")]),
            i("int.cast", ["wide"], [("byte", "u8")], mode="wrap"),
        ], ret("byte")),
    ])
    byte = ([i("call", ["bi"], [("byte", "u8")], function="byte_of")] if call else [
        c("three", "usize", 3),
        i("int.mul.wrap", ["bi", "three"], [("wide", "usize")]),
        i("int.cast", ["wide"], [("byte", "u8")], mode="wrap"),
    ])
    calculate = f("calculate", [("n", "usize")], ["u64"], ["trap"], [
        b("entry", [("n", "usize")], [
            i("record.make", ["n"], [("limit", "Limit")]),
            i("record.unpack", ["limit"], [("bound", "usize")]),
            c("zero_index", "usize", 0), c("zero_sum", "u64", 0),
        ], jump("head", "bound", "zero_index", "zero_sum")),
        b("head", [("hn", "usize"), ("hi", "usize"), ("hs", "u64")], [
            i("compare.lt", ["hi", "hn"], [("more", "bool")]),
        ], branch("more", ("body", "hn", "hi", "hs"), ("done", "hs"))),
        b("body", [("bn", "usize"), ("bi", "usize"), ("bs", "u64")], [
            *byte, i("int.cast", ["byte"], [("widened", "u64")], mode="checked"),
            i("int.add.checked", ["bs", "widened"], [("next_sum", "u64")]),
            c("one", "usize", 1),
            i("int.add.checked", ["bi", "one"], [("next_index", "usize")]),
        ], jump("head", "bn", "next_index", "next_sum")),
        b("done", [("answer", "u64")], [], ret("answer")),
    ])
    return module([record("Limit", [("value", "usize")])],
                  *((helper, calculate) if call else (calculate,)))


def initialized_buffer_program():
    run = f("initialize", [], ["u8"], ["alloc", "read", "write", "trap"], [
        b("entry", [], [
            c("size", "usize", 4),
            i("record.make", ["size"], [("limit", "Limit")]),
            i("record.unpack", ["limit"], [("bound", "usize")]),
            i("buffer.new", ["bound"], [("owned", "buffer")]),
            i("borrow.mut", ["owned"], [("writer", "mutbuf")]),
            c("zero", "usize", 0),
        ], jump("head", "bound", "zero", "owned", "writer")),
        b("head", [("hn", "usize"), ("hi", "usize"), ("ho", "buffer"), ("hw", "mutbuf")], [
            i("compare.lt", ["hi", "hn"], [("more", "bool")]),
        ], branch("more", ("body", "hn", "hi", "ho", "hw"), ("done", "ho", "hw"))),
        b("body", [("bn", "usize"), ("bi", "usize"), ("bo", "buffer"), ("bw", "mutbuf")], [
            c("value", "u8", 73), i("buffer.store", ["bw", "bi", "value"]),
            c("one", "usize", 1),
            i("int.add.checked", ["bi", "one"], [("next", "usize")]),
        ], jump("head", "bn", "next", "bo", "bw")),
        b("done", [("owner", "buffer"), ("write_view", "mutbuf")], [
            i("loan.end", ["write_view"]),
            i("borrow.read", ["owner"], [("reader", "readbuf")]),
            c("index", "usize", 0),
            i("buffer.load", ["reader", "index"], [("answer", "u8")]),
            i("loan.end", ["reader"]), i("owner.drop", ["owner"]),
        ], ret("answer")),
    ])
    return module([record("Limit", [("value", "usize")])], run)
