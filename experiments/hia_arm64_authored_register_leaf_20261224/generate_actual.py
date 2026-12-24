"""Actual original Core native HIALOW01 packet to independent register plan → exact lowerer → actual ELF."""
import argparse,copy,hashlib,json,os,platform,shutil,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE.parent/"hia_aarch64_stock_pure_cfg_20261224"))
sys.path.insert(0,str(HERE))
from qualify import caprun
from profile import admit,fixtures
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from hepta.hia_program import execute_program
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_arm64_scalar_packet_native import CORE_MAX_NODES,CORE_MAX_DEPTH,MAX_PACKET_BYTES
from tools.qualify_hia_android_arm64_scalar import elf_function
sha=lambda b:hashlib.sha256(b).hexdigest()
PIN={"packet":"1ceb46f5c28a2f5873117684289e58e93381883de15b1efabd30a5b32abdef21","lowerer":"c0cecde72188f612ada30766164deff7fdc1f31a778f1b7c694662860a39c1c2","container":"7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374","observer":"36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f","qemu":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943","libc":"ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac","loader":"393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e","as":"4e623869baaf4e0e165573b095f0aedaf47fe26f000ea8f3288e1c1a582cc644"}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("tool-root","helpers","lowerer-build","out","stock"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();root=a.tool_root.resolve();helpers=a.helpers.resolve();out=a.out.resolve()
    assert platform.machine()=="x86_64" and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024>=1<<30
    cross=root/"usr/aarch64-linux-gnu";paths={"packet":helpers/"arm64_scalar_packet.so","lowerer":a.lowerer_build.resolve()/"lowerer.so","container":helpers/"arm64_object_container.so","observer":helpers/"observer","qemu":root/"usr/bin/qemu-aarch64","libc":cross/"lib/libc.so.6","loader":cross/"lib/ld-linux-aarch64.so.1","as":root/"usr/bin/aarch64-linux-gnu-as"}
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
    stock=a.stock.resolve();prior=json.loads((stock/'summary.json').read_bytes());assert prior['actual_f0_calls']==44 and len(prior['actual_rows'])==11;old={r['name']:r for r in prior['actual_rows']};rows=[];work=fixtures()
    for f in work:
        name=f['name'];d=out/name;d.mkdir();core,expected=admit(f['document']);raw=core.canonical_bytes;(d/'core.json').write_bytes(raw);sr=old[name];original=(stock/name/'packet/input.bin').read_bytes();assert raw==original and sha(expected)==sr['actual_packet_sha256']
        for r in f['cases']:
            ans=execute_program(core,name,r['arguments'],max_steps=4096);assert ans['status']=='returned' and ans['values']==[r['expected']]
        status,b,w,source=packet(raw,d/'source-packet');assert status==len(expected) and b[:status]==expected;actual=b[:status];(d/'actual.packet').write_bytes(actual)
        status,b,w,lower=invoke('lowerer',actual,d/'lower',2480);assert status==0,(name,hex(status));size,frame=struct.unpack_from('<2Q',b);assert 0<size<=2464 and size%4==0 and frame==0 and w==struct.pack('<Q',size+16) and b[size+16:]==b'\xa5'*(2480-size-16);text=b[16:size+16];(d/'actual.text').write_bytes(text)
        wire=struct.pack('<8Q',int.from_bytes(b'HIAA64O1','little'),1,len(name),len(text),0,0,0,0)+name.encode()+text;status,b,w,container=invoke('container',wire,d/'container',4104);assert status==0;extent=struct.unpack_from('<Q',b)[0];obj=b[8:8+extent];assert w==struct.pack('<Q',extent+8) and b[8+extent:]==b'\xa5'*(4104-extent-8) and elf_function(obj,name,size)==text;(d/'actual.o').write_bytes(obj)
        so=(stock/name/'android-actual.o').read_bytes();baseline=sr['actual_objects'][0];assert sha(so)==baseline['actual_object_sha256'];oldtext=elf_function(so,name,sr['actual_lowering_text_bytes']);assert sha(oldtext)==sr['actual_lowering_text_sha256'] and size<len(oldtext)
        rows.append({'fixture':name,'canonical_core_sha256':core.sha256,'actual_packet_bytes':len(actual),'actual_wire_sha256':sha(actual),'actual_text_bytes':size,'actual_text_sha256':sha(text),'actual_object_bytes':extent,'actual_object_sha256':sha(obj),'actual_source_packet':source,'actual_lowerer':lower,'actual_container':container,'actual_frame_bytes':frame,'prior_actual_stack_frame_bytes':sr['actual_frame'],'prior_actual_stack_text_bytes':len(oldtext),'prior_actual_stack_text_sha256':sha(oldtext),'prior_actual_stack_object_sha256':sha(so),'exact_original_source_and_native_packet':True,'actual_native_packet_not_substituted':True,'actual_native_machine_bytes_not_substituted':True,'oracle_cases':len(f['cases'])})
    data=(out/'hia_portable_u8_added/actual.packet').read_bytes();rec=192
    def wm(at,v):b=bytearray(data);struct.pack_into('<Q',b,at,v);return bytes(b)
    b=bytearray(data);b[rec+48+10]=1;padding=bytes(b)
    b=bytearray(data);b[rec+432+48:rec+432+48+128]=data[rec+48:rec+48+128];struct.pack_into('<Q',b,rec+432+24,struct.unpack_from('<Q',data,rec+24)[0]);duplicate=bytes(b)
    b=bytearray(data);b[rec+432*2+176:rec+432*2+176+128]=b'missing'+b'\0'*121;struct.pack_into('<Q',b,rec+432*2+32,7);unknown=bytes(b)
    cases={'wrong-magic':wm(0,0),'too-many-register-args':wm(8,7),'too-many-ops':wm(16,13),'invalid-width':wm(24,16),'reserved':wm(40,1),'invalid-param-op':wm(rec,1),'invalid-dead-op':wm(rec+432*6,9),'out-of-width-constant':wm(rec+432+16,256),'nonzero-name-padding':padding,'duplicate-definition':duplicate,'unknown-input-name':unknown,'truncated':data[:-1],'invalid-return-name-length':wm(32,129)};refusals=[]
    for name,raw in cases.items():
        status,b,w,r=invoke('lowerer',raw,out/('refuse-'+name),2480);assert status==0xfffffffd and b==b'\xa5'*2480 and w==b'\x5a'*8,(name,hex(status));refusals.append({'name':name,**r,'actual_output_workspace_unchanged':True})
    report={'actual_profile':'explicit pure unsigned register-direct native AArch64 leaf plan consuming original HIALOW01 native source packet','actual_accepted_rows':rows,'actual_raw_refusals':refusals,'actual_helper_calls':33+len(refusals),'actual_original_caps':True,'actual_target_code_executed':False,'physical_arm64':False,'production':False,'actual_total_old_text_bytes':sum(r['prior_actual_stack_text_bytes'] for r in rows),'actual_total_new_text_bytes':sum(r['actual_text_bytes'] for r in rows)};(out/'summary.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
