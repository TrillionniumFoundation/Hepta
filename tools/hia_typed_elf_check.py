"""Independent, bounded translation validation of the final static x86-64 ELF.

Input: the *original* admitted Core with one explicit nullary scalar export.
No linking tables, build receipts, module names or emitter helpers are trusted.
Walk the machine calls from the exit wrapper and match their dataflow to Core.
No binary is executed. This experimental checker never grants Agent admission.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import operator
from pathlib import Path
import struct

from tools.hia_add_kernel_check import discharge

WIDTH = {"u8": 8, "u16": 16, "u32": 32, "u64": 64, "usize": 64}
NORMALIZE = {8: "4825ff000000", 16: "4825ffff0000", 32: "89c0", 64: ""}
# Semantics of the observed RAX, RCX operation, modulo the result width.
OPS = {
    "int.add.wrap": ("4801c8", "bvadd", operator.add),
    "int.sub.wrap": ("4829c8", "bvsub", operator.sub),
    "int.mul.wrap": ("480fafc1", "bvmul", operator.mul),
    "bit.and": ("4821c8", "bvand", operator.and_),
    "bit.or": ("4809c8", "bvor", operator.or_),
    "bit.xor": ("4831c8", "bvxor", operator.xor),
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def header(image):
    """One RX mapping, empty RW mapping, non-executable stack and no sections."""
    require(4096 <= len(image) <= 8 << 20 and len(image) % 4096 == 0, "ELF length")
    head = struct.unpack_from("<16sHHIQQQIHHHHHH", image)
    require(head == (b"\x7fELF\x02\x01\x01" + bytes(9), 2, 62, 1, 0x4000e8, 64, 0,
                     0, 64, 56, 3, 0, 0, 0), "ELF header")
    load, data, stack = [struct.unpack_from("<IIQQQQQQ", image, 64 + 56*i) for i in range(3)]
    end, next_addr = load[5], 0x400000 + len(image)
    require(load == (1, 5, 0, 0x400000, 0x400000, end, end, 4096)
            and 256 < end <= len(image) and (end + 4095) & ~4095 == len(image)
            and not any(image[end:]), "RX mapping or padding")
    require(data == (1, 6, len(image), next_addr, next_addr, 0, 0, 4096)
            and stack == (0x6474e551, 6, 0, 0, 0, 0, 0, 16), "data or stack mapping")
    return end


class Reader:
    def __init__(self, image, pos, end):
        require(232 <= pos < end, "transfer outside text")
        self.image, self.pos, self.end = image, pos, end

    def step(self, pattern):
        chunk = bytes.fromhex(pattern)
        require(self.pos + len(chunk) <= self.end and self.image.startswith(chunk, self.pos),
                f"instruction mismatch at {self.pos}")
        self.pos += len(chunk)

    def integer(self, size=4, signed=True):
        require(self.pos + size <= self.end, "short operand")
        self.pos += size
        return int.from_bytes(self.image[self.pos-size:self.pos], "little", signed=signed)

    def slot(self, instruction, distance):
        self.step(instruction)
        require(self.integer() == -distance, "incorrect frame slot")

    def call(self):
        self.step("e8")
        delta = self.integer()
        return self.pos + delta


def lemmas(used):
    for bits, op in sorted(used):
        alu = OPS[op][1]
        env = f"(declare-const x (_ BitVec {bits})) (declare-const y (_ BitVec {bits}))"
        left = f"((_ zero_extend {64-bits}) x)"
        right = f"((_ zero_extend {64-bits}) y)"
        trunc = f"(bvand ({alu} {left} {right}) (_ bv{(1 << bits)-1} 64))"
        ref = f"((_ zero_extend {64-bits}) ({alu} x y))"
        yield f"{op}.{bits}", env, f"(not (= {trunc} {ref}))"
    # Distances below the frame pointer grow downwards. The child writes
    # exactly one word through RSI. This word cannot alias an SSA slot,
    # the saved return pointer, saved frame pointer, or the child's own stack.
    yield "caller-slots", """
(declare-const n Int) (declare-const i Int)
(assert (and (<= 1 i) (<= i n) (<= n 8208)))
(define-fun frame () Int (+ 592 (* 16 n)))
(define-fun slot () Int (* 16 (+ i 1)))
(define-fun result () Int (- frame 512))
""", """(not (and (<= 16 (- slot 8)) (<= slot (- result 8)) (<= result frame)
                  (= 0 (mod frame 16))))"""
    yield "argument-layout", """
