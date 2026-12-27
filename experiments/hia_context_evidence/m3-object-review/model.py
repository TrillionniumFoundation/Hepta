"""Straight-line x86-64 fragment taken solely from the independent objdump listing."""
import re

import cvc5
import z3 as z

from subject import core, digest, need

CODE = 0x100000
SAVED = ("rbx","rbp","r12","r13","r14","r15")


def solve(term, wanted):
    q = z.SolverFor("QF_BV")
    q.add(term)
    text = q.sexpr()+"\n(check-sat)\n"
    q.set(timeout=30000)
    actual = str(q.check())
    need(actual in ("sat","unsat"), "indeterminate Z3 result")
    need(actual == wanted, "unexpected Z3 result")
    c = cvc5.Solver()
    c.setLogic("QF_BV")
    c.setOption("tlimit-per","30000")
    p = cvc5.InputParser(c)
    p.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,text,"m3")
    commands = []
    while True:
        cmd = p.nextCommand()
        if cmd.isNull():
            break
        name = cmd.getCommandName()
        need(name in ("declare-fun","assert","check-sat") and "check-sat" not in commands,
             "unexpected SMT command")
        commands.append(name)
        if name != "check-sat":
            need(not cmd.invoke(c,p.getSymbolManager()), "unexpected solver response")
    need(commands[-2:] == ["assert","check-sat"] and commands.count("assert") == 1
         and str(c.checkSat()) == wanted, "unexpected cvc5 result")
    return dict(z3=wanted,cvc5=wanted,smt_sha256=digest(text.encode()))


def analyze(entry, listing, depth, program, wrong):
    # All modeled addresses must simplify to fixed offsets from initial RSP.
    def bv(n):
        return z.BitVecVal(n,64)
    regs = {r:z.BitVec(r,64) for r in (*SAVED,"rsp","rax","rcx","rdx","rsi","rdi")}
    initial = dict(regs)
    sp, arg = regs["rsp"],regs["rdi"]
    ret = z.BitVec("caller_return",64)
    memory = {0:ret}
    # A canonical, contiguous private stack above the fixed code mapping.
    pre = z.And(sp&15 == 8, z.UGE(sp,0x200000+depth), z.ULE(sp,(1<<47)-16),
                z.UGE(ret,0x110000), z.ULT(ret,0x200000))
    errors, trace, accesses, uninitialized = [], [], [], []

    def relative(value):
        offset = z.simplify(value-sp)
        need(z.is_bv_value(offset), "not a fixed stack offset")
        return offset.as_signed_long()

    def address(token):
        m = re.fullmatch(r"\[(rbp|rsp|rdi|rdx)([+-]0x[0-9a-f]+)?\]",token)
        need(m, "unsupported addressing")
        return regs[m[1]] + bv(int(m[2] or "0",0))

    def access(addr, store=None):
        offset = relative(addr)
        write = store is not None
        accesses.append((pc, "W" if write else "R", offset, 8))
        need(offset % 8 == 0 and -depth <= offset <= (-8 if write else 0)
             and offset >= relative(regs["rsp"]), "outside allocated qword")
        errors.extend([z.ULT(addr,sp-depth), z.ULT(addr,regs["rsp"]),
                       z.UGT(addr+7,sp+(-1 if write else 7)), addr&7 != 0])
        if write:
            memory[offset] = store
        elif offset not in memory:
            uninitialized.append((pc,offset))
            memory[offset] = z.BitVec("stack_probe",64)
        return memory[offset]

    def read(token):
        if token in regs:
            return regs[token]
        if token.startswith("0x"):
            return bv(int(token,16))
        return access(address(token))

    def push(value):
        regs["rsp"] -= 8
        access(regs["rsp"],value)

    def pop():
        value = access(regs["rsp"])
        regs["rsp"] += 8
        return value

    pc, link, final = entry, None, None
    while True:
        need(pc in listing and pc not in trace, "unknown instruction or cycle")
        trace.append(pc)
        length, op, *a = listing[pc]
        nxt = pc+length
        if op == "push":
            need(a == ["rbp"], "unexpected push")
            push(regs["rbp"])
        elif op in ("mov","movabs"):
            dst, src = a
            value = read(src)
            if dst in regs:
                regs[dst] = value
            else:
                access(address(dst),value)
        elif op == "lea":
            dst, src = a
            need(dst in ("rdi","rsi"), "unexpected pointer destination")
            regs[dst] = address(src)
        elif op in ("sub","add","and"):
            dst, src = a
            left, right = regs[dst],read(src)
            regs[dst] = {"sub":left-right,"add":left+right,"and":left&right}[op]
        elif op == "call":
            need(a == ["0"] and link is None, "expected direct internal call")
            errors.append(regs["rsp"] & 15 != 0)
            link = nxt
            push(bv(CODE+nxt))
            nxt = 0
        elif op == "leave":
            regs["rsp"] = regs["rbp"]
            regs["rbp"] = pop()
        elif op == "ret":
            target = pop()
            if link is not None:
                errors.append(target != CODE+link)
                nxt, link = link, None
            else:
                final = target
                break
        else:
            raise ValueError("unsupported instruction")
        errors.extend([z.ULT(regs["rsp"],sp-depth),z.UGT(regs["rsp"],sp)])
        pc = nxt
    need(len(trace) == len(listing) and uninitialized == [(11,-depth)], "coverage or stack probe")
    errors.extend([regs[r] != initial[r] for r in SAVED])
    errors.extend([final != ret,regs["rsp"] != sp+8,memory[0] != ret])
    lo = z.Extract(7,0,arg)
    expected = z.ZeroExt(56,core(program,lo))
    erroneous = z.ZeroExt(56,core(wrong,lo))
    value = regs["rax"]
    errors.extend([value != expected, value != z.ZeroExt(56,lo)])
    proof = solve(z.And(pre,z.Or(*errors)), "unsat")
    # Require an actual satisfiable model with input zero for the rejected +1 variant.
    negative = solve(z.And(pre,arg==0,value==0,expected==0,erroneous==1,value!=erroneous), "sat")
    return dict(trace=trace, accesses=accesses, uninitialized_probe_offset=-depth,
                value_or_abi_or_bounds_violation=proof,
                rejected_plus_one_at_zero=negative)
