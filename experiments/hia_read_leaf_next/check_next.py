"""Local Core, scalar grammar and decoded word-path obligations for the measured profile."""
from collections import Counter
from pathlib import Path
import argparse
import json
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure_next as trial
import check_attributes as attr
from check_attributes import C, N, P, ZERO, ONE, READ, X, NEXT, z, old, words, run, require

DATA = X + NEXT
PRIOR = z.BitVec("arbitrary_carry", 64)
STOP = z.ZeroExt(48, z.BitVec("slow_mask",16))
COUNT = z.ZeroExt(48, z.BitVec("count_mask",16))
CARRY = z.BitVec("next_carry",64)
VALID = z.And(z.ULE(P,N),z.UGE(N-P,16))
BOUND = z.And(z.ULE(N,run.LIMIT),VALID)


def prove(case, assumption, *claims):
    s = z.SolverFor("QF_BV")
    s.set(timeout=30000)
    s.add(assumption)
    require(s.check() == z.sat, "empty premise "+case)
    s.add(z.Not(z.And(*claims)))
    query = s.to_smt2()
    r = s.check()
    if r != z.unsat:
        detail = str(s.model()) if r == z.sat else s.reason_unknown()
        raise ValueError(f"{case} {r} {detail}")
    return {"case": case, "checks":len(claims), "premise":"sat", "disagreement":str(r),
            "query_sha256":run.digest(query.encode())}


def scalar(fn, blocks):
    """Adapt the scalar contracts and successor assumptions to the new 16-byte minimum."""
    before = old.sign,old.expression,old.RANK
    rank = ("entry", "finish_name", "symbol", "skip", "rare", "classify", "alnum", "number",
            "number_next", "digit_span", "short_number", "number_look", "check_name", "name",
            "extend", "name_byte", "content", "escaped", "read_escape", "string", "short_string",
            "string_span", "quote_retry", "string_read", "resume", "step", "attribute", "morekeys",
            "decimal", "bulk", "tail", "wide")

    def expression(op,args,attrs,typ,checks):
        if op == "buffer.load.u64.le" and z.eq(args[1],P+8):
            require(args[0] is READ, "wrong word source")
            checks.append(VALID)
            return z.Concat(*reversed(NEXT))
        return before[1](op,args,attrs,typ,checks)
    try:
        old.sign = lambda b: z.Or(before[0](b), b == 42)
        old.expression = expression
        old.RANK = rank
        refs = attr.references(True)
        k, end = old.first_stop(old.plain)
        after = P+k+1
        refs["step"] = (*refs["step"][:3], z.UGE(N-P,16), *refs["step"][4:])
        refs["string_span"] = (*refs["string_span"][:3], z.And(end == 34, z.UGE(N-after,16)),
                              *refs["string_span"][4:])
        for name, need in (("attribute",32), ("morekeys",32), ("decimal",24), ("bulk",16)):
            refs[name] = (refs[name][0],need,*refs[name][2:])
        require(fn["entry"] == "entry" and set(blocks) == set(refs) | words.BATCH, "wrong blocks")
        require(set(rank) | {"done","bad"} == set(refs) and len(rank)==len(refs)-2, "wrong rank")
        return [old.verify(b,refs) for name,b in blocks.items() if name not in words.BATCH]
    finally:
        old.sign,old.expression,old.RANK = before


def operations(ops, env, checks):
    for op in ops:
        out, = op["out"]
        args = [env[n] for n in op["args"]]
        if op["op"] == "buffer.load.u64.le" and z.eq(args[1],P+8):
            require(args[0] is READ, "changed source")
            checks.append(VALID)
            value = z.Concat(*reversed(NEXT))
        elif op["op"] == "buffer.load":
            require(args[0] is READ, "changed byte source")
            delta = args[1]-P
            checks.extend([z.ULT(delta,16),z.ULT(args[1],N)])
            value = DATA[-1]
            for j in reversed(range(15)):
                value = z.If(delta==j, DATA[j], value)
        else:
            value = old.expression(op["op"],args,op["attrs"],out["type"],checks)
        env[out["name"]] = value


def until(block, name):
    return next(i+1 for i,op in enumerate(block["ops"]) if op["out"][0]["name"] == name)


def masks(block):
    checks = []
    env = dict(psrc=READ,pidx=P,ptotal=C,prior=PRIOR)
    ops = block["ops"][:until(block,"candidate_flags")]
    operations(ops,env,checks)
    require([op["out"][0]["name"] for op in ops if op["op"]=="buffer.load.u64.le"]
            == ["v_word","zv_word"], "unexpected reads")
    return env,checks


