"""Compare the admitted Core bulk block with a scalar prefix specification."""
from pathlib import Path
import json
import sys
import z3 as z

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prove as p


def check(block):
    values = {}
    p.reference(block, values)
    count = 0
    def prove(label, prop):
        nonlocal count
        p.need(p.query(z.Not(prop)) == z.unsat, label)
        count += 1

    def high(x, lane):
        return z.Extract(8*lane+7, 8*lane+7, x) == 1

    # At the head of an iteration only bit 7 of an incoming byte matters.
    carried = z.ULE(p.prior, 255)
    previous = high(p.prior, 0)
    prove("carry range", z.ULE(values["v_next_prior"], 255))
    stops = []
    starts = []
    for i in range(8):
        c = z.Extract(8*i+7, 8*i, p.word)
        def between(a, b):
            return z.And(z.UGE(c, ord(a)), z.ULE(c, ord(b)))
        head = z.Or(between("A", "Z"), between("a", "z"), c == 95)
        name = z.Or(head, between("0", "9"), c == 46)
        continuing = z.And(previous, name)
        space = z.Or(c == 10, c == 32)
        punct = z.Or(*(c == ord(ch) for ch in "(),-:=}"))
        start = z.Not(z.Or(space, continuing))
        stop = z.And(start, z.Not(z.Or(head, punct)))
        if i == 7:
            prove("last carry", z.Implies(z.ULT(c, 128), high(values["v_next_prior"], 0) == name))
        # A byte with the top bit set always stops. Its low bits do not
        # influence any accepted prefix. Nor does any byte following a stop.
        pre = z.And(carried, z.Not(z.Or(*stops)))
        prove("stop "+str(i), z.Implies(pre, high(values["v_stops"], i) == stop))
        prove("start "+str(i), z.Implies(z.And(pre, z.Not(stop)), high(values["v_candidates"], i) == start))
        starts.append(z.And(pre, z.Not(stop), start))
        stops.append(stop)
        previous = name
    first = p.bv(0)
    for i in range(7, -1, -1):
        first = z.If(stops[i], p.bv(128 << (8*i)), first)
    prove("first stop", z.Implies(carried, first == values["v_first_stop"]))
    prove("completion", z.Implies(carried, values["v_complete"] == z.Not(z.Or(*stops))))
    for i in range(8):
        prove("summand "+str(i), z.Implies(carried, high(values["v_starts"], i) == starts[i]))
    # Independently quantify the lane bits so the multiply lemma has no
    # dependency on the width of the alphabet or the order of stops.
    packed = z.BitVec("packed", 64)
    reps = p.bv(0x0101010101010101)
    prove("packed", values["v_packed_starts"] == z.LShR(values["v_starts"], 7) & reps)
    prove("packed count", values["v_increment"] == z.LShR(values["v_packed_starts"]*reps, 56))
    bits = [z.LShR(packed, i*8) & 1 for i in range(8)]
    prove("sum lemma", z.LShR((packed & reps) * reps, 56) == sum(bits, p.bv(0)))
    prove("count", values["v_next_count"] == p.count + values["v_increment"])
    return {"unsat_negations": count, "lanes": 8, "word_bits": 64,
            "carry_bits": 8, "punctuation": "(),-:=}", "partial_lexer": True,
            "core_sha256": p.CORE, "solver": z.get_version_string(), "status": "PASS"}


if __name__ == "__main__":
    p.need(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize, "run with -I -B")
    print(json.dumps(check(p.rebuild()[1]), sort_keys=True, indent=2))
