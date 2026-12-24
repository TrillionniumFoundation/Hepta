"""Finite exact evaluation row/frame/budget bounds and actual native mutation checks."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
import z3
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
g=load("evaluation_owner_author",HERE/"generate.py");q=load("evaluation_owner_test",HERE/"qualify.py")
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("cases","original","output"):ap.add_argument("--"+n,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    queries=[]
    def check(name,assumptions,bad,wanted=z3.unsat):
        s=z3.Solver();s.set(timeout=10000);s.add(*assumptions,bad)
        ans=s.check();q.require(ans==wanted,(name,ans));raw=s.to_smt2();(out/(name+".smt2")).write_text(raw)
        queries.append({"id":name,"result":str(ans),"query_sha256":hashlib.sha256(raw.encode()).hexdigest()})
    n,i,vals,p,idlen,mask,frontier,reasons=z3.Ints("n i vals p idlen mask frontier reasons")
    d=[n>=1,n<=128,i>=0,i<n,vals>=0,vals<=8320]
    rlen=248+272*n+8*vals+32+40*n+32+16*n;prev=rlen+96+32*n
    check("prior-native-prefix",d,z3.Or(rlen>108856,prev>113048,prev%8!=0))
    check("bound-context-region",d+[p>=0,p<=24,p%8==0],z3.Or(rlen+96+32*i+p+8>prev,128+p+8>160,176+p+8>248))
    check("rows-and-metadata",d+[p>=0,p<=136,p%8==0],z3.Or(72+208*i+208>72+208*n,248+272*i+p+8>248+272*n,72+208*i+176+32>72+208*n))
    check("contribution-digest-limits",[idlen>=1,idlen<=128,p>=0,p<=24,p%8==0],z3.Or(216+p+8>248,234+idlen>362))
    check("rank-frame-views",d,z3.Or(248+272*n+8*vals+32+40*n+32+16*n!=rlen,32+40*i+40>32+40*n,32+16*i+16>32+16*n))
    candidate=153+idlen;reject=8+idlen+reasons;part=z3.If(mask==0,candidate,reject)+z3.If(frontier==1,candidate,0)
    check("per-evaluation-record",[idlen>=1,idlen<=128,mask>=0,mask<=7,frontier>=0,frontier<=1,reasons>=0,reasons<=3],z3.Or(part<0,part>562))
    check("complete-frame-upper",d,110+562*n+132>72178)
    check("final-owner-output",d,z3.Or(prev+128+32*n>117272,(prev+128+32*n)%8!=0))
    check("receipt-phase-budget",d,113048+300000>q.BUDGET)
    check("evaluation-phase-budget",d,113048+128+72+208*n+32+40*n+32+16*n+72178+362+248+160+80+46+32*3+1088>q.BUDGET)
    check("profile-v2-frame-layout",[p>=0,p<=24,p%8==0],z3.Or(32+p+8>64,64+8>72,32+p+8>80))
    check("mutated-output-inclusive",d+[n==128,vals==8320],prev+128+32*n==117272,z3.sat)
    rows=json.loads(a.cases.read_bytes());original=json.loads(a.original.read_bytes())["rows"];by={x["id"]:x for x in original}
    tie=next(x for x in rows if x["id"]=="positive-tie")
    mutations=[
      ("request-hash-swapped","load_word(t, ranklen + p)","load_word(t, ranklen + 32 + p)"),
      ("wrong-units-digest","load_word(t, ranklen + 32 + i)","load_word(t, ranklen + 64 + i)"),
      ("wrong-row-v0","load_word(t, row + 264)","load_word(t, row + 216)"),
      ("wrong-eval-frame-size","length = 110","length = 109"),
      ("wrong-v2-disposition","load_word(t,eval_owner_rank_output_pos(t,n))","load_word(t,eval_owner_rank_output_pos(t,n)+8)"),
      ("inclusive-commit","total > length(out)","total >= length(out)")]
    obs=[];base=g.HELPERS
    wire=bytes.fromhex(tie["wire_hex"]);expected=q.expected(wire,by[tie["id"]]["response"]);init=b"\xa5"*len(expected)
    for name,before,after in mutations:
        q.require(base.count(before)==1,(name,"exact source mutation"))
        g.HELPERS=base.replace(before,after,1);raw,program=g.generate();img=emit_program_machine(program,foreign_buffer_exports=q.MANIFEST)
        lib=out/(name+".so");compile_program_machine(img,program=program,output=lib,kind="shared",linker="ld")
        with _sealed_native_functions(lib.read_bytes(),q.sigs()) as f:
            abi,code,data=q.q.q.call(f[q.NAMES[tie["profile"]]],wire,init,q.q.q.own.CAPS[tie["profile"]][3],q.BUDGET)
        q.require(abi==0 and (code,data)!=(len(expected),expected),(name,"actual mutant undetected"))
        obs.append({"id":name,"case":tie["id"],"object_sha256":img.sha256,"core_sha256":program.sha256,"actual_return":code,"expected_return":len(expected),"output_sha256":q.h(data).hex(),"expected_output_sha256":q.h(expected).hex(),"detected":True})
    g.HELPERS=base
    report={"schema":"hepta.hia.experimental.ndu-evaluation-owner-lemmas.v1","authority":"DENY_ALL","queries":queries,"actual_native_mutations":obs,"scope":"finite native owner layout/size/budget proof and actual compiled source corruption controls; not whole backend refinement"}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
