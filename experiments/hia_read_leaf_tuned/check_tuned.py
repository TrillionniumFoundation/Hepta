"""Recheck decoded changes against the pinned two-word HIA Core."""
from collections import Counter
from pathlib import Path
import argparse
import json
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare_tuned as bench
from common import OLD, checked, tree, trial, require, run
import check_next as base
from check_next import COUNT, STOP, P, PRIOR, C, READ, N, DATA, VALID, prove, z


def target(args):
    return int(args.split()[0],16)


def flags_dead(rows,start):
    # Folding the original address ADD removes a write to arithmetic flags.
    # Follow direct jumps until a full overwrite or function exit.
    addresses = {a:i for i,(a,_,_) in enumerate(rows)}
    seen = set()
    i = start
    while True:
        require(i not in seen,"unresolved flag cycle")
        seen.add(i)
        _,op,args = rows[i]
        if op in ("cmp","test","add","sub","xor","or","and","neg","ret","ud2"):
            return
        if op=="jmp":
            i = addresses[target(args)]
        else:
            require(op in ("mov","movzx","movabs","lea","not","imul","shr","shl","leave","nop"),
                    f"flags not known dead before {op}")
            i += 1


def normalized(rows, first, prefix):
    """Expand indexed loads to the earlier three instructions and normalize branch addresses."""
    positions, result, kinds = {}, [], Counter()
    for i in range(first,len(rows)):
        a,op,args = rows[i]
        positions[a] = len(result)
        m = re.fullmatch(r"(r\w+),(BYTE|QWORD) PTR \[r10\+(r\w+)\*1\]",args)
        if m:
            dst,width,index = m.groups()
            require(dst!=index and dst!="r10" and op==("movzx" if width=="BYTE" else "mov"),"unexpected load")
            result.extend([("mov",dst+",r10"),("add",dst+","+index),(op,f"{dst},{width} PTR [{dst}+0x0]")])
            kinds[width] += 1
            flags_dead(rows,i+1)
        else:
            result.append((op,args))
    out = []
    for op,args in [r[1:] for r in prefix]+result:
        if op.startswith("j") or op=="call":
            dest = target(args)
            args = ("suffix",positions[dest]) if dest in positions else ("prefix",dest)
        out.append((op,args))
    return out,dict(kinds)


