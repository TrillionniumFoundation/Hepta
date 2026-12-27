"""Joint model for local and eagerly bound Android AArch64 ELF calls."""
import struct
import z3 as z
from hepta.hia_arm64_object_machine import decode_arm64_scalar
from hepta.hia_safe_core import _Theory
from layout import need
from probe import disassemble


def decode(text):
    need(len(text)==196 and text[20:32] == bytes(12), "text partition")
    result = {}
    for off in range(0,196,4):
        word, = struct.unpack_from("<I",text,off)
        if 20 <= off < 32:
            op, args = "gap", ()
        elif word >> 26 == 0b100101:
            imm = word & 0x3ffffff
            delta = 4 * (imm - (1<<26) if imm & (1<<25) else imm)
            op, args = "bl", (delta,)
        else:
            ins, = decode_arm64_scalar(text[off:off+4])
            op, args = ins.operation, ins.arguments
        result[off] = (op,args)
    return result


def spelling(op, a):
    def reg(n):
        return "sp" if n == 31 else "x"+str(n)
    if op == "gap":
        return "udf #0"
    if op == "bl":
        return "bl #"+str(a[0])
    if op == "ret" and a == (30,):
        return "ret"
    if op in ("mul","adds","subs","mov"):
        need(31 not in a, "unexpected XZR")
        return op + " " + ", ".join(map(reg,a))
    if op in ("ldr","str") and a[2]==0 and a[0]!=31:
        return f"{op} {reg(a[0])}, [{reg(a[1])}]"
    if op in ("add_imm","sub_imm"):
        if op=="add_imm" and a[2]==0:
            return f"mov {reg(a[0])}, {reg(a[1])}"
        return f"{op[:3]} {reg(a[0])}, {reg(a[1])}, #{a[2]}"
    if op=="stp_pre" and a==(29,30,31,-16):
        return "stp x29, x30, [sp, #-16]!"
    if op=="ldp_post" and a==(29,30,31,16):
        return "ldp x29, x30, [sp], #16"
    raise ValueError("unreviewed operation")


def plt_code(stub):
    """Decode the reachable PLT entry only. The resolver header is never used."""
    need(len(stub)==16,"PLT size")
    word, = struct.unpack_from("<I",stub)
    need(word & 0x9f00001f == 0x90000010, "expected ADRP x16")
    pages = ((word>>5 & 0x7ffff)<<2) | (word>>29 & 3)
    if pages & 0x100000:
        pages -= (1<<21)
    load,add = decode_arm64_scalar(stub[4:12])
    need(load.operation=="ldr" and load.arguments[:2]==(17,16) and add.operation=="add_imm"
         and add.arguments[:2]==(16,16) and struct.unpack_from("<I",stub,12)[0]==0xd61f0220,
         "PLT load, add or indirect branch")
    return {240:("adrp",(16,pages*4096)),244:("ldr_slot",load.arguments),
            248:("add_imm",add.arguments),252:("br",(17,))}


