"""Actual Core JSON → native HCFG6401 packet → exact lowerer → actual ELF."""
import argparse,copy,hashlib,json,os,platform,shutil,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE.parent/"hia_aarch64_stock_pure_cfg_20261224"))
sys.path.insert(0,str(HERE.parent/"hia_arm64_authored_combined_cfg_call_20261224"))
from qualify import caprun
from fixture import admit,fixtures
from hepta.hia_program import execute_program
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_arm64_scalar_packet_native import CORE_MAX_NODES,CORE_MAX_DEPTH,MAX_PACKET_BYTES
from tools.qualify_hia_android_arm64_scalar import elf_function
sha=lambda b:hashlib.sha256(b).hexdigest()
PIN={"packet":"997b1c94e300178b9743f5753a49a26364751585ffc971998826067db9a03b44","lowerer":"893c7741b355529ba9ce44cd1044ce064787d21de1ed88199f4bf30bd979f79d","container":"7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374","observer":"36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f","qemu":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943","libc":"ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac","loader":"393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e"}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("tool-root","helpers","packet-build","lowerer-build","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();root=a.tool_root.resolve();helpers=a.helpers.resolve();out=a.out.resolve()
    assert platform.machine()=="x86_64" and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024>=1<<30
    cross=root/"usr/aarch64-linux-gnu";paths={"packet":a.packet_build.resolve()/"lowerer.so","lowerer":a.lowerer_build.resolve()/"lowerer.so","container":helpers/"arm64_object_container.so","observer":helpers/"observer","qemu":root/"usr/bin/qemu-aarch64","libc":cross/"lib/libc.so.6","loader":cross/"lib/ld-linux-aarch64.so.1"}
    assert {k:sha(v.read_bytes()) for k,v in paths.items()}==PIN
    out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))}
    def invoke(role,b,folder,cap,w=8,fill=90,outfill=165):
        assert 0<len(b)<=1<<20 and 0<cap<=1<<20 and 0<w<=1<<20
        folder.mkdir();source=folder/"input.bin";source.write_bytes(b);raw=folder/"output.bin";ws=folder/"workspace.bin"
        o,g=caprun([str(paths["qemu"]),"-cpu","max","-L",str(cross),"-E","LD_LIBRARY_PATH=/lib",str(paths["observer"]),str(paths[role]),str(source),str(raw),str(ws),str(cap),str(w),str(fill),str(outfill),str(paths["libc"])],folder,env)
        q=json.loads(o);output=raw.read_bytes();scratch=ws.read_bytes()
        assert source.read_bytes()==b and len(output)==cap and len(scratch)==w and q["abi_status"]==0 and q["actual_abi_guards"] and q["source_unchanged"] and q["loaded_hia_glibc_before_after"] and q["actual_original_numeric_process_bounds"]
        return q["core_u32"],output,scratch,{"role":role,"actual_status":q["core_u32"],"input_sha256":sha(b),"actual_output_sha256":sha(output),"actual_workspace_sha256":sha(scratch),"actual_stdout_sha256":g["stdout_sha256"],"exact_host_guest_abi_guards":True}
    def packet(raw,folder):
        ws,key=arena_sizes(len(raw),CORE_MAX_NODES,CORE_MAX_DEPTH)
        return invoke("packet",raw,folder,max(MAX_PACKET_BYTES,key),ws,0,0)
    rows=[];work=fixtures()
    for f in work:
        name=f["name"];d=out/name;d.mkdir()
        # Independent semantic Core admission and representation oracle
        # only. The oracle bytes are never passed to the lowerer.
        core,expected=admit(f["document"]);raw=core.canonical_bytes;(d/"core.json").write_bytes(raw)
        for r in f["cases"]:
            ans=execute_program(core,name,r["arguments"],max_steps=4096);assert ans["status"]=="returned" and ans["values"]==[r["expected"]]
        status,b,w,source=packet(raw,d/"source-packet")
        assert status==len(expected) and b[:status]==expected
        actual=b[:status];(d/"actual.packet").write_bytes(actual)
        status,b,w,lower=invoke("lowerer",actual,d/"lower",2480)
        assert status==0;size,frame=struct.unpack_from("<2Q",b)
        assert size in (1344,1920) and frame==80 and w==struct.pack("<Q",size+16) and b[size+16:]==b"\xa5"*(2480-size-16)
        text=b[16:16+size];(d/"actual.text").write_bytes(text)
        previously_verified=(HERE.parent/"hia_arm64_authored_combined_cfg_call_20261224/evidence/actual-generated"/(name+".o")).read_bytes()
        assert elf_function(previously_verified,name,size)==text
        wire=struct.pack("<8Q",int.from_bytes(b"HIAA64O1","little"),1,len(name),len(text),0,0,0,0)+name.encode("ascii")+text
        status,b,w,container=invoke("container",wire,d/"container",4104)
        assert status==0;extent=struct.unpack_from("<Q",b)[0];obj=b[8:8+extent]
        assert w==struct.pack("<Q",extent+8) and b[8+extent:]==b"\xa5"*(4104-8-extent) and obj==previously_verified
        (d/"actual.o").write_bytes(obj)
        rows.append({"fixture":name,"canonical_core_sha256":core.sha256,"actual_packet_bytes":len(actual),"actual_wire_sha256":sha(actual),"actual_text_bytes":size,"actual_text_sha256":sha(text),"actual_object_bytes":extent,"actual_object_sha256":sha(obj),"actual_source_packet":source,"actual_lowerer":lower,"actual_container":container,"original_proven_reference_object_sha256":sha(previously_verified),"actual_native_packet_not_substituted":True,"actual_native_machine_bytes_not_substituted":True,"oracle_cases":len(f["cases"])})
        print(json.dumps(rows[-1],sort_keys=True),flush=True)
    raw=admit(work[0]["document"])[0].as_dict()
    def mutate(name):
        d=copy.deepcopy(raw);fs=d["functions"];root=fs[0];callee=fs[1];call=root["blocks"][0]["ops"][0]
        if name=="recursive-self-call":call["attrs"]["function"]=root["name"]
        elif name=="unknown-function-target":call["attrs"]["function"]="unknown"
        elif name=="wrong-call-argc":call["args"].pop()
        elif name=="duplicate-function":callee["name"]=root["name"]
        elif name=="unreachable-function":fs.append({"name":"dead","params":[],"returns":["u64"],"effects":[],"entry":"entry","blocks":[{"id":"entry","params":[],"ops":[{"op":"const","args":[],"attrs":{"value":1},"out":[{"name":"one","type":"u64"}]}],"term":{"op":"ret","values":["one"]}}]})
        elif name=="five-functions":fs.extend(copy.deepcopy(fs));fs.append(copy.deepcopy(callee));assert len(fs)==5
        elif name=="too-many-global-blocks":callee["blocks"].extend(copy.deepcopy(callee["blocks"]));assert sum(len(f["blocks"]) for f in fs)==9
        elif name=="cross-function-edge":root["blocks"][0]["term"]={"op":"jump","target":"loop","args":["a","b","n"]}
        elif name=="wrong-callee-return":callee["returns"]=["bool"]
        elif name=="two-call-results":call["out"].append({"name":"bad","type":"u64"})
        elif name=="mutual-recursion":
            end=callee["blocks"][-1];end["ops"].append({"op":"call","args":["dx","dy","dx"],"out":[{"name":"recursive_result","type":"u64"}],"attrs":{"function":root["name"]}})
        else:raise AssertionError(name)
        return json.dumps(d,sort_keys=True,separators=(",",":")).encode()
    names=("recursive-self-call","unknown-function-target","wrong-call-argc","duplicate-function","unreachable-function","five-functions","too-many-global-blocks","cross-function-edge","wrong-callee-return","two-call-results","mutual-recursion")
    malformed=[(n,mutate(n),0xfffffffb) for n in names]+[("duplicate-json",b'{"schema":"x","schema":"y"}',0xfffffffc),("truncated-json",b'{"schema":',0xffffffff)]
    refusals=[]
    for name,raw,status in malformed:
        actual,b,w,r=packet(raw,out/("refuse-"+name));assert actual==status,(name,hex(actual),hex(status))
        refusals.append({"name":name,**r,"actual_scratch_changed":b!=bytes(len(b)) or w!=bytes(len(w)),"no_downstream_target_emission":True})
    report={"actual_source_profile":"HCFG6402 native canonical multi-function Core JSON representation","actual_source_packet_DSO_sha256":PIN["packet"],"actual_accepted_rows":rows,"actual_invalid_source_refusals":refusals,"actual_helper_calls":6+len(refusals),"actual_original_caps":True,"actual_target_code_executed":False,"physical_arm64":False,"production":False}
    (out/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps({"actual_accepted":len(rows),"actual_source_refusals":len(refusals)},sort_keys=True))
if __name__=="__main__":main()
