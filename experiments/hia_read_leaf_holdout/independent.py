"""Run each counter alone on tightly packed inputs and separately charge one-shot startup."""
from pathlib import Path
from statistics import median
import time

from corpus import HERE,match,run,require

NAMES = ("tuned","advanced","port_rs","port_cpp","lane_rs","lane_cpp")
SYMS = tuple(("context" if name=="advanced" else name)+"_tokens" for name in NAMES)


def build(tmp,linked):
    # Direct symbols. No objcopy, dormant comparison objects or reused timing loop.
    (tmp/"host.c").write_bytes((HERE/"host.c").read_bytes())
    argv = ["gcc","-std=c11","-Wall","-Wextra","-Werror","-O3","-march=x86-64","-mtune=generic",
            "-no-pie","-Wl,-z,noexecstack","host.c",*(k+".o" for k in NAMES),"-o","host"]
    run.command(*argv,cwd=tmp)
    addresses = {}
    for line in run.command("nm","-S","host",cwd=tmp).decode().splitlines():
        parts = line.split()
        if len(parts)==4 and parts[3] in SYMS:
            addresses[parts[3]]=parts[0]
            require(int(parts[1],16)==linked[parts[3]]["bytes"],"changed entry size")
    require(len(set(addresses.values()))==6,"counter alias")
    return {"command":argv,"linked":addresses, "host_sha256":run.digest((tmp/"host").read_bytes()),
            "objects":{name:run.digest((tmp/(name+".o")).read_bytes()) for name in NAMES}}


def collect(tmp,cpu,stream,repeats):
    data = []
    for pair in range(18):
        for position,offset in enumerate(match.bench.measure.SEED):
            slot=(pair+offset)%6
            for count in ((0,repeats) if pair%2==0 else (repeats,0)):
                started=time.perf_counter_ns()
                line=run.command("./host",str(cpu),str(slot),str(count),cwd=tmp,data=stream)
                total=time.perf_counter_ns()-started
                pid,actual,index,n,k,size,tokens,first,wall,thread=map(int,line.split())
                require(index==slot and k==count,"wrong executable turn")
                data.append({"pair":pair,"position":position,"name":NAMES[index],"pid":pid,
                             "cpu":actual,"passes":k,"items":n,"bytes":size,"tokens":tokens,
                             "first_ns":first,"wall_ns":wall,"thread_ns":thread,"launch_ns":total})
    return data


def summarize(data,cpu,meta,repeats):
    require(len(data)==216 and len({row["pid"] for row in data})==216,"missing host processes")
    paired = []
    for i in range(18):
        pairs={}
        for j,offset in enumerate(match.bench.measure.SEED):
            name = NAMES[(i+offset)%6]
            observations = data[i*12+j*2:i*12+j*2+2]
            for t,row in enumerate(observations):
                require((row["pair"],row["position"],row["name"],row["cpu"])==(i,j,name,cpu)
                        and row["passes"]==(repeats if (i+t)%2 else 0)
                        and row["items"]==meta["unique_files"] and row["bytes"]==meta["unique_bytes"]
                        and row["tokens"]==meta["unique_tokens"]
                        and row["wall_ns"]>0 and row["thread_ns"]>0 and row["first_ns"]>0
                        and row["launch_ns"]>=row["first_ns"]+row["wall_ns"],"bad host result")
            once,warm = sorted(observations,key=lambda r:r["passes"])
            pairs[name]={"startup_inclusive_ns":once["launch_ns"],"first_pass_ns":once["first_ns"],
                         "warm_pass_ns":warm["wall_ns"]/repeats,"warm_thread_ns":warm["thread_ns"]/repeats,
                         "warm_total_process_ns":warm["launch_ns"]}
        paired.append(pairs)
    result={}
    for clock in paired[0]["tuned"]:
        medians={n:median(pair[n][clock] for pair in paired) for n in NAMES}
        ratios={}
        for other in NAMES[1:]:
            values=[pair["tuned"][clock]/pair[other][clock] for pair in paired]
            ratios["tuned_over_"+other]={"paired":values,"median":median(values),
                                         "slower":sum(x>1 for x in values),
                                         "sign_interval":match.bench.interval(values)}
        result[clock]={"medians_ns":medians,"ratios":ratios}
    return result