def decode(rows, old):
    first, = [i for i,(_,op,_) in enumerate(rows) if op=="movdqu"]
    end = next(i for i in range(first,len(rows)) if rows[i][1]=="je")
    mid = next(i+1 for i in range(first,end) if rows[i][1:]==("or","rbx,rcx"))
    loop = rows[first:end+1]
    start = next(i for i,r in enumerate(rows) if r[1]=="movabs")
    after = next(i for i,r in enumerate(rows) if r[1]=="jmp")
    entry = next(i for i,r in enumerate(rows) if r[1:]==("mov","rdx,r11"))
    require(rows[:start]==old[:start],"unexpected entry change")
    constants = rows[start:after]
    require([op for _,op,_ in constants]==["movabs","movq","punpcklqdq"]*11, "changed constant setup")
    require([r[1:] for r in rows[entry:entry+2]]==[("mov","rdx,r11"),("sub","rdx,0x10")]
            and rows[entry+2][1]=="jb" and rows[entry+3][1:]==("cmp","r8,rdx") and rows[entry+4][1]=="ja",
            "wrong guard")
    trap = target(rows[entry+2][2])
    j = next(i for i,row in enumerate(rows) if row[0]==trap)
    require(target(rows[entry+4][2])==trap and [r[1] for r in rows[j:j+2]]==["call","ud2"],"missing trap")
    init = rows[entry+5:entry+8]
    require([r[1:] for r in init]==[("mov","rax,rdi"),("and","rax,0x80"),("movq","xmm4,rax")]
            and all(op=="nop" for _,op,_ in rows[entry+8:first]),"unexpected preheader")
    require(rows[first][1:]==("movdqu","xmm0,XMMWORD PTR [r10+r8*1]"),"wrong indexed word")
    require([(op,target(arg)) for _,op,arg in loop if op.startswith("j")] ==
            [("ja",rows[end+1][0]),("je",rows[first][0])], "wrong local branch")
    require(rows[end-3][1:]==("cmp","r8,rdx") and rows[end-1][1:]==("test","rbx,rbx"),"bad compare")
    require([r[1:] for r in rows[end+1:end+3]]==[("pmovmskb","edi,xmm4"),("shl","rdi,0x7")],
            "wrong carry extraction")
    require(all(not op.startswith("j") or not rows[entry][0]<target(arg)<=rows[end+2][0]
                or a in (rows[end-2][0],rows[end][0]) for a,op,arg in rows), "branch into region")
    require(all(not ("xmm" in arg) or start<=i<after or entry<=i<=end+2
                for i,(_,op,arg) in enumerate(rows)), "SIMD elsewhere")
    require(all(arg.split(",")[0] not in {"xmm"+str(i) for i in range(5,16)} | {"r10","r11","rdx"}
                for _,_,arg in loop), "modified extent, base or constant")
    previous_exit = next(i for i,r in enumerate(old) if r[1:]==("mov","rbx,r8") and i>entry)
    before,_ = normalized(old,previous_exit,old[after:entry])
    now,kinds = normalized(rows,end+3,rows[after:entry])
    require(before==now and kinds=={"BYTE":9,"QWORD":7},"unaccounted scalar, edge or wrapper change")
    stats = {"word_start":hex(rows[first][0]),"back_edge":hex(rows[end][0]),"instructions":len(loop),
             "bytes":rows[end+1][0]-rows[first][0],"frame_operands":sum("[rbp" in a for _,_,a in loop),
             "opcodes":dict(Counter(op for _,op,_ in loop)), "indexed_scalar_loads":kinds,
             "preheader_instructions":first-entry,"normalized_outer_instructions":len(now)}
    return constants,init,rows[first:mid],rows[mid:end-3],stats


def simd(constants,init,body,block):
    regs = {"rdi":PRIOR}
    base.execute(constants+init,regs)
    lane = z.BitVec("previous_lane",8)
    ext = z.BitVecVal(0,8)
    same = z.Extract(7,7,lane)==z.Extract(7,7,PRIOR)
    rows = [prove("initial_lane",True,regs["xmm4"][0]==(z.Extract(7,0,PRIOR)&128),
                  *(x==0 for x in regs["xmm4"][1:]))]
    regs["xmm4"] = [lane]+[ext]*15
    for a,op,args in body:
        d,s = args.split(",")
        require(d in {"xmm0","xmm1","xmm2","xmm3","xmm4","ebx","ecx","esi","rbx"},
                "changed persistent operand")
        if op=="movdqu":
            require((d,s)==("xmm0","XMMWORD PTR [r10+r8*1]"),"wrong pair load")
            regs[d] = DATA
        elif op=="pmovmskb":
            require(d in ("ebx","esi","ecx"),"wrong mask")
            regs["r"+d[1:]] = z.ZeroExt(48,z.Concat(*[z.Extract(7,7,v) for v in reversed(regs[s])]))
        elif op=="paddb":
            regs[d] = [x+y for x,y in zip(regs[d],regs[s],strict=True)]
        elif op=="psrldq":
            amount = int(s,0)
            require(0<amount<=16,"bad shift")
            regs[d] = regs[d][amount:]+[ext]*amount
        else:
            require(not base.execute([(a,op,args)],regs),"SIMD branch")
    env,checks = base.masks(block)
    output = regs["xmm4"]
    returned = z.ZeroExt(48,z.Concat(*[z.Extract(7,7,b) for b in reversed(output)]))<<7
    rows.extend([
        prove("read_and_shift",VALID,*checks),
        prove("carry_lane",same,*(b==0 for b in output[1:]),returned==env["zv_next_prior"],
              z.Extract(7,7,output[0])==z.Extract(7,7,env["zv_next_prior"])),
        prove("candidate_flags",same,regs["rsi"]==env["candidate_flags"]),
        prove("stop_flags",same,regs["rbx"]==env["stop_flags"]),
    ])
    return rows


