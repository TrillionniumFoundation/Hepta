"""Opt-in plans for one primitive u64 arithmetic DAG. No machine execution."""
from collections import Counter
import struct

PLAN = "hia.external.u64-register-plan.v1"
PARAMS = ("rdi","rsi","rdx","rcx","r8","r9")
REG = {"rax":0, "r10":10, "r11":11, "rdi":7, "rsi":6, "rdx":2, "rcx":1, "r8":8, "r9":9}
OPS = {"int.add.wrap":"add", "int.sub.wrap":"sub", "int.mul.wrap":"imul"}
MASK = (1 << 64) - 1


class PlanError(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise PlanError(why)


def graph(program):
    from hepta.hia_program_native import IMPORTS, _LOADER_HOOKS
    doc = program.as_dict()
    require(program.structured_bytes is None and doc["schema"] in
            ("hepta.hia.program.v8","hepta.hia.program.v9") and len(doc["functions"])==1,
            "one primitive Core v8 or v9 function required")
    f = doc["functions"][0]
    require(f["name"] not in IMPORTS | _LOADER_HOOKS and not f["name"].startswith("__hia_"),
            "reserved native entry")
    require(1<=len(f["params"])<=6 and all(p["type"]=="u64" for p in f["params"])
            and f["returns"]==["u64"] and f["effects"]==[] and len(f["blocks"])==1
            and doc.get("exports",[f["name"]])==[f["name"]], "signature or export outside profile")
    b = f["blocks"][0]
    require(f["entry"]==b["id"] and b["params"]==f["params"] and len(b["ops"])<=64 and
            b["term"]["op"]=="ret" and len(b["term"]["values"])==1, "single straight-line block required")
    nodes = {}
    args = {p["name"]:r for p,r in zip(f["params"],PARAMS)}
    known = set(args)
    for row in b["ops"]:
        require(len(row["out"])==1 and row["out"][0]["type"]=="u64" and
                row["out"][0]["name"] not in known and set(row["args"])<=known,"u64 SSA required")
        name = row["out"][0]["name"]
        if row["op"]=="const":
            require(not row["args"] and set(row["attrs"])=={"value"} and
                    type(row["attrs"]["value"]) is int and 0<=row["attrs"]["value"]<=MASK,"u64 literal")
        else:
            require(row["op"] in OPS and len(row["args"])==2 and not row["attrs"],"unsupported operation")
        nodes[name] = row
        known.add(name)
    result, = b["term"]["values"]
    require(result in known,"unknown return")
    uses = Counter(a for op in nodes.values() for a in op["args"])
    uses[result] += 1
    return f["name"],nodes,result,uses,{n:r for n,r in args.items() if uses[n]}


def signed(n):
    return n if n < 1<<63 else n-(1<<64)


def literals(nodes, result):
    """Choose explicit immediate operands only when every use can encode them."""
    chosen = set()
    for v,row in nodes.items():
        if row["op"]!="const" or v==result:
            continue
        k = signed(row["attrs"]["value"])
        users = [op for op in nodes.values() if v in op["args"]]
        if users and -(1<<31)<=k<1<<31 and all(
            op["args"].count(v)==1 and not chosen.intersection(op["args"]) and
            (op["op"]=="int.add.wrap" or (op["op"]=="int.sub.wrap" and op["args"][1]==v))
            for op in users):
            chosen.add(v)
    return chosen


def advance(live, uses, name, args, location):
    for v in args:
        uses[v] -= 1
        if not uses[v]:
            del live[v]
    if uses[name]:
        live[name] = location


def propose(program, *, inline=True, source_order=False):
    """Ready-list scheduling with deterministic, last-use-aware two-address allocation."""
    symbol, nodes, result, uses, live = graph(program)
    pending = dict(nodes)
    inline_set = literals(nodes,result) if inline else set()
    steps = []
    while pending:
        options = []
        free = [r for r in REG if r not in live.values()]
        for index,(v,row) in enumerate(pending.items()):
            if source_order and index:
                break
            operands = row["args"]
            if not all(a in live for a in operands):
                continue
            dying = {a for a,n in Counter(operands).items() if uses[a]==n and type(live[a]) is str}
            # Rank each ready operation by its effect on pressure and avoidable copies.
            alternatives = []
            if v in inline_set:
                alternatives.append((None,"literal",False,0))
            elif row["op"]=="const":
                n = row["attrs"]["value"]
                for r in free:
                    alternatives.append((r,"mov32" if n<1<<32 else "mov64",False,0))
            else:
                swaps = (False,True) if row["op"]!="int.sub.wrap" else (False,)
                for swap in swaps:
                    x,y = operands[::-1] if swap else operands
                    a,b = live[x],live[y]
                    if type(a) is not str:
                        continue
                    form = "reg" if type(b) is str else ("imm8" if -128<=signed(b)<=127 else "imm32")
                    for r in ([a] if x in dying else []) + free:
                        alternatives.append((r,form,swap,int(a!=r)))
            for dst,form,swap,copies in alternatives:
                delta = int(uses[v]>0 and dst is not None)-len(dying)
                rank = (delta,copies+int(v==result and dst!="rax"),index,
                        int(v==result and dst!="rax"),copies,swap,tuple(REG).index(dst) if dst else -1)
                step = {"value":v,"form":form,"target":dst,"swap":swap}
                options.append((rank,step))
        require(options,"register pressure: no legal ready operation without a spill")
        step = min(options,key=lambda item:item[0])[1]
        v = step["value"]
        row = pending.pop(v)
        advance(live,uses,v,row["args"],step["target"] if step["target"] else row["attrs"]["value"])
        steps.append(step)
    return {"schema":PLAN,"core_sha256":program.sha256,"function":symbol,
            "steps":steps,"return_from":live[result]}


def rr(op,dst,src):
    d,s = REG[dst],REG[src]
    reg,rm = (d,s) if op=="imul" else (s,d)
    rex = 0x48 | (reg >> 3)<<2 | (rm >> 3)
    opcode = {"mov":b"\x89","add":b"\x01","sub":b"\x29","imul":b"\x0f\xaf"}[op]
    return bytes([rex])+opcode+bytes([0xc0|((reg&7)<<3)|(rm&7)])


def load(dst,n,form):
    d = REG[dst]
    if form=="mov32":
        require(n<1<<32,"narrow literal loses bits")
        return (b"\x41" if d>=8 else b"")+bytes([0xb8+(d&7)])+struct.pack("<I",n)
    require(form=="mov64","constant form")
    return bytes([0x48+(d>>3),0xb8+(d&7)])+struct.pack("<Q",n)


def immediate(op,dst,n,form):
    require(op in ("add","sub") and form in ("imm8","imm32"),"immediate mode")
    d = REG[dst]
    k = signed(n)
    width = 1 if form=="imm8" else 4
    bound = 1 << (8*width - 1)
    require(-bound<=k<bound,"literal not preserved by sign extension")
    return bytes([0x48+(d>>3),0x83 if width==1 else 0x81,
                  (0xc0 if op=="add" else 0xe8)+(d&7)]) + k.to_bytes(width,"little",signed=True)


def emit(program, plan):
    """Replay a supplied schedule. Never repair a plan, allocate implicitly or fall back."""
    symbol,nodes,result,uses,live = graph(program)
    require(type(plan) is dict and set(plan)=={"schema","function","core_sha256","steps","return_from"}
            and plan["schema"]==PLAN and plan["core_sha256"]==program.sha256 and plan["function"]==symbol
            and type(plan["steps"]) is list and len(plan["steps"])==len(nodes),"plan identity or extent")
    code = bytearray()
    peak = len(live)
    for step in plan["steps"]:
        require(type(step) is dict and set(step)=={"value","target","form","swap"} and
                type(step["value"]) is str and step["value"] in nodes and type(step["swap"]) is bool
                and type(step["form"]) is str,"one step per distinct definition")
        v,dst,swap,form = (step[k] for k in ("value","target","swap","form"))
        row = nodes.pop(v)
        args = row["args"]
        require(all(a in live for a in args),"use before definition")
        if form=="literal":
            require(row["op"]=="const" and dst is None and not swap and uses[v]>0 and
                    v!=result,"only a used non-result constant can be folded")
            location = row["attrs"]["value"]
        else:
            require(type(dst) is str and dst in REG,"only SysV caller-clobbered general registers")
            location = dst
            if row["op"]=="const":
                require(not swap and dst not in live.values(),"constant overwrites a live register")
                code.extend(load(dst,row["attrs"]["value"],form))
            else:
                op = OPS[row["op"]]
                require(not swap or op in ("add","imul"),"noncommutative swap")
                x,y = args[::-1] if swap else args
                left,right = live[x],live[y]
                require(type(left) is str and (dst not in live.values() or
                        (dst==left and uses[x]==args.count(x))),"live value or second operand clobbered")
                if dst!=left:
                    code.extend(rr("mov",dst,left))
                if type(right) is str:
                    require(form=="reg","register form expected")
                    code.extend(rr(op,dst,right))
                else:
                    code.extend(immediate(op,dst,right,form))
        advance(live,uses,v,args,location)
        slots = [r for r in live.values() if type(r) is str]
        require(len(slots)==len(set(slots)),"live register alias")
        peak = max(peak,len(slots))
    require(not nodes and set(live)=={result} and plan["return_from"]==live[result]
            and live[result] in REG,"return register differs")
    if live[result]!="rax":
        code.extend(rr("mov","rax",live[result]))
    code.append(0xc3)
    return bytes(code),peak
