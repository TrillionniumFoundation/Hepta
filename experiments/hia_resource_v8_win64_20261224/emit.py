"""Exact original v8 resource direct Win64 COFF, separate selected scalar owner."""
import argparse,hashlib,json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta.hia_program_native import _implementation_hash,MAX_FRAME_BYTES,MAX_TEXT_BYTES,SUPPORTED_OPCODES
from experiments.hia_win64_ndu_word_object_20261224.emit import Producer,Function
from experiments.hia_win64_ndu_word_object_20261224.coff import write_coff,need
from hepta.hia_windows_x64_scalar import emit_windows_x64_scalar_object,WindowsX64ScalarRejected
from experiments.hia_win64_ndu_word_object_20261224.emit import emit as old_ndu
SOURCE="c66b6bb83bdfe6dea50c5e7499e0f7eb437aa56a84b80367ac0e070f6e721143"
CORE="18171a88b3f6bcb8c2855d76a17335f1e94bfdd5d83f842deb26dc3789ec9e02"
DESCRIPTOR="985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8"
PUBLIC=("source_plan_byte_length","source_plan_word_count","source_plan_word")
TARGET="x86_64-pc-windows-msvc"
sha=lambda b:hashlib.sha256(b).hexdigest()

class ScalarProducer(Producer):
    def wrapper(self,name):
        c=self.c;local=16;begin,frame,prolog=self.prologue(local)
        # No caller stack arguments: only source_plan_word consumes full RCX.
        if name==PUBLIC[2]:
            c.mov_rr("rax","rcx");c.store("rbp",-16,"rax")
        c.lea("rdi","rbp",-16);c.lea("rsi","rbp",-8)
        c.call(self.function_symbol(name));c.load("rax","rbp",-8)
        self.epilogue(frame);self.finish(name,begin,frame,prolog,True)

def emit(source,descriptor,*,target=TARGET):
    need(__debug__ and type(target) is str and target==TARGET and type(source) is bytes and sha(source)==SOURCE and type(descriptor) is bytes and len(descriptor)==8559 and sha(descriptor)==DESCRIPTOR,"exact selected Win64 v8 source/descriptor/target")
    need(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") and v for k,v in os.environ.items()),"explicit hosted reference source owner")
    p=assemble_program(source);q=verify_program(p);d=q.as_dict();fs=d["functions"]
    need(q.sha256==CORE and p.canonical_bytes==q.canonical_bytes and q.structured_bytes is None and d["schema"]=="hepta.hia.program.v8","exact immutable primitive Core")
    need(len(fs)==12 and set(q.scalar_entrypoints)==set(PUBLIC) and sum(len(f["blocks"]) for f in fs)==30 and sum(len(b["ops"]) for f in fs for b in f["blocks"])==4319,"exact original functions/blocks/ops")
    for f in fs:
        need(not f["effects"] and f["returns"]==["u64"] and len(f["params"])==(0 if f["name"] in PUBLIC[:2] else 1) and all(v["type"]=="u64" for v in f["params"]),"exact no-effect u64 signature")
        for b in f["blocks"]:
            need(b["term"]["op"] in {"ret","branch"} and all(p["type"]=="u64" for p in b["params"]) and all(o["op"] in SUPPORTED_OPCODES and o["op"] in {"const","compare.lt","compare.eq","select","call"} for o in b["ops"]),"exact source scalar instruction/terminator scope")
    before=_implementation_hash();own=Path(__file__).read_bytes()
    owners={x:sha((ROOT/x).read_bytes()) for x in ("experiments/hia_win64_ndu_word_object_20261224/emit.py","experiments/hia_win64_ndu_word_object_20261224/coff.py","hepta/hia_windows_x64_scalar.py")}
    b=ScalarProducer(q,())
    for f in fs:Function(b,f,b.indices[f["name"]]).render()
    for name in PUBLIC:b.wrapper(name)
    text,relocations=b.c.finalize();calls=[(r["offset"],r["symbol"]) for r in relocations]
    need(all(r["coff_type"]==4 and r["addend"]==0 for r in relocations) and len(b.rows)==15 and len(calls)==24 and sum(x[1]=="abort" for x in calls)==12 and len(text)<=MAX_TEXT_BYTES and max(x[4] for x in b.rows)<=MAX_FRAME_BYTES,"actual retained frame/text/call bounds")
    obj=write_coff(text,b.rows,calls)
    need(before==_implementation_hash() and own==Path(__file__).read_bytes() and all(sha((ROOT/k).read_bytes())==v for k,v in owners.items()),"declared owner closure unchanged")
    return obj,{"target":TARGET,"profile":"hepta.hia.experimental.win64-original-v8-resource-coff.v1","source_sha256":SOURCE,"core_sha256":CORE,"descriptor_sha256":DESCRIPTOR,"source_functions":12,"source_blocks":30,"source_operations":4319,"public_exports":list(PUBLIC),"public_word_args":[0,0,1],"machine_result":"RAX/u64","object_sha256":sha(obj),"object_bytes":len(obj),"text_sha256":sha(text),"text_bytes":len(text),"function_spans":len(b.rows),"call_sites":len(calls),"max_fixed_frame":max(x[4] for x in b.rows),"explicit_owner_source_identities":owners,"explicit_source_closure_sha256":sha(json.dumps({"shared":before,"own":sha(own),"owners":owners},sort_keys=True).encode()),"elf_conversion":False,"actual_windows_execution":False,"production":False}

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--source",type=Path,required=True);a.add_argument("--descriptor",type=Path,required=True);a.add_argument("--output",type=Path,required=True)
    n=a.parse_args();s=n.source.read_bytes();d=n.descriptor.read_bytes();out=n.output.resolve();out.mkdir(exist_ok=False)
    obj,report=emit(s,d)
    refusals={}
    for label,ss,dd,target in (("wrong-source",s+b"\n",d,TARGET),("wrong-descriptor",s,d+b"\n",TARGET),("wrong-target",s,d,"x86_64-unknown-linux-gnu")):
        try:emit(ss,dd,target=target)
        except ValueError as e:refusals[label]=str(e)
        else:raise ValueError("unexpected selection admission")
    try:emit_windows_x64_scalar_object(s,target=TARGET)
    except WindowsX64ScalarRejected as e:refusals["unchanged-scalar-leaf"]=str(e)
    else:raise ValueError("unexpected old leaf admission")
    try:emit_windows_x64_scalar_object(assemble_program(s).canonical_bytes,target=TARGET)
    except WindowsX64ScalarRejected as e:refusals["unchanged-scalar-leaf-canonical-core"]=str(e)
    else:raise ValueError("unexpected old canonical Core admission")
    try:old_ndu(s,d,target=TARGET)
    except ValueError as e:refusals["unchanged-selected-ndu"]=str(e)
    else:raise ValueError("unexpected old NDU admission")
    report["actual_selection_refusals"]=refusals
    (out/"resource.obj").write_bytes(obj);(out/"object-report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
