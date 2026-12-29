"""Actual typed two-module Core JSON to independent native-module object chain."""
import argparse,copy,hashlib,json,os,platform,shutil,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE.parent/"hia_aarch64_stock_pure_cfg_20261224"))
sys.path.insert(0,str(HERE))
from qualify import caprun
from profile import admit,fixtures
from hepta.hia_program import verify_program
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from hepta.hia_program import execute_program
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_arm64_scalar_packet_native import CORE_MAX_NODES,CORE_MAX_DEPTH,MAX_PACKET_BYTES
from tools.qualify_hia_android_arm64_scalar import elf_function
sha=lambda b:hashlib.sha256(b).hexdigest()
PIN={"packet":"997b1c94e300178b9743f5753a49a26364751585ffc971998826067db9a03b44","lowerer":"931f67aa7edcaf995c3232a0a30a81af8286089cb3f85d80710873840d1e5b5e","caller":"069dc9fc4f934f3272804cb0bd9f4fef38fe73828a86fbe776352c6240dbd8cd","container":"7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374","observer":"36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f","qemu":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943","libc":"ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac","loader":"393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e"}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("tool-root","helpers","packet-build","lowerer-build","container-build","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();root=a.tool_root.resolve();helpers=a.helpers.resolve();out=a.out.resolve()
    assert platform.machine()=="x86_64" and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024>=1<<30
    cross=root/"usr/aarch64-linux-gnu";paths={"packet":a.packet_build.resolve()/"lowerer.so","lowerer":a.lowerer_build.resolve()/"lowerer.so","container":helpers/"arm64_object_container.so","observer":helpers/"observer","qemu":root/"usr/bin/qemu-aarch64","libc":cross/"lib/libc.so.6","loader":cross/"lib/ld-linux-aarch64.so.1","caller":a.container_build.resolve()/"lowerer.so"}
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
    rows=[];work=fixtures();control=[]
    def caller_wire(root,callee,text,site):return struct.pack('<8Q',int.from_bytes(b'HIAA64R1','little'),1,len(root),len(callee),len(text),site,0,0)+root.encode()+callee.encode()+text
    def object_payload(role,wire,folder):
        status,b,w,r=invoke(role,wire,folder,4104);assert status==0;size=struct.unpack_from('<Q',b)[0];assert w==struct.pack('<Q',size+8) and b[size+8:]==b'\xa5'*(4104-size-8);return b[8:size+8],r
    for f in work:
        name=f['name'];d=out/name;d.mkdir();core,expected=admit(f['workspace']);raw=core.canonical_bytes;(d/'workspace.json').write_text(json.dumps(f['workspace'],indent=2,sort_keys=True)+'\n');(d/'core.json').write_bytes(raw)
        for i,c in enumerate(f['cases']):
            ccore=core if not i else verify_program({'schema':'hepta.hia.program.v8','module':c['name']+'_standalone','functions':c['document']['functions'],'exports':[c['name']]})
            for v in c['cases']:
                ans=execute_program(ccore,c['name'],v['arguments'],max_steps=4096);assert ans['status']=='returned' and ans['values']==[v['expected']]
        status,b,w,source=packet(raw,d/'source-packet');assert status==len(expected) and b[:status]==expected;actual=b[:status];(d/'actual.packet').write_bytes(actual)
        status,b,w,lower=invoke('lowerer',actual,d/'lower',2480);assert status==0;caller_n,callee_n,site,frame=struct.unpack_from('<4Q',b);assert (caller_n,callee_n,frame)==(288,288,80) and site in (48,72,96,120) and w==struct.pack('<Q',608) and b[608:]==b'\xa5'*(2480-608)
        at=[32,320];texts=[b[i:i+288] for i in at];root,callee=[v['name'] for v in f['cases']];assert texts[0][site:site+4]==b'\0\0\0\x94'
        cw=caller_wire(root,callee,texts[0],site);ow=struct.pack('<8Q',int.from_bytes(b'HIAA64O1','little'),1,len(callee),288,0,0,0,0)+callee.encode()+texts[1]
        rootobj,r=object_payload('caller',cw,d/'caller-container');calleeobj,k=object_payload('container',ow,d/'callee-container')
        from validate import bind
        reports=bind(rootobj,calleeobj,root,callee,site,texts)
        for symbol,obj,text in zip((root,callee),(rootobj,calleeobj),texts):(d/(symbol+'.o')).write_bytes(obj);(d/(symbol+'.text')).write_bytes(text)
        rows.append({'workspace_sha256':sha((d/'workspace.json').read_bytes()),'fixture':name,'canonical_core_sha256':core.sha256,'actual_wire_sha256':sha(actual),'actual_packet_bytes':len(actual),'actual_source_packet':source,'actual_lowerer':lower,'actual_caller_container':r,'actual_callee_container':k,'actual_objects':reports,'actual_native_packet_not_substituted':True,'actual_native_machine_bytes_not_substituted':True,'oracle_cases':sum(len(x['cases']) for x in f['cases'])})
    f=work[0];core,b=admit(f['workspace']);d=out/f['name'];actual=(d/'actual.packet').read_bytes()
    def mutate(packet,at,v):b=bytearray(packet);struct.pack_into('<Q',b,at,v);return bytes(b)
    # Actual source decoder/representation refusals, hash-bound original profile.
    doc=core.as_dict();bad=copy.deepcopy(doc);bad['functions'][0]['blocks'][0]['ops'][1]['attrs']['function']='unknown'
    raw=json.dumps(bad,sort_keys=True,separators=(',',':')).encode()
    for name,raw,expected in [('unknown-import-target',raw,0xfffffffb),('truncated-json',b'{"schema":',0xffffffff),('duplicate-json',b'{"schema":"x","schema":"y"}',0xfffffffc)]:
        status,b,w,r=packet(raw,out/('source-refuse-'+name));assert status==expected,(name,hex(status));control.append({'name':name,**r,'source_refusal':True,'no_downstream_emission':True})
    # Raw modular lowerer must refuse unchanged output/workspace; actual native bytes only.
    base=96;rec=base+128+64
    for name,raw in [('wrong-magic',mutate(actual,0,0)),('wrong-rank',mutate(actual,56,0)),('wrong-import-argc',mutate(actual,rec+40,3)),('wrong-import-target',mutate(actual,rec+32,0)),('root-not-ret',mutate(actual,base+16,2)),('callee-rank',mutate(actual,88,1))]:
        status,b,w,r=invoke('lowerer',raw,out/('lower-refuse-'+name),2480);assert status==0xfffffffd and b==b'\xa5'*2480 and w==b'\x5a'*8,(name,hex(status));control.append({'name':name,**r,'raw_no_write':True})
    cw=(d/'caller-container/input.bin').read_bytes();n,m=struct.unpack_from('<2Q',cw,16);site=struct.unpack_from('<Q',cw,40)[0];code=64+n+m
    variants=[('old-object-magic',mutate(cw,0,int.from_bytes(b'HIAA64O1','little'))),('reloc-unaligned',mutate(cw,40,site+1)),('wrong-reloc-site',mutate(cw,40,48 if site!=48 else 72)),('reserved-field',mutate(cw,48,1)),('bad-source-name',cw[:64]+b'!'+cw[65:]),('nonzero-addend-placeholder',cw[:code+site]+b'\1'+cw[code+site+1:]),('second-BL',cw[:code]+b'\0\0\0\x94'+cw[code+4:])]
    for name,raw in variants:
        status,b,w,r=invoke('caller',raw,out/('container-refuse-'+name),4104);assert status==0xfffffffd and b==b'\xa5'*4104 and w==b'\x5a'*8,(name,hex(status));control.append({'name':name,**r,'raw_no_write':True})
    report={'actual_source_profile':'experimental typed pure two-module HCFG6402 source/native object records and HIAA64R1 caller container','actual_accepted_rows':rows,'actual_refusals':control,'actual_helper_calls':8+len(control),'actual_original_caps':True,'actual_target_code_executed':False,'physical_arm64':False,'production':False}
    (out/'summary.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
