"""Bounded owner layout/permutation lemmas and actual native mutation controls."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
import z3
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
g=load("rank_owner_author",HERE/"generate.py");q=load("rank_owner_test",HERE/"qualify.py")
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("cases","original","output"):ap.add_argument("--"+n,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    queries=[]
    def check(name,assumptions,bad,wanted=z3.unsat):
        s=z3.Solver();s.set(timeout=10000);s.add(*assumptions,bad)
        ans=s.check();q.require(ans==wanted,(name,ans));raw=s.to_smt2()
        (out/(name+".smt2")).write_text(raw)
        queries.append({"id":name,"result":str(ans),"query_sha256":hashlib.sha256(raw.encode()).hexdigest()})
    n,i,j,h,used,k=z3.Ints("n i j h used k")
    d=[n>=1,n<=128,i>=0,i<n,h>=1,h<=512,used>=0,used+h+1<=8320]
    row=248+272*i
    check("table-row",d,z3.Or(row<248,row+272>35064))
    check("table-vector",d+[k>=0,k<=h],z3.Or(35064+8*(used+k)<35064,35064+8*(used+k)+8>101624))
    check("candidate-event-word",d+[k>=0,k<h],z3.Or(312+80*k<248,320+80*k+8>248+80*h,248+80*h>41208))
    check("exact-path-memory",d+[k>=0,k<h],z3.Or(16+16*k<16,24+16*k+8>16+16*h,8*(h+1)>4104,16+16*h>8208))
    check("rank-layout",d,z3.Or(32+40*i+40>32+40*n,32+16*i+16>32+16*n,8*i+8>8*n))
    total=248+272*n+8*(used+h+1)+32+40*n+32+16*n
    check("atomic-output-extent",d,z3.Or(total>108856,total<248, total>=2**32))
    check("stage-budget",d,101624+240+41208+16+16*h+8*(h+1)+8*n+32+40*n+32+16*n>q.STAGE)
    # Original raw event representation has two distinct 64-character digest fields.
    events=z3.Int("events")
    check("original-raw-vector-bound",[events>=0,n>=1,n<=128,128*events<=1048576],events+n>8320)
    arr=z3.Array("order",z3.IntSort(),z3.IntSort());swapped=z3.Store(z3.Store(arr,j-1,z3.Select(arr,j)),j,z3.Select(arr,j-1))
    check("adjacent-permutation",[j>=1,j<n,n<=128],z3.Or(z3.Select(swapped,j)!=z3.Select(arr,j-1),z3.Select(swapped,j-1)!=z3.Select(arr,j),z3.And(k!=j,k!=j-1,z3.Select(swapped,k)!=z3.Select(arr,k))))
    left,right=z3.Ints("left right")
    check("strict-adjacent-swap",[right<left],z3.Not(right<=left))
    check("mutated-output-inclusive",[n==128,used+h+1==8320,h==1],total==108856,z3.sat)
    # Actual mutation controls compile complete HIA v9 source; real normal stage calls are retained.
    cases=json.loads(a.cases.read_bytes());orig=json.loads(a.original.read_bytes())["rows"];by={r["id"]:r for r in orig}
    accepted=[c for c in cases if by[c["id"]]["status"]=="returned" and c["expected"]=="accepted" and len(bytes.fromhex(c["wire_hex"]))<14000]
    tie=next(c for c in accepted if c["id"]=="positive-tie")
    risk=next(c for c in accepted if any(x["risk_q32"]!=x["resource_cost_q32"] for x in json.loads(bytes.fromhex(c["wire_hex"]))["candidates"]))
    mutations=[
      ("reverse-sort","if ca < cb:","if ca > cb:",tie),
      ("rank-risk-cost","load_word(t, row + 216))","load_word(t, row + 208))",risk),
      ("wrong-ordinal","store_word(t, row + 248, ordinal)","store_word(t, row + 248, ordinal + 1)",tie),
      ("inclusive-extent","end > length(out)","end >= length(out)",tie),
      ("wrong-path-instant","load_word(c, 312 + 80 * i)","load_word(c, 320 + 80 * i)",tie)]
    observed=[];original_helpers=g.HELPERS
    for label,before,after,c in mutations:
        q.require(original_helpers.count(before)==1,(label,"mutation is not exact"))
        g.HELPERS=original_helpers.replace(before,after,1)
        raw,program=g.generate();img=emit_program_machine(program,foreign_buffer_exports=q.MANIFEST)
        lib=out/(label+".so");compile_program_machine(img,program=program,output=lib,kind="shared",linker="ld")
        wire=bytes.fromhex(c["wire_hex"]);expected=q.expected(wire,by[c["id"]]["response"]);init=b"\xa5"*len(expected)
        with _sealed_native_functions(lib.read_bytes(),q.signatures()) as native:
            abi,code,data=q.call(native[q.NAMES[c["profile"]]],wire,init,q.own.CAPS[c["profile"]][3])
        q.require(abi==0 and (code,data)!=(len(expected),expected),(label,"undetected native mutation"))
        observed.append({"id":label,"case":c["id"],"object_sha256":img.sha256,"core_sha256":program.sha256,"actual_return":code,"expected_return":len(expected),"detected":True,"output_sha256":hashlib.sha256(data).hexdigest(),"expected_output_sha256":hashlib.sha256(expected).hexdigest()})
    g.HELPERS=original_helpers
    report={"schema":"hepta.hia.experimental.ndu-rank-owner-lemmas.v1","authority":"DENY_ALL","queries":queries,"actual_native_mutations":observed,"scope":"finite mathematical bounds and local adjacent-swap/order facts, actual machine mutants; not whole-object refinement proof or full native selfhost"}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
