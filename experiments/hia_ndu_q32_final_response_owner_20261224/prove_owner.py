"""Bounded complete response owner layout and actual selected mutant execution."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
import z3
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
g=load("final_owner_author",HERE/"generate.py");q=load("final_owner_test",HERE/"qualify.py")
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from selection import SelectedArtifact,manifest
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("cases","original","output"):ap.add_argument("--"+n,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
    queries=[]
    def check(name,assumptions,bad,wanted=z3.unsat):
        s=z3.Solver();s.set(timeout=10000);s.add(*assumptions,bad)
        ans=s.check();q.require(ans==wanted,(name,ans));raw=s.to_smt2();(out/(name+".smt2")).write_text(raw)
        queries.append({"id":name,"result":str(ans),"query_sha256":hashlib.sha256(raw.encode()).hexdigest()})
    n,i,vals,vi,h,j,p,used=z3.Ints("n i vals vi h j p used")
    d=[n>=1,n<=128,i>=0,i<n,vals>=0,vals<=8320,vi>=0,h>=1,h<=512,vi+h<vals,used>=0,used+h<vals]
    ranklen=248+272*n+8*vals+32+40*n+32+16*n;receiptlen=ranklen+96+32*n;evallen=receiptlen+128+32*n
    check("private-evaluation-prefix",d,z3.Or(ranklen>108856,receiptlen>113048,evallen>117272))
    check("snapshot-row-region",d,z3.Or(248+296*i+296>248+296*n,248+272*i+272>248+272*n))
    check("snapshot-value-source",d+[j>=0,j<=h],248+272*n+8*(vi+j)+8>248+272*n+8*vals)
    check("snapshot-value-destination",d+[j>=0,j<=h],248+296*n+8*(used+j)+8>248+296*n+8*vals)
    check("provider-material",[p>=0,p<=88,p%8==0],z3.Or(p+8>96,len(g.DOMAIN)+p+8>len(g.DOMAIN)+96))
    check("provider-snapshot-region",[p>=0,p<=24,p%8==0],192+p+8>224)
    check("response-digest-source",d+[p>=0,p<=24,p%8==0],z3.Or(ranklen+96+32*i+p+8>receiptlen,receiptlen+96+p+8>receiptlen+128))
    check("snapshot-capacity",d,248+296*n+8*vals>104696)
    check("evaluation-phase-budget",d,117272+450000>q.BUDGET)
    check("snapshot-phase-budget",d,117272+104696+32+40*n+32+16*n+len(g.DOMAIN)+96+32+1088>q.BUDGET)
    check("bounded-wire-output",d,4096+2048*n+21*vals>q.OUT)
    check("mutated-ordinal-overflow",[n==128,i==n-1],i+1>=n,z3.sat)
    rows=json.loads(a.cases.read_bytes());orig=json.loads(a.original.read_bytes())["rows"];by={r["id"]:r for r in orig}
    tie=next(c for c in rows if c["id"]=="positive-tie");risk=next(c for c in rows if c["id"]=="all-reasons")
    mutations=[
      ("ordinal-plus-one","store_word(s,dst+136,load_word(t,row+248))","store_word(s,dst+136,load_word(t,row+248)+1)",tie),
      ("wrong-value-order","load_word(t,vbase+8*(vi+j))","load_word(t,vbase+8*j)",tie),
      ("wrong-final-v2","load_word(t,receiptlen+96+p)","load_word(t,receiptlen+64+p)",tie),
      ("wrong-risk","load_word(t,row+216)","load_word(t,row+208)",risk),
      ("wrong-recursive-digest","load_word(t,ranklen+96+32*i+p)","load_word(t,row+176+p)",tie)]
    observed=[];base=g.HELPERS
    for label,before,after,c in mutations:
        q.require(base.count(before)==1,(label,"exact source mutation"))
        g.HELPERS=base.replace(before,after,1);raw,program=g.generate();img=emit_program_machine(program,foreign_buffer_exports=q.MANIFEST)
        lib=out/(label+".so");compile_program_machine(img,program=program,output=lib,kind="shared",linker="ld");data=lib.read_bytes()
        m=manifest(raw,program,img,data);selected=SelectedArtifact(m,q.sha(m),raw,img.object_bytes,data)
        wire=bytes.fromhex(c["wire_hex"]);wanted=q.expected(by[c["id"]]["response"],selected.binding);init=b"\xa5"*len(wanted)
        with selected.native() as invoke:abi,code,result=invoke(q.PROFILE_NAMES[c["profile"]],wire,init,q.own.CAPS[c["profile"]][3],q.BUDGET)
        q.require(abi==0 and (code,result)!=(len(wanted),wanted),(label,"actual selected mutation undetected"))
        observed.append({"id":label,"case":c["id"],"object_sha256":img.sha256,"selected_manifest_sha256":selected.manifest_sha256,"actual_return":code,"expected_return":len(wanted),"output_sha256":q.sha(result),"expected_output_sha256":q.sha(wanted),"detected":True})
    g.HELPERS=base
    # Mutate the exact author of the provider tuple material, preserve actual newly
    # emitted mutant identity and compare it with independently correct binding.
    old=g.literal_author
    def corrupt():
        s=old();q.require(s.count("load_word(binding,p)")==1,"exact provider source mutation")
        return s.replace("load_word(binding,p)","load_word(binding,p) ^ 1",1)
    g.literal_author=corrupt;raw,program=g.generate();img=emit_program_machine(program,foreign_buffer_exports=q.MANIFEST);lib=out/"wrong-provider-tuple.so"
    compile_program_machine(img,program=program,output=lib,kind="shared",linker="ld");data=lib.read_bytes()
    m=manifest(raw,program,img,data);selected=SelectedArtifact(m,q.sha(m),raw,img.object_bytes,data)
    wire=bytes.fromhex(tie["wire_hex"]);wanted=q.expected(by[tie["id"]]["response"],selected.binding);init=b"\xa5"*len(wanted)
    with selected.native() as invoke:abi,code,result=invoke(q.PROFILE_NAMES[tie["profile"]],wire,init,q.own.CAPS[tie["profile"]][3],q.BUDGET)
    q.require(abi==0 and code==len(wanted) and result!=wanted,"actual provider tuple mutation undetected")
    observed.append({"id":"wrong-provider-tuple","case":tie["id"],"object_sha256":img.sha256,"selected_manifest_sha256":selected.manifest_sha256,"actual_return":code,"expected_return":len(wanted),"output_sha256":q.sha(result),"expected_output_sha256":q.sha(wanted),"detected":True})
    g.literal_author=old
    report={"schema":"hepta.hia.experimental.ndu-final-response-owner-lemmas.v1","authority":"DENY_ALL","queries":queries,"actual_native_mutations":observed,"scope":"finite exact owner layout and native mutant controls with each actual mutant separately bound; no whole backend refinement"}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
