"""Check every entry against the earlier closed two-stage controller."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,need,sha,pretty,compact,cli,setup
import build

CORE="9976d4461ac8bdac24f807a9dbef20498d8de08f8b9f635fdf0bbec8b5388996"
ENTRY="source_pair"
STEPS=10_000_000
HEAP=32<<20


def prepare(args):
    c=setup(args)
    raw,text=build.parts(c)
    need(text==(HERE/"materialize.hepta").read_bytes(),"regeneration")
    verified,meta=build.build(c,raw,text)
    need(pretty(meta)==(HERE/"build.json").read_bytes() and verified.sha256==CORE,"verified program")
    return c,verified


def cases(c,args):
    prior=json.loads((args.hand_dir/"controlled.json").read_bytes())["records"]
    result=[]
    for original,old in zip(c.trials.cases(args,c.info),prior,strict=True):
        name,inputs,status,expected=original
        if expected is None:
            blobs=[bytes.fromhex(old[k]) for k in ("output_hex","frames_hex")]
            expected=[v+b[len(v):] for v,b in zip(blobs,inputs[2:],strict=True)]
        need(old["name"]==name and old["input_sha256"]==list(map(sha,inputs)) and
             old["output_sha256"]==list(map(sha,expected)) and old["core_status"]==status,"old observation")
        result.append((name,inputs,status,expected))
    return result


def run(args):
    c,verified=prepare(args)
    from hepta.hia_program_runtime import _Machine,_Owner,_View,_underlying
    from hepta.hia_program import verify_program,HIAProgramRejected
    class Observed(_Machine):
        def invoke(self,fn,arguments,depth=0):
            if fn["name"]=="admit_f0":
                self.cores.append(bytes(_underlying(arguments[0]).data))
            if fn["name"] in ("authorize_frames","joint_joined","admit_f0","make_frames"):
                self.events.append(fn["name"])
            return super().invoke(fn,arguments,depth)
    previous={r["name"]:r for r in json.loads((args.admit_dir/"vm.json").read_bytes())["records"]}
    records=[]
    for name,inputs,status,expected in cases(c,args):
        vm=Observed(verified,STEPS,HEAP,None,256)
        vm.cores=[]
        vm.events=[]
        owners=tuple(_Owner(-i-1,bytearray(b)) for i,b in enumerate(inputs))
        views=[_View(o,i>=2) for i,o in enumerate(owners)]
        values=vm.invoke(vm.functions[ENTRY],views)
        if args.verbose:
            print(name,values,vm.events,vm.steps,file=sys.stderr,flush=True)
        need(values==[status] and [bytes(o.data) for o in owners]==inputs[:2]+expected,"VM observation "+name)
        ledger=vm.report(ENTRY,"returned",values=values,external_roots=owners)
        need(not vm.owners and not vm.chains and vm.loans_started==vm.loans_ended and
             all(v.active and v.parent is owners[i] and v.mutable is (i>=2) for i,v in enumerate(views)),
             "resource custody")
        extra={}
        if name in previous or name in ("declared_two_actual_one","body_31"):
            original=previous.get(name,previous["launch"])["whole_core"].encode()
            if name=="body_31":
                original=original.replace(b'"value":30',b'"value":31')
            need(vm.cores==[original] and vm.events==["authorize_frames","joint_joined","admit_f0"]+
                 (["make_frames"] if status in (0,3) else []),"entire materialized Core "+name)
            try:
                checked=verify_program(original)
            except HIAProgramRejected as exc:
                need(status in (4294967283,4294967285) and previous[name]["verdict"]["host_code"]==exc.code,
                     "matching refusal")
                extra["refusal"]=exc.code
            else:
                need(status in (0,3),"unexpected materialization")
                extra["formal_core"]=checked.sha256
            extra.update(input_core_sha256=sha(original),input_core_bytes=len(original))
        else:
            need(not vm.cores and vm.events in ([],["authorize_frames","joint_joined"]),"early rejection")
        records.append(dict(name=name,status=status,events=vm.events,steps=vm.steps,resources=ledger["resources"],
                            input_sha256=list(map(sha,inputs)),output_sha256=list(map(sha,expected)),**extra))
    c.parent.checkout(c.h)
    return dict(schema="hia.scalar-unified-vm.v1",program=CORE,records=records,max_steps=STEPS,max_heap=HEAP,
                reference_inventory=__import__("common").HAND,generated_target_invoked=False)


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run(cli().parse_args())))
