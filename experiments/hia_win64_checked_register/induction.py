# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Inductive Core checks for this Win64 HIA register validator."""
import copy
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import z3 as z


HERE=Path(__file__).resolve().parent
SOURCE="2a301ba35abacf3e4c1405357e55a882c53197ef16cbf6e2af6d1b8b82f37ae3"


def pin(path,digest):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(path.name)
    return data


def invariant(state):
    # ECX rather than EDI is always the first input. Other ready bits must
    # only denote permitted Win64 carriers. EDI/ESI are checked in f7.
    return z.And(state & 0xfc7 == state & 65535,state & 2 != 0,z.ULE(z.LShR(state,16),2))


def decoder(doc,x):
    # The pinned Linux evaluator identifies initial/transition/walk by
    # f4/f5/f6. Alpha-rename only those three functions and calls.
    names={"f6":"f4","f8":"f5","f9":"f6"}
    functions=[]
    for original in doc["functions"]:
        if original["name"] not in names:
            continue
        fn=copy.deepcopy(original)
        fn["name"]=names[fn["name"]]
        for block in fn["blocks"]:
            for op in block["ops"]:
                if op["op"]=="call":
                    a=op["attrs"]
                    a["function"]=names[a["function"]]
        functions.append(fn)
    pc,end,state,count,arity=z.BitVecs("pc end state count arity",64)
    domain=z.And(z.ULE(pc,end),z.ULE(end,1169))
    valid=z.And(domain,z.UGE(arity,1),z.ULE(arity,6))
    step=z.And(domain,z.ULE(count,128),invariant(state))
    word,buf,ram=x["word"],x["BUF"],x["RAM"]
    model=x["Loop"]({"functions":functions},pc,end)
    actual=model.evaluate("f6","b0",[buf,pc,end,arity])
    mask=word(0)
    for i,reg in enumerate((1,2,8,9,10,11),1):
        mask=mask|z.If(z.UGE(arity,i),word(1<<reg),word(0))
    initial=(z.BoolVal(True),pc,end,mask,word(0),word(0))
    check("initial_mask",valid,z.And(x["same"](actual,initial),invariant(actual[3])))
    result=model.evaluate("f6","b1",[buf,pc,end,state,count])
    more,next_pc,next_end,next_state,steps,output=result
    proceed,after,bound,mask2,count2,_=x["spec"](pc,end,state,count)
    # No ret inside the register-only interval. f7 alone checks the final
    # return and EAX. At the exact boundary f9 just reports count and state.
    finished=z.If(pc==end,(count<<24)|state,word(0))
    expected=(z.And(pc!=end,proceed),after,bound,mask2,count2,finished)
    check("instruction_contract",step,x["same"](result,expected))
    check("loads_and_shifts",step,z.And(*model.safety))
    check("preservation",step,z.Implies(more,z.And(next_end==end,z.ULT(pc,next_pc),
          z.ULE(next_pc,end),steps==count+1,z.ULE(steps,128),invariant(next_state),
          next_state & state & 65535 == state & 65535)))
    check("interior_ret_rejected",z.And(step,pc!=end,ram[pc]==195),z.And(z.Not(more),output==0))
    check("move_control",z.And(step,state==2,pc+2==end,ram[pc]==137,ram[pc+1]==200),
          z.Not(more),control=True)
    check("cmov_needs_comparison",z.And(step,state==0x10003,pc+3==end,
          ram[pc]==15,ram[pc+1]==68,ram[pc+2]==193),z.And(z.Not(more),output==0))
    if not all((fn,b) in model.visited for fn,blocks in model.blocks.items() for b in blocks):
        raise ValueError("unvisited block")
    return len(model.visited),len(model.safety)


RESULTS={}


def check(label,domain,claim,control=False):
    if label in RESULTS:
        raise ValueError("duplicate obligation")
    s=z.SolverFor("QF_AUFBV")
    s.set(timeout=30000)
    s.add(domain)
    if s.check()!=z.sat:
        raise ValueError("empty or unknown domain "+label)
    s.add(z.Not(claim))
    result=s.check()
    if result!=(z.sat if control else z.unsat):
        raise ValueError((label,str(result)))
    RESULTS[label]=str(result)


