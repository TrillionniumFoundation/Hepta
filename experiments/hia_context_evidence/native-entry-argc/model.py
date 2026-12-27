"""Symbolic x86-64 model for the exact argc and two-module entry paths."""
import re
from struct import unpack_from
from contract import (ARGS,BASE,CALL,END,ENTRY,EXIT,REGS,REJECT,RETURN,SYSCALL,TEXT,TRAP,require)
SAVED = ("rbx","rbp","r12","r13","r14","r15")


def closed_path(meta,image,listing,normal):
    code,cursor = {},ENTRY
    for pc,n,ins in listing:
        if cursor==END:
            cursor = TEXT
        require(pc==cursor and 1<=n<=15 and isinstance(ins,str),"decoder interval")
        code[pc] = n,ins
        cursor += n
    require(cursor==TEXT+meta["text_bytes"],"unclaimed image instructions")
    fixed = {ENTRY:(2,"xor ebp,ebp"),234:(4,"mov rdi,QWORD PTR [rsp]"),
             238:(7,f"cmp rdi,{unpack_from('<I',image,241)[0]:#x}"),245:(2,f"ja {BASE+REJECT:#x}"),
             247:(4,"and rsp,0xfffffffffffffff0"),CALL:(5,f"call {BASE+TEXT+meta['entry']:#x}"),
             RETURN:(3,"mov rdi,rax"),EXIT:(5,"mov eax,0x3c"),SYSCALL:(2,"syscall"),TRAP:(2,"ud2"),
             REJECT:(5,"mov edi,0x7d"),323:(2,f"jmp {BASE+EXIT:#x}")}
    for i,r in enumerate(ARGS[1:]):
        pos = 251+10*i
        fixed[pos] = 10,f"movabs {r},{unpack_from('<Q',image,pos+2)[0]:#x}"
    require({k:v for k,v in code.items() if k<TEXT}==fixed,"GNU argc startup operands")
    calls = {CALL:TEXT+meta["entry"],TEXT+meta["wrapper_call"]:TEXT} if normal else {}
    if normal:
        calls.update({TEXT+link["offset"]-1:TEXT+link["target"] for link in meta["cross_calls"]})
    path,stack = [],[]
    pc = ENTRY
    while True:
        require(pc in code and len(path)<256,"unknown or unbounded control")
        n,ins = code[pc]
        path.append(pc)
        nextpc = pc+n
        if pc in (245,323):
            dest = nextpc+unpack_from("<b",image,pc+1)[0]
            require(dest==(REJECT if pc==245 else EXIT) and int(ins.split()[1],16)==BASE+dest,"short branch")
            pc = nextpc if pc==245 and normal else dest
        elif ins.startswith("call "):
            require(pc in calls and n==5 and image[pc]==0xe8 and
                    calls[pc]==nextpc+unpack_from("<i",image,pc+1)[0]==int(ins.split()[1],16)-BASE,"call")
            stack.append(nextpc)
            pc = calls[pc]
        elif ins=="ret":
            require(n==1 and image[pc]==195 and stack,"return")
            pc = stack.pop()
        elif ins=="syscall":
            require(pc==SYSCALL and not stack and nextpc==TRAP,"kernel transfer")
            break
        else:
            require(ins.split()[0] in {"xor","cmp","and","push","mov","movabs","lea","sub","add","imul","leave"},
                    "unexpected control or flag consumer")
            pc = nextpc
    if normal:
        require(set(path)==set(code)-{TRAP,REJECT,323} and all(path.count(site)==1 for site in calls),
                "normal control coverage")
    else:
        require(path==[ENTRY,234,238,245,REJECT,323,EXIT,SYSCALL],"refusal control coverage")
    return code,path,calls


