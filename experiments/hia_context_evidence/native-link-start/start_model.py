"""Static instruction-by-instruction algebra for this exact straight-line startup and stack-slot profile."""
import re
from struct import unpack_from
from binding import BASE,ENTRY,FAIL,REGS,RETURN,SYSCALL,TEXT,require

SAVED = ("rbx","rbp","r12","r13","r14","r15")


def closed_path(meta,image,listing):
    """Partition every reachable opcode. Calls/RET are paired by exact target and continuation."""
    code = {}
    cursor = ENTRY
    for pc,n,ins in listing:
        if cursor==255:
            cursor = TEXT
        if cursor==TEXT+meta["gap_begin"]:
            end = TEXT+meta["gap_end"]
            require(cursor<=end<cursor+16 and not any(image[cursor:end]) and image[cursor-1]==195,
                    "only zero alignment after a terminal RET")
            cursor = end
        require(pc==cursor and 1<=n<=15 and isinstance(ins,str),"non-contiguous decoded interval")
        code[pc] = (n,ins)
        cursor += n
    require(cursor==TEXT+meta["text_bytes"],"unclaimed image instructions")
    fixed = {ENTRY:(2,"xor ebp,ebp"),234:(4,"and rsp,0xfffffffffffffff0"),
             238:(5,f"call {BASE+TEXT+meta['entry']:#x}"),RETURN:(3,"mov rdi,rax"),
             246:(5,"mov eax,0x3c"),SYSCALL:(2,"syscall"),FAIL:(2,"ud2")}
    require({pc:row for pc,row in code.items() if pc<TEXT}==fixed,"GNU startup")
    calls = {238:TEXT+meta["entry"],TEXT+meta["wrapper_call"]:TEXT}
    calls.update({TEXT+link["offset"]-1:TEXT+link["target"] for link in meta["cross_calls"]})
    path,stack = [],[]
    pc = ENTRY
    while True:
        require(pc in code and len(path)<256,"unknown or unbounded control")
        n,ins = code[pc]
        path.append(pc)
        nextpc = pc+n
        if ins.startswith("call "):
            require(pc in calls and n==5 and image[pc]==0xe8 and
                    calls[pc]==nextpc+unpack_from("<i",image,pc+1)[0]==int(ins.split()[1],16)-BASE,"call binding")
            stack.append(nextpc)
            pc = calls[pc]
        elif ins=="ret":
            require(n==1 and image[pc]==195 and stack,"return structure")
            pc = stack.pop()
        elif ins=="syscall":
            require(pc==SYSCALL and not stack and nextpc==FAIL,"kernel handoff")
            break
        else:
            require(ins.split()[0] in {"xor","and","push","mov","movabs","lea","sub","add","imul","leave"},
                    "unexpected control or flag consumer")
            pc = nextpc
    require(set(path)==set(code)-{FAIL} and all(path.count(site)==1 for site in calls),"coverage")
    return code,path,calls


def equations(t,meta,image,listing,*,parameters=()):
    """Build a static transfer formula from GNU operands. No image is loaded or invoked."""
    z,ctx = t.z,t.ctx
    code,path,calls = closed_path(meta,image,listing)
    def fresh(label):
        return z.BitVec("entry_"+label,64,ctx=ctx)
    def bv(k):
        return z.BitVecVal(k%(1<<64),64,ctx=ctx)
    initial = {r:fresh(r) for r in REGS}
    # Even in the symbolic template the parameters are immediates, never initial registers.
    nslots = meta["import_arity"]
    require(len(parameters) in (0,nslots),"symbolic value count")
    sites = [TEXT+row["offset"]-1 for row in meta["cross_calls"]]
    literals,sent,received,lanes,providers = [],[],[],[],[]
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
        # The universal interval lemma in audit_start.py covers every such pair.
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
            result = memory(addr)
            if operand.startswith("QWORD PTR [rdi"):
                require(pc>=TEXT+meta["gap_end"] and received and len(received[-1])<nslots,
                        "declared provider reads only")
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
        elif op=="and":
            require(ins=="and rsp,0xfffffffffffffff0","only stack alignment")
            regs["rsp"] = z.simplify(regs["rsp"] & value(args[1]))
        elif op in ("mov","movabs"):
            dst,src = args
            result = value(src)
            if op=="movabs" and TEXT<=pc<sites[0]:
                index = len(literals)
                require(index<nslots and n==10 and dst=="rax" and image[pc:pc+2]==bytes.fromhex("48b8")
                        and int(src,0)==unpack_from("<Q",image,pc+2)[0],"literal correspondence")
                literals.append([pc+2,int(src,0)])
                if parameters:
                    result = parameters[index]
            if dst=="eax":
                regs["rax"] = z.ZeroExt(32,z.Extract(31,0,result))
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
                require(len(literals)==nslots and pc==sites[len(sent)],"declared call site")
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
            if pc==238:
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
    require(original and expected and len(alignment)==2*len(calls) and len(return_checks)==len(calls)
            and checks and steps and min(steps)==min(row[2] for row in accesses),"trace extent")
    require(providers==sites and all(len(row)==nslots for row in received),"provider coverage")
    return dict(sent=sent,received=received,lanes=lanes,literals=literals,
                initial=initial,anchor=anchor,entry=original,expected=expected,syscall=regs,
                path=path,targets=calls,accesses=accesses,arbitrary_words=sorted(unknown),
                memory=checks,returns=return_checks,alignment=alignment,restored=restored,
                aligned_stack_bytes=-min(steps))