def wrapper(doc,x):
    # Symbolically interpret the actual f7 with f9 replaced by an arbitrary
    # result. Check the guard, call interval, result interpretation, and
    # masked little-endian loads for every supported signature and frame.
    ops={**x["OPERATIONS"],"int.sub.wrap":lambda a,b:a-b,"int.mul.wrap":lambda a,b:a*b}
    word,buf,ram=x["word"],x["BUF"],x["RAM"]
    fn,=[f for f in doc["functions"] if f["name"]=="f7"]
    blocks={b["id"]:b for b in fn["blocks"]}
    seen=set()
    start,size,abstract=z.BitVecs("start size walk_result",64)
    end=start+size
    # Subject to accepted layout: file length bounds, and at least one
    # symbol (18 bytes) and 4-byte string header follow the code.
    domain=z.And(z.ULE(start,219),z.UGE(size,3),z.ULE(size,791),z.ULE(end+22,1169))
    for frame in (0,1):
        for n in range(1,7):
            calls=[]
            guards=[]

            def block(label,values,reachable,depth=0):
                if depth>40:
                    raise ValueError("not the bounded argument loop")
                seen.add(label)
                b=blocks[label]
                env={v["name"]:a for v,a in zip(b["params"],values,strict=True)}
                for op in b["ops"]:
                    out,=op["out"]
                    tag=op["op"]
                    args=[env[name] for name in op["args"]]
                    if tag=="const":
                        value=word(op["attrs"]["value"])
                    elif tag=="int.cast":
                        a,=args
                        if op["attrs"]!={"mode":"wrap"} or out["type"] not in ("u64","usize"):
                            raise ValueError("cast")
                        value=z.ZeroExt(64-a.size(),a)
                    elif tag in ("buffer.load","buffer.load.u64.le"):
                        source,at=args
                        if source is not buf:
                            raise ValueError("not input")
                        width=1 if tag=="buffer.load" else 8
                        guards.append(z.Implies(reachable,z.And(z.UGE(at,start),
                                      z.ULE(at,end+22-width))))
                        value=ram[at] if width==1 else z.Concat(*[ram[at+i] for i in reversed(range(8))])
                    elif tag=="call":
                        if args[0] is not buf or op["attrs"]["function"]!="f9":
                            raise ValueError("unexpected helper")
                        calls.append((reachable,*args[1:]))
                        value=abstract
                    else:
                        if tag=="int.shl.checked":
                            guards.append(z.Implies(reachable,z.ULT(args[1],64)))
                        value=ops[tag](*args)
                    env[out["name"]]=z.simplify(value)
                term=b["term"]
                def edge(e,when):
                    return block(e["target"],[env[k] for k in e["args"]],when,depth+1)
                if term["op"]=="ret":
                    key,=term["values"]
                    return env[key]
                if term["op"]=="jump":
                    return edge(term,reachable)
                if term["op"]!="branch":
                    raise ValueError("term")
                pred=env[term["cond"]]
                if z.is_true(pred) or z.is_false(pred):
                    return edge(term["then" if z.is_true(pred) else "else"],reachable)
                return z.If(pred,edge(term["then"],z.And(reachable,pred)),
                            edge(term["else"],z.And(reachable,z.Not(pred))))

            got=block("b0",[buf,start,size,word(n),word(frame)],z.BoolVal(True))
            ((when,lo,hi,count),)=calls
            prefix=bytes.fromhex("57 56 48 83 ec 08") if frame else b""
            for param in range(5,n+1):
                offset=8*param+24*frame
                prefix+=bytes([0x44,0x8b,0x54 if param==5 else 0x5c,0x24,offset])
            suffix=bytes.fromhex("48 83 c4 08 5e 5f c3") if frame else b"\xc3"
            match=z.And(z.UGE(size,len(prefix)+len(suffix)+2),
                        *(ram[start+i]==v for i,v in enumerate(prefix)),
                        *(ram[end-i-1]==v for i,v in enumerate(reversed(suffix))))
            permitted=z.And(match,abstract & 1 == 1,(abstract & 192 != 0)==bool(frame))
            answer=z.If(permitted,abstract+((1+6*frame+max(n-4,0))<<24),word(0))
            check(f"frame{frame}_arity{n}",domain,z.And(
                when==match,got==answer,*guards,
                z.Implies(when,z.And(lo==start+len(prefix),hi==end-len(suffix),count==n,
                                      z.ULT(lo,hi),z.ULE(hi,end)))))
            # Every signature permits a successful nonzero wrapper result.
            check(f"reachable_frame{frame}_arity{n}",domain,got==0,control=True)
    if seen!=set(blocks):
        raise ValueError("unvisited frame block")
    return len(seen)


def main(root):
    base=root/"experiments/hia_checked_register"
    for path,key in (
        (root/"hepta/hia_agent_assembly.py","2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7"),
        (base/"induction.py","e8dc792e36ca3603d1a970c59f970596aa29483a2e35f109f146f8db7ca5100f"),
        (base/"build.py","37e7c66a3612cb6d3b29e11e49841a45050756f60ed1911cdcd7438561426f0d"),
    ):
        pin(path,key)
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    core=assemble_program(pin(HERE/"check.hepta",SOURCE))
    doc=core.as_dict()
    x=runpy.run_path(str(base/"induction.py"))
    blocks,guards=decoder(doc,x)
    frame_blocks=wrapper(doc,x)
    print(json.dumps(dict(format="hia-win64-check-lemmas.v1",source=SOURCE,
          core=sha256(core.canonical_bytes).hexdigest(),solver=z.get_version_string(),
          scope="HIA Core f6, f7, f8, f9 only",decoder_blocks=blocks,
          wrapper_blocks=frame_blocks,decoder_guards=guards,results=RESULTS),
          sort_keys=True,indent=2))


if __name__=="__main__":
    if len(sys.argv)!=2 or not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise SystemExit("python -IB induction.py HEPTA_ROOT")
    main(Path(sys.argv[1]).resolve(strict=True))
