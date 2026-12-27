"""Transport immutable, bounded scalar plan facts. No scheduler, search or code execution."""
from hepta.hia_program_native import IMPORTS, _LOADER_HOOKS

REGISTERS = {r:i for i,r in enumerate(("rax","rcx","rdx","rbx","rsp","rbp","rsi","rdi",
                                       "r8","r9","r10","r11","r12","r13","r14","r15"))}
FORMS = {"literal":0,"mov32":1,"mov64":2,"reg":3,"imm8":4,"imm32":5}
OPS = {"const":1,"int.add.wrap":2,"int.sub.wrap":3,"int.mul.wrap":4}
SCHEMA = "hia.external.u64-register-plan.v1"


class Refusal(ValueError):
    pass


def require(ok,category):
    if not ok:
        raise Refusal(category)


def append(code,word,origin,literal=None):
    """A native record describes up to four prefix bytes plus exact low literal bytes."""
    require(word!=0,origin)
    if word==1<<48:
        return
    n,k = (word>>32)&255,word>>40
    if not (1<=n<=4 and k in (0,1,4,8) and (word&0xffffffff)<(1<<(8*n))
            and (not k or type(literal) is int)):
        raise RuntimeError("malformed native output")
    code.extend(word.to_bytes(8,"little")[:n])
    if k:
        code.extend(literal.to_bytes(8,"little")[:k])


def scope(program,plan):
    doc = program.as_dict()
    require(program.structured_bytes is None and len(doc["functions"])==1 and
            doc["schema"] in ("hepta.hia.program.v8","hepta.hia.program.v9"),"host.profile")
    fn, = doc["functions"]
    name = fn["name"]
    require(not name.startswith("__hia_") and name not in IMPORTS|_LOADER_HOOKS and
            doc.get("exports",[name])==[name] and 1<=len(fn["params"])<=6 and
            all(p["type"]=="u64" for p in fn["params"]) and fn["returns"]==["u64"] and
            fn["effects"]==[] and len(fn["blocks"])==1,"host.signature")
    block, = fn["blocks"]
    require(block["params"]==fn["params"] and block["id"]==fn["entry"] and
            block["term"]["op"]=="ret" and len(block["term"]["values"])==1 and
            len(block["ops"])<=64,"host.block")
    require(all(op["op"] in OPS and len(op["out"])==1 and op["out"][0]["type"]=="u64"
                for op in block["ops"]),"host.operation")
    require(type(plan) is dict and set(plan)=={"schema","core_sha256","function","steps","return_from"}
            and plan["schema"]==SCHEMA and plan["core_sha256"]==program.sha256 and plan["function"]==name
            and type(plan["steps"]) is list and len(plan["steps"])==len(block["ops"])
            and type(plan["return_from"]) is str,"host.identity")
    return block


def emit(program,plan,invoke):
    block = scope(program,plan)
    args = [p["name"] for p in block["params"]]
    definitions = {op["out"][0]["name"]:op for op in block["ops"]}
    ids = {key:i for i,key in enumerate([*args,*definitions],1)}
    result = ids[block["term"]["values"][0]]
    location,birth,last,constants = {},{},{},{}
    for index,name in enumerate(args):
        origin = invoke("input",index)
        require(origin!=255,"hia.input")
        location[ids[name]],birth[ids[name]] = origin,0
    steps = []
    for position,step in enumerate(plan["steps"],1):
        require(type(step) is dict and set(step)=={"value","target","form","swap"} and
                type(step["value"]) is str and step["value"] in definitions and type(step["swap"]) is bool
                and type(step["form"]) is str and (step["target"] is None or type(step["target"]) is str),
                "host.step")
        name = step["value"]
        i = ids[name]
        form = FORMS.get(step["form"],255)
        dst = 16 if step["target"] is None else REGISTERS.get(step["target"],255)
        require(invoke("claim",birth.get(i,0),dst,form)==1,"hia.claim")
        birth[i],location[i] = position,dst
        op = definitions[name]
        kind,swap = OPS[op["op"]],int(step["swap"])
        if kind==1:
            left,right = 0,0
            constants[i] = op["attrs"]["value"]
        else:
            x,y = (ids[v] for v in op["args"])
            left = invoke("operand",kind,swap,0,x,y)
            right = invoke("operand",kind,swap,1,x,y)
            require(left!=0 and right!=0,"hia.operand")
        steps.append((i,kind,form,dst,swap,left,right))
    if set(ids.values())!=set(birth):
        raise RuntimeError("native definition census failed")
    # Pair every value with every consumer, including the synthetic return.
    terminal = len(steps)+1
    reads = [(s[-2],s[-1]) for s in steps]+[(result,0)]
    for value in birth:
        end = 0
        for pos,(x,y) in enumerate(reads,1):
            end = invoke("last",value,birth[value],end,x,y,pos)
            require(end!=255,"hia.last")
        last[value] = end
    code = bytearray()
    written = [ids[n] for n in args]
    for pos,(i,op,form,dst,swap,left,right) in enumerate(steps,1):
        a = location[left] if left else 16
        for previous in written:
            require(invoke("overlap",location[previous],last[previous],dst,pos,a)==1,"hia.overlap")
        written.append(i)
        if op==1:
            literal = constants[i]
            rec = invoke("const",form,dst,swap,literal,last[i],terminal)
            append(code,rec,"hia.const",literal)
        else:
            b = location[right]
            require(invoke("alu",op,form,a,b)==1,"hia.alu")
            append(code,invoke("rr",1,dst,a),"hia.rr")
            if b==16:
                literal = constants[right]
                append(code,invoke("imm",op,dst,literal,form),"hia.imm",literal)
            else:
                append(code,invoke("rr",op,dst,b),"hia.rr")
    claimed = REGISTERS.get(plan["return_from"],255)
    append(code,invoke("return",location[result],claimed),"hia.return")
    if not (1<=len(code)<=644):
        raise RuntimeError("unexpected code extent")
    census = [{"name":name,"first":birth[i],"last_use":last[i],"location":location[i]}
              for name,i in ids.items()]
    return bytes(code),census