def parsed(path):
    raw = run.command("objdump","-M","intel","-d","--no-show-raw-insn",str(path)).decode()
    rows = []
    for line in raw.splitlines():
        m = re.match(r"^\s*([a-f0-9]+):\s+(\w+)\s*(.*)$",line)
        if m:
            rows.append((int(m[1],16), m[2], m[3]))
    return rows


def split(rows):
    # Parse just the loop containing the unique MOVDQU. Validate its edges
    # so the straight-line evaluator never silently skips an instruction.
    li, = [i for i,row in enumerate(rows) if row[1]=="movdqu"]
    start = li-7
    end = next(i for i in range(li,len(rows)) if rows[i][1]=="jmp")
    head = next(i for i,row in enumerate(rows) if row[1]=="movabs")
    tail = next(i for i,row in enumerate(rows) if row[1]=="jmp")
    loop = rows[start:end+1]
    dest = lambda arg:int(arg.split()[0],16)
    require(dest(loop[-1][2]) == loop[0][0], "wrong back-edge")
    branch = [(op,dest(arg)) for _,op,arg in loop if op.startswith("j")]
    require([op for op,_ in branch] == ["jb","ja","jb","jne","jmp"]
            and branch[0][1] == branch[1][1] > loop[-1][0]
            and branch[2][1] == branch[3][1] == rows[end+1][0], "changed control flow")
    trapped = next(i for i,r in enumerate(rows) if r[0] == branch[0][1])
    require([op for _,op,_ in rows[trapped:trapped+2]] == ["call","ud2"], "missing trap")
    require(all(not ("xmm" in arg) or head<=i<tail or start<=i<=end
                for i,(_,op,arg) in enumerate(rows)), "unmodeled SIMD outside loop")
    require(all(arg.split(",")[0] not in {"xmm"+str(i) for i in range(5,16)} | {"r10","r11"}
                for _,_,arg in loop), "loop writes immutable input or constant")
    prologue = rows[head:tail]
    require([op for _,op,_ in prologue]==["movabs","movq","punpcklqdq"]*11, "wrong constants")
    require([(op,arg.split(" <")[0] if not op.startswith("j") else "") for _,op,arg in loop[:8]] ==
            [("mov","rdx,r11"), ("sub","rdx,0x10"), ("jb",""), ("cmp","r8,rdx"), ("ja",""),
             ("mov","rax,r10"), ("add","rax,r8"), ("movdqu","xmm0,XMMWORD PTR [rax]")], "wrong guard")
    bound, = [i for i,row in enumerate(rows) if row[1]=="bsf"]
    require([(op,arg) for _,op,arg in rows[bound-3:bound+2]] ==
            [("mov","rax,rbx"),("and","rax,0xffff"),("or","rax,0x10000"),("bsf","rax,rax"),
             ("mov","rbx,rax")], "wrong BSF")
    detailed = {"start":hex(loop[0][0]),"end":hex(loop[-1][0]),"instructions":len(loop),
                "frame_operands":sum("[rbp" in a for _,_,a in loop),
                "opcodes":dict(Counter(op for _,op,_ in loop))}
    mid = next(i+1 for i,(_,op,args) in enumerate(loop) if (op,args)==("mov","rbx,rcx"))
    return prologue+loop[7:mid], loop[mid:-1], detailed


