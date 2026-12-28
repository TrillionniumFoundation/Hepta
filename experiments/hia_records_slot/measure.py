"""Compare identical HIA workspace source compiled by lanes and scalar slot forwarding."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import shutil
import subprocess


HERE=Path(__file__).resolve().parent
DRIVER="49de383696b07903b3a655983229112330d72a163ecb62223d4f689810e4e644"
RECORDED="0df0b2ee5baafabcd54630c514bbc05b5c77efc28767ace5b69a611e1b91dec1"
RUNNER="f249ba36f54cf62ab1a542ec63ced237c6f7e07b3dc69f88597d362f72e423de"
REGULAR="002ff61567c98aa745cd641c691a2742c23a6f4aab1e7240ebd7a44e4c664377"
LANES=("plan_fused","regular","lanes_short","writer_opt")
SLOTS=("slot_plan","slot_read","slot_pack","slot_write")
ROUTES={
    "lanes":LANES,
    "read":(LANES[0],SLOTS[1],*LANES[2:]),
    "others":(SLOTS[0],LANES[1],*SLOTS[2:]),
    "slots":SLOTS,
    "rust":("plan_rust","reader_rust","rust","writer_rust"),
    "cpp":("plan_cpp","reader_cpp","cpp","writer_cpp"),
}


def sources():
    return {k:sha256((HERE/k).read_bytes()).hexdigest() for k in ("build.py","pool.py","measure.py")}


def load(native):
    if sha256((native/"measure.py").read_bytes()).hexdigest()!=RUNNER:
        raise ValueError("native runner")
    n=runpy.run_path(str(native/"measure.py"))
    n["instance"]=n["bind"](n["instance"],ROUTES=ROUTES)
    return n


def run(native,baseline,compiler,short,**opts):
    n=load(native)
    need,pin,digest=(n[k] for k in ("need","pin","digest"))
    recorded=json.loads(pin(baseline/"fast.json",RECORDED))
    pin(compiler,DRIVER)
    output=opts["output"]
    need(all(p.resolve()==p for p in (native,baseline,compiler,short)) and
         not any(output.is_relative_to(d) for d in (native,baseline,HERE)),"private output")
    extra={}

    def build(root,previous,scan,originals,driver,output,meta,m):
        tools=output/"bin"
        tools.mkdir(mode=0o700)
        for k,r in recorded["images"].items():
            pin(baseline/"bin"/k,r["sha256"])
            shutil.copyfile(baseline/"bin"/k,tools/k)
            (tools/k).chmod(0o500)
        need(meta["driver"]==recorded["driver"] and meta["head"]==recorded["head"],"baseline")
        pin(driver,meta["driver"])
        exp=root/"experiments"
        inputs=(exp/"hia_partition_next/fused.hepta",baseline/"regular.hepta",
                short,exp/"hia_workspace_writer/writer.hepta")
        generated={}
        for label,candidate,path in zip(LANES,SLOTS,inputs,strict=True):
            expected=REGULAR if label=="regular" else meta["sources"][label]
            raw=pin(path,expected)
            name=candidate+".hepta"
            generated[name]=expected
            (output/name).write_bytes(raw)
            for cli,key in ((driver,label),(compiler,candidate)):
                r=subprocess.run([cli],input=raw,cwd=output,capture_output=True,check=True,
                                 env=m["ENV"],timeout=45)
                need(not r.stderr and r.stdout,"compiler response")
                if key==label:
                    need(r.stdout==(tools/key).read_bytes(),"prior command")
                else:
                    (tools/key).write_bytes(r.stdout)
                    (tools/key).chmod(0o500)
                    print(key,len(r.stdout),digest(r.stdout),flush=True)
        images={p.name:m["binary_info"](p) for p in tools.iterdir()}
        need(all(images[k]==r for k,r in recorded["images"].items()),"prior ELF")
        need(len(set(r["sha256"] for r in images.values()))==len(images),"command distinctness")
        return tools,images,generated

    def control(root,tools,images,F,m,comp):
        original=n["control"](root,tools,images,F,m,comp)
        counts=Counter()
        for label,raw,expected in m["REF"]["controls"]():
            m["invoke"](tools/SLOTS[0],raw,expected)
            counts[label]+=1
        trace=sha256()
        for frame,expected in comp["controls"]():
            m["invoke"](tools/SLOTS[2],frame,expected)
            trace.update(sha256(frame).digest()+sha256(expected or b"").digest()+bytes([0 if expected else 2]))
        writers=runpy.run_path(str(root/"experiments/hia_workspace_writer/controls.py"))
        env=writers["invoke"].__globals__
        before=env["WRITER"]
        buf=io.StringIO()
        try:
            env["WRITER"]=images[SLOTS[3]]["sha256"]
            with redirect_stdout(buf):
                writers["check"](tools/SLOTS[3])
        finally:
            env["WRITER"]=before
        info=json.loads(buf.getvalue())
        need(counts==original["planner"] and trace.hexdigest()==original["records"] and
             info==dict(original["writer"]["writer"],writer=images[SLOTS[3]]["sha256"]),"control equivalence")
        extra.update(planner=counts,records=trace.hexdigest(),writer=info)
        return original

    measure=n["bind"](n["run"],ROUTES=ROUTES,instance=n["instance"],sources=sources,build=build,control=control)
    measure(**opts)
    pin(compiler,DRIVER)
    pin(baseline/"fast.json",RECORDED)
    result=json.loads((output/"native.json").read_bytes())
    need(result["inventory"]==recorded["inventory"] and result["controls"]==recorded["controls"],"real frames")
    result.update(schema="hia.workspace.slots.v1",runner=RUNNER,baseline=RECORDED,candidate=DRIVER,
                  additional=extra)
    with (output/"slots.json").open("x") as fp:
        fp.write(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
    print(digest((output/"slots.json").read_bytes()),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("root","native","baseline","compiler","short","flow","originals","compare","driver","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--cpus",type=int,nargs=2,required=True)
    args=vars(p.parse_args())
    run(**args,previous=args["native"],scan=args["baseline"])
