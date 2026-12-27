"""Offline v5 sidecar coverage. This client never starts or links an output."""
import concurrent.futures as cf
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


ROOT=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(ROOT))
from tools import hia_plan_text as m
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_machine_plan import VALUE_TYPES
from hepta.hia_core_upgrade import upgrade_core_to_v6
from hepta.hia_program import verify_program


def digest(b):
    return sha256(b).hexdigest()


def visit(name, *, override=None):
    data=(ROOT/name).read_bytes()
    entry=dict(path=name,sha256=digest(data),bytes=len(data),stage='source',status="HOLD")
    try:
        if data.lstrip().startswith(b"{"):
            entry['format']='core'
            program=verify_program(data)
            entry["original_core"]=program.sha256
            if program.structured_bytes is not None:
                # The existing verified primitive result, without nominal origins.
                entry["adapter"]="verified composite primitive projection"
                program=verify_program(program.canonical_bytes)
                assert program.sha256==entry["original_core"]
            elif program.as_dict()["schema"] in {"hepta.hia.program.v1","hepta.hia.program.v3","hepta.hia.program.v5"}:
                entry["adapter"]="upgrade_core_to_v6"
                prior=program.as_dict()
                program,_=upgrade_core_to_v6(program)
                assert {**prior,"schema":"hepta.hia.program.v6"}==program.as_dict()
            source=render_assembly(program).encode()
            if assemble_program(source).canonical_bytes!=program.canonical_bytes:
                raise ValueError("core replay changed")
        else:
            entry['format']=data.split()[0].decode("ascii")
            program=assemble_program(data)
            source=data
        fs=program.as_dict()["functions"]
        blocks=[b for f in fs for b in f["blocks"]]
        entry.update(core=program.sha256,functions=len(fs),blocks=len(blocks),
                     ops=sum(len(b["ops"]) for b in blocks),stage="template")
        export=()
        if not program.scalar_entrypoints:
            export=((fs[0]["name"],1048576),)
        entry["borrowed"]=list(export)
        if override is not None:
            assert export==(("load64le",1048576),)
            entry["first_entry"]=entry["borrowed"]
            export=((override,1048576),)
            entry["borrowed"]=list(export)
        rows=m.template(source,borrowed=export).decode().splitlines()
        # Each block receives one non-overlapping scalar location. No search.
        where={(f["name"],b["id"]):next((p["name"] for p in m.definitions(b)
              if p["type"] in VALUE_TYPES),None) for f in fs for b in f["blocks"]}
        count=0
        for i,line in enumerate(rows):
            if line.startswith("function "):
                fn=line.split()[1]
            elif line.startswith("block "):
                pick=where[fn,line.split()[1]]
            elif line.startswith("place ") and line.split()[1]==pick:
                rows[i]=f"place {pick} rbx"
                count+=1
        if count!=sum(v is not None for v in where.values()):
            raise ValueError("selector coverage")
        plan=("\n".join(rows)+"\n").replace("move_immediate movabs\n","move_immediate mov32_if_exact\n").replace(
             "alu_immediate imm32\n","alu_immediate imm8_if_exact\n").encode("ascii")
        entry.update(plan=digest(plan),registers=count,stage="build")
        obj,receipt=m.build(source,plan)
        info=receipt["mapping"]
        assert program.sha256==info['core_sha256'] and digest(obj)==info['object_sha256']
        assert count==sum(map(len,receipt["machine_plan"]["value_registers"].values()))
        entry.update(stage="done",status="PASS",object=digest(obj),object_bytes=len(obj),
                     text_bytes=info["machine_text_bytes"],text=info["machine_text_sha256"],
                     machine_plan=info["machine_plan_sha256"],nodes=len(info["nodes"]),
                     mapped=sum(r["status"]=="mapped" for r in info["nodes"]),
                     frame_sum=sum(r["planned_frame_bytes"] for r in receipt["frames"].values()))
    except Exception as exc:
        entry.update(reason=type(exc).__name__,detail=str(exc).replace(str(ROOT),"<checkout>")[:125])
    return entry


if __name__=="__main__":
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    paths=subprocess.check_output(["git","-C",str(ROOT),"ls-files","*.hepta"],text=True).splitlines()
    assert len(paths)==405
    paths.sort(key=lambda p:((ROOT/p).stat().st_size,p))
    important=["examples/hia_bootstrap/selfhost.hepta","examples/hia_bootstrap/machine_plan.hepta"]
    paths=important+[p for p in paths if p not in important]
    with cf.ProcessPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(visit,name) for name in paths]
        for job in cf.as_completed(jobs):
            print(json.dumps(job.result(),sort_keys=True),flush=True)
