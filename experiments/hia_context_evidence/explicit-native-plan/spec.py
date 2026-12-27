"""Independent pure Core vs plan rules. No native code, allocator, or emitter imports.

Each query is over the full u64 input domain, except for explicit register
preconditions on the three instruction encoders. Byte records describe only
the prefix and payload length. The transport supplies low literal bytes.
"""
from hashlib import sha256
import json
import operator

import z3 as z

REGISTERS = (0, 1, 2, 6, 7, 8, 9, 10, 11)
ARGUMENTS = (7, 6, 2, 1, 8, 9)
SKIP = 1 << 48
LIMIT_MS = 15000
SIGNATURES = {
    "plan_input": "index",
    "plan_claim": "previous dst form",
    "plan_last": "value producer prior left right position",
    "plan_overlap": "older last dst position left",
    "plan_operand": "op swap side x y",
    "plan_alu": "op form left right",
    "plan_const": "form dst swap value last terminal",
    "plan_rr": "op dst src",
    "plan_imm": "op dst value form",
    "plan_return": "actual claimed",
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def core_value(name, program, args, ctx):
    """Interpret only the checked, typed, straight-line operations used here."""
    doc = program.as_dict()
    fn, = doc["functions"]
    block, = fn["blocks"]
    params = [{"name":key,"type":"u64"} for key in SIGNATURES[name].split()]
    require(doc["schema"]=="hepta.hia.program.v8" and doc["module"]==fn["name"]==name
            and fn["entry"]==block["id"] and block["params"]==fn["params"]==params
            and fn["returns"]==["u64"] and not fn["effects"] and len(block["ops"])<=64
            and block["term"]["op"]=="ret", "unexpected pure plan signature")
    operations = {
        "compare.eq":operator.eq, "compare.ne":operator.ne, "compare.lt":z.ULT,
        "compare.le":z.ULE, "compare.gt":z.UGT, "compare.ge":z.UGE,
        "bool.and":z.And, "bool.or":z.Or, "bool.not":z.Not, "bit.and":operator.and_,
        "int.add.wrap":operator.add, "int.mul.wrap":operator.mul, "select":z.If,
    }
    env = dict(zip(SIGNATURES[name].split(),args,strict=True))
    for step in block["ops"]:
        out, = step["out"]
        op = step["op"]
        require(out["name"] not in env, "repeated SSA definition")
        if op=="const":
            n = step["attrs"]["value"]
            require(not step["args"] and type(n) is int and 0<=n<1<<64, "bad word literal")
            result = z.BitVecVal(n,64,ctx=ctx)
        else:
            require(op in operations and not step["attrs"], "operation outside plan model")
            result = operations[op](*(env[x] for x in step["args"]))
        require((out["type"]=="u64" and z.is_bv(result) and result.size()==64) or
                (out["type"]=="bool" and z.is_bool(result)), "symbolic Core type mismatch")
        env[out["name"]] = result
    ret, = block["term"]["values"]
    require(z.is_bv(env[ret]) and env[ret].size()==64, "bad symbolic return")
    return env[ret]


def rules(name, args, ctx):
    """Build the specification from the ABI, interval rule and ISA bit fields."""
    def bv(value, width=64):
        return z.BitVecVal(value,width,ctx=ctx) if type(value) is int else value

    def choose(cond, yes, no=0):
        return z.If(cond,bv(yes),bv(no))

    def member(x, values):
        return z.Or(*(x==v for v in values))

    def prefix(*octets, payload=0):
        # Zero-extended little endian prefix, length, payload size, reserved zeros.
        return z.Concat(bv(0,16),bv(payload,8),bv(len(octets),8),
                        *[bv(0,8) for _ in range(4-len(octets))],
                        *[bv(b,8) for b in reversed(octets)])

    def hi(r):
        return z.Extract(3,3,bv(r))

    def lo(r):
        return z.Extract(2,0,bv(r))

    def rex(reg,rm):
        # 0100 WRXB with W=1 and X=0.
        return z.Concat(bv(0b01001,5),hi(reg),bv(0,1),hi(rm))

    def modrm(reg,rm):
        return z.Concat(bv(0b11,2),lo(reg),lo(rm))

    def sign_exact(v,bits):
        return v==z.SignExt(64-bits,z.Extract(bits-1,0,v))

    if name=="plan_input":
        index, = args
        value = bv(255)
        for i,physical in enumerate(ARGUMENTS):
            value = choose(index==i,physical,value)
        return value

    if name=="plan_claim":
        previous,dst,form = args
        permitted = z.Or(z.And(form==0,dst==16),
                         z.And(member(form,(1,2,3,4,5)),member(dst,REGISTERS)))
        return choose(z.And(previous==0,permitted),1)

    if name=="plan_last":
        value,producer,prior,left,right,position = args
        absent = z.And(left!=value,right!=value)
        invalid = z.Or(z.ULE(position,producer),z.ULE(position,prior))
        return choose(absent,prior,choose(invalid,255,position))

    if name=="plan_overlap":
        older,last,dst,position,left = args
        # A destructive write may consume its first operand at its final read.
        allowed = z.Or(older==16,older!=dst,z.ULT(last,position),
                       z.And(left==older,position==last))
        return choose(allowed,1)

    if name=="plan_operand":
        op,swap,side,x,y = args
        # The ALU gate separately validates opcode membership.
        keep = choose(side==0,x,choose(side==1,y))
        reverse = choose(side==0,y,choose(side==1,x))
        return choose(swap==0,keep,choose(z.And(swap==1,member(op,(2,4))),reverse))

    if name=="plan_alu":
        op,form,left,right = args
        # This rule classifies operand forms. plan_claim checks physical IDs.
        reg = z.And(form==3,member(op,(2,3,4)),z.ULT(right,16))
        lit = z.And(member(form,(4,5)),member(op,(2,3)),right==16)
        return choose(z.And(z.ULT(left,16),z.Or(reg,lit)),1)

    if name=="plan_const":
        form,dst,swap,value,last,terminal = args
        opcode = z.Concat(bv(0b10111,5),lo(dst))
        narrow = choose(hi(dst)==1,prefix(0x41,opcode,payload=4),prefix(opcode,payload=4))
        wide = prefix(rex(0,dst),opcode,payload=8)
        skip = z.And(form==0,last!=0,z.ULT(last,terminal))
        fits = z.And(form==1,z.Extract(63,32,value)==0)
        return choose(swap==0,choose(skip,SKIP,choose(fits,narrow,choose(form==2,wide))))

    if name=="plan_rr":
        op,dst,src = args
        def ordinary(code):
            return prefix(rex(src,dst),code,modrm(src,dst))
        mov = choose(src==dst,SKIP,ordinary(0x89))
        mul = prefix(rex(dst,src),0x0f,0xaf,modrm(dst,src))
        return choose(op==1,mov,choose(op==2,ordinary(0x01),choose(op==3,ordinary(0x29),choose(op==4,mul))))

    if name=="plan_imm":
        op,dst,value,form = args
        def encoded(group):
            byte = prefix(rex(0,dst),0x83,modrm(group,dst),payload=1)
            word = prefix(rex(0,dst),0x81,modrm(group,dst),payload=4)
            return choose(z.And(form==4,sign_exact(value,8)),byte,
                          choose(z.And(form==5,sign_exact(value,32)),word))
        return choose(op==2,encoded(0),choose(op==3,encoded(5)))

    if name=="plan_return":
        actual,claimed = args
        tail = prefix(rex(actual,0),0x89,modrm(actual,0),0xc3)
        return choose(z.And(claimed==actual,member(actual,REGISTERS)),choose(actual==0,prefix(0xc3),tail))

    raise ValueError("unknown component")


def domain(name, args, ctx):
    inputs = dict(zip(SIGNATURES[name].split(),args,strict=True))
    def register(x):
        return z.Or(*(x==k for k in REGISTERS))
    if name=="plan_rr":
        return z.And(register(inputs["dst"]),register(inputs["src"])), "dst and src admitted"
    if name=="plan_imm":
        return register(inputs["dst"]), "dst admitted"
    if name=="plan_const":
        return z.If(inputs["form"]==0,inputs["dst"]==16,register(inputs["dst"])), (
            "dst is 16 for form 0, otherwise admitted")
    return z.BoolVal(True,ctx=ctx),"all u64 inputs"


class DifferentReturn(ValueError):
    def __init__(self, name, digest):
        super().__init__(f"{name} different_return returned sat")
        self.query_sha256 = digest


def prove(name, program):
    """Demand a nonempty input domain and no differing return in the model."""
    require(name in SIGNATURES and z.get_version_string()=="4.15.4","expected component and solver")
    ctx = z.Context()
    args = [z.BitVec("arg%d"%i,64,ctx=ctx) for i in range(len(SIGNATURES[name].split()))]
    actual = core_value(name,program,args,ctx)
    expected = rules(name,args,ctx)
    guard,description = domain(name,args,ctx)
    checks = []
    for label,answer in (("nonempty_domain","sat"),("different_return","unsat")):
        solver = z.Solver(ctx=ctx)
        solver.set(timeout=LIMIT_MS)
        solver.add(guard)
        if label=="different_return":
            solver.add(actual!=expected)
        query = (solver.sexpr()+"\n(check-sat)\n").encode()
        result = str(solver.check())
        if label=="different_return" and result=="sat":
            raise DifferentReturn(name,sha256(query).hexdigest())
        require(result==answer,f"{name} {label} returned {result}")
        checks.append({"name":label,"result":result,"query_sha256":sha256(query).hexdigest()})
    return {"schema":"hia.external.plan-rule-check.v1","component":name,
            "core_sha256":program.sha256,"solver":z.get_version_string(),
            "timeout_ms":LIMIT_MS,"domain":description,"admitted_registers":list(REGISTERS),
            "parameters":SIGNATURES[name].split(),"checks":checks}


def negative_controls(programs):
    """Each wrong but well-typed Core must give a SAT mismatch. Never emit it."""
    from hepta.hia_program import verify_program
    mutations = {
        # SSA result, original field value, replacement, changed behavior.
        "plan_input": ("s3", ["arg3","one","s4"], ["arg3","zero","s4"], "Map fourth argument to RAX"),
        "plan_claim": ("eleven", 11, 12, "Permit R12 as a destination"),
        "plan_last": ("ready", "compare.lt", "compare.le", "Permit read at definition"),
        "plan_operand": ("four", 4, 3, "Permit swapped subtraction"),
        "plan_overlap": ("liveson", "compare.gt", "compare.ge", "Reject legal final left-operand reuse"),
        "plan_alu": ("canembed", "compare.lt", "compare.le", "Permit immediate multiply"),
        "plan_const": ("fits", "compare.lt", "compare.le", "Permit MOV32 of 2^32"),
        "plan_rr": ("reg", ["mul","dst","src"], ["mul","src","src"], "Use source for IMUL reg field"),
        "plan_imm": ("positive8", 127, 128, "Permit sign-extension of +128 as imm8"),
        "plan_return": ("direct", "compare.eq", "compare.ne", "Omit move for a non-RAX return"),
    }
    require(set(programs)==set(mutations),"wrong plan mutation suite")
    results = []
    for name,(ssa,before,after,description) in mutations.items():
        doc = json.loads(programs[name].canonical_bytes)
        ops = doc["functions"][0]["blocks"][0]["ops"]
        step, = [op for op in ops if op["out"][0]["name"]==ssa]
        if type(before) is int:
            field, key = step["attrs"], "value"
        else:
            field, key = step, "op" if type(before) is str else "args"
        require(field[key]==before,"unexpected negative-control input")
        field[key] = after
        changed = verify_program(doc)
        require(changed.sha256!=programs[name].sha256,"mutation did not change Core")
        try:
            prove(name,changed)
        except DifferentReturn as mismatch:
            results.append({"name":name,"result":"sat","query_sha256":mismatch.query_sha256,
                            "mutated_core_sha256":changed.sha256,"description":description})
        else:
            raise ValueError(f"missed negative control for {name}")
    return results
