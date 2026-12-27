"""Recompute the 31 child reports from prior evidence without constructing a native image."""
import argparse
import json
from pathlib import Path
import runpy
from struct import unpack_from
from hashlib import sha256
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
DRIVER="a4a97299847a60ce90848e99ae04cefb868b44e0cb58325a2baf9f6286d1575a"


def need(ok,label):
    if not ok:
        raise ValueError(label)


def sha(b):
    return sha256(b).hexdigest()


def context():
    path=HERE/"run.py"
    need(sha(path.read_bytes())==DRIVER,"runner")
    m=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(path)).items() if not k.startswith("_")})
    return m,m.inputs()


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    for key,name in (("source","native-module-source"),("frame","native-module-frame"),
                     ("pair","native-link-pair"),("admit","native-module-admit")):
        p.add_argument("--"+key+"-dir",type=Path,default=HERE.parent/name)
    return p


def replay(args):
    runner,(proj,_,_,trials,identity)=context()
    info=proj.support(args)
    parent=info[3][5]
    rows=trials.cases(args,info)
    oracle=json.loads((HERE/"oracle.json").read_bytes())
    report=json.loads((HERE/"controlled.json").read_bytes())
    original=rows[0][3]
    changed={}
    actual=[]
    chain=sha256()
    counts={}
    for row,r in zip(rows,report["records"],strict=True):
        name,inputs,status,outputs=row
        extra={}
        if name=="body_31":
            extra={s:r[s] for s in ("output_hex","frames_hex")}
            raw,frames=[bytes.fromhex(x) for x in extra.values()]
            p,q=unpack_from("<2Q",raw)
            i,j=unpack_from("<2Q",frames)
            need(len(raw)==16+p+q and q==4096 and len(frames)==16+i+j
                 and raw[16:24]==b"HIALNK01" and raw[16+p:20+p]==b"\x7fELF","alternate framing")
            outputs=[raw+inputs[2][len(raw):],frames+inputs[3][len(frames):]]
            need(list(map(sha,outputs))==oracle[-1]["output_sha256"],"independent changed-body observation")
            olda,oldb=original
            need(oldb.count(b'{"value":30}')==1 and
                 outputs[1]==oldb.replace(b'{"value":30}',b'{"value":31}'),"exact changed module frame")
            need(olda[:16]==raw[:16] and olda[len(raw):]==outputs[0][len(raw):],"alternate link sizes")
            delta=[n for n,(a,b) in enumerate(zip(olda,outputs[0],strict=True)) if a!=b]
            need(len(delta)==2 and 16<=delta[0]<16+p<=delta[1]<len(raw)
                 and all((olda[k],outputs[0][k])==(30,31) for k in delta),"bounded literal change")
            changed=dict(packet_offset=delta[0]-16,image_offset=delta[1]-16-p,from_literal=30,to_literal=31)
        if status:
            need(outputs==inputs[2:],"no publication on rejection")
        stdout=runner.compact(runner.expected_report(identity,parent.RUNNER,status,[*inputs[:2],*outputs]))+b"\n"
        digest=sha(stdout)
        expected=dict(name=name,abi_status=0,core_status=status,input_sha256=list(map(sha,inputs)),
                output_sha256=list(map(sha,outputs)),stdout_sha256=digest,stderr_sha256=sha(b""),returncode=0,**extra)
        need(runner.compact(r)==runner.compact(expected),"observation "+name)
        actual.append(expected)
        chain.update(bytes.fromhex(digest))
        counts[str(status)]=counts.get(str(status),0)+1
    expected=dict(schema="hia.fixed-handoff.v1",checkout=parent.CHECKOUT,inputs_lock=runner.PINS,
           runner_sha256=parent.RUNNER,driver_sha256=DRIVER,artifact_sha256=runner.IMAGE,
           composition=identity,composition_sha256=sha(runner.compact(identity)),records=actual,
           budget=dict(timeout_seconds=5,memory_bytes=256<<20,max_extent=16384),
           host_between_stages=False,monolithic_core_verified=False,release_authority=False,generated_target_invoked=False)
    need((HERE/"controlled.json").read_bytes()==runner.pretty(expected),"canonical report")
    need(len(actual)==31 and counts["0"]==9 and counts["4294967283"]==2 and counts["4294967285"]==1,"inventory")
    return dict(schema="hia.fixed-handoff-replay.v1",observations=31,counts=counts,successes=9,
                rejected_external_outputs_unchanged=22,prior_successes_matched=8,whole_admission_refusals=3,
                changed_body=changed,stdout_digest_chain=chain.hexdigest(),composition=expected["composition_sha256"],
                controlled_sha256=sha(runner.pretty(expected)),controller_image=runner.IMAGE,
                native_image_loaded=False,receipts_authenticated=False)


if __name__=="__main__":
    print(json.dumps(replay(parser().parse_args()),indent=2,sort_keys=True))
