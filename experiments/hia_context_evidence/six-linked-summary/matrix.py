"""Check the sibling evidence and optionally repeat the five static verification runs."""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import struct
import subprocess
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HEAD = "3a3ccca949ca6e4bf3a42240af62d63968a984bb"
Q,OLD,LINUX,WIN,APPLE,DROID = ("six-qual","six-linux-proof","six-linux-link",
                               "six-windows-link","six-apple-proof","six-android-link")
PINS = {
    Q:"e58c21f868e8eb0c5d6955b649ce45f51bb80fb67cd0cdbc95ff918f96b6c0c8",
    OLD:"5a4da920a9a8f023f4fc33ec6481660153e8d9282cdc371d7c2667807cf16796",
    LINUX:"f5812d561ad8e1c9ae2cd7a9d37b1eab950911bca24e3d8e5af78558bab7668f",
    WIN:"68cbe666dbc3eb44fe3ab17eae157faa9fcec05c7ffe5143c0d83fa41326e2ca",
    APPLE:"94ea3b3565c2b66c0dfa02d2d23fa5590d2f8311281d06bce67408f2337e581c",
    DROID:"5481cbaf38558b5d762de94d26dc520853df9877cfa4d628c24d320c69f90f88",
}
QUALIFY = "a88e72cee1c6e0a32947544a75ea8ff1913f5e101e0dc9415c0101e3c1a2db86"
FLEET = "80f7ad9d5da18b3ed6e9038f2b7e0d70bbd6ee5d888eb3052626e34a62f1930e"
X,A,M,D,I,W,S = ("x86_64-unknown-linux-gnu","aarch64-unknown-linux-gnu","arm64-apple-macos13",
                 "aarch64-linux-android","arm64-apple-ios16","x86_64-pc-windows-msvc",
                 "arm64-apple-ios16-simulator")
TARGETS = (X,A,M,D,I,W,S)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return sha256(data).hexdigest()


def fixed(path,pin):
    need(path.is_file() and not path.is_symlink(),"missing input "+path.name)
    raw = path.read_bytes()
    need(sha(raw)==pin,"digest mismatch "+path.name)
    return raw


