"""Supplied actual Win64 scalar COFF mutations, no mutation execution."""
from pathlib import Path
import argparse,json,struct,sys,tempfile
from audit_object import audit,parse
def main():
    a=argparse.ArgumentParser();a.add_argument("object",type=Path);a.add_argument("source",type=Path);n=a.parse_args()
    raw=n.object.read_bytes();source=n.source.read_bytes();audit(n.object,source)
    text,rows,rel=parse(raw);sections={}
    for i in range(3):
        name,_,_,sz,off,ro,_,rc,_,ch=struct.unpack_from("<8sIIIIIIHHI",raw,20+40*i);sections[name.rstrip(b"\0").decode()]=(off,ro,rc)
    t,ro,rc=sections[".text"];x,_,_=sections[".xdata"];p,pr,pc=sections[".pdata"]
    wrapper=rows[-1];entry=wrapper[1]+wrapper[5]
    call=next(k for k,(name,_) in rel.items() if name=="__hia_win_fn_3")
    ir=next(ro+10*i for i in range(rc) if struct.unpack_from("<I",raw,ro+10*i)[0]==call)
    wrong=next(ro+10*i for i in range(rc) if struct.unpack_from("<I",raw,ro+10*i)[0]!=call and rel[struct.unpack_from("<I",raw,ro+10*i)[0]][0]=="__hia_win_fn_4")
    # call relocation retarget to a different admitted private function
    variants={}
    for label,at in (("wrong-unwind-code",x+4),("wrong-pdata-rva-relocation-type",pr+8),("wrong-public-rcx-wrapper",t+entry),("actual-prologue-probe",t+6),("wrong-call-placeholder",t+call)):
        m=bytearray(raw);m[at]^=1;variants[label]=m
    m=bytearray(raw);m[ir+4:ir+8]=raw[wrong+4:wrong+8];variants["wrong-internal-call-target"]=m
    result=[]
    with tempfile.TemporaryDirectory(prefix="hia-v8-win64-mutants-") as td:
        path=Path(td)/"mutant.obj"
        for label,b in variants.items():
            path.write_bytes(b)
            try:audit(path,source)
            except (ValueError,AssertionError,struct.error) as e:result.append({"mutation":label,"refused":True,"reason":str(e)})
            else:raise ValueError("mutation unexpectedly admitted "+label)
    print(json.dumps({"actual_object_mutants":result,"all_refused":True,"mutants_executed":False},sort_keys=True))
if __name__=="__main__":main()
