"""Verify original service source pins, isolated application execution and full observed streams."""
from copy import deepcopy
from pathlib import Path
from struct import pack
import argparse
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_roles as drive
from run_roles import cold,need,pin,canonical
import verify_cli as cli
import verify_exec as installed

TASKS = "c5d964b9551ba8dc2e9e8a8501b15f128be119e606090c273242e652fd169419"
LINK = "f08a87e7adf875ebdbdc6f31a67dfcc495e90bb000045070f8883a82bcf73969"
PINS = {
    "first": "d28c7fe731790f9bbc24a465f9513ee446c2bfd54fc4b8609f25e189549a5b99",
    "subjects": "4352875af2457920e8d1f636cbac98e2aab6d5b351fe35709861cf98dae1aa57",
    "checks": "9bc9f401c8364a60534e62e7f633150a6e21542dafdf574c6e679c18d416ae61",
    "stable": "5aa44c874a528ea8b28eb03d89cfd394eb5c7f81a34a911f87b0b4b87670bb50",
    "second": "555938e8024bfbcfeb286e55935c597f0e5df2c14cd66b74700d1d74fc6b8deb",
    "trace": "0f5c25cccbbd83b294d4576f0aab704309d2dd87e913a2690433ecc48fd7798a"
}


def stable(doc):
    d = deepcopy(doc)
    del d["device"]["elapsed_ns"],d["device"]["stdout_sha256"]
    del d["suite"]["elapsed_ns"],d["suite"]["stream_sha256"]
    for row in d["generations"]:
        del row["observed"],row["elapsed_ns"]
    for pair in d["samples"]:
        pair[0] = 0
    return pin(canonical(d))


def inventory(rows,subjects,checks,plan):
    previous = cli.load("subjects.json",cli.SUBJECTS)
    prior = cli.load(installed.HERE/"subjects.json",installed.PINS["subjects"])
    required = {k[5:] for k in previous if k.startswith("role-")}
    need(len(required)==62 and set(checks)==required-set(prior) and len(checks)==58 and
         set(subjects)==set(checks)|{"link"} and set(plan["images"])==set(checks),"all remaining owners")
    need(subjects["link"][1]==pin((HERE/"role_link.hepta").read_bytes())==LINK,"exact HIA linker")
    code = {"stage3":272888}
    labels = {label:k for k,items in checks.items() for label in items}
    need(len(labels)==79 and len(rows)==214,"case inventory")
    seen = {}
    for i,row in enumerate(rows):
        label,name,n,digest,cap,status,rc,count,output,plain = row
        need(name in code and label not in seen and 0<=n<=1048576 and 0<=count<=1048576 and
             cap==0 and cli.digest(digest) and cli.digest(output),"new call")
        if label in subjects:
            s = subjects[label]
            need((s[0],s[1],s[5],s[6])==(n,digest,count,output) and name=="stage3" and
                 (label=="link" or s==previous["role-"+label]),"complete original program")
            code[label] = s[3]
        elif label.startswith("run-"):
            role = label[4:]
            need(role in seen and name=="link" and n==subjects[role][5]+1 and
                 count==subjects[role][5] and [count,output]==plan["images"][role],"application packaging")
            code[label] = code[role]
        elif label in labels:
            role = labels[label]
            need(name=="run-"+role,"specific original service")
            sample = checks[role][label]
            need(sample["result"]==[count,output] and len(sample["input"])==2 and
                 0<=sample["input"][0]<=n-40 and cli.digest(sample["input"][1]) and
                 0<sample["steps"]<=300000000 and 0<=sample["rc"]<=0xffffffff and
                 cli.digest(sample["changed_sha256"]),"typed result")
            need(0<sample["changed_lines"]<=sum(sample["written_lines"]),"write footprint")
            if sample["prior"]:
                parent = sample["prior"]
                need(parent in seen and labels[parent]==role and sample["patches"]>0 and
                     label.startswith("resume-"),"on-device continuation")
            cap,work = sample["capacity"]
            need(0<cap<=32<<20 and 0<work<=384<<20 and 0<=sample["patches"]<=4096,"state limits")
            last = [0,0]
            total = 8
            for region,at,size in sample["projection"]:
                need(region in (0,1) and at>=last[region] and at%64==0 and size>0 and
                     at+size<=sample["capacity"][region],"disjoint projection")
                last[region] = at+size
                total += size
            need(last==[cap,work] and total==count and len(sample["projection"])<=4096,"complete windows")
        else:
            need(status==75 and label.startswith(("guard-","refuse-link-")) and output==pin(b"") and
                 not plain and count==0 and rc==0xffffffff,"refusal")
        need((status==75 and not plain) or (status==0 and rc==count and plain==int(name!="link")),
             "plain and audited responses")
        seen[label] = row
    need(set(labels)<=set(seen) and all("start-"+name in checks[name] for name in checks) and
         sum(bool(item["prior"]) for cases in checks.values() for item in cases.values())==13 and
         sum(r[5]==75 for r in rows)==18,"response cardinality")
    need(pin(canonical(rows))==plan["tasks"]==TASKS and pin(canonical(checks))==plan["checks"]==PINS["checks"]
         and pin(canonical(subjects))==plan["subjects"]==PINS["subjects"],"immutable fixtures")
    return code