def suffix(body,block):
    regs = dict(r8=P,r9=C,rbx=STOP,rsi=COUNT)
    def reg(name):
        return "r"+name[1:] if name.startswith("e") else name
    def value(arg,width):
        if arg in ("1",) or arg.startswith("0x"):
            return z.BitVecVal(int(arg,0),width)
        require(width==(32 if arg.startswith("e") else 64),"wrong operand width")
        return z.Extract(31,0,regs[reg(arg)]) if width==32 else regs[arg]
    for _,op,args in body:
        d,*src = args.split(",")
        width = 32 if d.startswith("e") else 64
        require(d in ("eax","ecx","r8","r9","r12"),"unexpected count register")
        if op=="lea":
            require(d=="eax" and src==["[r12-0x1]"],"wrong LEA")
            result = z.Extract(31,0,regs["r12"]-1)
        elif op=="neg":
            require(not src,"wrong negate")
            result = -value(d,width)
        elif op=="imul":
            a,b = src
            result = value(a,width)*value(b,width)
        elif op=="mov":
            s, = src
            result = value(s,width)
        else:
            s, = src
            a,b = value(d,width),value(s,width)
            result = {"sub":lambda:a-b,"add":lambda:a+b,"shr":lambda:z.LShR(a,b),"and":lambda:a&b}[op]()
        regs[reg(d)] = z.ZeroExt(32,result) if width==32 else result
    env = dict(psrc=READ,pidx=P,ptotal=C,prior=PRIOR,stop_flags=STOP,candidate_flags=COUNT,zv_next_prior=base.CARRY)
    obligations = []
    base.operations(block["ops"][base.until(block,"candidate_flags"):],env,obligations)
    index = regs["r8"]
    back = z.And(z.ULE(index,N-16),regs["rbx"]==0)
    entering = z.And(z.UGE(N,16),z.ULE(P,N-16))
    return [
        prove("guard",True,entering==VALID, z.And(z.UGE(N,8),z.ULE(P,N-8))==z.And(z.ULE(P,N),z.UGE(N-P,8))),
        prove("first_marker",True,regs["r12"]==env["first_marker"]),
        prove("count32",True,*obligations,regs["r9"]==env["v_next_count"]),
        prove("cursor",VALID,index==env["v_next_offset"],z.UGT(index,P),z.ULE(index,N)),
        prove("branch",VALID,back==env[block["term"]["cond"]]),
        prove("guard_reentry",z.And(entering,back),z.ULE(index,N),z.UGE(N-index,16)),
    ]


def mutate(rows, test, update):
    changed = rows[:]
    i = next(i for i,(_,op,args) in enumerate(rows) if test(op,args))
    a,op,args = changed[i]
    changed[i] = (a,*update(op,args))
    return changed


