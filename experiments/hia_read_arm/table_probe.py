"""Differential replay and optional Android build kit for the isolated TBL/TBX profile."""
from argparse import ArgumentParser
from hashlib import sha256
from base64 import b64encode
from pathlib import Path
import json
import re
import struct
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from generate import ANDROID,ROOT,snapshot,source
from images import require,body,digest
from build import fixtures,PIN
import bundle
import pack
from decode import decode


def emit(tmp):
    snapshot(tmp)
    from lower import compile_leaf
    from hepta.hia_agent_assembly import assemble_program
    text,obj,plan=compile_leaf(source(),"table")
    require(body(obj,"hia_table")==text,"object body changed")
    other=(HERE.parent/"hia_read_leaf_length/masked.hepta").read_text().replace('{"value":16}','{"value":15}',1)
    p=assemble_program(other)
    try:
        compile_leaf(p,"table")
    except ValueError:
        pass
    else:
        raise ValueError("accepted different Core")
    return text,obj,plan


def stream(peers,base):
    sys.path.insert(0,str(HERE.parent/"hia_read_leaf_length"))
    from native_trials import tail_controls
    from model import T,trial
    groups={}
    def check(key,records):
        src=sha256()
        dst=sha256()
        for i,(b,n) in enumerate(records):
            src.update(struct.pack("<II",len(b),n)+b)
            dst.update(struct.pack("<I",n))
            for machine in peers:
                require(machine.call(b,i%2)==n,f"mismatch at {key}/{i}")
                if key=="historical":
                    require(machine.call(b,1-i%2)==n,"wrong alignment")
                if i%2048==0:
                    machine.preserved()
        for machine in peers:
            machine.preserved()
        ref=base["groups"][key]
        require(src.hexdigest()==ref["inputs"] and dst.hexdigest()==ref["outputs"]
                and i+1==ref["cases"],"different cohort")
        groups[key]=ref
    cases,_=pack.materialize(ROOT)
    check("historical",cases)
    check("prior",((b,pack.count(b)) for b in (*T.controls(),*trial.lane.cases())))
    check("tail",((b,pack.count(b)) for b in tail_controls()))
    return groups


def cross(machine,repo):
    sys.path.insert(0,str(HERE.parent/"hia_token_transfer"))
    from transfer import runtime_files,RUNTIME
    base=json.loads((HERE/"results/runtime.json").read_bytes())
    require(RUNTIME==base["revision"],"runtime pin")
    src=sha256()
    dst=sha256()
    for i,(_,buf) in enumerate(runtime_files(repo)):
        n=pack.count(buf)
        src.update(struct.pack("<I",len(buf))+buf)
        dst.update(struct.pack("<I",n))
        require(machine.call(buf,True)==n and machine.call(buf,False)==n,"wrong runtime count")
        machine.preserved()
    require(src.hexdigest()==base["input_sha256"] and dst.hexdigest()==base["outputs_sha256"]
            and i+1==base["cohorts"]["all"]["cases"],"different runtime")
    return {"cases":i+1,"input_sha256":src.hexdigest(),"outputs_sha256":dst.hexdigest()}


