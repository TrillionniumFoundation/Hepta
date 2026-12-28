"""Explainable offline selection and a two-call-site x86-64 length dispatch."""
from pathlib import Path
import json
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import HERE,HOLD,run,require

VARIANTS=("entry_sum","entry_sumu","entry_strip","entry_stripu")
BINS=((64,255),(256,511),(512,1023))


def derive():
    raw=(HERE/"selection.json").read_bytes()
    training=json.loads(raw)
    obj=training["objects"]
    rows=training["buckets"]
    require(rows["all"]["sha256"]==json.loads((HOLD/"population.json").read_bytes())["groups"]["original"]["input_sha256"],
            "wrong training cohort")
    options={}
    for name in VARIANTS:
        ratios={}
        for key,group in rows.items():
            pairs=group["raw_thread_ns"]
            require(len(pairs)==22 and all(len(r)==11 and all(type(v) is int and v>0 for v in r.values()) for r in pairs),
                    "unexpected training records")
            ratios[key]=median(r[name]/r["tuned"] for r in pairs)
            require(ratios[key]==group["ratios"][name],"training ratio drift")
        options[name]={"median_time_ratios":ratios,"accepted":ratios["all"]<=0.95 and max(ratios.values())<1,
                       "short_image":obj[name]["raw"]}
    require(sorted((v["lo"],v["hi"]) for k,v in rows.items() if k!="all")==list(BINS),"different length bins")
    candidates=[name for name in options if options[name]["accepted"]]
    require(candidates,"insufficient training benefit")
    chosen=min(candidates,key=lambda name:(options[name]["median_time_ratios"]["all"],name))
    return {"schema":"experiment.hia.read_leaf.length.v1","profile":chosen,
            "source":"masked final pair, angle punctuation, clean SSE2 population reduction",
            "criterion":"At least 5% training savings overall and lower time in each length bin. Minimize the pooled paired median.",
            "training_sha256":run.digest(raw),"options":options,
            "min_bytes":BINS[0][0],"max_bytes":BINS[-1][1],
            "dispatch":"unsigned (n - min_bytes) <= (max_bytes - min_bytes) selects short_tokens",
            "otherwise":"tuned_tokens","long_image":obj["tuned"]["raw"],
            "short_image":obj[chosen]["raw"],"short_plan":obj[chosen]["plan"],"short_core":obj[chosen]["core"]}


def validate(plan):
    require(type(plan) is dict and run.json_bytes(plan)==run.json_bytes(derive()),"unbound length plan")


def route(plan,n):
    require(type(n) is int and 0<=n<1<<64,"expected u64")
    return "short" if plan["min_bytes"]<=n<=plan["max_bytes"] else "tuned"


def dispatch(plan):
    from hepta.hia_machine_x64 import Code
    from hepta.hia_machine_elf import write_elf_object
    validate(plan)
    lo,hi=plan["min_bytes"],plan["max_bytes"]
    c=Code()
    c.push("rbp")
    c.mov_rr("rbp","rsp")
    c.lea("rcx","rsi",-lo)
    c.alu_imm("cmp","rcx",hi-lo)
    c.jcc("a","long")
    c.call("short_tokens")
    c.leave()
    c.ret()
    c.label("long")
    c.call("tuned_tokens")
    c.leave()
    c.ret()
    text,relocs=c.finalize()
    require([s["symbol"] for s in relocs]==["short_tokens","tuned_tokens"],"unknown callee")
    return write_elf_object(text,[dict(name="agent_tokens",offset=0,size=len(text),**{"global":True})],relocs),text


if __name__=="__main__":
    print(json.dumps(derive(),sort_keys=True,indent=2))
