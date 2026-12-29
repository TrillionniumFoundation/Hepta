"""One private partition command with the frozen HIA request, configuration and receipt owners."""
from pathlib import Path
from struct import pack
from types import FunctionType
import json
import re
import sys

HERE=Path(__file__).resolve().parent
E=HERE.parent
CLI=E/"hia_a64_cli"
sys.path[:0]=[str(HERE),str(CLI),str(E/"hia_a64_worker_json")]
from author_worker import programs,ORIGINAL
import cli_seed as cold
from cli_seed import canonical,need,pin
import cli_flow as flow

REQUEST="96a27de1e09405d1893adf46980e473dc369e37350d6cf52035b25f673629bca"
TERMINAL="5ae1e067a6bc2f648c8d4ed0baf32200461f479dab65d485172001f578ab6688"
PART="6043d84a68df495c0bbdcc1fbead863460708230054c4161e2fe0ac247d060a8"
IMAGES=("config","admit","partition","terminal")
SUBJECTS=("worker_config_json","job_terminal_receipt","mcp_request_audit_leases")
LABELS=("alpha","beta","stopped","invalid")
TOOL="fixture_partition"
CATALOG=canonical(dict(schema="hepta.hia.private-test-catalog.v1",tools=[
    dict(name=TOOL,program_sha256=PART,parts=4)]))
EMPTY=pin(b"")


def gate(root):
    from tools import generate_hia_worker_request as owner
    compiled=(root/owner.SOURCE_PATH).read_bytes()
    need(pin(compiled)==REQUEST and owner.render_assembly(owner.document()).encode()==compiled,
         "unmodified checked request source")
    entry="""
def permit(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 16384:
        return 4294967293
    put(w,0,1)
    put(w,8,4300)
"""
    for i,v in enumerate(pin(CATALOG).encode()):
        entry+=f"    store(w,length(w)-{16320-i},{v})\n"
    entry+="    return worker_request(s,o,w)\n"
    fn=owner.document
    def source():
        return entry+owner.source_program()
    generate=FunctionType(fn.__code__,dict(fn.__globals__,source_program=source))
    body=owner.render_assembly(generate()).encode()
    saved=body[body.index(b"fn f1("):]
    restored=re.sub(rb"\bf([0-9]+)\b",lambda m:b"f"+str(int(m[1])-1).encode(),saved)
    need(restored==compiled[compiled.index(b"fn f0("):],"original request functions")
    return body


def json_wire(doc):
    return json.dumps(doc,sort_keys=True,separators=(",",":")).encode()


def envelope(profile,label,payload,catalog=None,tool=TOOL):
    body=dict(schema="hia-agent-worker-request-v1",tool=tool,
              arguments=dict(request_key=label,parts=4,input_sha256=pin(payload),input_bytes=len(payload)),
              catalog_sha256=catalog or pin(CATALOG),profile_sha256=profile)
    canonical_body=json_wire(body)
    return json_wire(dict(body,request_sha256=pin(canonical_body))),canonical_body


def receipt(status):
    data=dict(cancelled=False,exit_code=status,output_complete=True,timed_out=False)
    if status is None:
        data=dict(cancelled=False,effect_outcome="unknown",exit_code=None,output_complete=False,
                  output_durable=False,timed_out=False)
    return json_wire(data)


def schedule(root):
    sys.path.insert(0,str(root))
    from plan import r
    import cli
    from cli_cases import Schedule
    s=Schedule.__new__(Schedule)
    s.images={"stage3":cli.product(cli.source())}
    need(pin(s.images["stage3"][0])==cold.IMAGE,"bootstrap")
    s.rows=[]
    s.saved=set()
    s.role_pin=REQUEST
    for name in ("subjects","raw","expected","products","sources","docs","trials","objects"):
        setattr(s,name,{})
    corpus,_=r.resume.roster(root)
    sources=[programs(root)["native"],gate(root),(E/"hia_native_partition/partition.hepta").read_bytes(),
             corpus["job_terminal_receipt"]]
    need(pin(sources[2])==PART and pin(sources[3])==TERMINAL and pin(corpus["worker_config_json"])==ORIGINAL,
         "unchanged service sources")
    for key,src in zip(IMAGES,sources,strict=True):
        s.build(key,src)
    need(canonical(s.docs["terminal"])==canonical(json.loads((CLI/"subjects.json").read_bytes())
         ["role-job_terminal_receipt"]),"same receipt owner")
    units={key:r.wide.admit(s.subjects[key]) for key in ("admit","config","terminal","partition")}
    def evaluate(key,data):
        rc,output,steps=r.resume.evaluate.evaluate(units[key],data)
        need(rc is not None,"bounded owner return")
        return rc,output
    config=canonical(dict(hia_worker=dict(host="local",artifact_roots=["/fixture"],worker_sha256=s.docs["admit"][-1],
              backend_sha256=s.docs["partition"][-1],catalog_sha256=pin(CATALOG),
              native_helpers_sha256=s.docs["terminal"][-1]),hosts=dict(local=dict(native_jobs=dict(scope="private")))))
    code,metadata=evaluate("config",config)
    need(code==len(metadata)>512 and metadata[:8]==b"HIAWCM01","loaded configuration")
    entries=[]
    tasks={row[0]:row for row in json.loads((CLI/"tasks.json").read_bytes())}
    for k,name in zip(LABELS,SUBJECTS+("invalid",),strict=True):
        data=b"\x04"+(corpus[name] if name!="invalid" else b"x")
        message,body=envelope(pin(config),k,data)
        need(evaluate("admit",message)==(len(body),body),"HIA request digest "+k)
        if name=="invalid":
            rc,result=evaluate("partition",data)
            need(rc>1048576 and not result,"native refusal")
            expected=[rc,0,EMPTY]
        else:
            row=tasks["plan-"+name]
            need(row[2:4]==[len(data),pin(data)] and row[5]==0,"real workload")
            expected=row[6:9]
        entries.append(dict(label=k,name=name,wire=message,accepted=body,input=data,answer=expected))
    for code,state in ((0,5),(75,4),(None,1)):
        need(evaluate("terminal",receipt(code))==(16,b"HIAJTV01"+pack("<Q",state)),"receipt classification")
    return s,config,metadata,entries,evaluate


if __name__=="__main__":
    s,config,metadata,entries,evaluate=schedule(Path(sys.argv[1]).resolve())
    print(pin(config),len(metadata),[e["answer"] for e in entries])
    print(pin(canonical(s.docs)))
