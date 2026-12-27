"""Joint model for both public entry points of this fixed Apple arm64 test image."""
import struct
import z3 as z
from hepta.hia_arm64_object_machine import decode_arm64_scalar
from hepta.hia_safe_core import _Theory
from macho import need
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


def analyze(t, text, paired, reference):
    """Translate one bounded path. Stack words must be at exact SP-relative offsets."""
    def var(name):
        return z.BitVec(name,64,ctx=t.ctx)
    code = decode(text)
    s, base, lr = var("entry_sp"), var("linked_text_address"), var("entry_lr")
    depth = 96 if paired else 80
    domain = z.And(s&15==0,z.UGE(s,depth),lr&3==0,base&15==0,z.UGE(base+196,base),
                   z.Or(z.ULE(s,base),z.UGE(s-depth,base+196)))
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
            need(paired and pc==8 and pc+a[0]==32 and continuation is None, "wrong BL target")
            continuation = (nxt,list(r))
            checks["frames"] += [r[31]==s-16,r[29]==s-16,stack[-8]==lr,stack[-16]==initial[29]]
            checks["frames"] += [r[i]==t.words[i] for i in range(4)]
            r[30] = base+nxt
            nxt = pc+a[0]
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
    expected = ([0,4,8] if paired else []) + list(range(32,196,4)) + ([12,16] if paired else [])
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
                 min_access=-depth+8,reads=sum(op=="R" for _,_,op in events),
                 writes=sum(op=="W" for _,_,op in events),word_accesses=events)
    return domain, result, trace


def prove(fn,text,query):
    t = _Theory(z,180000)
    t.arguments(fn)
    ref, = t.reference(fn,{"entry":fn["blocks"][0]},None)
    need(ref["kind"]=="return" and z.is_true(ref["path"]), "reference outcome")
    value = ref["value"]
    x,gain,bias,charge = t.words
    code = decode(text)
    lines = disassemble(text)
    need(lines=={pc:spelling(*item) for pc,item in code.items()}, "LLVM disagreement")
    need(not any(18 in args for _,args in code.values()), "unexpected Darwin x18 use")
    common = dict(disassembly=lines,formula=query(value != x*gain+bias-charge,"unsat","formula"),
                  reserved_x18_unused=True,unreachable_padding=[20,24,28])
    for paired,name in ((False,"weighted"),(True,"hia_probe")):
        domain,checks,trace = analyze(t,text,paired,value)
        proof = {"contract":query(domain,"sat",name+"_contract")}
        for key,test in checks.items():
            proof[key] = query(z.And(domain,z.Not(test)),"unsat",name+"_"+key)
        common[name] = dict(trace=trace,obligations=proof)

    def change(at,old,new):
        need(text[at:at+4]==bytes.fromhex(old),"negative-control site")
        return text[:at]+bytes.fromhex(new)+text[at+4:]
    witness = z.And(x==7,gain==6,bias==9,charge==2)
    controls = {}
    for label,key,altered in (
        ("sub_to_add","result",change(164,"29010aeb","29010aab")),
        ("wrong_arg4","result",change(80,"e90303aa","e90302aa")),
        ("reserved_x18","preserved",change(80,"e90303aa","f20303aa")),
        ("nested_ret_x29","control",change(192,"c0035fd6","a0035fd6")),
        ("outer_ret_x29","control",change(16,"c0035fd6","a0035fd6"))):
        other,failed,_ = analyze(t,altered,True,value)
        need(z.eq(other,domain),"control domain changed")
        controls[label] = query(z.And(domain,witness,z.Not(failed[key])),"sat",label)
    for label,reason,altered in (
        ("wrong_bl","wrong BL target",change(8,"06000094","07000094")),
        ("below_sp_store","outside active stack",change(48,"b02300d1","b04301d1")),
        ("overwrite_frame","body touches frame record",change(48,"b02300d1","b00300d1")),
        ("uninitialized_slot","uninitialized load",change(92,"b02300d1","b00301d1"))):
        try:
            analyze(t,altered,True,value)
        except ValueError as exc:
            need(str(exc)==reason,"wrong control refusal")
            controls[label]=reason
        else:
            raise ValueError("accepted "+label)
    common["controls"]=controls
    return common
