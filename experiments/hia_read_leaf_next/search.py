"""Training only. Time a fixed historical one-eighth sample and retain the rejected choices."""
from pathlib import Path
import sys, os, ctypes, random, time, tempfile, statistics, json
HERE=Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"hia_read_leaf")]
sys.path.append(str(HERE.parents[1]))
import compare as prev
from compare import T,run,agent_plan
from hepta import hia_read_leaf_machine as leaf
from hepta.hia_agent_assembly import assemble_program
from loop import classify

def pilot(label, candidates, repeats=15, root=HERE.parents[1]):
    cpu=max(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{cpu})
    records=list(map(json.loads,(prev.PRIOR/"results/historical.jsonl").read_bytes().splitlines()))[::8]
    samples=[((root/r['path']).read_bytes(),r['tokens']) for r in records]
    tests=samples+[(s,T.oracle(s)[0]) for s in T.controls()]
    results={"label":label, "cpu":cpu, "clock":"thread_time_ns", "files":len(samples),
             "sample_sha256":run.digest(run.pack(samples)), "checks":len(tests), "results":{}}
    with tempfile.TemporaryDirectory(dir=HERE) as root:
        fns=[]
        for key, (src, emit) in candidates.items():
            p=assemble_program(src)
            v=T.old.placement.tuned(p,T.measure.plan)
            plan=agent_plan.plan_for(p,v,leaf)
            obj=Path(root)/(key+".o")
            so=obj.with_suffix(".so")
            image=emit(p,plan=plan,foreign_buffer_exports=(('context_tokens',run.LIMIT),))
            obj.write_bytes(image.object_bytes)
            run.command("ld","-shared","-z","noexecstack","-o",str(so),str(obj))
            f=ctypes.CDLL(so).context_tokens
            f.argtypes=[ctypes.c_char_p,ctypes.c_uint64]
            f.restype=ctypes.c_uint64
            for j,(s,want) in enumerate(tests):
                got=f(s,len(s))
                run.require(got==want, f"candidate {key} failed case {j}, observed {got}, expected {want}")
            try:
                static=classify(obj)
            except (ValueError,IndexError):
                static=None
            result={"source_sha256":run.digest(src.encode()),"object_sha256":image.sha256,
                    "loop":static,"text_bytes":len(image.text_bytes),"raw_ns":[]}
            results["results"][key]=result
            fns.append((f,result))
        expected=sum(t for _,t in samples)
        for i in range(repeats):
            random.Random(i+2337).shuffle(fns)
            for f,result in fns:
                start=time.thread_time_ns()
                total=sum(f(s,len(s)) for s,_ in samples)
                result['raw_ns'].append(time.thread_time_ns()-start)
                run.require(total==expected,"bad timed result")
        for k,v in results["results"].items():
            v["median_ns"]=statistics.median(v["raw_ns"])
            print(k, round(v["median_ns"]/1e6,4), v["text_bytes"], (v["loop"] or {}).get("instructions"))
    return results
