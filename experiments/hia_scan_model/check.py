"""SysV x86-64 cutpoint checks for four registered HIA v2 scanner objects."""
from argparse import ArgumentParser
import json
from pathlib import Path
import runpy
import subprocess
import sys
import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from x64 import State, digest, need, low32, read_elf, u64, wide

LEDGER = "e8d96befd4b49829a61d4340617a0ed0fa42e5f1f8b517b531e4df1e55aee1e1"
PROPOSAL = "cf3803d6f9d335c947dfae5e50255aec099e06d0b9584e633d7dfa3b017b079b"
ARITHMETIC = "88ce21c384d53d85eb84d5522b754e0c5ef96b68a0a38b6cce0b6d3d354cc4d8"
RECEIPT = "0f6cdb3158df8d31648cf0b9caa0dea6372615fab5d72448b75bdf582c924547"
ENTRY = ("empty", "nonempty", "over_cap", "null", "wrap")
LOOP = ("batch_step", "handoff", "tail_step", "done")
BP = -104
P, N, I = z.BitVecs("ptr length index", 64)
A = z.BitVec("acc", 32)
VALID = [z.ULE(N,65535), z.Or(N == 0,P != 0), z.UGE(P+N,P)]


def pin(path, expected):
    data = path.read_bytes()
    need(not path.is_symlink() and digest(data) == expected, path.name)
    return data


def lanes(w):
    lo, hi = 0x7f7f7f7f7f7f7f7f, 0x8080808080808080
    x = w ^ 0x0a0a0a0a0a0a0a0a
    return z.LShR(~(((x & lo)+lo) | x) & hi, 7), z.LShR(~(w & ~(w+w)) & hi, 7)


def reduce_lanes(v):
    return z.LShR(v*0x0101010101010101,56)


def word_delta(words):
    lines = heads = u64(0)
    for w in words:
        lf, start = lanes(w)
        lines += lf
        heads += start
    return low32(reduce_lanes(heads))*65536 + low32(reduce_lanes(lines))


def bind_arithmetic(path):
    # The original script is also replayed unmodified in a clean child.
    # Here collect its Z3 targets for structural comparison with our terms.
    ns = runpy.run_path(str(path))
    goals = {}

    def observe(label, pre, goal, *args):
        goals[label] = goal

    ns["word"].__globals__["prove"] = observe
    ns["word"]()
    for kind, lane in zip(("linefeed", "head"), lanes(z.BitVec("word",64))):
        for i in range(8):
            proven = goals[f"{kind}-lane-{i}"].arg(0)
            need(proven.eq(z.Extract(8*i+7,8*i,lane)), (kind,i,"expression mismatch"))
    packed = z.Concat(*[z.BitVec(f"a{i}",8) for i in reversed(range(8))])
    need(goals["lane-reduction"].arg(0).arg(0).eq(reduce_lanes(packed)), "reduction term")


def packed_step(width):
    # Group count increments are bounded by width via the lane proof.
    # Show exact agreement at the u32 boundary, including the two limbs.
    start, lines = z.Extract(31,16,A), z.Extract(15,0,A)
    dh, df = z.BitVecs("new_starts new_lines",16)
    s = z.SolverFor("QF_BV")
    s.set(timeout=20000)
    s.add(z.ULE(N,65535), z.ULE(I,N), z.UGE(N-I,width),
          z.ULE(wide(start),I), z.ULE(wide(lines),I),
          z.ULE(dh,width), z.ULE(df,width))
    need(s.check() == z.sat, "empty packed precondition")
    updated = A + (z.ZeroExt(16,dh)*65536 + z.ZeroExt(16,df))
    s.add(z.Not(z.And(wide(z.Extract(31,16,updated)) == wide(start)+wide(dh),
                      wide(z.Extract(15,0,updated)) == wide(lines)+wide(df),
                      z.ULE(wide(start)+wide(dh),I+width),
                      z.ULE(wide(lines)+wide(df),I+width))))
    need(s.check() == z.unsat, ("packed increment",width))


def byte_delta(b):
    return z.If(b == 10, z.BitVecVal(1,32), z.BitVecVal(0,32)) + z.If(
        b & 192 != 128, z.BitVecVal(65536,32), z.BitVecVal(0,32))


