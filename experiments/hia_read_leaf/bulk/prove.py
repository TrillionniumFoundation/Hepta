"""Independent, restricted x86 decoder for one measured v9 bulk block."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
D = HERE.parent
ROOT = D.parents[1]
START, EXIT, NEXT, TRAP = 0x134, 0x354, 0x388, 0x1a41
CORE = "262d7255e25513fc6e8b989dd6b340a45d719e7fd26e599b597af3b7b8295df8"
OBJECT = "b72414e0c3d9f34f9bdc211256f44705397cb78e0cf3b4c29e1d8fee41dd18dd"
base, n, idx, count, prior, word = z.BitVecs("base n idx count prior word", 64)


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def bv(x):
    return z.BitVecVal(x, 64)


def bit(p):
    return z.If(p, bv(1), bv(0))


def digest(b):
    return sha256(b).hexdigest()


def reference(block, capture=None):
    """SSA evaluation uses no information about machine instructions or locations."""
    need(block["id"] == "bulk" and [p["name"] for p in block["params"]]
         == ["psrc", "pidx", "ptotal", "prior"], "unexpected block")
    values = dict(psrc=(base, n), pidx=idx, ptotal=count, prior=prior)
    ops = {"int.add.wrap": lambda a, b: a+b, "int.sub.wrap": lambda a, b: a-b,
           "int.mul.wrap": lambda a, b: a*b, "bit.and": lambda a, b: a & b,
           "bit.or": lambda a, b: a | b, "bit.xor": lambda a, b: a ^ b,
           "bit.not": lambda a: ~a, "bool.and": z.And,
           "compare.ge": z.UGE, "compare.eq": lambda a, b: a == b}
    loads = []
    for op in block["ops"]:
        args = [values[k] for k in op["args"]]
        kind = op["op"]
        if kind == "const":
            value = bv(op["attrs"]["value"])
        elif kind == "buffer.load.u64.le":
            ((addr, length), pos) = args
            loads.append((addr + pos, z.And(z.ULE(pos, length), z.UGE(length-pos, 8))))
            value = word
        elif kind == "buffer.len":
            value = args[0][1]
        elif kind == "int.shr.checked":
            need(z.is_bv_value(args[1]) and args[1].as_long() < 64, "shift proof")
            value = z.LShR(*args)
        else:
            value = ops[kind](*args)
        out, = op["out"]
        need(out["type"] in ("bool", "u64", "usize"), "unknown type")
        need(z.is_bool(value) == (out["type"] == "bool"), "sort")
        values[out["name"]] = value

    def edge(e, dest):
        need(e["target"] == dest and e["args"][0] == "psrc", "successor")
        args = [values[arg] for arg in e["args"][1:]]
        return [*values["psrc"], *(bit(x) if z.is_bool(x) else x for x in args)]
    if capture is not None:
        capture.update(values)
    term = block["term"]
    need(term["op"] == "branch" and len(loads) == 1, "block shape")
    return (*loads[0], values[term["cond"]], edge(term["then"], "bulk"), edge(term["else"], "partial"))


class Decode:
    """Consume bytes once in address order. Only the two edges fork state."""

    def __init__(self, text):
        self.text = text
        self.ip = START
        self.r = {6: idx}  # RSI
        self.stack = {-56: base, -48: n, -72: count, -80: prior}
        self.access = []
        self.flags = None
        self.read = None
        self.traps = []
        self.count = 0

    def get(self, size=1, signed=False):
        chunk = self.text[self.ip:self.ip+size]
        need(len(chunk) == size and self.ip + size <= NEXT, "truncated")
        self.ip += size
        return int.from_bytes(chunk, "little", signed=signed)

    def set(self, reg, expr):
        need(reg not in (4, 5), "stack register write")
        self.r[reg] = expr

    def one(self):
        self.count += 1
        x = self.get()
        rex = 0
        if 0x40 <= x < 0x50:
            rex = x
            x = self.get()
        need(rex in (0, 0x41, 0x48, 0x49, 0x4c, 0x4d), "unsupported prefix")
        wide = bool(rex & 8)
        if 0xb8 <= x <= 0xbf:
            need(rex in (0, 0x41, 0x48, 0x49), "immediate")
            self.set((x-0xb8) + 8*(rex & 1), bv(self.get(8 if wide else 4)))
            return
        if x == 0x0f:
            x = 0xf00 + self.get()
        if x in (0xf87, 0xf82, 0xf84, 0xe9):
            need(not rex, "branch prefix")
            delta = self.get(4, True)
            target = self.ip + delta
            if x == 0xe9:
                return ("jump", target)
            need(self.flags is not None, "no flags")
            cf, zf = self.flags
            if x == 0xf84:
                return ("exit", target, zf)
            need(target == TRAP and self.read is None, "invalid trap edge")
            self.traps.append(cf if x == 0xf82 else z.And(z.Not(cf), z.Not(zf)))
            return
        m = self.get()
        mod, op = m >> 6, (m >> 3) & 7
        a, b = (m & 7) + 8*(rex & 1), op + 2*(rex & 4)
        if x in (0xf93, 0xf94):
            need(rex == 0x41 and mod == 3 and op == 0 and self.flags is not None, "setcc")
            cond = z.Not(self.flags[0]) if x == 0xf93 else self.flags[1]
            self.set(a, (self.r[a] & bv(-256)) | bit(cond))
            return
        need(wide, "need 64-bit operation")
        if mod != 3:
            need(mod == 2 and x in (0x8b, 0x89), "unknown memory mode")
            disp = self.get(4, True)
            if a == 5:
                self.access.append((disp, x == 0x89))
                if x == 0x89:
                    need(disp in WRITES, "frame write outside designated cells")
                    self.stack[disp] = self.r[b]
                else:
                    self.set(b, self.stack[disp])
            else:
                need(a == 0 and x == 0x8b and self.read is None and len(self.traps) == 2,
                     "unexpected non-frame access")
                self.read = self.r[a] + disp
                self.set(b, word)
            return
        if x == 0x89:
            self.set(a, self.r[b])
            return
        if x == 0x83:
            need(op == b and b in (0, 5, 7), "immediate ALU")
            rhs = bv(self.get(1, True))
            x = {0: 1, 5: 0x29, 7: 0x39}[op]
        elif x == 0xf7:
            need(op == b == 2, "not")
            self.set(a, ~self.r[a])
            return
        elif x == 0xc1:
            need(op == b and b in (4, 5), "shift")
            k = self.get() & 63
            self.set(a, self.r[a] << k if b == 4 else z.LShR(self.r[a], k))
            self.flags = None
            return
        elif x == 0xfaf:
            self.set(b, self.r[a]*self.r[b])
            self.flags = None
            return
        else:
            rhs = self.r[b]
        lhs = self.r[a]
        if x == 0x39:
            self.flags = (z.ULT(lhs, rhs), lhs == rhs)
        elif x == 0x85:
            self.flags = (z.BoolVal(False), (lhs & rhs) == 0)
        else:
            op = {1: lhs+rhs, 0x29: lhs-rhs, 0x31: lhs ^ rhs, 9: lhs | rhs, 0x21: lhs & rhs}
            need(x in op, "ALU")
            self.set(a, op[x])
            self.flags = None

    def until_branch(self):
        while True:
            branch = self.one()
            if branch:
                return branch

    def model(self):
        cond = self.until_branch()
        need(cond[:2] == ("exit", EXIT) and len(self.traps) == 2 and self.read is not None, "guards")
        saved = self.r.copy(), self.stack.copy()
        need(self.until_branch() == ("jump", START) and self.ip == EXIT, "back edge")
        loop = [self.stack[-56], self.stack[-48], self.r[6], self.stack[-72], self.stack[-80]]
        hot = self.count
        self.r, self.stack = saved
        need(self.until_branch() == ("jump", NEXT) and self.ip == NEXT, "partial edge")
        partial = [self.stack[-192], self.stack[-184], self.r[3], self.r[12], self.r[13],
                   self.r[14], self.r[15]]
        need({d for d, write in self.access if write} == WRITES, "write set")
        return (self.read, z.Not(z.Or(*self.traps)), z.Not(cond[2]), loop, partial), hot


WRITES = {-72, -80, -136, -152, -192, -184}


def obligations(actual, expected):
    addr, valid, back, loop, partial = actual
    a, ok, take, then, other = expected
    result = {"guard": valid == ok, "address": z.Implies(ok, addr == a),
              "branch": z.Implies(ok, back == take)}
    for name, guard, xs, ys in [("bulk", take, loop, then), ("partial", z.Not(take), partial, other)]:
        for i, (x, y) in enumerate(zip(xs, ys, strict=True)):
            result[name+str(i)] = z.Implies(z.And(ok, guard), x == y)
    return result


def query(expr):
    s = z.SolverFor("QF_BV")
    s.set(timeout=15000)
    s.add(z.simplify(expr))
    answer = s.check()
    need(answer != z.unknown, "solver did not decide")
    return answer


def prove(text, block):
    exp = reference(block)
    decoder = Decode(text)
    actual, hot = decoder.model()
    need(hot == 117, "incorrect hot path")
    claims = obligations(actual, exp)
    for name, claim in claims.items():
        need(query(z.Not(claim)) == z.unsat, name)
    _, ok, branch, _, _ = exp
    # Each destination has at least one reachable modeled input.
    feasible = [z.Not(ok), z.And(ok, branch), z.And(ok, z.Not(branch))]
    need(all(query(p) == z.sat for p in feasible), "vacuous")
    # Byte changes are never executed. Semantic controls are checked by the
    # model, before and independently of the identity guard on genuine input.
    controls = {}
    for label, pc, old, change in [
        ("load_width_guard", 0x14c, 8, 7), ("input_offset", 0x166, 0, 1),
        ("increment", 0x301, 8, 9), ("count_operator", 0x2f9, 1, 0x29),
        ("carry_shift", 0x216, 56, 55), ("reload_width", 0x30f, 8, 9),
        ("completion", 0x31d, 0, 1), ("exit_count", 0x372, 0xdc, 0xf4),
        ("exit_position", 0x37f, 0xf3, 0xfb)]:
        altered = bytearray(text)
        need(altered[pc] == old, label)
        altered[pc] = change
        wrong, _ = Decode(altered).model()
        mismatches = [k for k, claim in obligations(wrong, exp).items()
                      if query(z.Not(claim)) == z.sat]
        need(mismatches, "no witness for " + label)
        controls[label] = mismatches
    rejected = []
    for label, pc in [("unsupported", START), ("unreviewed_stack_write", 0x20c),
                      ("trap_target", 0x143), ("back_target", 0x350), ("partial_target", 0x384)]:
        altered = bytearray(text)
        altered[pc] ^= 1
        try:
            Decode(altered).model()
        except (ValueError, KeyError):
            rejected.append(label)
        else:
            raise ValueError("structural control " + label)
    return {"text_sha256": digest(text), "interval_sha256": digest(text[START:NEXT]),
            "interval": [START, NEXT], "block": block["id"], "core_ops": len(block["ops"]),
            "decoded_instructions": decoder.count, "back_edge_instructions": hot,
            "frame_writes_union": sorted(WRITES), "input_loads": 1,
            "unsat_negations": list(claims), "feasible": ["trap", "bulk", "partial"],
            "semantic_controls_sat": controls, "structural_controls_refused": rejected}


def rebuild():
    sys.path[:0] = [str(ROOT), str(D.parent / "hia_token_transfer")]
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_read_leaf_machine import emit_read_leaf_machine
    import attribute
    doc = assemble_program(attribute.source())
    plan = json.loads((D/"results/plan.json").read_bytes())
    recorded = json.loads((D/"results/measurements.json").read_bytes())["identity"]["build"]
    image = emit_read_leaf_machine(doc, plan=plan, foreign_buffer_exports=(("context_tokens", 1048576),))
    need(digest(image.object_bytes) == OBJECT == recorded["candidate_sha256"] and
         doc.sha256 == CORE == recorded["core_sha256"] and
         digest(image.text_bytes) == recorded["text_sha256"], "measured object identity")
    need(image.object_bytes.count(image.text_bytes) == 1, "missing or ambiguous text")
    block, = [b for b in doc.as_dict()["functions"][0]["blocks"] if b["id"] == "bulk"]
    return image.text_bytes, block


if __name__ == "__main__":
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize, "run with -I -B")
    result = prove(*rebuild())
    result.update(object_sha256=OBJECT, core_sha256=CORE, solver=z.get_version_string(),
                  full_function=False, runtime_execution=False, status="PASS")
    print(json.dumps(result, indent=2, sort_keys=True))
