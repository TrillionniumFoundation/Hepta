# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Induction obligations for the checker's HIA Core f4, f5 and f6, not for the native compiler."""
import argparse
import json
import operator
from pathlib import Path
import sys
import z3 as z

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import HERE, SOURCE, pinned, require, digest

BUF = object()
U64 = z.BitVecSort(64)
RAM = z.Array("read_buffer",U64,z.BitVecSort(8))
WIDTH = {"u8":8,"u64":64,"usize":64}


def word(x):
    return z.BitVecVal(x,64)


def one_of(x,*choices):
    return z.Or(*(x==k for k in choices))


def invariant(state):
    return z.And(state & 0xe3f == state & 65535, state & 1 != 0, z.ULE(z.LShR(state,16),2))


def instruction(pc):
    return z.Concat(*(RAM[pc+i] for i in (3,2,1,0)))


def spec(pc,end,state,count):
    """Architectural fields of unshifted 32-bit instructions, in little-endian order."""
    ins, next_ins = instruction(pc), instruction(pc+4)
    d, n, m = z.Extract(4,0,ins), z.Extract(9,5,ins), z.Extract(20,16,ins)
    top, amount = z.Extract(31,21,ins), z.Extract(15,10,ins)
    cond = z.Extract(15,12,ins)
    allowed = (0,1,2,3,4,5,9,10,11)
    def ready(reg):
        return z.Or(*(z.And(reg==r,z.Extract(r,r,state)==1) for r in allowed))
    def opcode(base):
        return z.And(top==base>>21, amount==(base>>10)&63)
    flagset = z.Extract(23,16,state)
    readable = z.And(ready(n),ready(m))
    same_dst = z.And(readable,d==n)
    # Wide immediate move. A MOVK only extends MOVZ of the same register.
    load = z.And(one_of(z.Extract(31,22,ins),0x4a,0x14a),one_of(d,*allowed))
    two = z.And(top==0x294,z.Extract(31,21,next_ins)==0x395,z.Extract(4,0,next_ins)==d)
    move = z.And(opcode(0x2a000000),one_of(d,*allowed),n==31,ready(m))
    invert = z.And(opcode(0x2a200000),d==m,n==31,ready(m))
    add = z.And(opcode(0x2b000000),same_dst)
    subtract = z.And(opcode(0x6b000000),readable,z.Or(d==n,d==31))
    logic = z.And(same_dst,z.Or(*(opcode(x) for x in (0x0a000000,0x2a000000,0x4a000000,0x1b007c00))))
    select = z.And(top==0xd4,z.Extract(11,10,ins)==0,readable,d==m,
                   z.Or(z.And(flagset==1,one_of(cond,2,3)),z.And(flagset==2,one_of(cond,0,1,2,3,8,9))))
    more = z.And(z.ULT(pc+8,end),z.ULT(count,128),
                 z.Or(load,move,invert,add,subtract,logic,select))
    after = pc+z.If(two,word(8),word(4))
    new_reg = z.If(z.Or(load,move),word(1)<<z.ZeroExt(59,d),word(0))
    flags = z.If(add,word(1),z.If(subtract,word(2),z.If(logic,word(0),z.ZeroExt(56,flagset))))
    updated = (state & 65535) | new_reg | (flags << 16)
    finish = z.And(pc+8==end,ins==0x2a0903e0,next_ins==0xd65f03c0,z.Extract(9,9,state)==1)
    return more,after,end,updated,count+1,z.If(finish,state,word(0))


OPERATIONS = {
    "bit.and":operator.and_, "bit.or":operator.or_, "bool.or":z.Or, "bool.and":z.And,
    "compare.lt":z.ULT, "compare.le":z.ULE, "compare.gt":z.UGT, "compare.ge":z.UGE,
    "compare.eq":operator.eq, "compare.ne":operator.ne, "select":z.If, "int.add.wrap":operator.add, "int.sub.wrap":operator.sub,
    "int.shl.checked":operator.lshift, "int.shr.checked":z.LShR,
}


class Loop:
    """Evaluate actual typed HIA blocks until a return or the next arrival at the loop head."""
    def __init__(self, core, pc, end):
        self.blocks = {f["name"]:{b["id"]:b for b in f["blocks"]} for f in core["functions"]}
        self.visited = set()
        self.safety = []
        self.pc, self.end = pc, end

    def evaluate(self, fn, label, values, guard=z.BoolVal(True), depth=0):
        require(depth < 70 and fn in ("f4","f5","f6"),"outside model")
        block = self.blocks[fn][label]
        self.visited.add((fn,label))
        env = {p["name"]:v for p,v in zip(block["params"],values,strict=True)}
        for op in block["ops"]:
            dst, = op["out"]
            args = [env[key] for key in op["args"]]
            tag = op["op"]
            if tag=="const":
                value = word(op["attrs"]["value"])
            elif tag=="buffer.load.u64.le":
                buf,index = args
                require(buf is BUF,"different buffer")
                self.safety.append(z.Implies(guard,z.And(z.UGE(index,self.pc),z.ULT(index,self.end),
                                                        z.ULE(index+8,self.end))))
                value = z.Concat(*(RAM[index+i] for i in range(7,-1,-1)))
            elif tag=="int.cast":
                item, = args
                require(op["attrs"]=={"mode":"wrap"} and item.size()<=WIDTH[dst["type"]],"unexpected cast")
                value = z.ZeroExt(WIDTH[dst["type"]]-item.size(),item)
            elif tag=="call":
                target = op["attrs"]["function"]
                require(target in ("f4","f5"),"unexpected helper")
                value, = self.evaluate(target,"b0",args,guard,depth+1)
            else:
                if tag in ("int.shl.checked","int.shr.checked"):
                    self.safety.append(z.Implies(guard,z.ULT(args[1],64)))
                value = OPERATIONS[tag](*args)
            if dst["type"]=="bool":
                require(z.is_bool(value),"Boolean output")
            else:
                require(z.is_bv(value) and value.size()==WIDTH[dst["type"]],"bit width")
            env[dst["name"]] = value
        term = block["term"]
        def edge(target,condition):
            node = target["target"]
            args = [env[k] for k in target["args"]]
            if fn=="f6" and node=="b1":
                require(len(args)==5 and args[0] is BUF, "loop interface")
                return (z.BoolVal(True),*args[1:],word(0))
            return self.evaluate(fn,node,args,condition,depth+1)
        if term["op"]=="ret":
            result, = (env[name] for name in term["values"])
            if fn != "f6":
                return (result,)
            return (z.BoolVal(False),word(0),word(0),word(0),word(0),result)
        if term["op"]=="jump":
            return edge(term,guard)
        require(term["op"]=="branch","unexpected terminator")
        cond = env[term["cond"]]
        yes = edge(term["then"],z.And(guard,cond))
        no = edge(term["else"],z.And(guard,z.Not(cond)))
        return tuple(z.If(cond,a,b) for a,b in zip(yes,no,strict=True))