class Program:
    def __init__(self, path, raw, k):
        self.entry, self.text, self.code = read_elf(path, raw)
        self.k = k
        self.width = 8*k
        pairs = [(pc, end+imm) for pc, (_, op, imm, end) in self.code.items()
                 if op == "jmp" and imm < 0]
        (loop1, self.batch), (loop2, self.tail) = pairs
        need(0 < self.batch < loop1 < self.tail < loop2 < self.entry, "loop cuts")
        self.return_pc, = [end for _, op, _, end in self.code.values() if op == "call"]
        self.base = {self.batch: 0x50, self.tail: 0x330+0x120*(k-1)}
        self.sp = BP - (0x6f0+0x120*(k-1))
        self.fixed = {0:"return", -8:"old_bp", -96:self.return_pc, BP:-8, BP-8:-72}
        self.seen = set()
        self.controls = 0
        self.checks = 0

    def slots(self, where, index, acc):
        pos = BP-self.base[where]
        return {pos:P, pos+8:N, pos-16:index, pos-32:wide(acc)}

    def initial(self, name):
        if name in ENTRY:
            state = State(dict(sp=0, bp="old_bp", di=P, si=N), {0:"return"})
            cases = {
                "empty":[N == 0], "nonempty":[*VALID,N != 0], "over_cap":[z.UGT(N,65535)],
                "null":[P == 0, N != 0, z.ULE(N,65535)],
                "wrap":[P != 0, z.ULE(N,65535), z.ULT(P+N,P)]}
            return self.entry, state, cases[name]
        where = self.batch if name in ("batch_step","handoff") else self.tail
        state = State(dict(sp=self.sp, bp=BP), self.fixed | self.slots(where, I, A))
        pre = [z.ULE(N,65535), z.ULE(I,N)]
        pre.append(z.UGE(N-I,self.width) if name == "batch_step" else z.ULT(N-I,self.width))
        if name in ("tail_step","done"):
            pre.append(I == N if name == "done" else z.ULT(I,N))
        return where, state, pre

    def prove(self, pre, goals, label, control=False):
        s = z.SolverFor("QF_BV")
        s.set(timeout=20000)
        s.add(*pre)
        need(s.check() == z.sat, ("vacuous", label))
        s.add(z.Not(z.And(*goals)))
        result = s.check()
        need(result == (z.sat if control else z.unsat), (label, result, s.reason_unknown()))
        if control:
            self.controls += 1
        else:
            self.checks += 1

    def path(self, name):
        start, state, pre = self.initial(name)
        # Decisions select a proposed instruction trace. Their actual truth
        # is a goal. No chosen branch condition enters the solver assumptions.
        def decisions(pc, op):
            if pc >= self.entry:
                return {"jbe":name != "over_cap", "je":name == "empty",
                        "jne":name != "null", "jae":name != "wrap"}[op]
            return name in ("handoff","done") if op == "je" else True

        stop = state.run(self.code, start, self.base, decisions)
        self.seen.update(state.trace)
        self.prove(pre, state.guards, name+"_branches")
        footprint, results = [], []
        widths = {"batch_step":[8]*self.k, "tail_step":[1]}.get(name, [])
        need([width for _, width, _ in state.reads] == widths, (name,"read sequence"))
        for j, (addr, width, _) in enumerate(state.reads):
            delta = j*8
            footprint += [addr == P+I+delta, z.UGE(I+delta,I), z.UGE(I+delta+width,I+delta),
                          z.ULE(I+delta+width,N)]
        if footprint:
            self.prove(pre, footprint, name+"_reads")
            self.prove(pre, [state.reads[0][0] == P+I+1], name+"_bad_address", True)
        if name in ("done","over_cap","null","wrap"):
            need(stop == "return" and state.r["sp"] == 8 and state.r["bp"] == "old_bp",
                 (name,"external return"))
            answer = {"done":wide(A), "over_cap":u64(1<<32),
                      "null":u64(2<<32), "wrap":u64(3<<32)}[name]
            results.append(state.r["ax"] == answer)
        else:
            cut = self.batch if name in ("batch_step","empty","nonempty") else self.tail
            need(stop == cut and state.r["sp"] == self.sp and state.r["bp"] == BP, (name,"frame"))
            need(all(state.mem[at] == val for at,val in self.fixed.items()), "saved stack words")
            index, value = I, A
            if name in ENTRY:
                index, value = u64(0), z.BitVecVal(0,32)
            elif name in ("batch_step","tail_step"):
                advance = sum(widths)
                words = [w for _, _, w in state.reads]
                delta = word_delta(words) if name == "batch_step" else byte_delta(words[0])
                value = A+delta
                index = I+advance
                results += [z.UGT(index,I), z.ULE(index,N), z.ULT(N-index,N-I)]
                at = BP-self.base[cut]-32
                self.prove(pre, [state.mem[at] == wide(A+(delta & 65535))], name+"_missing_starts", True)
            if cut == self.tail:
                results.append(z.ULT(N-index,self.width))
            for slot, expected in self.slots(cut, index, value).items():
                results.append(state.mem[slot] == expected)
        self.prove(pre, results, name+"_post")
        return dict(start=start, stop=stop, instructions=len(state.trace), flags=len(state.guards),
                    reads=widths, path_sha256=digest(b"".join(i.to_bytes(4,"little") for i in state.trace)))

    def verify(self):
        paths = {name:self.path(name) for name in ENTRY+LOOP}
        traps = {pc for pc, (_, op, _, _) in self.code.items() if op == "ud2"}
        need(set(self.code)-self.seen == traps, "uncovered nontrap instruction")
        return dict(paths=paths, instructions=len(self.code), text_sha256=digest(self.text),
                    unreachable_ud2=sorted(traps), stack_bytes=-self.sp, entry=self.entry,
                    batch=self.batch, tail=self.tail, checks=self.checks, controls=self.controls)