def canonical(row):
    return json.dumps(row,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def inputs():
    records = {k:json.loads(fixed(ROOT/k/"observed.json",v)) for k,v in PINS.items()}
    fixed(ROOT/Q/"qualify.py",QUALIFY)
    q = records[Q]
    need(q["hepta"]==HEAD and q["clean_before_and_after"] and q["files_checked"]==4608,
         "qualified source identity")
    archives = {k:q["archives"][k]["sha256"] for k in ("6","7")}
    for key,record in records.items():
        if key==Q:
            continue
        need(all(record[k]==q[k] for k in ("hepta","tree","source_sha256","core_sha256"))
             and record["archives"]==archives and record.get("prior_sha256",record.get("six_qual_sha256"))==PINS[Q],
             "identity chain "+key)
        for file,pin in record.get("checker_sha256",record.get("checkers",{})).items():
            fixed(ROOT/key/file,pin)
        need(record.get("object_execution",record.get("native_execution")) is False
             and record.get("emulation",False) is False,"scope changed "+key)
    payloads = {}
    cases = None
    for count,label in ((6,"six"),(7,"seven")):
        raw = fixed(ROOT/Q/("weighted-"+label+".zip"),archives[str(count)])
        with ZipFile(BytesIO(raw)) as z:
            need(len(set(z.namelist()))==len(z.namelist())==count+3,"ZIP inventory")
            m=json.loads(z.read("manifest.json"))
            source,core=z.read("source.hepta"),z.read("program.core.hepta")
            need(sha(source)==q["source_sha256"]==m["source"]["sha256"] and
                 sha(core)==q["core_sha256"]==m["core_sha256"] and m["export"]=="weighted"
                 and set(m["objects"])==set(TARGETS[:count]),"bundle subject")
            for target,record in m["objects"].items():
                item=q["matrix"][target]
                data=z.read(item["path"])
                need(payloads.setdefault(target,data)==data and sha(data)==record["sha256"]==item["sha256"]
                     and len(data)==record["bytes"]==item["bytes"],"target object "+target)
            expected = m["emulation"]["matched_cases"]
            need(len(expected)==43 and m["emulation"]["calls"]==172
                 and len(m["emulation"]["instruction_images"])==4 and (cases is None or expected==cases),
                 "original emulation corpus")
            cases=expected
    return records,archives,cases


def replay(checkout,lld):
    # Only pinned static verifiers. Do not run the earlier emulation or native workflows.
    for key in (OLD,LINUX,WIN,APPLE,DROID):
        sub=ROOT/key
        script="prove.py" if key==OLD else "verify.py"
        args=[sys.executable,"-I","-B",script,"--checkout",checkout.resolve()]
        if key!=OLD:
            args.extend(("--lld",lld.absolute()))
        data=subprocess.check_output(args,cwd=sub,timeout=420)
        need(sha(data)==PINS[key],"replay mismatch "+key)


def historical(q,cases):
    """Three unique historical contents. Multiplicities come only from the pinned operator summary."""
    root=HERE/"historical"
    previous=json.loads(fixed(root/"fleet.json",FLEET))
    prior=q["historical_five"]
    need(previous["verified_zip_sha256"]==prior["sha256"] and previous["configured_slots"]==7
         and previous["distinct_devices_verified"] is False,"historical scope")
    values=[tuple(r["arguments"]) for r in cases]
    h,m=1<<63,(1<<64)-1
    def oracle(x,g,b,c):
        return (x*g+b-c)&m
    need(all(oracle(*r["arguments"])==r["result"] for r in cases),"43-row oracle")
    values.extend(product((0,1,2,h-1,h,h+1,m-1,m), repeat=4))
    stamp=sha(b"".join(struct.pack("<5Q",*args,oracle(*args)) for args in values))
    need(len(values)==4139 and len(set(values))==4128 and stamp==previous["packed_sha256"],
         "historical corpus digest")
    groups={k:Counter(v) for k,v in previous["canonical_receipts"].items()}
    rows=[]
    for file in ("linux-1.json","linux-3.json","macos-1.json"):
        d=json.loads((root/file).read_bytes())
        arch=d["target"]
        pin=sha(canonical(d))
        count=groups[arch].pop(pin,0)
        item=q["matrix"][arch]
        run=d["execution"]
        need(count>0 and d["native_execution"] is True and d["ok"] is True and
             d["source_sha256"]==q["source_sha256"] and d["core_sha256"]==q["core_sha256"]
             and d["verified_zip_sha256"]==prior["sha256"] and d["object_sha256"]==item["sha256"]
             and d["text_sha256"]==item["text_sha256"] and run["matched"]==4139 and run["distinct"]==4128
             and run["packed_sha256"]==stamp and run["extra_controls"]==[49,35],"historical receipt")
        rows.append(dict(target=arch,content_sha256=pin,slots=count,
                         historical_image_sha256=d.get("shared_sha256",run.get("executable_sha256"))))
    need(not any(groups.values()) and sum(r["slots"] for r in rows)==7,"receipt multiplicities")
    return dict(historical_commit=prior["hepta"],zip_sha256=prior["sha256"],fleet_sha256=FLEET,
                slots_by_target=previous["receipts_by_target"],contents=rows,per_slot_rows=len(values),
                distinct_inputs=len(set(values)),packed_sha256=stamp,
                authenticated=False,distinct_physical_hosts_verified=False,
                same_objects=True,same_final_images=False)


def smt(records, expected_sat):
    hashes=[]
    for item in records:
        need(item["z3"]==item["cvc5"] and item["z3"] in ("sat","unsat"),"solver disagreement")
        need(len(bytes.fromhex(item["smt2_sha256"]))==32,"query digest")
        hashes.append(item["smt2_sha256"])
    sat=sum(item["z3"]=="sat" for item in records)
    need(sat==expected_sat,"unexpected satisfiable count")
    return dict(sat=sat,unsat=len(records)-sat,ordered_hashes_sha256=sha(canonical(hashes)))


def summarize(records,archives,cases):
    q=records[Q]
    prior=historical(q,cases)
    old,linux,win,apple,android=[records[k] for k in (OLD,LINUX,WIN,APPLE,DROID)]
    need(linux["builds_per_target"]==apple["builds_per_target"]==android["builds_per_mode"]
         ==win["independent_builds"]==2,"build count")
    matrix={}
    groups={}
    def group(name, positive, count_sat, controls, other):
        solver_controls=[v for v in controls.values() if type(v) is dict]
        groups[name]=dict(positive=smt(positive,count_sat),
                          negative_sat=smt(solver_controls,len(solver_controls)),
                          negative_checks=len(controls)+other)
    def add(target,key,obj,text,layout,abi,proof,assumptions):
        upstream=q["matrix"][target]
        need(obj==upstream["sha256"] and text==upstream["text_sha256"],"subject mismatch "+target)
        prior_rows=[r for r in prior["contents"] if r["target"]==target]
        need(all(r["historical_image_sha256"] not in [v["sha256"] for v in layout]
                 for r in prior_rows),"old image mistaken for new")
        matrix[target]=dict(object_sha256=obj,object_bytes=upstream["bytes"],text_sha256=text,
                  backend=upstream["backend"],registered=upstream["registered_backend"],
                  bundles=[7] if target==S else [6,7],abi=abi,linked=layout,linked_proof=proof,
                  receipt=key,required_assumptions=assumptions,
                  current_binary_execution=False,older_native_slots=sum(r["slots"] for r in prior_rows))

    for target in (X,A):
        r=linux["targets"][target]
        d=r["linked"]
        older=old["targets"][target]
        need(older["object_sha256"]==r["object_sha256"] and older["resolved_sha256"]==r["prior_resolved_sha256"]
             and d["imports"]==["abort"] and d["dynamic_relocations"]==["abort:JUMP_SLOT"],
             "Linux wrapper identity")
        entries=r["proof"]["entries"]
        pos=[entries["formula"]]+[v for k in ("weighted","hia_probe") for v in entries[k]["obligations"].values()]
        group(target,pos,2,r["proof"]["controls"],len(r["controls"]))
        layout=dict(sha256=d["sha256"],bytes=d["bytes"],exports=d["exports"],
                    calls="local",external="abort@plt",stack_bytes={k:entries[k]["trace"]["active_stack_bytes"]
                    for k in ("weighted","hia_probe")})
        add(target,LINUX,r["object_sha256"],r["object_text_sha256"],[layout],older["abi"],target,
            ["host supplies abort for eager binding","abort call unreachable in modeled paths"])

    p=apple["linked_proof"]
    crossed=apple["controls"]["crossed_inputs"]
    need(len(crossed)==12 and all(v["checker"]=="refused" for v in crossed) and
         sum(v["darwin_lld"]=="accepted_identical_output" for v in crossed)==4,"cross-platform controls")
    group("Apple shared text",[p["formula"]]+[v for k in ("weighted","hia_probe")
          for v in p[k]["obligations"].values()],2,p["controls"],len(crossed)+len(apple["controls"]["structural"]))
    for platform,expected in (("macos",1),("ios",2),("ios-simulator",7)):
        r=apple["targets"][platform]
        need(r["platform"]==expected and r["dynamic_fixups"]==0 and r["sdk_field"]==0
             and r["text_sha256"]==android["layouts"]["local"]["text_sha256"],"Apple platform or code")
        add(r["target"],APPLE,r["object_sha256"],r["object_text_sha256"],
            [dict(sha256=r["dylib_sha256"],bytes=r["dylib_bytes"],exports=r["exports"],
             platform=r["platform"],minimum=r["minimum_os"],calls="local BL",signed=False)],
            "Darwin arm64","Apple shared text",["verify both input platforms before link","no SDK or dyld check"])

    p=android["linked_proof"]
    group(D,[p["formula"]]+[v for mode in ("local","plt") for k in ("weighted","hia_probe")
             for v in p[mode][k]["obligations"].values()],4,p["controls"],len(android["controls"]))
    variants=android["layouts"]
    need(variants["local"]["dynamic_relocations"]==0 and variants["plt"]["dynamic_relocations"]==1
         and variants["plt"]["relocation_symbol"]=="weighted","Android binding")
    add(D,DROID,android["object_sha256"],android["object_text_sha256"],
        [dict(sha256=v["file_sha256"],bytes=v["file_bytes"],exports=v["exports"],calls=k,
              dynamic_relocations=v["dynamic_relocations"]) for k,v in variants.items()],
        "AAPCS64",D,["PLT mode assumes correct eager binding","no NDK, Bionic, JNI or ART check"])

    p=win["linked_proof"]
    pair=win["pair"]
    group(W,list(p["obligations"].values()),1,p["controls"],
          len(win["structural_controls"])+len(pair["linker_controls"]))
    need(pair["client"]["imports"]==["weighted.dll!weighted"] and not pair["provider"]["imports"],
         "PE import")
    add(W,WIN,win["object_sha256"],pair["provider"]["text_sha256"],
        [dict(sha256=pair[k]["file_sha256"],bytes=pair[k]["file_bytes"],role=k,
              exports={pair[k]["export"]:pair[k]["export_rva"]}) for k in ("provider","client")],
        "Microsoft x64",W,["preferred image bases","correct named IAT binding","no Windows loader check"])

    hashes=[item["sha256"] for row in matrix.values() for item in row["linked"]]
    need(set(matrix)==set(TARGETS) and len(set(hashes))==len(hashes)==9,"complete matrix")
    counts=dict(positive_sat=sum(g["positive"]["sat"] for g in groups.values()),
                positive_unsat=sum(g["positive"]["unsat"] for g in groups.values()),
                negative_sat=sum(g["negative_sat"]["sat"] for g in groups.values()),
                negative_all=sum(g["negative_checks"] for g in groups.values()))
    need(list(counts.values())==[11,67,29,116],"scope counts")
    return dict(schema="weighted-linked-matrix.v1",hepta=HEAD,tree=q["tree"],source_sha256=q["source_sha256"],
                core_sha256=q["core_sha256"],archives=archives,records=PINS,targets=matrix,proof_groups=groups,
                proof_counts=counts,linked_file_count=9,targets_per_bundle=[6,7],all_device_execution=False,
                current_images_run=0,network=False,application_delivery=False,installation=False,
                historical_native=prior,original_emulation=dict(rows=43,instruction_images=4,calls=172),
                trusted=["fixed input hashes","Python and toolchain","closed instruction models",
                         "conforming callers and valid mapped memory","Z3 and cvc5 on shared formulas"])


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--replay",action="store_true",help="rerun the five pinned static verifiers")
    ap.add_argument("--checkout",type=Path)
    ap.add_argument("--lld",type=Path)
    args=ap.parse_args()
    if args.replay and not (args.checkout and args.lld):
        ap.error("--replay requires --checkout and --lld")
    state=inputs()
    report=summarize(*state)
    if args.replay:
        replay(args.checkout,args.lld)
        need(report==summarize(*inputs()),"records changed during replay")
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
