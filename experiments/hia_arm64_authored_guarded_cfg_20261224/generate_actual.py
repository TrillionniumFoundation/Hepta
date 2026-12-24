"""Actual Core JSON → native HCFG6409 guarded checked arithmetic packet → exact lowerer → actual ELF."""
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
PIN={"packet":"228014bd9990a62f724da49f87760f53e8216cec7a4579051b696684152e1e2b","lowerer":"7bb986e6519e2d29d40139f9ca92a6ddfe45b86b474433037dfea586c10f3de7","container":"7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374","observer":"36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f","qemu":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943","libc":"ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac","loader":"393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e","as":"4e623869baaf4e0e165573b095f0aedaf47fe26f000ea8f3288e1c1a582cc644"}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("tool-root","helpers","packet-build","lowerer-build","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();root=a.tool_root.resolve();helpers=a.helpers.resolve();out=a.out.resolve()
    assert platform.machine()=="x86_64" and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024>=1<<30
    cross=root/"usr/aarch64-linux-gnu";paths={"packet":a.packet_build.resolve()/"lowerer.so","lowerer":a.lowerer_build.resolve()/"lowerer.so","container":helpers/"arm64_object_container.so","observer":helpers/"observer","qemu":root/"usr/bin/qemu-aarch64","libc":cross/"lib/libc.so.6","loader":cross/"lib/ld-linux-aarch64.so.1","as":root/"usr/bin/aarch64-linux-gnu-as"}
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
        name=f['name'];d=out/name;d.mkdir();core,expected=admit(f['document']);raw=core.canonical_bytes;(d/'core.json').write_bytes(raw)
        for r in f['cases']:
            ans=execute_program(core,name,r['arguments'],max_steps=4096);assert ans['status']=='returned' and ans['values']==[r['semantic_expected']]
        status,b,w,source=packet(raw,d/'source-packet');assert status==len(expected) and b[:status]==expected,(name,status,len(expected));actual=b[:status];(d/'actual.packet').write_bytes(actual)
        status,b,w,lower=invoke('lowerer',actual,d/'lower',2480);assert status==0,(name,hex(status));size,frame=struct.unpack_from('<2Q',b);assert size==48+256*struct.unpack_from('<Q',actual,8)[0] and frame==64 and w==struct.pack('<Q',size+16) and b[size+16:]==b'\xa5'*(2480-size-16)
        text=b[16:16+size];(d/'actual.text').write_bytes(text)
        wire=struct.pack('<8Q',int.from_bytes(b'HIAA64O1','little'),1,len(name),len(text),0,0,0,0)+name.encode()+text
        status,b,w,container=invoke('container',wire,d/'container',4104);assert status==0;extent=struct.unpack_from('<Q',b)[0];obj=b[8:8+extent];assert w==struct.pack('<Q',extent+8) and b[8+extent:]==b'\xa5'*(4104-8-extent) and elf_function(obj,name,size)==text;(d/'actual.o').write_bytes(obj)
        rows.append({'fixture':name,'canonical_core_sha256':core.sha256,'actual_packet_bytes':len(actual),'actual_wire_sha256':sha(actual),'actual_text_bytes':size,'actual_text_sha256':sha(text),'actual_object_bytes':extent,'actual_object_sha256':sha(obj),'actual_source_packet':source,'actual_lowerer':lower,'actual_container':container,'actual_native_packet_not_substituted':True,'actual_native_machine_bytes_not_substituted':True,'oracle_cases':len(f['cases'])})
    original=admit(work[0]['document'])[0].as_dict();div=admit(work[2]['document'])[0].as_dict()
    def mutate(name):
        d=copy.deepcopy(div if name.startswith('div-') else original);f=d['functions'][0];e,g,b=f['blocks']
        if name=='wrong-width-limit':e['ops'][0]['attrs']['value']=9
        elif name=='wrong-compare':e['ops'][1]['op']='compare.ne'
        elif name=='wrong-guard-variable':e['ops'][1]['args'][0]='a'
        elif name=='wrong-edge-count':e['term']['then']['args']=['n','a']
        elif name=='false-to-safe':e['term']['else']={'target':'safe','args':['a','n']}
        elif name=='missing-trap-effect':f['effects']=[]
        elif name=='guard-removed':e['term']={'op':'jump','target':'safe','args':['a','n']}
        elif name=='unsafe-op-args':g['ops'][0]['args']=['vn','va']
        elif name=='extra-safe-op':g['ops'].append({'op':'const','args':[],'out':[{'name':'extra','type':'u8'}],'attrs':{'value':1}})
        elif name=='signed-guard':
            for bl in f['blocks']:
                for x in bl['params']:x['type']='i8'
                for op in bl['ops']:
                    for x in op['out']:
                        if x['type']=='u8':x['type']='i8'
            for x in f['params']:x['type']='i8'
            f['returns']=['i8'];b['ops'][0]['attrs']['value']=-1
        elif name=='div-wrong-zero':e['ops'][0]['attrs']['value']=1
        elif name=='div-wrong-predicate':e['ops'][1]['op']='compare.eq'
        else:raise AssertionError(name)
        return json.dumps(d,sort_keys=True,separators=(',',':')).encode()
    names=('wrong-width-limit','wrong-compare','wrong-guard-variable','wrong-edge-count','false-to-safe','missing-trap-effect','guard-removed','unsafe-op-args','extra-safe-op','signed-guard','div-wrong-zero','div-wrong-predicate');malformed=[(n,mutate(n),0xfffffffb) for n in names]+[('duplicate-json',b'{"schema":"x","schema":"y"}',0xfffffffc),('truncated-json',b'{"schema":',0xffffffff)];refusals=[]
    for name,raw,status in malformed:
        actual,b,w,r=packet(raw,out/('refuse-'+name));assert actual==status,(name,hex(actual),hex(status));refusals.append({'name':name,**r,'no_downstream_target_emission':True})
    actual=(out/work[0]['name']/'actual.packet').read_bytes();d=(out/work[2]['name']/'actual.packet').read_bytes();e=32;g=352;rec=e+160
    def wm(data,at,x):b=bytearray(data);struct.pack_into('<Q',b,at,x);return bytes(b)
    cases={'old-magic':wm(actual,0,int.from_bytes(b'HCFG6408','little')),'missing-trap-effect':wm(actual,24,1),'wrong-width-limit':wm(actual,rec+24,9),'wrong-compare':wm(actual,rec+40,6),'wrong-guard-variable':wm(actual,rec+40+8,0),'wrong-true-edge-count':wm(actual,e+72,0),'wrong-false-edge':wm(actual,e+48,1),'unsafe-operation-count':wm(actual,g+160+16,0),'wrong-safe-type':wm(actual,g+128,2),'wrong-div-zero':wm(d,rec+24,1),'wrong-div-predicate':wm(d,rec+40,5),'wrong-safe-target':wm(actual,e+32,2)};wire_refusals=[]
    for name,raw in cases.items():
        status,b,w,r=invoke('lowerer',raw,out/('wire-refuse-'+name),2480);assert status==0xfffffffd and b==b'\xa5'*2480 and w==b'\x5a'*8,(name,hex(status));wire_refusals.append({'name':name,**r,'actual_output_workspace_unchanged':True})
    report={'actual_source_profile':'HCFG6409 native exact guarded unsigned checked shift/division/remainder','actual_accepted_rows':rows,'actual_invalid_source_refusals':refusals,'actual_invalid_wire_refusals':wire_refusals,'actual_helper_calls':12+len(refusals)+len(wire_refusals),'actual_original_caps':True,'actual_target_code_executed':False,'physical_arm64':False,'production':False};(out/'summary.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