def main(objects, scan):
    need(sys.flags.isolated and sys.dont_write_bytecode and z.get_version_string() == "4.15.4",
         "use Python -IB and z3-solver 4.15.4.0")
    products = json.loads(pin(scan/"objects.json",LEDGER))["artifacts"]
    pin(scan/"propose.py", PROPOSAL)
    proposal = runpy.run_path(str(scan/"propose.py"))["candidate"]
    reports = {}
    for k in (1,2,4,8):
        stem = f"p{k}"
        item = products[stem]
        src = pin(objects/(stem+".hepta"), item["source_sha256"])
        need(proposal(k).encode() == src and item["limit"] == 65535 and
             item["exports"] == ["both"], "source contract")
        path = objects/(stem+".o")
        raw = pin(path, item["object_sha256"])
        report = Program(path, raw, k).verify()
        reports[stem] = dict(**report, **item)
    # Nonwrapping address interval over mathematical unsigned values. The
    # BV obligations proved the concrete offsets and relative endpoint.
    p, n, offset, size = z.Ints("base extent offset size")
    address = z.SolverFor("QF_LIA")
    address.add(p >= 0, n >= 0, n <= 65535, p+n < 2**64, offset >= 0,
                size > 0, offset+size <= n)
    need(address.check() == z.sat, "empty address assumptions")
    address.add(z.Not(z.And(p <= p+offset, p+offset < p+offset+size,
                            p+offset+size <= p+n, p+offset+size < 2**64)))
    need(address.check() == z.unsat, "wrapping address")
    pin(scan/"prove.py", ARITHMETIC)
    receipt = pin(scan/"proof.json", RECEIPT)
    proof = subprocess.check_output([sys.executable, "-IB", scan/"prove.py"],
                                    env={"PATH":"/usr/bin:/bin","LC_ALL":"C"}, timeout=180)
    need(proof == receipt, "SWAR arithmetic receipt")
    bind_arithmetic(scan/"prove.py")
    strides = (1,8,16,32,64)
    for width in strides:
        packed_step(width)
    return dict(packed_steps=strides, matched_arithmetic_terms=17, address_interval="unsat", schema="hepta.hia.scan-cutpoints.v1", targets=reports, ledger_sha256=LEDGER,
                proposal_sha256=PROPOSAL, arithmetic_source_sha256=ARITHMETIC,
                arithmetic_receipt_sha256=RECEIPT, arithmetic_checks=json.loads(proof)["proved"],
                model_checks=sum(p["checks"] for p in reports.values()),
                model_controls=sum(p["controls"] for p in reports.values()),
                z3=z.get_version_string(), native_executed=False, general_compiler_proof=False)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("objects", type=Path)
    parser.add_argument("--scan", type=Path, default=HERE.parent/"hia_agent_scan")
    args = parser.parse_args()
    report = main(args.objects.resolve(strict=True), args.scan.resolve(strict=True))
    print(json.dumps(report, sort_keys=True, indent=2))