def negative_controls(rows,old,segments,block,program,plan):
    from copy import deepcopy
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_machine_plan import MachinePlanRejected
    from hepta import hia_read_leaf_machine as leaf
    import tuned

    const,init,vector,count,_ = segments
    checks = []
    for label,mode,changed,want in [
        ("letter_bound","simd",mutate(vector,lambda op,args:op=="paddb",lambda op,args:(op,"xmm1,xmm6")),"carry_lane"),
        ("cross_word_carry","simd",mutate(vector,lambda op,args:op=="psrldq",lambda op,args:(op,"xmm4,0xe")),"carry_lane"),
        ("lost_high_bit","simd",mutate(vector,lambda op,args:op=="or",lambda op,args:("mov",args)),"stop_flags"),
        ("population_product","suffix",mutate(count,lambda op,args:op=="imul",
                                            lambda op,args:(op,"eax,eax,0x1000000")),"count32"),
    ]:
        try:
            if mode=="simd":
                simd(const,init,changed,block)
            else:
                suffix(changed,block)
        except ValueError as e:
            if not str(e).startswith(want+" sat "):
                raise
            checks.append({"mutation":label,"case":want,"disagreement":"sat"})
        else:
            raise ValueError("missed semantic mutation "+label)
    for label,mutant,want in [
        ("wrong_index",mutate(rows,lambda op,args:"BYTE PTR [r10+rsi" in args,
                              lambda op,args:(op,args.replace("rsi","r8"))),"unaccounted scalar"),
        ("skip_boundary",mutate(rows,lambda op,args:op=="ja",lambda op,args:("jae",args)),"wrong guard"),
    ]:
        try:
            decode(mutant,old)
        except ValueError as e:
            require(str(e).startswith(want),"unexpected decoder refusal")
            checks.append({"mutation":label,"refused":str(e)})
        else:
            raise ValueError("missed decode mutation "+label)
    swapped = deepcopy(plan)
    for key,reg in list(swapped["transient_registers"].items()):
        swapped["transient_registers"][key] = {"r8":"r9","r9":"r8"}.get(reg,reg)
    text = trial.source.replace(trial.source.advanced(),"bit.and(negative_flags,stop_flags)",
                                "bit.or(negative_flags,stop_flags)")
    program2 = assemble_program(text)
    first = trial.agent_plan.plan_for(program2,trial.T.old.placement.tuned(program2,trial.measure.plan),leaf)
    plan2 = trial.schedule.schedule(program2,first,leaf)
    renamed = assemble_program(re.sub(r"\bbulk\b","renamed",trial.source.advanced()))
    alt = trial.agent_plan.plan_for(renamed,trial.T.old.placement.tuned(renamed,trial.measure.plan),leaf)
    for label,p,spec,reason in [("homes",program,swapped,"unexpected word homes"),
                                ("renamed_classifier",renamed,alt,"different word loop"),
                                ("word_marker",program2,plan2,"different word loop")]:
        try:
            tuned.emit(p,plan=spec,foreign_buffer_exports=(("context_tokens",run.LIMIT),),choices=bench.CHOSEN)
        except MachinePlanRejected as exc:
            require(reason in str(exc),"unexpected matcher refusal "+str(exc))
            checks.append({"mutation":label,"refused":str(exc),"core_sha256":p.sha256})
        else:
            raise ValueError("missed matcher mutation "+label)
    return checks


def physical_scratch(rows,tmp,program,plan):
    # The v5 validator permits the other assignment of R10 and R11.
    # Compare every decoded operand including all SIB addresses.
    from copy import deepcopy
    import tuned
    other = deepcopy(plan)
    other["base"]["scratch_registers"] = {"r10":"r11","r11":"r10"}
    image = tuned.emit(program,plan=other,foreign_buffer_exports=(("context_tokens",run.LIMIT),),choices=bench.CHOSEN)
    path = tmp/"alternate.o"
    path.write_bytes(image.object_bytes)
    alternate = base.parsed(path)
    mapping = {"r10":"r11","r11":"r10"}
    swapped = [(a,op,re.sub(r"\b(?:r10|r11)\b",lambda m:mapping[m[0]],args)) for a,op,args in rows]
    require(alternate==swapped and alternate!=rows,"incorrect scratch renaming")
    return {"object_sha256":image.sha256,"decoded_rows":len(alternate),
            "renamed_operands":sum(x!=y for x,y in zip(rows,alternate,strict=True))}