def equations(t,meta,image,listing,normal):
    """Build a static transfer formula from GNU operands. No image is loaded or invoked."""
    z,ctx = t.z,t.ctx
    code,path,calls = closed_path(meta,image,listing,normal)
    def fresh(label):
        return z.BitVec("entry_"+label,64,ctx=ctx)
    def bv(k):
        return z.BitVecVal(k%(1<<64),64,ctx=ctx)
    initial = {r:fresh(r) for r in REGS}
    nslots = meta["import_arity"]
    sites = [TEXT+meta["wrapper_call"]]+[TEXT+row["offset"]-1 for row in meta["cross_calls"]] if normal else []
    sent,received,lanes,providers = [],[],[],[]
    argc = fresh("initial_qword_at_rsp")
    inputs,branch = [],None
    regs = dict(initial)
    sp = initial["rsp"]
    anchor = z.simplify(sp & bv(-16))
    original,expected = {},{}
    stack,unknown,slots,accesses,frames = {},{},[],[],[]
    checks,return_checks,alignment,restored,steps = [],[],[],[],[]
    def relative(addr):
        offset = z.simplify(addr-anchor)
        require(z.is_bv_value(offset),"stack displacement must be independent of data")
        return offset.as_signed_long()
    def address(operand):
        match = re.fullmatch(r"(?:QWORD PTR )?\[(r[a-z0-9]+)([+-]0x[0-9a-f]+)?\]",operand)
        require(match is not None and match[1] in regs,"register and optional displacement expected")
        return z.simplify(regs[match[1]]+bv(int(match[2] or "0",0)))
    def memory(addr,value=None):
        off = relative(addr)
        low = relative(regs["rsp"])
        require(off%8==low%8==0 and -16384<=low<=off and off+8<=0,"active aligned stack extent")
        # relative() reduced both differences to exact bit-vector constants.
        # The universal interval lemma in prove_argc.py covers every such pair.
        checks.append((low,off))
        accesses.append((pc,low,off,"read" if value is None else "write"))
        if value is not None:
            require(off not in slots,"overwriting a pending return address")
            stack[off] = value
            return None
        if off in stack:
            return stack[off]
        if off not in unknown:
            unknown[off] = fresh("stack_word_at_minus_"+str(-off))
        return unknown[off]
    def value(operand):
        if operand in regs:
            return regs[operand]
        if operand.startswith("QWORD PTR "):
            addr = address(operand)
            if pc==234:
                require(operand=="QWORD PTR [rsp]" and z.eq(addr,sp),"argc from original stack pointer")
                inputs.append((pc,0,8))
                return argc
            result = memory(addr)
            if operand.startswith("QWORD PTR [rdi"):
                provider = pc>=TEXT+meta["objects"][0]["text_bytes"]
                require(received and len(received[-1])<nslots and provider==(len(received)>1)
                        and (provider or TEXT<=pc<TEXT+meta["entry"]),
                        "declared application or provider reads only")
                require(relative(addr)==lanes[-1][len(received[-1])],"16-byte argument lane")
                received[-1].append(result)
            return result
        require(re.fullmatch(r"0x[0-9a-f]+",operand),"immediate")
        return bv(int(operand,0))
    for pc in path:
        n,ins = code[pc]
        op,_,rest = ins.partition(" ")
        args = rest.split(",") if rest else []
        if pc>=TEXT:
            steps.append(relative(regs["rsp"]))
        if op=="xor":
            require(ins=="xor ebp,ebp","only entry clear")
            regs["rbp"] = bv(0)
        elif op=="cmp":
            require(pc==238 and args[0]=="rdi" and 1<=int(args[1],16)<=255,"unsigned bound")
            # CMP sets CF for unsigned borrow and ZF for equality. JA requires neither.
            lhs,rhs = regs[args[0]],value(args[1])
            flags = z.ULT(lhs,rhs),lhs==rhs
        elif op=="ja":
            require(pc==245 and path[path.index(pc)-1]==238,"immediate flag consumption")
            above = z.And(z.Not(flags[0]),z.Not(flags[1]))
            branch = z.Not(above) if normal else above
        elif op=="jmp":
            require(pc==323 and not normal,"refusal continuation")
        elif op=="and":
            require(ins=="and rsp,0xfffffffffffffff0","only stack alignment")
            regs["rsp"] = z.simplify(regs["rsp"] & value(args[1]))
        elif op in ("mov","movabs"):
            dst,src = args
            result = value(src)
            if dst in ("eax","edi"):
                regs["rax" if dst=="eax" else "rdi"] = z.ZeroExt(32,z.Extract(31,0,result))
            elif dst in regs:
                regs[dst] = result
            else:
                require(dst.startswith("QWORD PTR ") and src in regs,"word store")
                memory(address(dst),result)
        elif op=="lea":
            dst,src = args
            require(dst in regs,"address target")
            regs[dst] = address(src)
        elif op in ("add","sub","imul"):
            dst,src = args
            lhs,rhs = regs[dst],value(src)
            # Low 64 bits are the same for signed and unsigned multiplication.
            regs[dst] = z.simplify(lhs+rhs if op=="add" else lhs-rhs if op=="sub" else lhs*rhs)
        elif op=="push":
            require(ins=="push rbp","only frame push")
            regs["rsp"] = z.simplify(regs["rsp"]-bv(8))
            memory(regs["rsp"],regs["rbp"])
        elif op=="leave":
            regs["rsp"] = regs["rbp"]
            regs["rbp"] = memory(regs["rsp"])
            regs["rsp"] = z.simplify(regs["rsp"]+bv(8))
        elif op=="call":
            if pc in sites:
                require(pc==sites[len(sent)],"declared call site")
                offsets = [relative(regs["rdi"])+16*i for i in range(nslots)]
                require(all(relative(regs["rsp"])<=v<=-8 and v in stack and v not in slots
                            for v in offsets),"fully initialized active argument lanes")
                lanes.append(offsets)
                sent.append([stack[v] for v in offsets])
                received.append([])
                providers.append(pc)
            before = dict(regs)
            alignment.append((regs["rsp"] & bv(15))==0)
            regs["rsp"] = z.simplify(regs["rsp"]-bv(8))
            alignment.append((regs["rsp"] & bv(15))==8)
            memory(regs["rsp"],bv(BASE+pc+n))
            slots.append(relative(regs["rsp"]))
            frames.append((pc+n,before))
            if pc==CALL:
                original = dict(regs)
                expected = dict(return_address=bv(BASE+pc+n),wrapper=bv(BASE+calls[pc]))
        elif op=="ret":
            require(len(frames)==len(slots)>0 and relative(regs["rsp"])==slots.pop(),"return slot")
            continuation,before = frames.pop()
            back = memory(regs["rsp"])
            return_checks.append(back==bv(BASE+continuation))
            regs["rsp"] = z.simplify(regs["rsp"]+bv(8))
            restored.extend(regs[r]==before[r] for r in (*SAVED,"rsp"))
        elif op=="syscall":
            require(pc==SYSCALL and not frames and not slots,"final transfer")
        else:
            raise ValueError("unexpected operation")
        if pc==RETURN:
            expected["returned_rax"] = regs["rax"]
            expected["restored_sp"] = regs["rsp"]
    require(inputs==[(234,0,8)] and branch is not None,"sole process-stack data read")
    if not normal:
        require(not any((steps,accesses,stack,unknown,slots,alignment,frames,return_checks,calls,original,expected)),
                "refusal reached an application instruction or write")
        return dict(argc=argc,branch=branch,path=path,syscall=regs,initial=initial,inputs=inputs)
    require(original and expected and len(alignment)==2*len(calls) and len(return_checks)==len(calls)
            and checks and steps and min(steps)==min(row[2] for row in accesses),"trace extent")
    require(providers==sites and all(len(row)==nslots for row in received),"provider coverage")
    return dict(sent=sent,received=received,lanes=lanes,argc=argc,branch=branch,inputs=inputs,
                initial=initial,anchor=anchor,entry=original,expected=expected,syscall=regs,
                path=path,targets=calls,accesses=accesses,arbitrary_words=sorted(unknown),
                memory=checks,returns=return_checks,alignment=alignment,restored=restored,
                aligned_stack_bytes=-min(steps))