(declare-const i Int) (declare-const j Int)
(assert (and (<= 0 i) (< i 16) (<= 0 j) (< j 16) (not (= i j))))
(define-fun a () Int (* 16 i))
(define-fun b () Int (* 16 j))
""", """(not (and (<= 0 a) (<= (+ a 8) 512)
                  (or (<= (+ a 8) b) (<= (+ b 8) a))))"""
    yield "call-stack", """
(declare-const sp Int) (declare-const f Int)
(assert (and (= 0 (mod sp 16)) (= 0 (mod f 16)) (>= f 64) (>= sp (+ 16 f))))
(define-fun child () Int (- sp 16 f))
""", """(not (and (>= child 0) (= 0 (mod child 16)) (= (+ child f 16) sp)
                  (< child (- sp 8))))"""


def decode(core, image, *, stack_limit=8 << 20):
    """Check correspondence under the finite frame ABI, without trusting VM traces."""
    doc = core.as_dict()
    exports = doc.get("exports", [])
    require(doc["schema"] == "hepta.hia.program.v8" and len(exports) == 1, "one v8 export required")
    functions = {f["name"]: f for f in doc["functions"]}
    require(0 < len(functions) <= 128, "function bound")
    require(not functions[exports[0]]["params"], "entry must have no parameters")
    for f in functions.values():
        require(len(f["params"]) <= 16 and all(p["type"] in WIDTH for p in f["params"])
                and not f["effects"] and len(f["returns"]) == 1
                and f["returns"][0] in WIDTH and len(f["blocks"]) == 1
                and f["blocks"][0]["params"] == f["params"] and f["blocks"][0]["term"]["op"] == "ret",
                "requires pure single-block scalar functions")
    end = header(image)
    machine = Reader(image, 232, end)
    machine.step("31ed4883e4f0")
    wrapper = machine.call()
    machine.step("4889c7b83c0000000f050f0b00")
    ranges = [(232, machine.pos)]
    machine = Reader(image, wrapper, end)
    machine.step("554889e54881ec40000000")
    machine.slot("488dbd", 64)
    machine.slot("488db5", 64)
    entry = machine.call()
    machine.slot("488b85", 64)
    machine.step(NORMALIZE[WIDTH[functions[exports[0]]["returns"][0]]])
    machine.step("c9c3")
    ranges.append((wrapper, machine.pos))
    starts, completed, calls, used = {}, {}, [], set()

    def visit(name, pc):
        if name in starts:
            require(starts[name] == pc and name in completed, "inconsistent target or recursive call")
            return completed[name]
        require(pc not in starts.values(), "function entries alias")
        starts[name] = pc
        f = functions[name]
        block = f["blocks"][0]
        params = f["params"]
        require(1 <= len(block["ops"]) + len(params) <= 8208 and len(block["ops"]) <= 8192,
                "unsupported frame size")
        frame = 592 + 16 * (len(params) + len(block["ops"]))
        r = Reader(image, pc, end)
        r.step("554889e5")
        left = frame
        while left:
            r.step("4881ec")
            require(r.integer() == min(left, 4096), "stack adjustment")
            r.step("488b0424")
            left -= min(left, 4096)
        r.slot("4889b5", 8)
        slots, types = {}, {}
        for j, param in enumerate(params):
            r.step("488b87")
            require(r.integer() == 16 * j, "wrong incoming argument slot")
            x = param["name"]
            slots[x], types[x] = 16 * (j + 2), param["type"]
            r.slot("488985", slots[x])
        deepest = 0
        for i, ins in enumerate(block["ops"], start=len(params) + 1):
            require(len(ins["out"]) == 1 and ins["out"][0]["type"] in WIDTH, "scalar results only")
            var, typ = ins["out"][0]["name"], ins["out"][0]["type"]
            bits = WIDTH[typ]
            op = ins["op"]
            if op == "const":
                r.step("48b8")
                value = r.integer(8, False)
                require(value == ins["attrs"]["value"] and value < (1 << bits), "wrong constant")
            elif op == "call":
                callee = ins["attrs"]["function"]
                require([types[x] for x in ins["args"]] == [p["type"] for p in functions[callee]["params"]]
                        and functions[callee]["returns"] == [typ], "call signature")
                for j, x in enumerate(ins["args"]):
                    r.slot("488b85", slots[x])
                    r.slot("488985", frame - 16 * j)
                r.slot("488dbd", frame)
                r.slot("488db5", frame - 512)
                target = r.call()
                calls.append([name, r.pos - 5, callee, target])
                depth = visit(callee, target)
                deepest = max(deepest, depth)
                r.slot("488b85", frame - 512)
                r.step(NORMALIZE[bits])
            else:
                require(op in OPS and len(ins["args"]) == 2, "unsupported operator")
                x, y = ins["args"]
                require(types[x] == types[y] == typ, "operator widths")
                r.slot("488b85", slots[x])
                r.slot("488b8d", slots[y])
                r.step(OPS[op][0])
                r.step(NORMALIZE[bits])
                used.add((bits, op))
            slots[var] = 16 * (i + 1)
            types[var] = typ
            r.slot("488985", slots[var])
        key, = block["term"]["values"]
        r.slot("488b85", slots[key])
        r.step(NORMALIZE[WIDTH[f["returns"][0]]])
        r.slot("488bb5", 8)
        r.step("48898600000000c9c3")
        ranges.append((pc, r.pos))
        completed[name] = 16 + frame + deepest
        return completed[name]

    depth = visit(exports[0], entry)
    require(set(completed) == set(functions), "unreachable functions")
    # Alignment at process entry consumes at most 15 bytes. Each frame counts
    # both its pushed return address and its saved RBP, including the wrapper.
    need = depth + 80 + 15
    require(need <= stack_limit, "insufficient declared stack")
    cursor = 232
    for start, stop in sorted(ranges):
        require(start == cursor or (start == (cursor+15) & ~15 and not any(image[cursor:start])),
                "overlap or unexplained executable bytes")
        cursor = stop
    require(cursor == end, "unexplained RX suffix")
    # Decode each body once, but evaluate every invocation with its own inputs.
    # This keeps shared callees with different arguments semantically distinct.
    remaining = 1_000_000
    def evaluate(name, args):
        nonlocal remaining
        fn = functions[name]
        block = fn["blocks"][0]
        remaining -= 1 + len(block["ops"])
        require(remaining >= 0, "concrete evaluation budget")
        values = {p["name"]: a for p, a in zip(fn["params"], args, strict=True)}
        for ins in block["ops"]:
            out, = ins["out"]
            inputs = [values[x] for x in ins["args"]]
            op = ins["op"]
            if op == "const":
                value = ins["attrs"]["value"]
            elif op == "call":
                value = evaluate(ins["attrs"]["function"], inputs)
            else:
                value = OPS[op][2](*inputs) & ((1 << WIDTH[out["type"]]) - 1)
            values[out["name"]] = value
        return values[block["term"]["values"][0]]

    result = evaluate(exports[0], [])
    return {"core_sha256": core.sha256, "image_sha256": sha256(image).hexdigest(),
            "rx_bytes": end, "file_bytes": len(image), "entry": exports[0],
            "functions": len(completed), "body_offsets": starts, "calls": calls,
            "operations": sum(len(f["blocks"][0]["ops"]) for f in functions.values()),
            "required_stack_bytes": need, "result": result, "exit_byte": result & 255}, used


def check(core, image, *, stack_limit=8 << 20):
    record, used = decode(core, image, stack_limit=stack_limit)
    version, checks = discharge(lemmas(used))
    return {**record, "solver": version, "step_lemmas": checks,
            "scope": "x86_64-linux typed scalar v1, original Core to final static executable",
            "assumes": ["admitted Core semantics", "handwritten instruction semantics",
                        "ordinary Linux exit ABI", "mapped writable stack of the indicated size"],
            "executed": False, "agent_adoption_authorized": False}


def main():
    from hepta.cli import _admit_cli_input
    from hepta.hia_agent_store import stable_read
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("program", type=Path)
    p.add_argument("elf", type=Path)
    p.add_argument("--stack-limit", type=int, default=8 << 20)
    a = p.parse_args()
    core = _admit_cli_input(stable_read(a.program, 8 << 20))
    print(json.dumps(check(core, stable_read(a.elf, 8 << 20), stack_limit=a.stack_limit), indent=2))


if __name__ == "__main__":
    main()