def execute(rows,regs):
    """Independent straight-line semantics for the decoded Intel operands."""
    guards = []
    flags = None
    for _,op,args in rows:
        if op in {"jb","jne"}:
            require(flags is not None, "missing condition")
            a,b = flags
            guards.append(z.UGE(a,b) if op=="jb" else a==b)
            flags = None
            continue
        d,s = args.split(",")
        if op == "movdqu":
            require(d=="xmm0" and s=="XMMWORD PTR [rax]","wrong memory")
            regs[d] = DATA
            continue
        if op == "pcmpeqb" and d == s and d not in regs:
            regs[d] = [z.BitVecVal(255,8)]*16
            continue
        src = z.BitVecVal(int(s,16),64) if s.startswith("0x") else regs[s]
        if op=="movq":
            require(d.startswith("xmm") and s=="rax" and src.size()==64,"unexpected MOVQ")
            regs[d] = [z.Extract(i*8+7,i*8,src) for i in range(8)]+[z.BitVecVal(0,8)]*8
        elif op=="punpcklqdq":
            regs[d] = regs[d][:8]+src[:8]
        elif op=="pslldq":
            require(s=="0x1","unexpected lane shift")
            regs[d] = [z.BitVecVal(0,8)]+regs[d][:-1]
        elif op=="pmovmskb":
            require(d in ("eax","ecx","edx"),"wrong scalar operand")
            regs["r"+d[1:]] = z.ZeroExt(48,z.Concat(*[z.Extract(7,7,v) for v in reversed(src)]))
        elif op in {"mov","movabs","movdqa"}:
            if d.endswith("d"):
                require(s=="0x0" and d.startswith("r"),"wrong 32-bit write")
                d = d[:-1]
            regs[d] = src
        elif op in {"cmp","test"}:
            if op=="test":
                require(d==s,"unexpected TEST")
            flags = (regs[d],src if op=="cmp" else ZERO)
        elif op.startswith("p"):
            def lane(x,y):
                return {"por":lambda:x|y, "pxor":lambda:x^y, "pand":lambda:x&y,
                        "pandn":lambda:(~x)&y, "pcmpeqb":lambda:z.If(x==y,~z.BitVecVal(0,8),z.BitVecVal(0,8)),
                        "pcmpgtb":lambda:z.If(x>y,~z.BitVecVal(0,8),z.BitVecVal(0,8))}[op]()
            regs[d] = [lane(x,y) for x,y in zip(regs[d],src,strict=True)]
        else:
            require(flags is None,"unexpected flag overwrite")
            x,y = regs[d],src
            regs[d] = {"and":lambda:x&y, "or":lambda:x|y, "add":lambda:x+y,
                       "sub":lambda:x-y, "shr":lambda:z.LShR(x,y)}[op]()
    return guards


def classifier(block, simd):
    regs = {"rdi":PRIOR}
    require(not execute(simd,regs), "SIMD branch")
    require(all(a.split(",")[0] not in ("r8","r9") for _,_,a in simd), "clobbered loop state")
    env,checks = masks(block)
    # Prove both the full load/trap guard and the classifier's three live outputs.
    literal = z.And(z.ULE(P,N), z.UGE(N-P,8), z.ULE(P+8,N), z.UGE(N-(P+8),8))
    compact = z.And(z.UGE(N,16), z.ULE(P,N-16))
    rows = [prove("guards",True, literal==compact,compact==VALID),
            prove("word_reads_shifts",VALID,*checks, env["zwidx"]==P+8),
            prove("carry",True,env["zv_next_prior"]==regs["rdi"])]
    for name, reg in (("candidate_flags","rsi"),("stop_flags","rbx")):
        rows.append(prove(name,True,env[name]==regs[reg]))
    active = (PRIOR & 128)!=0
    prefix = z.BoolVal(True)
    # State beyond the first rejected lane is intentionally discarded.
    for i,b in enumerate(DATA):
        repeat = z.And(active,old.name(b))
        blank = old.among(b,b" \n")
        accept = z.Or(old.first(b), blank, old.among(b,b"(),-:=}"), repeat)
        counted = (regs["rsi"]&(1<<i)) != 0
        slow = (regs["rbx"]&(1<<i)) != 0
        rows.append(prove(f"lane{i}",prefix,slow==z.Not(accept),
                          z.Implies(accept,counted==z.Not(z.Or(blank,repeat)))))
        prefix = z.And(prefix,accept)
        active = old.name(b)
    rows.append(prove("next_carry",prefix,regs["rdi"]==z.If(active,ZERO+128,ZERO)))
    return rows


def exits(blocks, env):
    """Execute exactly the intermediate blocks, retaining path guard implications."""
    end, seen, checks = {}, set(), []

    def step(key, local, path):
        require(key not in seen,"unexpected join")
        seen.add(key)
        term = blocks[key]["term"]
        require(term["op"]=="branch","unexpected exit")
        test = local[term["cond"]]
        for edge,flag in (("then",test), ("else",z.Not(test))):
            target = term[edge]["target"]
            values = tuple(local[a] for a in term[edge]["args"])
            taken = z.And(path,flag)
            if target not in words.BATCH or target=="bulk":
                require(target not in end,"unexpected duplicate target")
                end[target] = taken,values
                continue
            b = blocks[target]
            ins = {p["name"]:v for p,v in zip(b["params"],values,strict=True)}
            bounds = []
            operations(b["ops"],ins,bounds)
            checks.extend(z.Implies(taken,fact) for fact in bounds)
            step(target,ins,taken)
    step("bulk",env,True)
    require(seen==words.BATCH, "missing word block")
    return end,checks


