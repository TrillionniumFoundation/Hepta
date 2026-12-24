"""Actual old/new literal-tail native behavior across complete key inventory."""
from pathlib import Path
import argparse,ctypes,importlib.util,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from split_literal import split,sha,require
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.hia_agent_buffers import PROFILE
WRAPPER={"name":"literal_probe_hcl2_split","params":[{"name":"s","type":"readbuf"},{"name":"at","type":"u64"},{"name":"size","type":"u64"},{"name":"code","type":"u64"}],"returns":["u32"],"effects":["read","write","trap"],"entry":"start","blocks":[{"id":"start","params":[{"name":"s","type":"readbuf"},{"name":"at","type":"u64"},{"name":"size","type":"u64"},{"name":"code","type":"u64"}],"ops":[{"op":"call","args":["s","at","size","code"],"out":[{"name":"r","type":"u64"}],"attrs":{"function":"literal"}},{"op":"int.cast","args":["r"],"out":[{"name":"r32","type":"u32"}],"attrs":{"mode":"wrap"}}],"term":{"op":"ret","values":["r32"]}}]}
MANIFEST=(("literal_probe_hcl2_split",1<<20),)
SIG={"literal_probe_hcl2_split":{"params":["readbuf","u64","u64","u64"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":1<<20}}
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--output",type=Path,required=True);args=a.parse_args();out=args.output.resolve();out.mkdir(exist_ok=False,parents=True)
    source=(HERE.parent/"hia_ndu_q32_final_response_owner_20261224/q32_final_response_owner.hepta").read_bytes()
    transformed,_,proof=split(source)
    # Separate test-only wrapper, never in candidate production/packet source.
    def build(raw,name):
        doc=assemble_program(raw).as_dict();doc["functions"].append(WRAPPER)
        p=assemble_program(render_assembly(doc).encode());img=emit_program_machine(p,foreign_buffer_exports=MANIFEST)
        lib=out/(name+".so");compile_program_machine(img,program=p,output=lib,kind="shared",linker="ld")
        return lib.read_bytes(),{"core_sha256":p.sha256,"object_sha256":img.sha256,"linked_sha256":sha(lib.read_bytes())}
    old,old_identity=build(source,"original");new,new_identity=build(transformed,"tail-split")
    sp=importlib.util.spec_from_file_location("original_wire_literal_author",HERE.parent/"hia_ndu_q32_wire_binding_20261224/generate.py");author=importlib.util.module_from_spec(sp);sp.loader.exec_module(author)
    codes=author.CODES;cases=[]
    for offset in (0,1,23):
        for text,actual_code in codes.items():
            data=bytes([0xa6])*offset+text.encode("ascii")+bytes([0x71])*32
            for code in codes.values():cases.append((data,offset,len(text),code,int(code==actual_code)))
            for size in (0,len(text)-1,len(text)+1):cases.append((data,offset,size,actual_code,0))
            for code in (0,len(codes)+1,(1<<64)-1):cases.append((data,offset,len(text),code,0))
        for text,code in codes.items():
            for i in range(len(text)):
                raw=bytearray(text.encode("ascii"));raw[i]^=1
                cases.append((bytes([0xa6])*offset+bytes(raw)+bytes(32),offset,len(raw),code,0))
    def call(fn,data,at,size,code):
        guard=bytes([0xa5])*32;src=ctypes.create_string_buffer(guard+data+guard,len(data)+64)
        r=int(fn(ctypes.addressof(src)+32,len(data),at,size,code))
        require(r>>32==0 and src.raw==guard+data+guard,"actual probe ABI/canary")
        return r&0xffffffff
    with _sealed_native_functions(old,SIG) as a,_sealed_native_functions(new,SIG) as b:
        for i,(raw,at,size,code,wanted) in enumerate(cases):
            x=call(a["literal_probe_hcl2_split"],raw,at,size,code);y=call(b["literal_probe_hcl2_split"],raw,at,size,code)
            require(x==y==wanted,(i,at,size,code,wanted,x,y))
    report={"schema":"hepta.hia.experimental.literal-tail-split-actual-native.v1","authority":"DENY_ALL","structural":proof,"test_only_wrapper":WRAPPER,
            "complete_literal_symbols":len(codes),"actual_original_calls":len(cases),"actual_split_calls":len(cases),"all_exact":True,"offsets":[0,1,23],
            "old_identity":old_identity,"split_identity":new_identity,"scope":"test-only actual native literal key equality differential, original semantic function not changed otherwise"}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps({k:v for k,v in report.items() if k not in ("test_only_wrapper","structural")},sort_keys=True))
if __name__=="__main__":main()
