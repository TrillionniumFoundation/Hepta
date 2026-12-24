"""Exact authored native lowerer→existing object container under original A64 guest caps."""
import argparse,hashlib,json,os,platform,shutil,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE.parent/"hia_aarch64_stock_pure_cfg_20261224"))
from qualify import caprun
from profile import admit,fixtures
from reference import assembly
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from tools.qualify_hia_android_arm64_scalar import elf_function
from hepta.hia_program import execute_program
sha=lambda b:hashlib.sha256(b).hexdigest()
PIN={"lowerer":"893c7741b355529ba9ce44cd1044ce064787d21de1ed88199f4bf30bd979f79d","container":"7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374","observer":"36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f","qemu":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943","as":"4e623869baaf4e0e165573b095f0aedaf47fe26f000ea8f3288e1c1a582cc644","libc":"ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac","loader":"393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e"}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for q in ("tool-root","helpers","build","out"):p.add_argument("--"+q,type=Path,required=True)
    n=p.parse_args();root=n.tool_root.resolve();helpers=n.helpers.resolve();build=n.build.resolve();out=n.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    cross=root/"usr/aarch64-linux-gnu";paths={"lowerer":build/"lowerer.so","container":helpers/"arm64_object_container.so","observer":helpers/"observer","qemu":root/"usr/bin/qemu-aarch64","as":root/"usr/bin/aarch64-linux-gnu-as","libc":cross/"lib/libc.so.6","loader":cross/"lib/ld-linux-aarch64.so.1"}
    assert {k:sha(v.read_bytes()) for k,v in paths.items()}==PIN
    assert platform.machine()=="x86_64" and int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024>=1<<30
    out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))};records=[]
    def invoke(role,b,folder,cap,w=8):
        folder.mkdir();source=folder/"input.bin";source.write_bytes(b);raw=folder/"output.bin";ws=folder/"workspace.bin"
        o,g=caprun([str(paths["qemu"]),"-cpu","max","-L",str(cross),"-E","LD_LIBRARY_PATH=/lib",str(paths["observer"]),str(paths[role]),str(source),str(raw),str(ws),str(cap),str(w),"90","165",str(paths["libc"])],folder,env)
        q=json.loads(o);output=raw.read_bytes();scratch=ws.read_bytes()
        assert source.read_bytes()==b and len(output)==cap and len(scratch)==w and q["abi_status"]==0 and q["actual_abi_guards"] and q["source_unchanged"] and q["loaded_hia_glibc_before_after"] and q["actual_original_numeric_process_bounds"]
        return q["core_u32"],output,scratch,{"role":role,"actual_status":q["core_u32"],"input_sha256":sha(b),"actual_output_sha256":sha(output),"actual_workspace_sha256":sha(scratch),"actual_stdout_sha256":g["stdout_sha256"],"exact_host_guest_abi_guards":True}
    first=None
    for fixture in fixtures():
        name=fixture["name"];d=out/name;d.mkdir();core,packet=admit(fixture["document"]);(d/"core.json").write_bytes(core.canonical_bytes);(d/"wire.bin").write_bytes(packet)
        for case in fixture["cases"]:
            result=execute_program(core,name,case["arguments"],max_steps=4096);assert result["status"]=="returned" and result["values"]==[case["expected"]]
        status,b,w,lower=invoke("lowerer",packet,d/"lower",2480);assert status==0
        size,frame=struct.unpack_from("<2Q",b);assert size==32*struct.unpack_from("<Q",packet,8)[0]+256*struct.unpack_from("<Q",packet,16)[0] and frame==80 and w==struct.pack("<Q",size+16) and b[16+size:]==b"\xa5"*(2480-16-size)
        text=b[16:16+size];(d/"actual.text").write_bytes(text)
        # Independent mnemonic reference is not the artifact passed to HIA.
        asm=assembly(packet,name);src=d/"reference.s";src.write_text(asm);ref=d/"reference.o"
        z=subprocess.run([str(paths["as"]),str(src),"-o",str(ref)],capture_output=True,env=dict(os.environ,LD_LIBRARY_PATH=str(root/"usr/lib/x86_64-linux-gnu")),timeout=10);assert z.returncode==0 and not z.stdout and not z.stderr
        parsed=Elf(ref.read_bytes(),1);assert parsed.body(name)==text and ".rela.text" not in parsed.by_name
        wire=struct.pack("<8Q",int.from_bytes(b"HIAA64O1","little"),1,len(name),len(text),0,0,0,0)+name.encode("ascii")+text
        status,b,w,container=invoke("container",wire,d/"container",4104);assert status==0
        extent=struct.unpack_from("<Q",b)[0];assert 0<extent<=4096 and w==struct.pack("<Q",extent+8) and b[8+extent:]==b"\xa5"*(4104-8-extent)
        obj=b[8:8+extent];assert elf_function(obj,name,len(text))==text
        (d/"actual.o").write_bytes(obj)
        records.append({"fixture":name,"canonical_core_sha256":core.sha256,"actual_wire_sha256":sha(packet),"actual_text_bytes":size,"actual_text_sha256":sha(text),"actual_object_bytes":extent,"actual_object_sha256":sha(obj),"actual_lowerer":lower,"actual_container":container,"independent_reference_object_sha256":sha(ref.read_bytes()),"exact_whole_reference_text":True,"oracle_cases":len(fixture["cases"])})
        print(json.dumps(records[-1],sort_keys=True),flush=True)
        if first is None:first=packet
    # Independent invalid packet mutations, refuse before any output write.
    def mutate(at,value):
        q=bytearray(first);struct.pack_into("<Q",q,at,value);return bytes(q)
    nf,nb=struct.unpack_from("<2Q",first,8);base=32+nf*32;rec=base+128
    def combine(*pairs):
        b=bytearray(first)
        for at,v in pairs:struct.pack_into("<Q",b,at,v)
        return bytes(b)
    cases={"wrong-magic":mutate(0,0),"old-HCFG6401":mutate(0,int.from_bytes(b"HCFG6401","little")),"truncated":first[:-1],"oversized-function-table":mutate(8,5),"oversized-block-table":mutate(16,9),"bad-first-block-index":mutate(32,1),"bad-entry-arity":mutate(48,4),"rank-out-of-range":mutate(56,nf),"invalid-call-target":mutate(rec+32,nf),"recursive-self-target":mutate(rec+32,0),"wrong-call-argc":mutate(rec+40,3),"undefined-call-argument":mutate(rec+8,7),"nonzero-unused-call-argument":mutate(rec+48,1),"nonzero-reserved-call-field":mutate(rec+24,1),"cross-function-edge":combine((base+16,2),(base+24,0),(base+32,1),(base+40,2),(base+64,0),(base+72,1))}
    refusals=[]
    for name,b in cases.items():
        status,raw,w,r=invoke("lowerer",b,out/("refuse-"+name),2480);assert status==0xfffffffd and raw==b"\xa5"*2480 and w==b"\x5a"*8
        refusals.append({"name":name,**r,"actual_output_and_workspace_unchanged":True})
    report={"actual_source_profile":"HCFG6402 explicit pure scalar acyclic calls CFG","authored_lowerer_DSO_sha256":PIN["lowerer"],"actual_accepted_rows":records,"actual_invalid_packet_refusals":refusals,"actual_helper_calls":4+len(refusals),"actual_original_caps":True,"actual_target_code_executed":False,"physical_arm64":False,"production":False}
    (out/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps({"actual_accepted":len(records),"actual_refusals":len(refusals)},sort_keys=True))
if __name__=="__main__":main()
