"""Generate page-membership masks with HIA. Trusted, fixed input only."""
import argparse
import json
from pathlib import Path
from struct import pack
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"hia_overlap")]
import overlap as ov
ENTRY="cover"
STATE=1<<20
EXPORTS=((ENTRY,STATE),)
need=ov.need
sha=ov.digest

def build():
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine
    raw = (HERE / "cover.hepta").read_bytes()
    core = assemble_program(raw)
    need(verify_program(core.canonical_bytes).sha256 == core.sha256, "canonical coverage program")
    obj = emit_program_machine(core, foreign_buffer_exports=EXPORTS)
    need(obj.core_sha256 == obj.input_sha256 == core.sha256 and
         obj.machine_plan_sha256 is None and obj.target == "x86_64-unknown-linux-gnu" and
         obj.foreign_buffer_exports == EXPORTS and obj.exports == (ENTRY,) and
         sha(obj.object_bytes) == obj.sha256, "direct object")
    return core, obj, dict(source=sha(raw), core=core.sha256, object=obj.sha256,
                           object_bytes=len(obj.object_bytes), text_bytes=len(obj.text_bytes))


def vm(core, inputs, fail):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    roots = tuple(_Owner(-1-i, bytearray(data)) for i, data in enumerate(inputs))
    views = [_View(root, i == 2) for i, root in enumerate(roots)]
    machine = _Machine(core, 10_000_000, 16 << 20, fail, 256)
    values = machine.invoke(machine.functions[ENTRY], views)
    report = machine.report(ENTRY, "returned", values, external_roots=roots)
    need(all(v.active and v.parent is roots[i] and v.mutable == (i == 2)
             for i, v in enumerate(views)) and not machine.live_bytes and not machine.chains and
         not machine.owners and machine.loans_started == machine.loans_ended and
         all(roots[i].data == inputs[i] for i in (0, 1)), "VM resource or input change")
    status, = values
    return status, bytes(roots[2].data), report["steps"]


def native(core, obj, inputs, expected):
    # Check the newly linked program's build receipt before the existing
    # public helper starts its isolated child. No supplied binary is loaded.
    from hepta import hia_program_native as backend
    from hepta.hia_native_byte_runner import invoke_byte_program
    original = backend.build_program_machine
    builds = []

    def build_exact(*args, **kw):
        receipt = original(*args, **kw)
        need(not builds and receipt["object_sha256"] == obj.sha256 and
             receipt["core_sha256"] == core.sha256 and receipt["exports"] == [ENTRY] and
             receipt["machine_plan_sha256"] is None, "unexpected native build")
        builds.append(receipt["artifact_sha256"])
        return receipt

    with patch.object(backend, "build_program_machine", build_exact):
        result = invoke_byte_program(core, ENTRY, inputs, maximum_bytes=STATE,
                                     timeout_ms=5000, memory_bytes=256 << 20)
    need(result["status"] == "returned" and result["returncode"] == 0 and
         result["termination_confirmed"] and result["runner_source_unchanged"] and
         result["core_sha256"] == core.sha256 and builds == [result["artifact_sha256"]] and
         result["abi_status"] == 0 and result["arguments"][:2] == list(inputs[:2]),
         "native observation")
    actual = (result["core_status"], result["arguments"][2])
    need(actual == expected, "VM/native disagreement")
    return actual, dict(image=builds[0], runner=result["runner_sha256"])



def words(items):
    return pack("<%dQ"%len(items),*items)


def csr(rows):
    offsets=[0]
    targets=[]
    for row in rows:
        targets+=row
        offsets.append(len(targets))
    return words([len(rows),len(targets),*offsets,*targets])


def input_graph(folder):
    raw,_,compose,_=ov.fixtures(folder)
    doc=compose.snapshot(raw)
    names=[f["name"] for f in doc["functions"]]
    index={v:i for i,v in enumerate(names)}
    need(len(names)==len(index) and names[0]==ov.ENTRY, "entry")
    graph=[[index[t] for _,_,_,t,_ in ov.sites(fn)] for fn in doc["functions"]]
    roots=words([index[name] for name in ov.STAGES])
    table=csr(graph)
    return doc,graph,table,roots


