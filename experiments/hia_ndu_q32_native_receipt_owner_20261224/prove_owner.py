"""Finite material/context/frame extent proofs and genuine native corruption controls."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
import z3
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
g=load("receipt_owner_author",HERE/"generate.py");q=load("receipt_owner_test",HERE/"qualify.py")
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
    n,i,h,j,k,vi,total,u,r=z3.Ints("n i h j k vi total u r")
    d=[n>=1,n<=128,i>=0,i<n,h>=1,h<=512,vi>=0,vi+h<total,total<=8320]
    row=248+272*i;vbase=248+272*n+8*vi;used=248+272*n+8*total+32+40*n+32+16*n
    check("rank-row-bound",d,z3.Or(row+272>248+272*n,row<248))
    check("candidate-event-frame-bound",d+[j>=0,j<h,k>=0,k<=72,k%8==0],z3.Or(248+80*j+k+8>248+80*h,192+88*j+8+k+8>192+88*h))
    check("receipt-value-source",d+[j>=0,j<=h],z3.Or(vbase+8*j<248+272*n,vbase+8*j+8>248+272*n+8*total))
    check("receipt-value-destination",d+[j>=0,j<=h],z3.Or(192+88*h+8*j+8>204+96*h-4,204+96*h+41>49397))
    check("projection-count-zero-extent",d,192+88*h+8*(h+1)+4!=204+96*h)
    check("common-context-region",[k>=0,k<=24,k%8==0],z3.Or(128+k+8>160,64+k+8>96,176+k+8>208))
    units_base=sum(len(g.LITS[x]) for x in (0,5,6));rs=z3.If(r==2,5,z3.If(z3.Or(r==1,r==3),12,11))
    check("units-material-size",[u>=1,u<=128,r>=0,r<=3],z3.Or(units_base+rs+u>256,units_base+rs+u<1))
    check("snapshot-id-size",[u>=1,u<=128],z3.Or(32+u>256,32+u<33))
    check("native-digest-destination",d,z3.Or(32*i+32>32*n,used+96+32*n>113048,(used+96+32*n)%8!=0))
    check("separate-rank-budget",d,108856+163640>q.BUDGET)
    check("separate-receipt-budget",d,108856+96+32*n+41208+32+256+(204+96*h)+(245+96*h)+32+1088>q.BUDGET)
    check("mutated-sequence-outside-first",[j==0,h==1],j+2>h,z3.sat)
    rows=json.loads(a.cases.read_bytes());original=json.loads(a.original.read_bytes())["rows"];by={x["id"]:x for x in original}
    tie=next(x for x in rows if x["id"]=="positive-tie")
    mutations=[
      ("sequence-plus-two","store_word(out, e, i + 1)","store_word(out, e, i + 2)"),
      ("swapped-context-digests","load_word(common, 64 + p)","load_word(common, 32 + p)"),
      ("wrong-id-byte","byte(t, row + 8 + i)","byte(t, row + 9 + i)"),
      ("wrong-event-data","load_word(c, 248 + 80*i + p)","load_word(c, 256 + 80*i + p)"),
      ("inclusive-commit-extent","total > length(out)","total >= length(out)")]
    obs=[];base=g.HELPERS
    wire=bytes.fromhex(tie["wire_hex"]);expected=q.expected(wire,by[tie["id"]]["response"]);init=b"\xa5"*len(expected)
    for name,before,after in mutations:
        q.require(base.count(before)==1,(name,"exact source mutation"))
        g.HELPERS=base.replace(before,after,1);raw,program=g.generate();img=emit_program_machine(program,foreign_buffer_exports=q.MANIFEST)
        lib=out/(name+".so");compile_program_machine(img,program=program,output=lib,kind="shared",linker="ld")
        with _sealed_native_functions(lib.read_bytes(),q.sigs()) as f:
            abi,code,data=q.q.call(f[q.NAMES[tie["profile"]]],wire,init,q.q.own.CAPS[tie["profile"]][3],q.BUDGET)
        q.require(abi==0 and (code,data)!=(len(expected),expected),(name,"actual mutant undetected"))
        obs.append({"id":name,"case":tie["id"],"object_sha256":img.sha256,"core_sha256":program.sha256,"actual_return":code,"expected_return":len(expected),"output_sha256":q.h(data).hex(),"expected_output_sha256":q.h(expected).hex(),"detected":True})
    g.HELPERS=base
    report={"schema":"hepta.hia.experimental.ndu-receipt-owner-lemmas.v1","authority":"DENY_ALL","queries":queries,"actual_native_mutations":obs,"scope":"bounded owner arithmetic, material/frame lengths and actual corruption controls, not whole backend refinement"}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
