"""Actual original HIA Core VM + direct x64 resource word query on all bytes."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from contextlib import ExitStack
import ctypes,_ctypes,hashlib,json,os,struct,sys
from pathlib import Path

ROOT=Path(sys.argv[1]).resolve(strict=True);SOURCE=Path(sys.argv[2]).resolve(strict=True)
DESCRIPTOR=Path(sys.argv[3]).resolve(strict=True);OUT=Path(sys.argv[4]).resolve();OUT.mkdir(exist_ok=False)
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program_runtime import execute_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols

sha=lambda b:hashlib.sha256(b).hexdigest()
raw=DESCRIPTOR.read_bytes();src=SOURCE.read_bytes()
checked=assemble_program(src);d=checked.as_dict()
assert assemble_program(render_assembly(checked)).canonical_bytes==checked.canonical_bytes
assert all(f["effects"]==[] for f in d["functions"])
expected=tuple(int.from_bytes(raw[i:i+8].ljust(8,b"\0"),"little") for i in range(0,len(raw),8))
invalid=(len(expected),len(expected)+1,1<<32,1<<63,(1<<64)-1)
assert d["exports"]==["source_plan_byte_length","source_plan_word_count","source_plan_word"]
samples=sorted(set([0,1,len(expected)-1]+[v for v in range(0,len(expected),128)]+[v-1 for v in range(128,len(expected),128)]))
assert execute_program(checked,"source_plan_byte_length",[])["result"]==len(raw)
assert execute_program(checked,"source_plan_word_count",[])["result"]==len(expected)
for idx in samples:assert execute_program(checked,"source_plan_word",[idx])["result"]==expected[idx]
for idx in invalid:assert execute_program(checked,"source_plan_word",[idx])["result"]==0
vm_calls=len(samples)+len(invalid)+2
print(json.dumps({"vm_calls":vm_calls,"canonical_core_sha256":checked.sha256},sort_keys=True),flush=True)
image=emit_program_machine(checked)
obj=OUT/"selected-resource.o";obj.write_bytes(image.object_bytes)
shared=OUT/"selected-resource.so";compile_program_machine(image,program=checked,output=shared,kind="shared",linker="ld")
raw_so=shared.read_bytes()
# Independent ELF symbol spans for actual loaded complete source function text.
def spans(blob):
    shoff=struct.unpack_from("<Q",blob,40)[0];ss,num=struct.unpack_from("<HH",blob,58)
    sections=[struct.unpack_from("<II4QII2Q",blob,shoff+i*ss) for i in range(num)]
    rows={}
    for section in sections:
        if section[1]!=11:continue
        st=sections[section[6]];names=blob[st[4]:st[4]+st[5]]
        for off in range(section[4],section[4]+section[5],24):
            n,info,_,si,v,size=struct.unpack_from("<IBBHQQ",blob,off)
            if not size or not si or info&15!=2:continue
            name=names[n:names.index(b"\0",n)].decode()
            target=sections[si];at=target[4]+v-target[3]
            assert 0<=at and at+size<=len(blob) and target[4]<=at<target[4]+target[5]
            rows[name]=(v,blob[at:at+size])
    return rows
rows=spans(raw_so)
U=ctypes.c_uint64
with ExitStack() as stack:
    fd,_=_sealed_executable(raw_so);stack.callback(os.close,fd)
    assert os.pread(fd,len(raw_so)+1,0)==raw_so
    lib=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
    stack.callback(_ctypes.dlclose,lib._handle)
    funcs={n:getattr(lib,n) for n in d["exports"]}
    verify_loaded_symbols(fd,funcs)
    for f in funcs.values():f.restype=U
    funcs["source_plan_word"].argtypes=[U]
    base=ctypes.cast(funcs["source_plan_word"],ctypes.c_void_p).value-rows["source_plan_word"][0]
    for name,(va,body) in rows.items():assert ctypes.string_at(base+va,len(body))==body,name
    assert funcs["source_plan_byte_length"]()==len(raw)
    assert funcs["source_plan_word_count"]()==len(expected)
    actual=[]
    for idx,word in enumerate(expected):
        got=funcs["source_plan_word"](idx);assert got==word,(idx,got,word);actual.append(got)
    for idx in invalid:assert funcs["source_plan_word"](idx)==0
    result=b"".join(w.to_bytes(8,"little") for w in actual)[:len(raw)]
    assert result==raw
    for name,(va,body) in rows.items():assert ctypes.string_at(base+va,len(body))==body,name
report={"schema":"hepta.audit.selected-plan-native-resource.v1","descriptor_sha256":sha(raw),
        "descriptor_bytes":len(raw),"source_sha256":sha(src),"core_sha256":checked.sha256,
        "functions":len(d["functions"]),"blocks":sum(len(f["blocks"]) for f in d["functions"]),
        "operations":sum(len(b["ops"]) for f in d["functions"] for b in f["blocks"]),
        "export_names":d["exports"],"words":len(expected),"invalid_indices":list(invalid),
        "vm_calls":vm_calls,"actual_native_calls":len(expected)+len(invalid)+2,
        "direct_x64_object_sha256":sha(image.object_bytes),"linked_sha256":sha(raw_so),
        "actual_loaded_symbol_spans":len(rows),"actual_resource_sha256":sha(result),
        "complete_byte_readback":True,"source_effects_empty":True,
        "production_activated":False,"installed_mcp_resource":False,
        "selfhosted_compiler_used":False}
(OUT/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps(report,sort_keys=True))
