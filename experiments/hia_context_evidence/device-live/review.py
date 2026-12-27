"""Verify the four historical, transport-bound statements and make a review-only HIA choice."""
import base64
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.exceptions import InvalidSignature
import itertools
import io
import json
from pathlib import Path
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from receive import KIT,LIN,MAC,CORE,sha,wire
OLD = HERE.parent/"native-device-admit/device_admit.hepta"
TARGETS = {LIN:(1,1,"Linux","x86_64",4096), MAC:(4,7,"Darwin","arm64",16384)}
H = "0785eef9cebb818efdf88cfb31617acaeb839466"


def pinned(path, digest):
    data = path.read_bytes()
    assert sha(data)==digest
    return data


def authentic(d, fingerprint):
    assert set(d)=={"body","signature","public"}
    pub=base64.b64decode(d["public"],validate=True)
    assert sha(pub)==fingerprint
    key=serialization.load_pem_public_key(pub)
    assert isinstance(key,ec.EllipticCurvePublicKey) and key.curve.name=="secp256r1"
    key.verify(base64.b64decode(d["signature"],validate=True),wire(d["body"]),ec.ECDSA(hashes.SHA256()))
    return d["body"]


def validate(offers,records,expected,kit):
    assert set(records)==set(offers["offers"])==set(expected)==set("abcd")
    assert len(set(expected.values()))==4
    assert sha(kit)==KIT
    results={}
    seen=set()
    for peer in "abcd":
        q=authentic(offers["offers"][peer],offers["controller"])
        r=authentic(records[peer],expected[peer])
        assert r["request"]==sha(wire(q)) and r["peer"]==q["peer"]==peer
        assert r["receiver"]==expected[peer] and r["publisher"]==offers["controller"]
        assert q["scope"]=="hia.signed-object-review.v1" and q["sha256"]==KIT
        assert q["until"]-q["issue"]==600 and q["issue"]<=r["observed"]<q["until"]
        assert len(bytes.fromhex(q["nonce"]))==32 and q["nonce"] not in seen
        seen.add(q["nonce"])
        info=r["selection"]
        t=info["target"]
        abi,slot,os,cpu,page=TARGETS[t]
        with zipfile.ZipFile(io.BytesIO(kit)) as z:
            obj=z.read(t+".o")
            assert sha(z.read("program.core.hepta"))==CORE
        assert info==dict(slot=slot,target=t,os=os,arch=cpu,page=page,object=sha(obj),
                          bytes=len(obj),core=CORE,decision="review_only",executed=False,installed=False)
        results[peer]=(slot,page,abi,r["observed"])
    return results


def review(checkout):
    def guard():
        def git(*args):
            return subprocess.check_output(["git","--no-replace-objects","-C",checkout,*args],text=True).strip()
        assert git("rev-parse","HEAD")==H and not git("status","--porcelain")
    guard()
    offers=json.loads(pinned(HERE/"offers.json","8ff9dcefdff5195f8d6d633ee9be15d438f6cd38478d81444c104e6d1572a98a"))
    records=json.loads(pinned(HERE/"receipts.json","d15f4a59994e60c45b007c12c4dbe23b8baae3897981eb9f3c3141d22356edf5"))
    peers={p:r["body"]["receiver"] for p,r in records.items()}
    kit=pinned(HERE.parent/"six-qual/weighted-seven.zip",KIT)
    results=validate(offers,records,peers,kit)
    rejects=[]
    for label in ["other_peer","retag","different_key","package","public_key","offer_time"]:
        o,r,k=json.loads(wire(offers)),json.loads(wire(records)),dict(peers)
        raw=kit
        if label=="other_peer":
            r["a"],r["b"]=r["b"],r["a"]
        if label=="retag":
            r["a"]["body"]["selection"]["target"]=MAC
        if label=="different_key":
            k["a"],k["d"]=k["d"],k["a"]
        if label=="package":
            raw=kit[:-1]
        if label=="public_key":
            o["controller"]="0"*64
        if label=="offer_time":
            o["offers"]["c"]["body"]["until"]+=1
        try:
            validate(o,r,k,raw)
        except (AssertionError,InvalidSignature):
            rejects.append(label)
        else:
            raise AssertionError(label)
    sys.path.insert(0,str(checkout))
    from hepta.hia_agent_assembly import assemble_program, canonicalize_assembly
    from hepta.hia_program import execute_program
    from hepta.hia_program_native import emit_program_machine
    src=(HERE/"pick.hepta").read_bytes()
    route=pinned(OLD,"98865747f0cc4e48e09da39c7d52dd5645652b6c30dbcde7cbf1d790f238d79c")
    assert src[src.index(b"fn route("):src.index(b"fn pick(")]==route[route.index(b"fn route("):route.index(b"fn ticket(")]
    p=assemble_program(src)
    assert p.sha256=="4adb72e7f95c67a07c74e005ff59563b247c1adcce831fc3dad297f0c25b3e7c"
    assert assemble_program(canonicalize_assembly(src)["source"].encode()).sha256==p.sha256
    obj=emit_program_machine(p)
    start,=set(v["body"]["issue"] for v in offers["offers"].values())
    end=start+600
    latest=max(row[-1] for row in results.values())
    checks=[]
    decisions={}
    for target,(abi,slot,_,_,page) in TARGETS.items():
        for a,b in itertools.permutations(results,2):
            for now in (start-1,start,latest-1,latest,end-1,end):
                for allow,other in itertools.product((0,1,2),repeat=2):
                    first,second=results[a],results[b]
                    words=[abi,now,start,end,*first,allow,*second,other]
                    options=[(row[-1],index+1) for index,(row,ready) in enumerate(((first,allow),(second,other)))
                             if row[:3]==(slot,page,abi) and start<=row[-1]<=now<end and ready==1]
                    expected=min(options)[1] if options else 0
                    res=execute_program(p,"pick",words,max_steps=149,max_heap_bytes=0)
                    assert res["status"]=="returned" and res["result"]==expected and res["steps"]==149
                    checks.append([words,expected])
                    if a+b in ("ab","cd") and first[2]==abi and now in (latest,end) and other==1 and allow in (0,1):
                        key=("expired" if now==end else "both" if allow else "withdraw_first")
                        decisions.setdefault(target,{})[key]=[None,a,b][expected]
    assert len(checks)==1296
    assert decisions=={LIN:dict(both="a",withdraw_first="b",expired=None),MAC:dict(both="c",withdraw_first="d",expired=None)}
    guard()
    return dict(head=H,core=p.sha256,plan_sha256=sha(src),object=obj.sha256,text_bytes=len(obj.text_bytes),
                decisions=decisions,review_only=True,negative_controls=rejects,cases=len(checks),
                vm_trace=sha(wire(checks)),elapsed_claim_seconds={k:v[-1]-start for k,v in results.items()},
                discovery="configured_endpoints",endpoint_identity="historical_transport_session",
                public_key_enrollment=False,phone=False,installed=False,executed=False)


if __name__=="__main__":
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("use Python -I -B")
    print(json.dumps(review(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
