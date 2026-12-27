"""Use a fixed HIA program as the plan checker and ELF writer. Never run its output."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import signal
import subprocess
import sys
from types import ModuleType
import time

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
CONTEXT="01d036a938865fe3dfe889cd916adc8b073a7aaaf570d28f138b5699fdc51c4a"
SOURCE="2a55e85b61b0ca42c2f078807b26822dccb043d306a82ce525d807d9ce93ed85"
CORE="6da116ee379b9bcdf7c5fed48a0ab87b90eb50ff247c9d0e5d21c91bfef0e1d1"
TARGET="x86_64-unknown-linux-gnu"
REGS=["rax","rcx","rdx","rsi","rdi","r8","r9","r10","r11"]
FORMS=["literal","mov32","mov64","reg","imm8","imm32"]
MODEL="hia_plan_profile"
CHECK="hia_plan_check"
LIMIT=500000
def digest(raw):
    return sha256(raw).hexdigest()

path=BASE/"agent-v2-context/context.py"
blob=path.read_bytes()
if path!=path.resolve() or digest(blob)!=CONTEXT:
    raise SystemExit("context source differs")
ctx=ModuleType("context")
ctx.__file__=str(path)
exec(compile(blob,str(path),"exec"),vars(ctx))
p=ctx.p

def load_deps():
    wire=ctx.module(BASE/"native-plan-loop/wire.py","298b528ed2d028a8dde0df06a8010f16bc535938180473a887646bad45dd63af")
    corpus=ctx.module(BASE/"native-object-loop/corpus.py","319303211a2c8ed60684c6e381a4b73aec3d8f42264168021657870c0399b1c2")
    elf=ctx.module(BASE/"native-object-loop/elf_check.py","18f0a059c360e2278f27e4e714a2541f6e31126ed4ddb35e636dd94bfa53fc22")
    ref=ctx.module(BASE/"scalar-general/allocate.py","c0478d5cd23b5d74a4d2efa3f10e6568fc2432bb4d80929a4166b563d94b15d0")
    return wire,corpus,elf,ref

def profile():
    example=json.loads(p.trusted_bytes(BASE/"explicit-native-plan/example/weighted.plan.json",
                     "56026e4775cf628127d0f63469ac80ea67262fe7a79be3360524865bde25e148"))
    return dict(schema="hia.external.u64-register-plan.v1",target=TARGET,abi="SysV AMD64",
        backend_core=CORE,backend_source=SOURCE,controller="object_loop",vm_steps_limit=LIMIT,
        identity_limits=dict(degree=64,terms=256,product_pairs_shared_between_core_and_machine=100000,
                             complete=False,undecided="E_IDENTITY_UNESTABLISHED does not imply inequivalence"),
        limits=dict(functions=1,blocks=1,definitions=64,parameters=[1,6],type="u64",effects=[],
                    operations=["const","int.add.wrap","int.sub.wrap","int.mul.wrap"],
                    swap_allowed=["int.add.wrap","int.mul.wrap"],return_register="rax",
                    inputs=["rdi","rsi","rdx","rcx","r8","r9"],assignable=REGS,forms=FORMS,
                    object_bytes=1424,text_bytes=644,spills=False,imports=False,relocations=False),
        example=dict(name=CHECK,arguments=dict(source=p.example,expected_source_sha256=digest(p.example.encode()),
                     target=TARGET,plan=example)),proof_claimed=False,execution=False)

def run_controller(data,program):
    from hepta import hia_agent_buffers as buffers
    capture={}
    original=buffers.buffer_observation
    def observe(index,typ,raw):
        result=original(index,typ,raw)
        p.a.need(index not in capture,"E_REPEATED_BUFFER","controller")
        capture[index]=bytes(raw)
        return result
    # The official VM reports only hashes. Retain the same observed buffers in this
    # single-request interpreter while leaving its validation and result intact.
    buffers.buffer_observation=observe
    try:
        record=buffers.reference_observation(program,
            {"function":"object_loop","arguments":[{"bytes_hex":raw.hex()} for raw in data]},
            (("object_loop",4800),),steps=LIMIT,heap=0)
    finally:
        buffers.buffer_observation=original
    p.a.need(record["status"]=="returned" and len(record["values"])==1 and
             0<record["ledger"]["steps"]<=LIMIT and set(capture)=={0,1,2} and
             capture[0]==data[0] and capture[1]==bytes(4800) and len(capture[2])==1432 and
             [row["sha256"] for row in record["buffers"]]==[digest(capture[i]) for i in range(3)],
             "E_CONTROLLER","controller")
    out,code=capture[2],record["values"][0]
    if code:
        p.a.need(out==data[2],"E_PARTIAL_OUTPUT","controller")
        reasons={4:"definition or register",5:"operation or swap",6:"use before definition",
                 7:"live register interference",8:"constant form",9:"binary form",
                 10:"immediate range",11:"return register",12:"capacity or internal record"}
        raise p.a.Refused("E_PLAN_REFUSED","controller",controller_code=code,
                          reason=reasons.get(code,"frame, symbol or range"),output_unchanged=True)
    length=int.from_bytes(out[:8],"little")
    p.a.need(64<=length<=1424 and out[8+length:]==data[2][8+length:],"E_EXTENT","controller")
    return out[8:8+length],record["ledger"]["steps"]

def check(args):
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import assemble_program
    source=p.a.source(args["source"])
    p.a.need(digest(source)==args["expected_source_sha256"],"E_SOURCE","binding")
    service=p.a.Service()
    v,mapping=service.admit(source)
    plan=args["plan"]
    p.a.need(v.sha256==plan["core_sha256"],"E_PLAN_CORE","binding")
    wire,corpus,elf,ref=load_deps()
    try:
        symbol=plan["function"].encode("ascii")
        data=corpus.arguments(wire.pack(v,plan),symbol)
    except (ValueError,KeyError,OverflowError,TypeError):
        raise p.a.Refused("E_PLAN_PROFILE","serialization")
    controller=verify_program(assemble_program(p.trusted_bytes(BASE/"native-object-loop/object_loop.hepta",SOURCE)))
    p.a.need(controller.sha256==CORE,"E_CONTROLLER_CORE","binding")
    obj,steps=run_controller(data,controller)
    body,peak=ref.emit(v,plan)
    elf.inspect_elf(obj,symbol,body)
    spans=locations(ref,v,plan,mapping,body)
    identity=ctx.module(HERE/"identity.py","2a14dc66d995e0d8c352c23cc60d7cae643d81a4e7cdc24654136954988894c0")
    try:
        replay=identity.verify(v,body,spans)
    except (ValueError,KeyError):
        raise p.a.Refused("E_IDENTITY_UNESTABLISHED","machine")
    return dict(core_sha256=v.sha256,source_sha256=digest(source),plan_sha256=digest(p.a.wire(plan)),
        target=TARGET,object_format="ELF64 ET_REL",symbol=plan["function"],
        controller_core_sha256=CORE,controller_vm_steps=steps,frame_sha256=digest(data[0]),
        object_sha256=digest(obj),object_bytes=len(obj),text_bytes=len(body),text_sha256=digest(body),
        differential_text_equal=True,peak_live_registers=peak,locations=spans,
        identity=replay,whole_machine_proved=False,linked=False,executed=False,adopted=False)

def locations(ref,v,plan,mapping,body):
    """Replay individual encoding boundaries and compare the full covered byte stream."""
    _,nodes,_,_,loc=ref.graph(v)
    indices={name:i for i,name in enumerate(nodes)}
    spans={r["path"]:r for r in mapping["nodes"]}
    rows=[]
    offset=0
    def emit(raw,role,path,origins=()):
        nonlocal offset
        p.a.need(raw and body[offset:offset+len(raw)]==raw,"E_MAP_BYTES","mapping")
        rows.append(dict(role=role,source=spans[path],additional_sources=[spans[x] for x in origins],
                         text=[offset,offset+len(raw)],file=[64+offset,64+offset+len(raw)],sha256=digest(raw)))
        offset+=len(raw)
    def path(name):
        return "/functions/0/blocks/0/ops/"+str(indices[name])
    for item in plan["steps"]:
        name,dst,form=item["value"],item["target"],item["form"]
        op=nodes[name]
        if op["op"]=="const":
            k=op["attrs"]["value"]
            if form=="literal":
                loc[name]=k
                continue
            emit(ref.load(dst,k,form),form,path(name))
        else:
            x,y=op["args"][::-1] if item["swap"] else op["args"]
            tag=ref.OPS[op["op"]]
            if loc[x]!=dst:
                emit(ref.rr("mov",dst,loc[x]),"copy",path(name))
            if type(loc[y]) is str:
                emit(ref.rr(tag,dst,loc[y]),tag,path(name))
            else:
                emit(ref.immediate(tag,dst,loc[y],form),tag+"."+form,path(name),[path(y)])
        loc[name]=dst
    ret="/functions/0/blocks/0/term"
    if plan["return_from"]!="rax":
        emit(ref.rr("mov","rax",plan["return_from"]),"return_copy",ret)
    emit(bytes([195]),"ret",ret)
    p.a.need(offset==len(body),"E_MAP_COVERAGE","mapping")
    return rows

def choice(values):
    return {"type":"string","enum":values}

name={"type":"string","minLength":1,"maxLength":128}
register=choice(REGS)
step=p.obj(dict(value=name,swap={"type":"boolean"},form=choice(FORMS),
                target={"enum":[None,*REGS]}))
pin={"type":"string","pattern":p.PIN}
plan_schema=p.obj(dict(function=name,schema=choice(["hia.external.u64-register-plan.v1"]),
    core_sha256=pin,return_from=register,steps={"type":"array","items":step,"minItems":0,"maxItems":64}))
schemas={MODEL:p.obj({}),CHECK:p.obj(dict(target=choice([TARGET]),expected_source_sha256=pin,
    source={"type":"string","minLength":1,"maxLength":32768},plan=plan_schema))}
descriptions={MODEL:"Get a bound u64 register plan example and constraints for the experimental HIA ELF writer.",
    CHECK:"Check your complete explicit plan against the exact inline source. Report ELF digests and spans, never run or install the target."}

def match(x,s):
    if "enum" in s:
        return x in s["enum"]
    if s["type"]=="boolean":
        return type(x) is bool
    if s["type"]=="array":
        return type(x) is list and len(x)<=s["maxItems"] and all(match(t,s["items"]) for t in x)
    if s["type"]=="object":
        return type(x) is dict and set(x)==set(s["required"]) and all(
            match(value,s["properties"][key]) for key,value in x.items())
    return p.valid(x,s)

def worker(root):
    try:
        raw=sys.stdin.buffer.read(262145)
        verify=p.setup(root)
        req=p.a.parse_request(raw)
        name,args=req["name"],req["arguments"]
        if set(req)!={"name","arguments"} or not match(args,schemas[name]):
            return 2
        sys.stdout.buffer.write(b"!")
        sys.stdout.buffer.flush()
        scanning=[False]
        sys.addaudithook(lambda event,data: None if scanning[0] else p.audit(event,data))
        try:
            value=profile() if name==MODEL else check(args)
            output=p.a.envelope(True,result=value)
        except p.a.Refused as exc:
            output=p.a.envelope(False,diagnostic=exc.record)
        except Exception:
            output=p.refuse("E_CHECK_FAILED","validation")
        scanning[0]=True
        verify()
        if len(p.a.wire(output))>p.RESULT_LIMIT:
            output=p.refuse("E_RESPONSE_SIZE","response")
        sys.stdout.buffer.write(p.a.wire(output))
        return 0
    except Exception:
        return 2

class PlanJob(p.Job):
    def __init__(self,root,raw,token):
        self.pending,self.token=memoryview(raw),token
        self.received=bytearray()
        self.deadline=time.monotonic()+p.DEADLINE
        self.p=subprocess.Popen([sys.executable,"-I","-S","-B",str(HERE/"plan.py"),
            "--worker","--checkout",str(root)],env=p.ENV,stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=0,start_new_session=True)

class Server(ctx.ContextServer):
    def send(self,**data):
        result=data.get("result",{})
        if "tools" in result:
            result["tools"].extend([{"name":k,"description":descriptions[k],"inputSchema":s,
                **({"outputSchema":p.outputs()} if self.modern else {}),
                "annotations":{"readOnlyHint":True,"destructiveHint":False,
                  "idempotentHint":True,"openWorldHint":False}} for k,s in schemas.items()])
        if "serverInfo" in result:
            result["serverInfo"]["name"]="hepta-plan-study"
            result["instructions"]+=" Use hia_plan_profile then hia_plan_check for the external ELF experiment. Only the fixed checker runs in the Core VM."
            result["instructions"]+=" See hia_context_contracts for wrap-u64 and the separate standard plan contract."
            return p.Server.send(self,**data)
        return super().send(**data)

    def message(self,req):
        params=req.get("params") if type(req) is dict else None
        if (self.phase!="ready" or type(params) is not dict or req.get("method")!="tools/call"
                or type(params.get("name")) is not str or params["name"] not in schemas
                or req.get("jsonrpc")!="2.0" or set(req)!={"jsonrpc","id","method","params"}
                or not p.identifier(req["id"]) or req["id"] in self.active
                or type(params.get("_meta",{})) is not dict):
            return super().message(req)
        key,args,ident=params["name"],params.get("arguments",{}),req["id"]
        token=params.get("_meta",{}).get("progressToken")
        if (set(params)-{"name","arguments","_meta"} or token is not None and not p.identifier(token)
                or not match(args,schemas[key])):
            return self.error(ident,-32602,"Arguments do not match inputSchema")
        if len(self.active)>=p.MAX_ACTIVE:
            return self.error(ident,-32001,"Two preview workers already active")
        raw=p.a.wire({"name":key,"arguments":args})
        if len(raw)>p.a.REQUEST_LIMIT:
            return self.answer(ident,p.refuse("E_REQUEST_SIZE"))
        try:
            self.active[ident]=PlanJob(self.root,raw,token)
        except OSError:
            self.answer(ident,p.refuse("E_WORKER","isolation"))

def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--checkout",type=Path,required=True)
    parser.add_argument("--worker",action="store_true",help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.worker:
        return worker(args.checkout)
    p.setup(args.checkout)
    p.trusted_bytes(BASE/"syntax-trial/trial.py",ctx.TRIAL)
    p.trusted_bytes(BASE/"native-object-loop/object_loop.hepta",SOURCE)
    load_deps()
    signal.signal(signal.SIGTERM,signal.default_int_handler)
    try:
        Server(args.checkout).run()
    except (KeyboardInterrupt,BrokenPipeError):
        return 1
    return 0

if __name__=="__main__":
    raise SystemExit(main())