def same(actual,expected):
    return z.And(actual[0]==expected[0],actual[-1]==expected[-1],
                 z.Implies(actual[0],z.And(*(a==b for a,b in zip(actual[1:5],expected[1:5],strict=True)))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=lambda x:Path(x).resolve(strict=True),required=True)
    root = parser.parse_args().root
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python3 -IB")
    pinned(root/"hepta/hia_agent_assembly.py","2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7")
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    core = assemble_program(pinned(HERE/"check.hepta",SOURCE))
    doc = core.as_dict()
    pc,end,state,count,arity = z.BitVecs("pc end state count arity",64)
    bounds = z.And(z.ULE(pc,end),z.ULE(end,1771))
    entry_bounds = z.And(bounds,z.UGE(arity,1),z.ULE(arity,6))
    step_bounds = z.And(bounds,z.ULE(count,128),invariant(state))
    model = Loop(doc,pc,end)
    entry = model.evaluate("f6","b0",[BUF,pc,end,arity])
    # Third output column is the unchanged end. Count starts at zero.
    mask = word(0)
    for i,reg in enumerate(range(6),1):
        mask = mask | z.If(z.UGE(arity,i),word(1<<reg),word(0))
    init = (z.BoolVal(True),pc,end,mask,word(0),word(0))
    initial_safety = z.And(*model.safety)
    model.safety.clear()
    step = model.evaluate("f6","b1",[BUF,pc,end,state,count])
    more,newpos,newend,updated,steps,output = step
    preserve = z.Implies(more,z.And(newend==end,z.ULT(pc,newpos),z.ULE(newpos,end),steps==count+1,
                                    z.ULE(steps,128),invariant(updated),updated & state & 65535 == state & 65535))
    terminal = z.Implies(output!=0,z.And(z.Not(more),pc+8==end,instruction(pc)==0x2a0903e0,
                                        instruction(pc+4)==0xd65f03c0,state & 512 != 0,
                                        output==state, z.ULE(count,128)))
    expected = spec(pc,end,state,count)
    obligations = {"abi_initialization":(entry_bounds,z.And(initial_safety,same(entry,init),invariant(entry[3]))),
                   "loads_and_shifts":(step_bounds,z.And(*model.safety)),
                   "inductive_step":(step_bounds,preserve),
                   "single_final_return":(step_bounds,terminal),
                   "instruction_contract":(step_bounds,same(step,expected))}
    results = {}
    for name,(domain,prop) in obligations.items():
        q = z.SolverFor("QF_AUFBV")
        q.set(timeout=30000)
        q.add(domain,z.Not(prop))
        results[name] = str(q.check())
        require(results[name]=="unsat",("not proved",name,results[name]))
    controls = {}
    for name,goal in (("defined_move", z.And(state==1,count==0,end==pc+12,instruction(pc)==0x2a0003e9,
                                               more,updated==513)),
                      ("two_instruction_literal",z.And(state==1,count==0,end==pc+16,more,newpos==pc+8)),
                      ("defined_return",z.And(state==513,count==1,output!=0)),
                      ("empty_input_rejected",z.And(pc==end,z.Not(more),output==0)),
                      ("add_no_carry_select",z.And(state==0x10203,instruction(pc)==0x1a893009,more)),
                      ("sub_borrow_select",z.And(state==0x20203,instruction(pc)==0x1a893009,more))):
        q = z.SolverFor("QF_AUFBV")
        q.set(timeout=10000)
        q.add(step_bounds,goal)
        controls[name] = str(q.check())
        require(controls[name]=="sat","expected reachable control")
    for fn in ("f4","f5","f6"):
        require(all((fn,key) in model.visited for key in model.blocks[fn]), "not all blocks traversed")
    print(json.dumps(dict(source=SOURCE,core=digest(core.canonical_bytes),scope="HIA Core f4,f5,f6 only",
                          solver=z.get_version_string(),logic="QF_AUFBV",counterexamples=results,controls=controls,
                          symbolic_blocks=len(model.visited),guarded_obligations=len(model.safety),
                          bounds=dict(byte_end=1771,operation_limit=128,arity=[1,6])),indent=2,sort_keys=True))


if __name__=="__main__":
    main()