def analyze(t, text, paired, reference, stub, details, *, unresolved=False):
    """Translate one bounded path. Stack words must be at exact SP-relative offsets."""
    def var(name):
        return z.BitVec(name,64,ctx=t.ctx)
    code = decode(text)
    s,bias,lr = var("entry_sp"),var("load_bias"),var("entry_lr")
    base = bias + details["exports"]["hia_probe"]
    indirect = stub is not None
    if indirect:
        code.update(plt_code(stub))
        slot = bias + details["jump_slot"]
        # Contract with the resolver. One zero-addend R_AARCH64_JUMP_SLOT
        # naming the checked definition. Never assume generic interposition.
        target = bias + details["exports"]["weighted"] + details["addend"]
        contents = t.bv(details["initial_slot"]) if unresolved else target
    depth = 96 if paired else 80
    domain = z.And(s&15==0,z.UGE(s,depth),lr&3==0,bias&4095==0,z.UGE(bias+0xc000,bias),
                   z.Or(z.ULE(s,bias),z.UGE(s-depth,bias+0xc000)))
    r = [var("initial_x"+str(n)) for n in range(32)]
    r[:4], r[30], r[31] = t.words, lr, s
    initial = list(r)
    stack, events, path, checks = {}, [], [], {"control":[],"preserved":[],"frames":[]}
    continuation = None
    pc = 0 if paired else 32
    floor = 0

    def delta(address):
        diff = z.simplify(address-s)
        need(z.is_bv_value(diff), "address not bound to entry SP")
        return diff.as_signed_long()

    def sp():
        nonlocal floor
        n = delta(r[31])
        need(-depth <= n <= 0 and n%16 == 0, "misaligned or oversized frame")
        floor = min(floor,n)
        return n

    def access(address, value=None, *, frame=False):
        n = delta(address)
        limit = -32 if paired else -16
        need(sp() <= n <= -8 and n%8 == 0, "outside active stack")
        need(frame or n+8 <= limit, "body touches frame record")
        events.append((pc,n,"R" if value is None else "W"))
        if value is not None:
            stack[n] = value
        else:
            need(n in stack, "uninitialized load")
            return stack[n]

    for _ in range(len(code)):
        need(pc in code and pc not in path, "unknown PC or loop")
        sp()
        path.append(pc)
        op,a = code[pc]
        nxt = pc+4
        if op=="stp_pre":
            need(a==(29,30,31,-16), "unexpected frame save")
            r[31] -= 16
            access(r[31],r[29],frame=True)
            access(r[31]+8,r[30],frame=True)
        elif op=="ldp_post":
            need(a==(29,30,31,16), "unexpected frame restore")
            r[29] = access(r[31],frame=True)
            r[30] = access(r[31]+8,frame=True)
            r[31] += 16
        elif op in ("add_imm","sub_imm"):
            d,n,imm = a
            r[d] = r[n] + (imm if op=="add_imm" else -imm)
        elif op=="mov":
            need(31 not in a, "XZR move")
            r[a[0]] = r[a[1]]
        elif op in ("str","ldr"):
            reg,n,imm = a
            need(reg != 31, "XZR access")
            address = r[n]+imm
            if op=="str":
                access(address,r[reg])
            else:
                r[reg] = access(address)
        elif op in ("adds","subs","mul"):
            d,n,m = a
            need(31 not in a,"XZR ALU")
            # No admitted instruction consumes NZCV.
            r[d] = r[n]+r[m] if op=="adds" else r[n]-r[m] if op=="subs" else r[n]*r[m]
        elif op=="bl":
            need(paired and pc==8 and pc+a[0]==(240 if indirect else 32)
                 and continuation is None, "wrong BL target")
            continuation = (nxt,list(r))
            checks["frames"] += [r[31]==s-16,r[29]==s-16,stack[-8]==lr,stack[-16]==initial[29]]
            checks["frames"] += [r[i]==t.words[i] for i in range(4)]
            r[30] = base+nxt
            nxt = pc+a[0]
        elif op=="adrp":
            # ADRP uses a 4096-byte architectural granule even on 16 KiB Android.
            r[a[0]] = ((base+pc)&t.bv(-4096)) + a[1]
        elif op=="ldr_slot":
            d,n,imm = a
            address = r[n]+imm
            checks["plt"] = [address==slot,slot&7==0]
            r[d] = z.If(address==slot,contents,var("other_memory"))
        elif op=="br":
            need(pc==252 and a==(17,) and continuation is not None, "unexpected PLT exit")
            checks["plt"] += [r[16]==slot, r[17]==base+32, r[30]==base+12]
            checks["plt"] += [r[i]==t.words[i] for i in range(4)]
            # The only possible edge in the admitted image. Its destination
            # must be proved separately before the result can be accepted.
            nxt = 32
        elif op=="ret":
            need(a[0]<31, "invalid return register")
            if continuation is None:
                checks["control"] += [r[a[0]] == lr, r[30] == lr]
                checks["preserved"] += [r[i]==initial[i] for i in (*range(18,30),31)]
                break
            nxt,prior = continuation
            # Continue at the unique saved site only after recording this edge
            # as a separate proof obligation. No correctness assumption is added.
            checks["control"] += [r[a[0]]==base+nxt, r[30]==base+nxt]
            checks["preserved"] += [r[i]==prior[i] for i in (*range(18,30),31)]
            continuation = None
        else:
            raise ValueError("unreviewed operation or padding reached")
        pc = nxt
        if pc==40:  # immediately after HIA saves its frame and sets x29
            dist = 32 if paired else 16
            checks["frames"] += [r[29]==s-dist, r[31]==s-dist, stack[-dist+8]==(base+12 if paired else lr),
                                 stack[-dist]==(s-16 if paired else initial[29])]
    else:
        raise ValueError("missing return")
    expected = ([0,4,8] if paired else []) + ([240,244,248,252] if paired and indirect else [])
    expected += list(range(32,196,4)) + ([12,16] if paired else [])
    need(path==expected and floor == -depth and min(n for _,n,_ in events) == -depth+8, "path extent")

    # Every concrete access above uses a checked 8-byte offset in the current
    # aligned frame. Prove the address arithmetic for any such word and SP.
    k,d = var("active_depth"),var("word_distance")
    allowed = z.And(z.ULE(k,depth),k&15==0,z.UGE(d,8),z.ULE(d,k),d&7==0)
    addr = s-d
    checks["stack"] = [z.Implies(allowed,z.And(z.UGE(s-k,s-depth),(s-k)&15==0,
                z.UGE(addr,s-k),z.UGE(addr+8,addr),z.ULE(addr+8,s),addr&7==0))]
    checks["result"] = [r[0]==reference]
    result = {name:z.And(*items) for name,items in checks.items()}
    trace = dict(instructions=len(path),offsets=path,stack_bytes=depth,
                 min_stack_access=-depth+8,got_reads=int(indirect and paired),stack_reads=sum(op=="R" for _,_,op in events),
                 stack_writes=sum(op=="W" for _,_,op in events),word_accesses=events)
    return domain, result, trace