def post(blocks, tail):
    bulk = blocks["bulk"]
    start = until(bulk,"candidate_flags")
    env = dict(psrc=READ,pidx=P,ptotal=C,prior=PRIOR,stop_flags=STOP,candidate_flags=COUNT,zv_next_prior=CARRY)
    bounds = []
    operations(bulk["ops"][start:],env,bounds)
    regs = dict(rbx=STOP,rsi=COUNT,rdi=CARRY,r8=P,r9=C,r11=N)
    guards = execute(tail,regs)
    require(len(guards)==2,"changed back-edge conditions")
    rows = [prove("decoded_suffix", True, *bounds, regs["r9"]==env["v_next_count"],
                  regs["r8"]==env["v_next_offset"], regs["r12"]==env["first_marker"],
                  regs["rdi"]==CARRY, regs["r11"]==N, z.And(*guards)==env[bulk["term"]["cond"]])]
    f = blocks["first_bad"]
    marker = z.BitVec("arbitrary_marker",64)
    local = dict(all_stops=marker)
    bsf_check = []
    operations(f["ops"][:until(f,"first_index")],local,bsf_check)
    operand = (marker&65535)|65536
    index = ZERO+16
    for i in reversed(range(16)):
        index = z.If(operand & (1<<i) != 0, ZERO+i, index)
    rows.append(prove("bsf_nonzero",True,*bsf_check,operand!=0,local["first_index"]==index))
    # Prove population count independently of the lane mask and all selected exits.
    m = z.ZeroExt(48,z.BitVec("valid",16))
    masked = dict(valid_flags=m,v_unit=ONE)
    extra = []
    operations(bulk["ops"][until(bulk,"valid_flags"):until(bulk,"v_increment")],masked,extra)
    expected = sum((z.ZeroExt(63,z.Extract(i,i,m)) for i in range(16)),ZERO)
    rows.append(prove("prefix_population",True,*extra,masked["v_increment"]==expected))
    all_exits, obligations = exits(blocks,env)
    require(set(all_exits)=={"bulk","done","tail","symbol","attribute","name"},"changed exits")
    need = {"bulk":16,"name":1,"tail":1,"attribute":32,"symbol":0}
    total = C+env["v_increment"]
    cases = []
    for i in range(17):
        prefix = (1<<i)-1
        first = STOP&prefix == 0
        if i<16:
            first = z.And(first,STOP&(1<<i)!=0)
            pos = P+i+1
            brace = z.And(DATA[i]==123,z.UGE(N-pos,32))
            spec = {"attribute":(brace,(READ,pos,total)), "symbol":(z.Not(brace),(READ,pos,total,DATA[i]))}
        else:
            pos = P+16
            again = z.UGE(N-pos,16)
            rest = z.And(z.Not(again),z.ULT(pos,N))
            active = (CARRY&128)!=0
            spec = {"bulk":(again,(READ,pos,total,CARRY)), "done":(pos==N,(total,)),
                    "tail":(z.And(rest,z.Not(active)),(READ,pos,total)),
                    "name":(z.And(rest,active),(READ,pos,total))}
        cases.append(first)
        checks = [env["valid_flags"]==COUNT&prefix, *obligations]
        for dest,(taken,values) in all_exits.items():
            if dest not in spec:
                checks.append(z.Not(taken))
                continue
            condition, reference = spec[dest]
            checks.append(condition==taken)
            if dest!="done":
                x = values[1]
                checks.append(z.Implies(taken,z.And(z.ULT(P,x),z.ULE(x,N),z.UGE(N-x,need[dest]))))
            for actual,wanted in zip(values,reference,strict=True):
                if wanted is READ:
                    require(actual is READ,"changed read loan")
                else:
                    checks.append(z.Implies(taken,actual==wanted))
        rows.append(prove("exit"+str(i),z.And(BOUND,first),*checks))
    rows.append(prove("exit_coverage",True,z.Or(*cases)))
    return rows