def addressing(tmp):
    """Decode every base assignment, index and destination admitted here."""
    from hepta.hia_machine_x64 import Code
    from hepta.hia_machine_plan import MachinePlanRejected
    from hepta import hia_read_leaf_machine as leaf
    import tuned

    locations = (*leaf.EXTRA,*leaf.plans.VALUE_REGISTERS)
    encoded = bytearray()
    expected = []
    for base,length in (("r10","r11"),("r11","r10")):
        code = Code(scratch_registers={"r10":base,"r11":length})
        for idx in ("rcx",*locations):
            address = f"[{base}+{idx}*1]"
            for kind,mnemonic,size in (("byte","movzx","BYTE"),("word","mov","QWORD")):
                for dst in ("rax",*locations):
                    tuned.indexed(code,kind,dst,idx)
                    expected.append((mnemonic,f"{dst},{size} PTR {address}"))
            tuned.indexed(code,"pair","xmm0",idx)
            expected.append(("movdqu",f"xmm0,XMMWORD PTR {address}"))
        try:
            tuned.indexed(code,"byte","rax","rsp")
        except MachinePlanRejected:
            pass
        else:
            raise ValueError("unexpected no-index encoding")
        encoded.extend(code.data)
    path = tmp/"addresses.bin"
    path.write_bytes(encoded)
    output = run.command("objdump","-D","-b","binary","-m","i386:x86-64","-M","intel",
                         "--no-show-raw-insn",str(path)).decode()
    actual = re.findall(r"^[ \t]*[a-f0-9]+:[ \t]+(\w+)[ \t]+([^\n]+)$",output,flags=re.MULTILINE)
    require(actual==expected,"wrong scalar or vector base plus index")
    return {"instructions":len(expected),"encoded_sha256":run.digest(encoded),"rejected_rsp":2}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results",type=Path,default=HERE/"results")
    args = parser.parse_args()
    identity = json.loads((args.results/"measurements.json").read_bytes())["identity"]
    baseline = json.loads((OLD/"results/obligations.json").read_bytes())
    require(identity["freeze"]==bench.freeze(),"changed inputs")
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tmp = Path(td)
        tree(tmp,core_only=True)
        program,plan = checked()
        profile = bench.selected()
        _,original,_,_ = trial.candidate()
        require(program.sha256==identity["build"]["core_sha256"]==baseline["core_sha256"]
                and original.sha256==baseline["object_sha256"]
                and profile.sha256==identity["build"]["object_sha256"]
                and profile.implementation_sha256==identity["build"]["implementation_sha256"],"object drift")
        block, = (b for b in program.as_dict()["functions"][0]["blocks"] if b["id"]=="bulk")
        a,b = tmp/"t.o",tmp/"prior.o"
        a.write_bytes(profile.object_bytes)
        b.write_bytes(original.object_bytes)
        rows,old = base.parsed(a),base.parsed(b)
        addresses = addressing(tmp)
        scratch = physical_scratch(rows,tmp,program,plan)
        decoded = decode(rows,old)
        const,init,vector,count,stats = decoded
        queries = simd(const,init,vector,block)+suffix(count,block)
        negatives = negative_controls(rows,old,decoded,block,program,plan)
        print(json.dumps({"core_sha256":program.sha256,"object_sha256":profile.sha256,
                          "prior_proof_sha256":run.digest((OLD/"results/obligations.json").read_bytes()),
                          "checker_sha256":{p.name:run.digest(p.read_bytes()) for p in
                                            map(Path,(__file__,base.__file__,base.old.__file__))},
                          "solver":z.get_version_string(),
                          "objdump":run.command("objdump","--version").decode().splitlines()[0],
                          "scope":"decoded classifier, carry, count, local branch and normalized outer instructions",
                          "full_machine_refinement":False,"whole_program_equivalence":False,
                          "word_loop":stats,"addressing":addresses,"checks":queries,"negatives":negatives,"scratch":scratch},indent=2,sort_keys=True))


if __name__=="__main__":
    main()
