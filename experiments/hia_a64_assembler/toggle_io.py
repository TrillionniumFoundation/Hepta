"""Verified control-flow cuts around the pinned ARM64 toggle function under a Linux syscall model."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from struct import unpack_from
import sys
import z3 as z

sys.path.insert(0, str(Path(__file__).resolve().parent))
import toggle_proof as body
from toggle_proof import BASE, BODY, CAP, DST, SRC, WORK, bv, load64, need, pin, sext

START, READ, AFTER_CALL, WRITE, END = 0xf0, 0x110, 0x1bc, 0x1ec, 0x2ac


@dataclass
class PathEnd:
    kind: str
    guard: object
    regs: list
    calls: list
    sites: list


def explore(image, entry, initial, argc, result):
    """Stop at the next loop head, the f0 call, or the non-returning exit syscall."""
    def walk(pc, r, flags, guard, calls, trace):
        while True:
            if trace and pc in (READ, WRITE):
                yield PathEnd("read" if pc == READ else "write", guard, r, calls, trace)
                return
            need(START <= pc < END and pc % 4 == 0 and pc not in trace, "unmodeled path")
            site = pc
            trace.append(site)
            w = unpack_from("<I", image, site)[0]
            pc += 4
            d, a, b = w & 31, (w >> 5) & 31, (w >> 16) & 31
            if w == 0xf94003e9:
                need(site == START, "initial stack word")
                r[9] = argc
            elif w & 0xff800000 in (0xd2800000, 0xf2800000):
                need(d != 31, "zero register")
                r[d] = load64(w, r[d])
            elif w & 0xffe0fc1f == 0xeb00001f:
                need(31 not in (a, b), "compare registers")
                flags = r[a], r[b]
            elif w & 0xffc0001f == 0xf100001f:
                need(a != 31, "compare immediate")
                flags = r[a], bv((w >> 10) & 4095)
            elif w & 0xffc00000 in (0x91000000, 0xd1000000):
                need(31 not in (a, d), "address immediate")
                imm = (w >> 10) & 4095
                r[d] = r[a] - imm if w & 0x40000000 else r[a] + imm
            elif w & 0xffe0fc00 in (0x8b000000, 0xcb000000):
                need(31 not in (a, b, d), "address registers")
                r[d] = r[a] - r[b] if w & 0x40000000 else r[a] + r[b]
            elif w & 0xfc000000 == 0x14000000:
                pc = site + 4 * sext(w & 0x3ffffff, 26)
            elif w & 0xff000010 == 0x54000000:
                need(flags is not None, "conditional without comparison")
                x, y = flags
                cond = {0: x == y, 1: x != y, 3: z.ULT(x, y), 9: z.ULE(x, y), 13: x <= y}[w & 15]
                target = site + 4 * sext((w >> 5) & 0x7ffff, 19)
                yield from walk(target, r.copy(), flags, z.And(guard, cond), calls.copy(), trace.copy())
                guard = z.And(guard, z.Not(cond))
            elif w == 0xd63f0120:
                need(pc == AFTER_CALL, "only the f0 handoff is allowed")
                r[30] = bv(BASE + pc)
                yield PathEnd("call", guard, r, calls, trace)
                return
            elif w == 0xd4000001:
                code = z.simplify(r[8]).as_long()
                if code == 93:
                    yield PathEnd("exit", guard, r, calls, trace)
                    return
                need(code in (63, 64) and not calls, "one modeled transfer per path")
                calls.append((code, *r[:3]))
                # No assumption on flags or x1 through x17 after transfer.
                r[0] = result
                for k in range(1, 18):
                    r[k] = z.BitVec(f"clobber_{k}", 64)
                flags = None
            else:
                raise ValueError("unknown A64 startup instruction " + hex(site))
    return list(walk(entry, initial, None, z.BoolVal(True), [], []))


def rank(remaining, retries, new_remaining, new_retries):
    return z.Or(z.ULT(new_remaining, remaining),
                z.And(remaining == new_remaining, z.ULT(new_retries, retries)))


def prove(data):
    need(pin(data) == body.IMAGE, "expected physical toggle")
    body.header(data)
    argc, count, length, retries, result = z.BitVecs("argc count length retries syscall_result", 64)
    records, visited = {}, set()

    def path_check(stage, start, regs, domain, contract):
        paths = explore(data, start, regs, argc, result)
        checks = []
        for row in paths:
            solver = z.Solver()
            solver.set(timeout=10000)
            solver.add(*domain, row.guard)
            need(solver.check() == z.sat, "unreachable or unknown preconditions " + stage)
            post = contract(row)
            solver.add(z.Not(z.And(*post)))
            digest = pin(solver.sexpr().encode())
            need(solver.check() == z.unsat, "counterexample or unknown " + stage)
            visited.update(row.sites)
            checks.append({"outcome": row.kind, "words": len(row.sites), "query_sha256": digest})
        coverage = z.Solver()
        coverage.set(timeout=10000)
        coverage.add(*domain, z.Not(z.Or(*(row.guard for row in paths))))
        need(coverage.check() == z.unsat, "incomplete paths " + stage)
        records[stage] = dict(paths=checks, all_preconditions="sat", violations="unsat", uncovered="unsat")

    def setup(row):
        need(not row.calls, "unexpected transfer")
        if row.kind == "read":
            return [argc == 1, row.regs[19] == 0, row.regs[20] == CAP+1, row.regs[21] == 8]
        need(row.kind == "exit", "argument path")
        return [argc != 1, row.regs[0] == 64]

    def after_call(row):
        need(not row.calls, "unexpected transfer")
        if row.kind == "write":
            return [z.UGT(length, 0), z.ULE(length, CAP), row.regs[19] == length,
                    row.regs[20] == DST, row.regs[21] == 8]
        need(row.kind == "exit", "return path")
        return [z.Or(z.And(length == 0, row.regs[0] == 0), z.And(z.UGT(length, CAP), row.regs[0] == 2))]

    def read(row):
        need(len(row.calls) == 1 and row.calls[0][0] == 63, "read only")
        _, fd, ptr, want = row.calls[0]
        post = [fd == 0, ptr == SRC + count, want == CAP+1-count, z.UGT(want, 0),
                z.UGE(ptr, SRC), ptr+want == SRC+CAP+1]
        r = row.regs
        if row.kind == "read":
            return post + [r[20] == CAP+1, z.ULE(r[19], CAP), z.ULE(r[21], 8),
                           z.Or(z.And(result == -4, retries > 0, r[19] == count, r[21] == retries-1),
                                z.And(result > 0, result < want, r[19] == count+result, r[21] == retries)),
                           rank(want, retries, CAP+1-r[19], r[21])]
        if row.kind == "call":
            return post + [result == 0, r[9] == BASE+BODY, r[30] == BASE+AFTER_CALL,
                           *[r[k] == v for k, v in enumerate([SRC, count, DST, CAP, WORK, CAP])]]
        need(row.kind == "exit", "read destination")
        return post + [z.Or(z.And(result == want, r[0] == 3),
                            z.And(result < 0, z.Or(result != -4, retries == 0), r[0] == 4))]

    def write(row):
        need(len(row.calls) == 1 and row.calls[0][0] == 64, "write only")
        _, fd, ptr, want = row.calls[0]
        post = [fd == 1, ptr == DST + count, want == length-count, z.UGT(want, 0),
                z.UGE(ptr, DST), ptr+want == DST+length]
        r = row.regs
        if row.kind == "write":
            return post + [z.UGT(r[19], 0), z.ULE(r[19], length), r[20]+r[19] == DST+length,
                           z.ULE(r[21], 8), z.UGE(r[20], DST), z.ULT(r[20], DST+length),
                           z.Or(z.And(result == -4, retries > 0, r[20] == ptr, r[19] == want, r[21] == retries-1),
                                z.And(result > 0, result < want, r[20] == ptr+result, r[19] == want-result,
                                      r[21] == retries)),
                           rank(want, retries, r[19], r[21])]
        need(row.kind == "exit", "write destination")
        return post + [z.Or(z.And(result == want, r[0] == 0, r[19] == 0, r[20] == DST+length),
                            z.And(z.Or(result <= 0, result > want), z.Or(result != -4, retries == 0),
                                  r[0] == 4))]

    base = [z.BitVec("incoming_" + str(k), 64) for k in range(31)]
    path_check("argc", START, base.copy(), [], setup)
    reader = base.copy()
    reader[19:22] = [count, bv(CAP+1), retries]
    path_check("read", READ, reader,
               [z.ULE(count, CAP), z.ULE(retries, 8), result >= -4095, result <= CAP+1-count], read)
    returning = base.copy()
    returning[0] = length
    path_check("return", AFTER_CALL, returning, [], after_call)
    writer = base.copy()
    writer[19:22] = [length-count, DST+count, retries]
    # Include a defensive rejection path for a positive over-report.
    path_check("write", WRITE, writer, [z.ULT(count, length), z.ULE(length, CAP), z.ULE(retries, 8),
                                       result >= -4095, result <= CAP+1], write)
    gaps = set(range(START, END, 4)) - visited
    need(gaps == {0x268, 0x278, 0x288, 0x298, 0x2a8} and
         all(unpack_from("<I", data, site)[0] == 0xd4200000 for site in gaps), "caller coverage")
    return dict(status="restricted-syscall-control-verified", schema="hia.experimental.arm64-toggle-io.v1",
                image_sha256=pin(data), model_sha256=pin(Path(__file__).read_bytes()),
                function_checker_sha256=pin(Path(body.__file__).read_bytes()), z3=z.get_version_string(),
                stages=records, paths=sum(len(k["paths"]) for k in records.values()),
                reached_words=len(visited), unreachable_brk_after_exit=len(gaps), retry_budget_per_phase=8,
                syscall_implementation_proved=False, external_io_progress_assumed=True,
                rollback_partial_writes=False, actual_kernel_verified=False)


if __name__ == "__main__":
    need(len(sys.argv) == 4, "supply ELF, toggle.hepta and usb.json")
    image, source, receipt = [Path(p).read_bytes() for p in sys.argv[1:]]
    proof = body.verify(image, source, receipt)
    report = prove(image)
    report["function_check"] = proof["status"]
    print(json.dumps(report, indent=2, sort_keys=True))
