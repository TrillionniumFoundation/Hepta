"""Replay signed, byte-bound mobile object updates. This is a local test, not an installer."""
import argparse
from base64 import b64decode,b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LIB = HERE.parent/"device-delivery"
OWNER = "9628db1b819d5b7c1d2ea5fdb2836c347795802a"
CHECKER = "eee26bdbb00ac9a8c2e55806b9742ecc523e748de19426f86047e8fe333c9e06"
PROVER = "e1c0b154dacd2da801a8caac517a07d7b61de337ad2978b5719b5161c66717cb"
if not (sys.flags.isolated and sys.dont_write_bytecode and __debug__):
    raise RuntimeError("use python3 -I -B")
sys.pycache_prefix = os.devnull
for file,pin in [(LIB/"delivery.py","195194e66a61abd8a9a9fcd6f2f4dfb813b9d7f9735a9d7ea6bf87a9482ed331"),
                 (LIB/"development.py","125b7e5eb80a3418cdd2134b69a48d6257b56de581bdb86144e86176ec505739"),
                 (HERE/"prove.py",PROVER)]:
    if file.is_symlink() or sha256(file.read_bytes()).hexdigest() != pin:
        raise RuntimeError("changed local tool")
sys.path.insert(0,str(LIB))
import delivery as d
import development as dev

NOW = dev.NOW
DEVICES = [
    dict(os="android",cpu="aarch64",abi="arm64-v8a",format="ELF64",bits=64,endian="little",os_major=None),
    dict(os="ios-device",cpu="aarch64",abi="apple-arm64",format="MACHO64",bits=64,endian="little",os_major=16),
]
TARGETS = tuple(d.choose(device) for device in DEVICES)
VALID = dict(caller_precondition_is_satisfiable="sat",
             stack_accesses_within_owned_initialized_frame="unsat",
             integer_callee_state_and_sp_preserved="unsat",
             complete_straight_line_returns_to_restored_lr="unsat",
             full_x0_equals_zero_extended_core_result="unsat")
BAD = dict(VALID,full_x0_equals_zero_extended_core_result="sat")


def unpack(raw,target):
    d.require(len(raw) <= d.MAX_PACKAGE and raw[:24] == struct.pack("<8sQQ",b"HIAREL01",4,0),"header")
    at,files = 24,{}
    for _ in range(4):
        d.require(at+24 <= len(raw),"extent")
        size,mode,count = struct.unpack_from("<QQQ",raw,at)
        at += 24
        d.require(1 <= size <= 127 and mode == 0o400 and at+size+count <= len(raw),"bounds")
        name = raw[at:at+size].decode("ascii")
        at += size
        files[name] = raw[at:at+count]
        at += count
    d.keys(files,"source.hepta","program.core.hepta","release.json",target+".o")
    d.require(d.pack(files) == raw,"inventory")
    return files


def issue(batch):
    """Only for disposable development signatures. Sign all three, including the negative control."""
    d.require(d.sha(d.wire(batch)) == "9a2b8df3f45ca8e7c07912113b5b46492e7f15fa0c1a7df90bda9d05b42c1d13", "development_inputs")
    root,private = dev.keys()
    records = {}
    for t in TARGETS:
        packets,items = {},[]
        for v in (1,2,3):
            raw = b64decode(batch[t][str(v)],validate=True)
            data = unpack(raw,t)
            body = d.claims(t,v,data,raw,NOW-60,NOW+3600)
            signed = dev.sign(private,"release",body)
            packets[str(v)] = d.parse(dev.packet(signed,raw))
            items.append(d.Artifact(v,d.sha(raw),raw))
        old = d.State(2,items[1],items[0],2,NOW)
        grant = dev.sign(private,"rollback",d.permission(t,old,old.previous,NOW,NOW+240))
        records[t] = dict(packets=packets,permit=grant)
    return d.wire(dict(root=d.parse(root),records=records))