def compare(text,plan):
    # The two fast paths contain an identical classifier. Inspect decoded
    # operands and the literal bytes actually read from the linked symbol.
    labels=plan["labels"]
    n=labels["literal0"]
    rows=list(decode(text[:n]))
    require(n%16==0 and n+128==len(text),"invalid pool")
    require(rows[labels["trap"]//4:]==["brk #0"]+["nop"]*3,"pool guard")
    init=rows[6:labels["entry"]//4]
    require(init[:3]==["movi v16.16b, #64","movi v17.16b, #32","movi v19.16b, #1"] and len(init)==11,
            "table constants")
    for j,line in enumerate(init[3:]):
        m=re.fullmatch(r"ldr q(\d+), #(\d+)",line)
        require(m and int(m[1])==20+j and 4*(9+j)+int(m[2])==n+16*j,"load position")
    expected=["ldr q0, [x0, x2]","tbl v1.16b, { v20.16b, v21.16b, v22.16b, v23.16b }, v0.16b",
              "eor v0.16b, v0.16b, v16.16b","tbx v1.16b, { v24.16b, v25.16b, v26.16b, v27.16b }, v0.16b",
              "cmtst v2.16b, v1.16b, v16.16b","cmeq v0.16b, v1.16b, v17.16b","cmlt v1.16b, v1.16b, #0",
              "ext v3.16b, v4.16b, v2.16b, #15","and v3.16b, v3.16b, v2.16b","mov v4.16b, v2.16b",
              "orr v2.16b, v0.16b, v3.16b","mvn v2.16b, v2.16b","bic v6.16b, v2.16b, v1.16b"]
    hits=[i for i,s in enumerate(rows) if s==expected[0]]
    require(hits==[labels["paired"]//4,labels["nonempty_tail"]//4+12] and
            all(rows[i:i+len(expected)]==expected for i in hits),"different classifier")
    for i,line in enumerate(rows):
        if re.match(r"(b[ .]|cbn?z )",line):
            target=i*4+int(line.split("#")[-1])
            require(0<=target<=labels["trap"],"branch into pool")
        if i>=labels["entry"]//4:
            require(not re.match(r"^\S+ [vq](1[6-9]|2[0-7])\b",line),"clobbered constant")
    total=0
    # Current unsigned byte and the predecessor state form the complete
    # local state space. Non-ASCII always stops before its count is live.
    for prev in (False,True):
        for x in range(256):
            f=text[n+x] if x<64 else 0
            if (x^64)<64:
                f=text[n+64+(x^64)]
            word=bool(f&64)
            count=not (f==32 or (word and prev))
            stop=count and f<128
            y=x&127
            head=y==95 or 65<=y<=90 or 97<=y<=122
            digit=47<=(y^1)<=57
            ref=bool(head or digit)
            punct=any(y&m==a for m,a in ((58,40),(123,58),(63,61)))
            candidate=not (y in (10,32) or (ref and prev))
            slow=x>=128 or (candidate and not (punct or head))
            require(slow==stop and (slow or (word==ref and count==candidate)),"table disagreement")
            total+=1
    return total


def kit(obj,text,plan,path):
    require(digest((ANDROID/"objects.json").read_bytes())==PIN,"different predecessor")
    fixtures()
    meta=json.loads((ANDROID/"objects.json").read_bytes())
    del meta["objects"]["hia_scalar"]
    meta["objects"]["hia_table"]={"elf":b64encode(obj).decode(),"plan":plan,
        "text_sha256":digest(text),"sha256":digest(obj)}
    data=(json.dumps(meta,sort_keys=True,indent=2)+"\n").encode()
    with zipfile.ZipFile(path,"x") as out:
        for name in bundle.FILES:
            if name=="objects.json":
                raw=data
            else:
                raw=(ANDROID/name).read_bytes()
                if name in ("analyze.py","build.py","images.py","runner.c"):
                    require(b"hia_scalar" in raw,"label not found")
                    raw=raw.replace(b"hia_scalar",b"hia_table")
                if name=="build.py":
                    raw=raw.replace(PIN.encode(),digest(data).encode())
                if name=="README.md":
                    raw=(b"This variant replaces the original hia_scalar entry with hia_table. "
                         b"The original hia_neon remains the numerator of all ratios. "
                         b"Ratios above one against hia_table favor the new table code.\n\n"+raw)
            info=zipfile.ZipInfo("android/"+name)
            info.external_attr=0o100644<<16
            out.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return {"bytes":path.stat().st_size,"sha256":digest(path.read_bytes()),"bundle_sha256":digest(data)}


def main():
    p=ArgumentParser()
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        text,obj,plan=emit(Path(work))
        from emulate import Machine
        machine=Machine(text)
        results={"object":digest(obj),"text":digest(text),"bytes":len(text),
                 "guards":machine.guards(),"lane_transitions":compare(text,plan)}
        changed=bytearray(text)
        changed[plan["labels"]["literal0"]+65]=0
        try:
            compare(bytes(changed),plan)
        except ValueError:
            results["mutation_rejected"]=True
        else:
            raise ValueError("changed literal admitted")
        results["groups"]=stream([machine],json.loads((HERE/"results/verified.json").read_bytes()))
        results["runtime"]=cross(machine,args.runtime)
        results["kit"]=kit(obj,text,plan,args.output)
        print(json.dumps(results,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
