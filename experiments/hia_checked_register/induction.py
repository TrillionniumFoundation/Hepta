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
    return z.And(state & 0xfc7 == state & 65535, state & 128 != 0, z.ULE(z.LShR(state,16),2))


def spec(pc,end,state,count):
    """ISA-side transition. Names are hardware numbers. An absent return or a bad step returns zero."""
    first = RAM[pc]
    has_rex = one_of(first,0x41,0x44,0x45)
    rex = z.If(has_rex,first,z.BitVecVal(0,8))
    op_pc = pc + z.If(has_rex,word(1),word(0))
    op, ext = RAM[op_pc], RAM[op_pc+1]
    escaped = op==15
    literal = z.Extract(7,3,op)==0b10111
    modrm = z.If(escaped,RAM[op_pc+2],ext)
    length = z.If(literal,word(5),z.If(escaped,word(3),word(2)))
    after = op_pc+length
    def register(high,low):
        return z.Concat(high,low)
    r = register(z.Extract(2,2,rex),z.Extract(5,3,modrm))
    m = register(z.Extract(0,0,rex),z.Extract(2,0,modrm))
    dst = register(z.Extract(0,0,rex),z.Extract(2,0,op))
    def allowed(reg):
        return one_of(reg,0,1,2,6,7,8,9,10,11)
    def defined(reg):
        return z.Or(*[
            z.And(reg==i,z.Extract(i,i,state)==1) for i in (0,1,2,6,7,8,9,10,11)])
    def bit(reg):
        return word(1) << z.ZeroExt(60,reg)
    flagset = z.Extract(23,16,state)
    copy = z.And(op==0x89,defined(r),allowed(m))
    invert = z.And(op==0xf7,r==2,defined(m))
    multiply = z.And(escaped,ext==0xaf)
    move = z.And(escaped,z.Or(z.And(flagset==1,one_of(ext,0x42,0x43)),
                             z.And(flagset==2,one_of(ext,0x42,0x43,0x44,0x45,0x46,0x47))))
    binary = z.And(defined(r),defined(m),z.Or(multiply,move,one_of(op,1,9,0x21,0x29,0x31,0x39)))
    forms = z.Or(z.And(literal,z.Not(z.Extract(2,2,rex)==1),allowed(dst)),
                 z.And(z.Extract(7,6,modrm)==3,z.Or(copy,invert,binary)))
    is_return = z.And(first==0xc3,pc+1==end,z.Extract(0,0,state)==1)
    proceed = z.And(z.ULT(count,128),z.ULE(after,end),forms)
    mask = state & 65535
    new_flags = z.If(one_of(op,0x29,0x39),word(2),
                     z.If(op==1,word(1),z.If(z.Or(multiply,one_of(op,9,0x21,0x31)),
                                             word(0),z.ZeroExt(56,flagset))))
    new_defs = z.If(copy,bit(m),z.If(literal,bit(dst),word(0)))
    output = z.If(is_return,state+((count+1)*16777216),word(0))
    return proceed,after,end,mask | new_defs | (new_flags*65536),count+1,output


OPERATIONS = {
    "bit.and":operator.and_, "bit.or":operator.or_, "bool.or":z.Or, "bool.and":z.And,
    "compare.lt":z.ULT, "compare.le":z.ULE, "compare.gt":z.UGT, "compare.ge":z.UGE,
    "compare.eq":operator.eq, "compare.ne":operator.ne, "select":z.If, "int.add.wrap":operator.add,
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
            elif tag=="buffer.load":
                buf,index = args
                require(buf is BUF,"different buffer")
                self.safety.append(z.Implies(guard,z.And(z.UGE(index,self.pc),z.ULT(index,self.end))))
                value = RAM[index]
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
    bounds = z.And(z.ULE(pc,end),z.ULE(end,1675))
    entry_bounds = z.And(bounds,z.UGE(arity,1),z.ULE(arity,6))
    step_bounds = z.And(bounds,z.ULE(count,128),invariant(state))
    model = Loop(doc,pc,end)
    entry = model.evaluate("f6","b0",[BUF,pc,end,arity])
    # Third output column is the unchanged end. Count starts at zero.
    mask = word(0)
    for i,reg in enumerate((7,6,2,1,8,9),1):
        mask = mask | z.If(z.UGE(arity,i),word(1<<reg),word(0))
    init = (z.BoolVal(True),pc,end,mask,word(0),word(0))
    require(not model.safety,"unexpected entry hazards")
    step = model.evaluate("f6","b1",[BUF,pc,end,state,count])
    more,newpos,newend,updated,steps,output = step
    preserve = z.Implies(more,z.And(newend==end,z.ULT(pc,newpos),z.ULE(newpos,end),steps==count+1,
                                    z.ULE(steps,128),invariant(updated),updated & state & 65535 == state & 65535))
    terminal = z.Implies(output!=0,z.And(z.Not(more),pc+1==end,RAM[pc]==0xc3,state & 1 == 1,
                                        z.LShR(output,24)==count+1,z.ULE(z.LShR(output,24),129)))
    expected = spec(pc,end,state,count)
    obligations = {"abi_initialization":(entry_bounds,z.And(same(entry,init),invariant(entry[3]))),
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
    for name,goal in (("defined_move", z.And(state==128,count==0,end==pc+3,RAM[pc]==137,
                                                 RAM[pc+1]==248,more,updated==129)),
                      ("defined_return",z.And(state==129,count==1,output!=0)),
                      ("empty_input_rejected",z.And(pc==end,z.Not(more),output==0))):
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
                          bounds=dict(byte_end=1675,operation_limit=128,arity=[1,6])),indent=2,sort_keys=True))


if __name__=="__main__":
    main()