def authenticate(trust,t,v,packet,now):
    d.keys(packet,"signed","package")
    body = trust.check(packet["signed"],"release",now)
    d.require(body.get("target") == t and d.number(body.get("version")) == v,"target_or_version")
    raw = b64decode(packet["package"],validate=True)
    d.require(b64encode(raw).decode() == packet["package"] and d.sha(raw) == body["package_sha256"],
              "package_digest")
    data = unpack(raw,t)
    expected = d.claims(t,v,data,raw,body["issued"],body["expires"])
    d.require(d.wire(expected) == d.wire(body),"claims")
    release = dict(schema="weighted-upgrade.v1",hepta=OWNER,target=t,version=v,execute=False,
                   source_sha256=d.sha(data["source.hepta"]),core_sha256=d.sha(data["program.core.hepta"]))
    d.require(d.wire(release) == data["release.json"],"owner")
    return d.Artifact(v,d.sha(raw),raw),data


def proof_gate(t,item,data,proof):
    obj = d.sha(data[t+".o"])
    core = d.sha(data["program.core.hepta"])
    own,ref = proof["own"],proof["reference"]
    d.require(proof["package_sha256"] == item.digest and own["core_sha256"] == core
              and ref["core_sha256"] == d.CORE and own["object_sha256"] == ref["object_sha256"] == obj,
              "proof_subject")
    d.require(own["status"] == "smt_validated_not_executed" and own["outcomes"] == VALID,"own_core")
    d.require(ref["status"] == "smt_validated_not_executed" and ref["outcomes"] == VALID,
              "baseline_equivalence")
    d.require(proof["independent_cvc5"]["result"] == "unsat" and
              proof["independent_cvc5"].get("text_sha256") == proof["text_sha256"] ==
              own["text_sha256"] == ref["text_sha256"],"second_solver")


def select(trust,t,old,expected,action,v,packet,proof,permit=None,now=NOW):
    d.require(type(expected) is tuple and d.wire(old.cursor()) == d.wire(expected)
              and old.last_time <= now,"stale")
    item,files = authenticate(trust,t,v,packet,now)
    proof_gate(t,item,files,proof)
    if action == "activate":
        d.require(permit is None and v > old.highest,"version_floor")
    else:
        d.require(action == "rollback" and permit is not None,"permit_required")
        d.require(item == old.previous and v < old.current.version,"previous")
        claim = trust.check(permit,"rollback",now)
        bound = d.permission(t,old,item,claim["issued"],claim["expires"])
        d.require(d.wire(claim) == d.wire(bound),"permit_binding")
    record = d.selection(old.sequence+1,action,item.digest,old.cursor()[1])
    return d.State(old.sequence+1,item,old.current,max(v,old.highest),now,record)


