"""Two direct unmodified invoke_byte_program observations without private relinking."""
from base64 import b64encode
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,need,sha,pretty,compact,cli
from exercise import prepare,cases,CORE,ENTRY
from restrict import REFERENCE


def expected(image,runner,status,payload):
    return compact(dict(schema="hepta.hia.byte-observation.v1",artifact_sha256=image,
        core_sha256=CORE,runner_sha256=runner,function=ENTRY,abi_status=0,core_status=status,
        arguments=[b64encode(x).decode() for x in payload],complete=True))+b"\n"


def run(args):
    c,verified=prepare(args)
    from hepta.hia_native_byte_runner import invoke_byte_program
    pinned=(HERE/"candidate.json").read_bytes()
    need(sha(pinned)==REFERENCE,"build")
    ref=json.loads(pinned)
    records=[]
    for name,inputs,status,output in cases(c,args):
        if name not in {"launch","signature_mismatch"}:
            continue
        r=invoke_byte_program(verified,ENTRY,inputs,maximum_bytes=16384,timeout_ms=5000,memory_bytes=256<<20)
        need(r["status"]=="returned" and r["execution_started"] and r["returncode"]==0 and
             r["termination_confirmed"] and r["leader_termination_confirmed"] and
             r["runner_source_unchanged"] and r["runner_sha256"]==c.parent.RUNNER and r["core_sha256"]==CORE
             and r["artifact_sha256"]==ref["artifact_sha256"] and r["abi_status"]==0 and
             r["core_status"]==status and r["arguments"]==inputs[:2]+output and
             r["stderr_sha256"]==sha(b"") and all(r["build_receipt"][k]==v for k,v in ref.items() if k!="abi") and
             r["stdout_sha256"]==sha(expected(ref["artifact_sha256"],c.parent.RUNNER,status,inputs[:2]+output)),
             "upper call "+name)
        records.append(dict(name=name,**{k:r[k] for k in ("status","runner_sha256","runner_source_unchanged",
            "termination_confirmed","leader_termination_confirmed","returncode","execution_started","artifact_sha256",
            "core_sha256","abi_status","core_status","stdout_sha256","stderr_sha256")}))
    c.parent.checkout(c.h)
    return dict(records=records,generated_target_invoked=False)


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run(cli().parse_args())))
