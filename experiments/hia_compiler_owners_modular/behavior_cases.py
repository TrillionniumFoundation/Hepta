"""Fixed finite behavior programs for the complete-owner operation repair."""
from __future__ import annotations

from copy import deepcopy
from experiments.hia_compiler_modules_v5.scale_fixture import Body, SCHEMA
from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import wire
from experiments.hia_compiler_modules_v5_workspace.run_qualification import qualification_inputs

MASK = (1 << 64) - 1
WIDEN_INPUTS = (0, 1, 0x7fffffff, 0x80000000, 0xffffffff, 0x100000001,
                0xffffffff80000000, 0xffffffffffffffff)
ARITHMETIC_INPUTS = ((0, 1), (1, 1), (2, 1), (MASK, 1), (MASK, 2),
                    (MASK, MASK), (MASK, 1 << 63), (1 << 63, 3),
                    (1 << 63, 1 << 63), (0x100000001, 0xffffffff))
ZERO_DIVIDENDS = (0, 1, MASK)
PROBES = ("u32-widen", "checked-div", "checked-rem")


def load_u64(body, offset):
    factor = body.const(256)
    value = None
    for index in range(offset + 7, offset - 1, -1):
        at = body.const(index, "usize")
        byte = body.emit("buffer.load", ["v0", at], "u8")
        word = body.emit("int.cast", [byte], "u64", {"mode": "wrap"})
        value = word if value is None else body.emit("int.add.wrap", [
            body.emit("int.mul.wrap", [value, factor], "u64"), word], "u64")
    return value


def functions(kind, operand_type="u64"):
    p = [{"name": "v0", "type": "readbuf"}, {"name": "v1", "type": "mutbuf"},
         {"name": "v2", "type": "mutbuf"}]
    body = Body(p)
    left = load_u64(body, 0)
    zero = body.const(0, "usize")
    if kind == "u32-widen":
        narrow = body.emit("int.cast", [left], "u32", {"mode": "wrap"})
        wide = body.emit("call", [narrow], "u64", {"function": "f1"})
        equal = body.emit("compare.eq", [wide, left], "bool")
        yes, no = body.const(1), body.const(0)
        selected = body.emit("select", [equal, yes, no], "u64")
        low = body.emit("int.cast", [wide], "u8", {"mode": "wrap"})
        flag = body.emit("int.cast", [selected], "u8", {"mode": "wrap"})
        body.emit("buffer.store", ["v1", zero, low])
        body.emit("buffer.store", ["v2", zero, flag])
        result = body.emit("int.cast", [selected], "u32", {"mode": "wrap"})
        helper = Body([{"name": "v0", "type": "u32"}])
        widened = helper.emit("int.cast", ["v0"], "u64", {"mode": "wrap"})
        second = helper.function("f1", widened, "u64")
    else:
        if kind not in ("checked-div", "checked-rem") or operand_type not in ("u64", "u32"):
            raise ValueError("fixed arithmetic probe required")
        right = load_u64(body, 8)
        if operand_type == "u32":
            left = body.emit("int.cast", [left], "u32", {"mode": "wrap"})
            right = body.emit("int.cast", [right], "u32", {"mode": "wrap"})
        value = body.emit("call", [left, right], operand_type, {"function": "f1"})
        if operand_type == "u32":
            value = body.emit("int.cast", [value], "u64", {"mode": "wrap"})
        for index in range(8):
            # Output bytes observe the entire u64 result, including its high half.
            divisor = body.const(1 << (8 * index))
            shifted = body.emit("int.div.checked", [value, divisor], "u64")
            byte = body.emit("int.cast", [shifted], "u8", {"mode": "wrap"})
            at = body.const(index, "usize")
            body.emit("buffer.store", ["v1", at, byte])
        result = body.emit("int.cast", [value], "u32", {"mode": "wrap"})
        helper = Body([{"name": "v0", "type": operand_type}, {"name": "v1", "type": operand_type}])
        operation = "int.div.checked" if kind == "checked-div" else "int.rem.checked"
        value = helper.emit(operation, ["v0", "v1"], operand_type)
        second = helper.function("f1", value, operand_type)
    return body.function("f0", result, "u32"), second


def workspace(kind, operand_type="u64", *, missing_trap=False, overflowing_literal=False):
    first, second = functions(kind, operand_type)
    if missing_trap:
        second["effects"] = ["read", "write"]
    if overflowing_literal:
        operation = next(op for op in first["blocks"][0]["ops"] if op["op"] == "const")
        operation["attrs"]["value"] = 1 << 64
    return {"schema": "hepta.hia.core-workspace.v1", "entry": "probe_main", "modules": [
        {"core": {"schema": SCHEMA, "module": "probe_helper", "functions": [second]},
         "imports": [], "exports": ["f1"]},
        {"core": {"schema": SCHEMA, "module": "probe_main", "functions": [first]},
         "imports": [{"alias": "f1", "module": "probe_helper", "symbol": "f1"}], "exports": ["f0"]}]}


def normal_inputs(kind):
    if kind == "u32-widen":
        return tuple(value.to_bytes(8, "little") for value in WIDEN_INPUTS)
    if kind in ("checked-div", "checked-rem"):
        return tuple(left.to_bytes(8, "little") + right.to_bytes(8, "little")
                     for left, right in ARITHMETIC_INPUTS)
    raise ValueError("fixed known probe required")


def zero_inputs(kind):
    if kind not in ("checked-div", "checked-rem"):
        raise ValueError("zero-divisor inputs require checked arithmetic")
    return tuple(value.to_bytes(8, "little") + bytes(8) for value in ZERO_DIVIDENDS)


def initial_regions(kind):
    if kind == "u32-widen":
        return b"\xa5", b"\xa5"
    if kind in ("checked-div", "checked-rem"):
        return b"\xa5" * 8, b"\x5a"
    raise ValueError("fixed probe allocation profile required")


def oracle(kind, raw):
    if kind == "u32-widen":
        if len(raw) != 8:
            raise ValueError("one exact u64 bit pattern required")
        original = int.from_bytes(raw, "little")
        widened = original & 0xffffffff
        flag = int(widened == original)
        return flag, bytes([widened & 255]), bytes([flag])
    if kind not in ("checked-div", "checked-rem") or len(raw) != 16:
        raise ValueError("two exact u64 operands required")
    left, right = int.from_bytes(raw[:8], "little"), int.from_bytes(raw[8:], "little")
    if right == 0:
        return None
    value = left // right if kind == "checked-div" else left % right
    return value & 0xffffffff, value.to_bytes(8, "little"), b"\x5a"


def compilation_cases():
    originals = qualification_inputs()
    positive = tuple((kind, wire(workspace(kind)), "f0", "COMPILE_ONLY_PASS", 6, None, None)
                     for kind in PROBES)
    return originals + positive


def refusal_cases():
    return tuple((kind + "-u32-type", wire(workspace(kind, "u32")), "f0",
                  "WORKSPACE_REJECTED", 3, "native_object", 0xffffffff)
                 for kind in ("checked-div", "checked-rem")) + (
        ("overflowing-u64-literal", wire(workspace("checked-div", overflowing_literal=True)),
         "f0", "WORKSPACE_REJECTED", 1, "whole_core", "E_HIA_TYPE"),
        ("missing-trap-effect", wire(workspace("checked-div", missing_trap=True)),
         "f0", "WORKSPACE_REJECTED", 1, "whole_core", "E_HIA_EFFECT"),
    )
