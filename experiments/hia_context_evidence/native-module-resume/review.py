"""Offline record checks, including both stored snapshots. No VM or solver dependency."""
from pathlib import Path
import sys,json,lzma,argparse
from struct import pack,unpack_from
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context import sha,need,HERE,FACTS,PIN

def folder(path,pin):
    d=path.resolve(strict=True)
    raw=(d/"SHA256SUMS").read_bytes()
    need(sha(raw)==pin,"dependency")
    for row in raw.decode().splitlines():
        digest,name=row.split("  ")
        f=d/name
        need(f.resolve()==f and sha(f.read_bytes())==digest,"frozen file")
    return d

def read(name,root=HERE):
    raw=(root/(name+".json")).read_bytes()
    data=json.loads(raw)
    need(raw==(json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+"\n").encode(),"receipt shape")
    return data

def q(buf,at):
    return unpack_from("<Q",buf,at)[0]

def source_check(row):
    import offline,compose,model
    raw,_=offline.load()
    doc=compose.snapshot(raw)
    jobs=sha256()
    answer=sha256()
    size=0
    for i,fn in enumerate(doc["functions"]):
        for j,body in enumerate((fn,compose.witness(fn))):
            data=model.wire(dict(doc,functions=[body]))
            jobs.update(pack("<2Q",i*2+j,len(data))+data)
            answer.update(pack("<Q",i*2+j)+sha256(data).digest())
            size+=16+len(data)
    need(sha(raw)==row["source"] and jobs.hexdigest()==row["service"][0]["payloads"][0]
         and answer.hexdigest()==row["service"][0]["reply"] and size==row["service"][0]["sizes"][0],
         "byte exact HIA hash-service stream and response")
    return dict(bytes=size,jobs=len(doc["functions"])*2,request=jobs.hexdigest(),reply=answer.hexdigest())

def main():
    p=argparse.ArgumentParser()
    for key in ("facts","partition","composition"):
        p.add_argument("--"+key+"-dir",type=Path,default=HERE.parent/("native-module-"+key))
    args=p.parse_args()
    facts=folder(args.facts_dir,FACTS)
    previous=read("general",facts)
    part=folder(args.partition_dir,previous["partition_inventory"])
    comp=folder(args.composition_dir,"1486a560433974bc243c750f90e9b380e776d5bfc27407366bb4b2a46bd2b2dc")
    sys.path.insert(0,str(comp))
    proof=read("symbolic")
    bad=read("challenges")
    program=proof["program"]
    own=(HERE/"resume.hepta").read_bytes()
    text=own+(facts/"facts.hepta").read_bytes().split(b"\n",1)[1]+(part/"partition.hepta").read_bytes().split(b"\n",1)[1]
    need(program==bad["program"] and program["core"]==PIN and program["source"]==sha(text) and
         program["helpers"]==sha(own) and program["exact_reuse"]==30 and program["nodes"]<262144,
         "controller bytes")
    records={}
    for case in ("general","control"):
        trial=read(case)
        row=trial["records"][case]
        prior=read(case,facts)["records"][case]
        need(trial["activation"]==program and trial["previous"]==FACTS and
             trial["checkout"]==previous["checkout"] and row["source"]==prior["source"]
             and all(not trial[k] for k in ("objects_emitted","objects_loaded","objects_executed",
                                             "whole_approval_issued")),"claim scope")
        log=row["ledger"]
        steps=len(prior["segments"])
        need(len(log)==steps+4 and [v[0] for v in log]==list(range(1,steps+5))
             and [v[1] for v in log]==[1]*(steps-2)+[2,3,4,5,6,7]
             and [v[2] for v in log]==[1]*steps+[2,1,3,0]
             and [v[4:7] for v in log[:steps]]==[entry[2:] for entry in prior["segments"]]
             and all(v[4:7]==log[-1][4:7] for v in log[-4:])
             and [v[0] for v in log if v[8]]==[4] and row["delegated"]==4
             and len({r[7] for r in log})==len(log)
             and row["terminal"]==log[-1][7] and max(v[3] for v in log)==row["peak"]<10_000_000
             and sum(v[3] for v in log)==row["steps"],"session progression")
        request,response=row["service"]
        need(request["ordinal"]==steps+1 and request["code"]==2 and request["reply_size"]==prior["definitions"]*80
             and request["payloads"][1]==sha(b"") and response["ordinal"]==steps+3 and response["code"]==3
             and response["payloads"]==row["approved_pages"]==prior["pages"] and response["reply"]==prior["receipt"]
             and row["metadata"]==prior["complete_metadata"] and row["scratch"]==prior["scratch"]
             and row["whole"]==prior["api"],"original formal binding")
        path=HERE/(case+".checkpoint.xz")
        need(path.resolve()==path and 0<path.stat().st_size<=32768,"snapshot")
        dec=lzma.LZMADecompressor(memlimit=32<<20)
        raw=dec.decompress(path.read_bytes(),max_length=262401)
        need(dec.eof and not dec.unused_data and len(raw)==262400 and sha(raw)==log[2][7] and
             raw[128:160].hex()==log[1][7] and raw[160:192].hex()==row["source"] and
             [q(raw,i) for i in range(0,112,8)]==[3544415819513284936,3,1,row["job"],
             1 if case=="general" else 2,*log[2][4:7],131072,0,0,101,1,prior["source_bytes"]]
             and raw[40:64]==raw[256:280] and q(raw,280)==prior["source_bytes"] and q(raw,131328)==0,
             "third HIA checkpoint")
        resumed=read("restored-"+case)
        need(resumed["core"]==PIN and resumed["checkpoint_sha256"]==sha(raw)
             and resumed["result_sha256"]==log[3][7] and resumed["steps"]==log[3][3]
             and resumed["fresh_interpreter"] and not resumed["prior_steps_replayed"]
             and not resumed["objects_executed"],"restored step")
        records[case]=dict(steps=len(log),restored=log[3][7],terminal=row["terminal"],whole=row["whole"]["wire"])
    refused=bad["refusals"]
    need(len(refused)==bad["refusal_count"]==27 and bad["reference_terminal"]==records["control"]["terminal"]
         and bad["both_state_and_anchor_rollback_reproduces_step"] and bad["host_duplicate_install_rejected"]
         and bad["single_digest_failure_deferred"] and not bad["authority_published_for_bad_data"]
         and not bad["object_invoked"] and all(v["code"]>3 for v in refused.values())
         and refused["hash_substitution"]["code"]==60 and refused["changed_last_commitment"]["code"]==64,
         "negative checks")
    need(proof["normal_returns"] and proof["assume_helper_contracts"] and not proof["full_proof"] and
         not proof["object_invoked"] and len(proof["queries"])==4,"scope of local proof")
    for name,check in proof["queries"].items():
        expected="sat" if name.endswith("_changed") else "unsat"
        need((check["core"]==PIN)==(expected=="unsat") and check["z3"]==check["cvc5"]==expected,
             "local query")
    return dict(records=records,general_service=source_check(read("general")["records"]["general"]),
                refusals=len(refused),joint_rollback_blocked=False,vm_rerun=False,solvers_rerun=False,
                research_objects_run=False)

if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))