def replay(args):
    evidence = (HERE/"public.json").read_bytes()
    public = d.parse(evidence)
    d.keys(public,"root","records")
    trust = d.Trust(d.wire(public["root"]),args.root_sha256)
    records = public["records"]
    d.keys(records,*TARGETS)
    proof_input = {t:{} for t in TARGETS}
    for t,row in records.items():
        d.keys(row,"packets","permit")
        d.keys(row["packets"],"1","2","3")
        for key,packet in row["packets"].items():
            item,_ = authenticate(trust,t,int(key),packet,NOW)
            proof_input[t][key] = b64encode(item.raw).decode()
    # Only locally pinned sources and the six authenticated, in-memory data packages
    # reach the separate verifier. No supplied proof receipt or target runs.
    child = subprocess.run([str(args.proof_python.absolute()),"-I","-B",str(HERE/"prove.py"),
                            "--checkout",str(args.checkout.resolve())],
                           input=d.wire(proof_input),stdout=subprocess.PIPE,check=True,timeout=120)
    results = d.parse(child.stdout)
    d.require(results["hepta"] == OWNER and results["checker_sha256"] == CHECKER
              and results["payload_executed"] is False and results["z3"] == "4.15.4"
              and results["cvc5"] == "1.3.1","proof_owner")
    steps,negative = {},{}
    for t,other in (TARGETS,TARGETS[::-1]):
        def reject(label,code,*params,**kwargs):
            try:
                select(trust,t,*params,**kwargs)
            except d.Refused as err:
                assert str(err) == code,(label,err)
                negative[t+" "+label] = code
                return
            raise AssertionError(label)
        row = records[t]
        p1,p2,p3 = [row["packets"][str(i)] for i in (1,2,3)]
        q1,q2,q3 = [results["results"][t][str(i)] for i in (1,2,3)]
        grant = row["permit"]
        for field in ("object_sha256","core_sha256"):
            assert q1["own"][field] != q2["own"][field]
        assert q1["text_sha256"] != q2["text_sha256"]
        assert q3["own"]["outcomes"] == VALID and q3["reference"]["status"] == "refuted"
        assert q3["reference"]["outcomes"] == BAD and q3["independent_cvc5"]["result"] == "sat"
        first = select(trust,t,d.State(),(0,None),"activate",1,p1,q1)
        nxt = (first,first.cursor(),"activate",2)
        reject("other OS","target_or_version",*nxt,records[other]["packets"]["2"],q2)
        reject("changed object","package_digest",*nxt,dict(p2,package=p1["package"]),q2)
        reject("ported proof","proof_subject",*nxt,p2,q1)
        reject("missing independent proof","second_solver",*nxt,p2,dict(q2,independent_cvc5={"result":"unknown"}))
        reject("ported cvc5 proof","second_solver",*nxt,p2,dict(q2,independent_cvc5=q1["independent_cvc5"]))
        reject("changed signature","signature",*nxt,dict(p2,signed=dict(p2["signed"],signature="0"*128)),q2)
        reject("missing stack check","own_core",*nxt,p2,dict(q2,own=dict(q2["own"],outcomes={})))
        updated = select(trust,t,*nxt,p2,q2)
        reject("signed wrong arithmetic","baseline_equivalence",updated,updated.cursor(),"activate",3,p3,q3)
        reject("implicit downgrade","version_floor",updated,updated.cursor(),"activate",1,p1,q1)
        back = (updated,updated.cursor(),"rollback",1,p1,q1)
        reject("missing authorization","permit_required",*back)
        reject("other platform permit","permit_binding",*back,records[other]["permit"])
        reject("stale authorization","rollback_time",*back,grant,now=NOW+240)
        reject("stale release","release_time",*back,grant,now=NOW+3600)
        restored = select(trust,t,*back,grant)
        reject("stale cursor","stale",restored,updated.cursor(),"rollback",1,p1,q1,grant)
        reject("old version rebound","version_floor",restored,restored.cursor(),"activate",2,p2,q2)
        assert restored.current == first.current and restored.highest == 2
        steps[t] = [dict(**s.summary(),action=action,object_sha256=q["own"]["object_sha256"])
                    for s,action,q in [(first,"activate",q1),(updated,"activate",q2),(restored,"rollback",q1)]]
    return dict(schema="hia-weighted-signed-machine-upgrade.v1",root_sha256=args.root_sha256,
                public_sha256=d.sha(evidence),clock_epoch=NOW,sequence=steps,proofs=results,
                negative=negative,negative_count=len(negative),hardware=False,network=False,installed=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkout",type=Path)
    parser.add_argument("--proof-python",type=Path,default=Path(sys.executable))
    parser.add_argument("--root-sha256")
    parser.add_argument("--issue-development-fixture",action="store_true")
    args = parser.parse_args()
    if args.issue_development_fixture:
        sys.stdout.buffer.write(issue(d.parse(sys.stdin.buffer.read(32769))))
    else:
        if not args.root_sha256 or not args.checkout:
            parser.error("--checkout and --root-sha256 required for local replay")
        print(json.dumps(replay(args),indent=2,sort_keys=True))
