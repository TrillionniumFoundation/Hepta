"""Deterministic sidecar for exact x64 plan replay. Layout declarations are checked, never patched."""
from hashlib import sha256
import json, re

SCHEMA="hia.external.u64-register-plan.v1"
TARGET="x86_64-unknown-linux-gnu"
REGS=("rax","rcx","rdx","rsi","rdi","r8","r9","r10","r11")
FORMS=("reg","literal","mov32","mov64","imm8","imm32")
ROLES=("copy","return_copy","ret","mov32","mov64","add","sub","imul",
       "add.imm8","sub.imm8","imul.imm8","add.imm32","sub.imm32","imul.imm32")
HEADER=("hia-plan.v1","target "+TARGET+" sysv-amd64 baseline")
CONTRACT=("requires valid-sysv-call","ensures same-u64-return-as-core","effects no-body-memory",
          "layout ELF64-ET_REL .text file-offset 64 align 16")

def digest(b):
    return sha256(b).hexdigest()

def canonical(plan):
    return json.dumps(plan,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

class Diagnostic(ValueError):
    def __init__(self,code,line,expected):
        self.info=dict(code=code,line=line,expected=expected)
        super().__init__(json.dumps(self.info,sort_keys=True))

def require(cond,code,line,expected):
    if not cond:
        raise Diagnostic(code,line,expected)

def number(s,low,high,line):
    require(re.fullmatch("0|[1-9][0-9]{0,3}",s) and low<=int(s)<=high,
            "E_RANGE",line,[low,high])
    return int(s)

def name(s,line):
    require(re.fullmatch("[A-Za-z_][a-zA-Z_0-9]{0,127}",s),"E_NAME",line,"ASCII identifier")
    return s

def parse(raw,source):
    require(type(raw) is bytes and 0<len(raw)<=32768 and raw.isascii() and raw.endswith(b"\n"),
            "E_TEXT",1,"1..32768 ASCII bytes ending in LF")
    require(type(source) is bytes and 0<len(source)<=32768 and source.startswith(b"hia-asm.v2 "),
            "E_SOURCE",4,"exact hia-asm.v2 bytes")
    try:
        original=source.decode("utf8")
    except UnicodeError:
        raise Diagnostic("E_SOURCE",4,"UTF-8") from None
    lines=raw.decode("ascii").split("\n")[:-1]
    i=0
    def take(word,n):
        nonlocal i
        parts=lines[i].split(" ") if i<len(lines) else []
        i+=1
        require(len(parts)==n and parts[0]==word and all(parts),"E_SYNTAX",i,dict(keyword=word,fields=n-1))
        return parts[1:]
    def exact(wanted):
        nonlocal i
        i+=1
        require(i<=len(lines) and lines[i-1]==wanted,"E_DECLARATION",i,wanted)
    for h in HEADER:
        exact(h)
    fn,=take("function",2)
    name(fn,i)
    exact("source "+digest(source))
    core,=take("core",2)
    require(re.fullmatch("[0-9a-f]{64}",core),"E_CORE",i,"64 lower-case hexadecimal digits")
    for h in CONTRACT:
        exact(h)
    budget,=take("max-text-bytes",2)
    budget=number(budget,1,644,i)
    steps=[]
    values=set()
    while i<len(lines) and lines[i].startswith("step "):
        value,form,dest,order=take("step",5)
        require(len(steps)<64 and name(value,i) not in values,"E_DEFINITION",i,"at most 64 unique values")
        values.add(value)
        require(form in FORMS,"E_FORM",i,FORMS)
        valid=("-",) if form=="literal" else REGS
        require(dest in valid,"E_TARGET",i,valid)
        order_set=("keep",) if form in ("literal","mov32","mov64") else ("keep","swap")
        require(order in order_set,"E_OPERAND_ORDER",i,order_set)
        steps.append(dict(value=value,form=form,target=None if dest=="-" else dest,swap=order=="swap"))
    reg,=take("return",2)
    require(reg in REGS,"E_RETURN",i,REGS)
    layout=[]
    offset=0
    while i<len(lines) and lines[i].startswith("at "):
        start,size,role,origin=take("at",5)
        require(start==str(offset),"E_OFFSET",i,offset)
        size=number(size,1,15,i)
        require(role in ROLES,"E_ROLE",i,ROLES)
        require(origin=="term" or origin.startswith("op") and len(steps)>0 and
                number(origin[2:],0,len(steps)-1,i)>=0,"E_ORIGIN",i,"opN or term")
        layout.append((offset,size,role,origin))
        offset+=size
        require(offset<=budget,"E_BUDGET",i,dict(required=offset,available=budget))
    require(layout and layout[-1][2:]==("ret","term"),"E_LAYOUT",i+1,"ret term")
    exact("end")
    require(i==len(lines),"E_TRAILING",i+1,"EOF")
    plan=dict(schema=SCHEMA,function=fn,core_sha256=core,steps=steps,return_from=reg)
    return dict(source=original,expected_source_sha256=digest(source),target=TARGET,plan=plan),budget,layout

def positions(result):
    offset=0
    for row in result["locations"]:
        a,b=row["text"]
        require(a==offset<b and row["file"]==[64+a,64+b],"E_FILE_MAP",0,[64+a,64+b])
        offset=b
        path=row["source"]["path"]
        m=re.fullmatch(r"/functions/0/blocks/0/(term|ops/([0-9]+))",path)
        require(m,"E_CORE_MAP",0,"one verified entry block")
        yield (a,b-a,row["role"],"op"+m[2] if m[2] is not None else "term")
    require(offset==result["text_bytes"],"E_COVERAGE",0,result["text_bytes"])

def check(raw,source,result):
    args,limit,wanted=parse(raw,source)
    plan=args["plan"]
    require(result["source_sha256"]==args["expected_source_sha256"] and result["target"]==TARGET and
            result["symbol"]==plan["function"] and result["object_format"]=="ELF64 ET_REL",
            "E_RESULT",3,"matching verified source, target, symbol and ELF format")
    require(result["core_sha256"]==plan["core_sha256"],"E_CORE_BINDING",5,result["core_sha256"])
    require(result["plan_sha256"]==digest(canonical(plan)),"E_PLAN_BINDING",11,"same plan")
    proof=result["identity"]
    require(proof["expression_equal"] is True and proof["assumed_call_and_return"] is True and
            proof["decoded_boundaries_equal"] is True and proof["coefficient_bits"]==64 and
            result["differential_text_equal"] is True,"E_POSTCONDITION",7,"matching modular proof")
    require(proof["no_body_memory_operands"] is True,"E_EFFECT",8,"no body memory operands")
    require(result["text_bytes"]<=limit,"E_BUDGET",10,result["text_bytes"])
    actual=list(positions(result))
    for i in range(max(len(actual),len(wanted))):
        expected=actual[i] if i<len(actual) else "end"
        require(i<len(wanted) and wanted[i]==expected,"E_INSTRUCTION",12+len(plan["steps"])+i,expected)
    require(all(result[k] is False for k in ("linked","executed","adopted")),"E_SCOPE",1,"read-only")
    return dict(sidecar=digest(raw),core=result["core_sha256"],object=result["object_sha256"],
                plan=result["plan_sha256"],identity=proof["identity_sha256"],instructions=len(wanted),
                bytes=result["text_bytes"],limit=limit,executed=False)

def render(args,result,limit):
    plan=args["plan"]
    rows=[*HEADER,"function "+plan["function"],"source "+args["expected_source_sha256"],
          "core "+plan["core_sha256"],*CONTRACT,"max-text-bytes "+str(limit)]
    for v in plan["steps"]:
        rows.append(" ".join(("step",v["value"],v["form"],v["target"] or "-","swap" if v["swap"] else "keep")))
    rows.append("return "+plan["return_from"])
    rows.extend("at %d %d %s %s"%p for p in positions(result))
    raw=("\n".join([*rows,"end",""])).encode("ascii")
    require(parse(raw,args["source"].encode())[0]==args,"E_LOSSY",1,"exact argument round trip")
    check(raw,args["source"].encode(),result)
    return raw