def prove(fn, local, dynamic, query):
    t = _Theory(z,180000)
    t.arguments(fn)
    outcome, = t.reference(fn,{"entry":fn["blocks"][0]},None)
    need(outcome["kind"]=="return" and z.is_true(outcome["path"]), "reference outcome")
    ref = outcome["value"]
    x,gain,bias,charge = t.words
    result = dict(formula=query(ref != x*gain+bias-charge,"unsat","formula"))
    need(local[0][:8]+local[0][12:] == dynamic[0][:8]+dynamic[0][12:], "more than BL differs")
    for text,stub,details in (local,dynamic):
        name = details["mode"]
        decoded = decode(text)
        lines = disassemble(text)
        need(lines == {at:spelling(*item) for at,item in decoded.items()}, "ELF disassembly")
        need(not any(18 in args for op,args in decoded.values()),"reserved x18")
        if stub is not None:
            st = plt_code(stub)
            need(disassemble(stub)=={0:"adrp x16, #"+str(st[240][1][1]),
                                      4:"ldr x17, [x16, #"+str(st[244][1][2])+"]",
                                      8:"add x16, x16, #"+str(st[248][1][2]),
                                      12:"br x17"}, "PLT disassembly")
        row = dict(disassembly=lines)
        for paired,entry in ((False,"weighted"),(True,"hia_probe")):
            domain,checks,trace = analyze(t,text,paired,ref,stub,details)
            prefix = name+"_"+entry+"_"
            proof = dict(contract=query(domain,"sat",prefix+"contract"))
            for key,test in checks.items():
                proof[key] = query(z.And(domain,z.Not(test)),"unsat",prefix+key)
            row[entry] = dict(trace=trace,obligations=proof)
        result[name] = row

    # Control all machine variants in memory. Only original objects are ever linked.
    witness = z.And(x==7,gain==6,bias==9,charge==2)
    controls = {}
    text,stub,details = dynamic
    def edit(raw,pos,old,new):
        need(raw[pos:pos+4]==bytes.fromhex(old),"mutation location")
        return raw[:pos]+bytes.fromhex(new)+raw[pos+4:]
    for label,key,changed,altered in (
        ("unresolved_slot","plt",text,stub),
        ("slot_offset","plt",text,edit(stub,4,"114642f9","114242f9")),
        ("wrong_page","plt",text,edit(stub,0,"30000090","10000090")),
        ("sub_to_add","result",edit(text,164,"29010aeb","29010aab"),stub),
        ("wrong_arg4","result",edit(text,80,"e90303aa","e90302aa"),stub),
        ("clobber_x18","preserved",edit(text,80,"e90303aa","f20303aa"),stub),
        ("wrong_return","control",edit(text,192,"c0035fd6","a0035fd6"),stub)):
        guard,failed,_ = analyze(t,changed,True,ref,altered,details,unresolved=label=="unresolved_slot")
        need(z.eq(guard,domain),"control domain")
        controls[label] = query(z.And(domain,witness,z.Not(failed[key])),"sat",label)
    for name,why,changed in (
        ("bad_bl","wrong BL target",edit(text,8,"3a000094","39000094")),
        ("below_sp","outside active stack",edit(text,48,"b02300d1","b04301d1")),
        ("frame_write","body touches frame record",edit(text,48,"b02300d1","b00300d1")),
        ("uninitialized","uninitialized load",edit(text,92,"b02300d1","b00301d1"))):
        try:
            analyze(t,changed,True,ref,stub,details)
        except ValueError as exc:
            need(str(exc)==why,"unexpected refusal")
            controls[name]=why
        else:
            raise ValueError("missed "+name)
    result["controls"]=controls
    return result