def negatives(src, assemble, simd, suffix):
    import bounded
    from hepta import hia_read_leaf_machine as leaf
    from hepta.hia_machine_plan import MachinePlanRejected
    cases = [
        ("masked_digit", 'v_mask81:u64 = const() {"value":5859553999884210513}',
         'v_mask81:u64 = const() {"value":5859553999884210512}', "candidate_flags", "classifier"),
        ("low_sentinel", 'index_high:u64 = const() {"value":65536}',
         'index_high:u64 = const() {"value":32768}',"bsf_nonzero","index"),
        ("wrong_byte_minimum", 'pbwidth:usize = const() {"value":32}',
         'pbwidth:usize = const() {"value":31}', "exit0",None),
        ("lost_marker", "bit.and(negative_flags,stop_flags)", "bit.or(negative_flags,stop_flags)",
         "decoded_suffix",None),
        ("escaped_word", "int.sub.wrap(v_nil,stop_flags)", "int.sub.wrap(v_word,stop_flags)",
         None,"different live outputs"),
        ("escaped_index", "int.cast(first_index)", "int.cast(short_index)", None,"unexpected index live output"),
    ]
    result = []
    for label, before, after, fails, rejection in cases:
        text = trial.source.replace(src,before,after)
        test = assemble(text)
        fn, = test.as_dict()["functions"]
        blocks = {b["id"]:b for b in fn["blocks"]}
        entry = {"mutation":label,"core_sha256":test.sha256}
        if rejection:
            initial = trial.T.old.placement.tuned(test, trial.measure.plan)
            plan = trial.schedule.schedule(test, trial.agent_plan.plan_for(test, initial, leaf), leaf)
            try:
                bounded.emit(test,plan=plan,foreign_buffer_exports=(("context_tokens",run.LIMIT),))
            except MachinePlanRejected as ex:
                require(rejection in str(ex), "wrong matcher failure "+str(ex))
                entry["refused"] = str(ex)
            else:
                raise ValueError("missed matcher mutation "+label)
        if fails:
            try:
                if rejection == "classifier":
                    classifier(blocks["bulk"],simd)
                else:
                    post(blocks,suffix)
            except ValueError as ex:
                if not str(ex).startswith(fails+" sat "):
                    raise
                entry.update(case=fails,disagreement="sat")
            else:
                raise ValueError("missed semantic mutation "+label)
        result.append(entry)
    # Keep the Core fixed and change one decoded SIMD comparator.
    mutated = simd[:]
    i = next(i for i,(_,op,_) in enumerate(mutated) if op=="pcmpgtb")
    a,_,arg = mutated[i]
    mutated[i] = (a,"pcmpeqb",arg)
    bulk, = (b for b in assemble(src).as_dict()["functions"][0]["blocks"] if b["id"]=="bulk")
    try:
        classifier(bulk,mutated)
    except ValueError as ex:
        if not str(ex).startswith("carry sat "):
            raise
        result.append({"mutation":"decoded_comparison","case":"carry","disagreement":"sat"})
    else:
        raise ValueError("missed decoded mutation")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results",type=Path,default=HERE/"results")
    args = parser.parse_args()
    identity = json.loads((args.results/"measurements.json").read_bytes())["identity"]
    require(trial.freeze()==identity["freeze"],"experiment source drift")
    build = identity["build"]
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        tmp = Path(work)
        tree,_ = trial.V.snapshot(tmp, core_only=True)
        (tree/"hepta"/trial.prev.BACKEND.name).write_bytes(trial.prev.BACKEND.read_bytes())
        sys.path.insert(0,str(tree))
        from hepta.hia_agent_assembly import assemble_program
        src,image,ordinary,plan = trial.candidate()
        program = assemble_program(src)
        require(build["sources"]["advanced"] == run.digest(src.encode())
                and build["candidate_sha256"]==image.sha256 and build["core_sha256"]==program.sha256
                and build["canonical_sha256"]==ordinary.sha256 and build["implementation_sha256"]==image.implementation_sha256
                and (args.results/"plan.json").read_bytes()==run.json_bytes(plan), "different measured candidate")
        obj = tmp/"measured.o"
        obj.write_bytes(image.object_bytes)
        simd,suffix,path = split(parsed(obj))
        fn, = program.as_dict()["functions"]
        blocks = {b["id"]:b for b in fn["blocks"]}
        checks = {"scalar":scalar(fn,blocks), "masks":classifier(blocks["bulk"],simd),
                  "post":post(blocks,suffix)}
        negative = negatives(src,assemble_program,simd,suffix)
        print(json.dumps({"solver":z.get_version_string(),"objdump":run.command("objdump","--version").decode().splitlines()[0],
                          "core_sha256":program.sha256,"object_sha256":image.sha256,
                          "checker_sha256":{p.name:run.digest(p.read_bytes()) for p in
                                         map(Path,(__file__,attr.__file__,words.__file__,attr.verify.__file__,old.__file__))},
                          "word_loop":path, "checks":checks, "negatives":negative,
                          "scope":"local Core block and 16-lane contracts; selected decoded word path and BSF",
                          "whole_program_equivalence":False,"full_machine_refinement":False},indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