def all_four(core):
    # Every simple directed relation on the two stages plus one extra
    # function, allowing loops. The entry and its two calls are fixed.
    stages=words([1,2])
    counts={"accepted":0,"refused":0,"max_steps":0}
    for mask in range(512):
        edge=[[bool((mask>>(3*i+j))&1) for j in range(3)] for i in range(3)]
        rows=[[1,2]]+[[1+j for j,used in enumerate(line) if used] for line in edge]
        reach=[[i==j or edge[i][j] for j in range(3)] for i in range(3)]
        for k in range(3):
            for i in range(3):
                for j in range(3):
                    reach[i][j] |= reach[i][k] and reach[k][j]
        bad=reach[0][1] or reach[1][0] or not (reach[0][2] or reach[1][2])
        before=b"\xa5"*72
        got,arr,steps=vm(core,(csr(rows),stages,before),None)
        want=before if bad else words([1,*reach[0],1,*reach[1]])+before[64:]
        need(got==(6 if bad else 64) and arr==want,"four functions "+str(mask))
        counts["refused" if bad else "accepted"]+=1
        counts["max_steps"]=max(counts["max_steps"],steps)
    return counts


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta",type=Path,required=True)
    parser.add_argument("--fixtures",type=Path,default=HERE.parent/"hia_context_evidence/native-module-composition")
    parser.add_argument("--native-object-sha256")
    parser.add_argument("--masks",type=Path)
    args=parser.parse_args()
    root=args.hepta.resolve(strict=True)
    _,policy=ov.policy(root)
    doc,graph,table,roots=input_graph(args.fixtures.resolve(strict=True))
    core,obj,identity=build()
    if args.native_object_sha256:
        need(args.native_object_sha256==obj.sha256,"unreviewed coverage object")
    results=[]
    def test(label,data,stages,width,error=0,fail=None,want=None):
        initial=b"\xa5"*width
        inputs=(data,stages,initial)
        code,out,steps=vm(core,inputs,fail)
        if error:
            need(code==error and out==initial, "unexpected refusal or output "+label)
        else:
            need(code==len(want) and out[:code]==want and out[code:]==initial[code:], "result "+label)
        evidence=None
        if args.native_object_sha256 and fail is None:
            (code,out),evidence=native(core,obj,inputs,(code,out))
        results.append(dict(case=label,status=code,steps=steps,output=sha(out),native=evidence))
        return out[:code]

    # The Python traversal only supplies the comparison oracle. The program
    # receives neither the expected masks nor a partition of the graph.
    index,covers=ov.topology(doc)
    oracle=words([int(name in cover) for cover in covers for name in index])
    actual=test("full",table,roots,len(oracle)+24,want=oracle)
    test("allocation",table,roots,len(oracle),4,1)
    test("short",table,roots,len(oracle)-1,3)
    test("truncated",table[:-1],roots,len(oracle),1)
    test("stages",table,roots[8:]+roots[:8],len(oracle),2)
    st=words([1,2])
    def example(name,rows,expected):
        if type(expected) is int:
            test(name,csr(rows),st,16*len(rows),expected)
        else:
            test(name,csr(rows),st,16*len(rows),want=words(expected))
    example("leaves",[[1,2],[],[]],[1,1,0,1,0,1])
    example("overlap",[[1,2],[3,3],[3],[4],[3,4]],[1,1,0,1,1,1,0,1,1,1])
    example("back_to_root",[[1,2],[0],[]],5)
    example("unknown",[[1,2],[3],[]],5)
    example("cross_stage",[[1,2],[2],[]],6)
    example("unreached",[[1,2],[],[],[3]],6)
    example("same_root",[[1,1],[],[]],2)
    test("decreasing",words([3,2,0,2,1,2,1,2]),st,48,5)
    test("range",words([3,2,0,2,3,2,1,2]),st,48,5)
    test("limit",words([1025,2]),st,48,1)
    test("edge_limit",words([3,65537]),st,48,1)
    deep=[[1,2],[3],[]]+[[i+1] for i in range(3,1023)]+[[1023]]
    example("max_nodes",deep,[1,1,0]+[1]*1021+[1,0,1]+[0]*1021)
    example("max_edges",[[1,2],[1]*65534,[]],[1,1,0,1,0,1])
    extra=all_four(core)
    need(ov.policy(root)[1]==policy,"checker changed")
    if args.masks:
        with args.masks.open("xb") as f:
            f.write(actual)
    report=dict(schema="hia.overlap.coverage.v1",source=ov.SOURCE,table=sha(table),roots=sha(roots),
                functions=len(graph),calls=sum(map(len,graph)),policy=policy,program=identity,
                masks=sha(actual),bytes=len(actual),tests=results,native=bool(args.native_object_sha256),
                four_function_vm=extra,input_target_executed=False,whole_program_issued=False)
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