def validate(d,rows,subjects,checks):
    need(d["schema"]==drive.SCHEMA and "incomplete" not in d and d["sources"]==drive.sources() and
         d["commit"]=="c462f377d6c8da77b61e2f1ede73a70ddd1b59a4","source identities")
    device = d["device"]
    need(device["sources"]==cli.inputs() and device["pin_rechecked"] is True and
         device["cleanup_confirmed"] is True and device["stdout_bytes"]==2948143 and
         cli.digest(device["stdout_sha256"]) and 0<device["elapsed_ns"]<240000000000,"physical text boot")
    need([g["generation"] for g in d["generations"]]==[1,2,3] and all(
         g["product"]==cold.IMAGE and g["before"]==g["after"]==cold.TEXT and
         cli.digest(g["observed"]) and 0<g["elapsed_ns"]<20000000000 for g in d["generations"]),"cold images")
    code = inventory(rows,subjects,checks,d["plan"])
    s = d["suite"]
    need(s["controls"]=={"badseed":91,"badchild":92} and cli.digest(s["stream_sha256"]) and
         s["stream_bytes"]==sum(31+2*code[r[1]]+r[7] for r in rows),"observed extent and gates")
    need(len(d["samples"])==len(rows) and all(type(ns) is int and type(f) is int and
         0<ns<20000000000 and f in (0,1) for ns,f in d["samples"]) and
         sum(x[0] for x in d["samples"])<s["elapsed_ns"]<1200000000000,"complete clocks")
    need(stable(d)==PINS["stable"],"execution identity")


def fresh(a,b):
    need(a["device"]["stdout_sha256"]!=b["device"]["stdout_sha256"] and
         a["suite"]["stream_sha256"]!=b["suite"]["stream_sha256"] and
         sum(x[0]!=y[0] for x,y in zip(a["samples"],b["samples"],strict=True))>180,
         "independent physical executions")


def retained(extra=None):
    rows = cli.load(HERE/"tasks.json",TASKS)
    checks = cli.load(HERE/"checks.json",PINS["checks"])
    subjects = cli.load(HERE/"subjects.json",PINS["subjects"])
    docs = [cli.load(HERE/(k+".json"),PINS[k]) for k in ("first","second")]
    if extra:
        docs.append(cli.load(extra.resolve()))
    for i,d in enumerate(docs):
        validate(d,rows,subjects,checks)
        for other in docs[:i]:
            fresh(other,d)
    trace = cli.load(HERE/"trace.json",PINS["trace"])
    need(trace["schema"]=="hepta.hia.a64-role-exec-trace.v1" and trace["results_sha256"]==PINS["second"]
         and trace["counts"]=={"python":1,"git":60,"adb":docs[1]["host_process_requests"]["adb"]}
         and trace["manifest_keys"]==["adb","device"] and
         trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"] and
         trace["trace_driver_sha256"]==pin((HERE/"trace_roles.py").read_bytes()) and
         all(trace["binaries"][k]==docs[1][k+"_sha256"] for k in ("adb","git")),"traced transfers")
    return rows,subjects,checks,docs


def rebuild(root,rows,subjects,checks,docs):
    sys.path.insert(0,str(root))
    import cli as native
    import cli_flow
    from plan import r
    from role_schedule import Schedule
    from role_reference import ref
    r.inputs(root)
    s = Schedule(root)
    need(rows==s.rows and subjects==s.docs and canonical(checks)==canonical(s.checks) and
         s.subjects["link"]==(HERE/"role_link.hepta").read_bytes(),"Core replay")
    import expected_states
    expected_states.check(s)
    linker = ref.unit(s.subjects["link"])["fn0"]
    for label,key,_,_,_,status,rc,*_ in rows:
        if key=="link":
            out = bytearray(b"\xa5"*1048576)
            got = linker(s.raw[label],out,bytearray(1048576))
            need(got==rc and (status!=0 or out[:got]==s.expected[label]),"independent linker "+label)
    files,_ = cli_flow.recipe(s)
    package = drive.inventory(s,files)
    image,text = s.images["stage3"]
    verify = native.bind(cli_flow.verify,EXPORT=())
    for d in docs:
        need(d["plan"]==package,"complete inputs and package")
        data = cold.HEADER+b"".join(text+pack("<3Q",len(image),g["elapsed_ns"],0)+text+image
                                  for g in d["generations"])+image
        need(cold.parse(data)==(image,d["generations"]) and pin(data)==d["device"]["stdout_sha256"],
             "complete compiler stream")
        raw = cli_flow.rebuild(s,d["samples"],{})
        need(pin(raw)==d["suite"]["stream_sha256"] and verify(s,raw)==(d["samples"],{}),
             "complete application stream")
    print("PASS regenerated all 58 application bodies, packets, memory windows and process streams")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path)
    parser.add_argument("--compare",type=Path)
    args = parser.parse_args()
    records = retained(args.compare)
    if args.root:
        rebuild(args.root.resolve(strict=True),*records)
    print("PASS all 58 remaining original service entry points")
