"""Actual source-native packet → compact HIA machine helper → unchanged native ELF.
No generated target calls; exact proof remains separate.
"""
import argparse,hashlib,json,os,platform,shutil,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE.parent/'hia_aarch64_stock_pure_cfg_20261224'));sys.path.insert(0,str(HERE))
from qualify import caprun
from profile import admit,fixtures
from prove import prove
from hepta.hia_program import execute_program
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_arm64_scalar_packet_native import CORE_MAX_NODES,CORE_MAX_DEPTH,MAX_PACKET_BYTES
from tools.qualify_hia_android_arm64_scalar import elf_function
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest()
PIN={'packet':'997b1c94e300178b9743f5753a49a26364751585ffc971998826067db9a03b44','lowerer':'89bcb357157a5c2e33d1d29adaa9fb8a1cae748ac51d74f345d0c735f3b85702','container':'7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374','observer':'36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f','qemu':'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943','libc':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac','loader':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e'}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('tool-root','helpers','packet-build','lowerer-build','out'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();root=a.tool_root.resolve();helpers=a.helpers.resolve();out=a.out.resolve();cross=root/'usr/aarch64-linux-gnu';assert platform.machine()=='x86_64' and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024>=1<<30
    paths={'packet':a.packet_build.resolve()/'lowerer.so','lowerer':a.lowerer_build.resolve()/'lowerer.so','container':helpers/'arm64_object_container.so','observer':helpers/'observer','qemu':root/'usr/bin/qemu-aarch64','libc':cross/'lib/libc.so.6','loader':cross/'lib/ld-linux-aarch64.so.1'};assert {k:sha(v.read_bytes()) for k,v in paths.items()}==PIN
    out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};observations=[]
    def invoke(role,b,folder,cap,w=8,fill=90,outfill=165):
        assert 0<len(b)<=1<<20 and 0<cap<=1<<20 and 0<w<=1<<20;folder.mkdir();source=folder/'input.bin';source.write_bytes(b);raw=folder/'output.bin';ws=folder/'workspace.bin'
        o,g=caprun([str(paths['qemu']),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(paths['observer']),str(paths[role]),str(source),str(raw),str(ws),str(cap),str(w),str(fill),str(outfill),str(paths['libc'])],folder,env)
        q=json.loads(o);output=raw.read_bytes();scratch=ws.read_bytes();assert source.read_bytes()==b and len(output)==cap and len(scratch)==w and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds'];r={'role':role,'status':q['core_u32'],'input_sha256':sha(b),'output_sha256':sha(output),'workspace_sha256':sha(scratch),'actual_stdout_sha256':g['stdout_sha256'],'exact_original_host_guest_caps':True};observations.append(r);return q['core_u32'],output,scratch,r
    rows=[];proofs=[];prior=HERE.parent/'hia_arm64_authored_calls_cfg_20261224/evidence';refs={r['fixture']:r for r in json.loads((prior/'actual-generation.json').read_bytes())['actual_accepted_rows']};raw_fixture=None
    for f in fixtures():
        name=f['name'];d=out/name;d.mkdir();core,wire=admit(f['document']);raw=core.canonical_bytes;(d/'core.json').write_bytes(raw)
        for r in f['cases']:
            result=execute_program(core,name,r['arguments'],max_steps=4096);assert result['status']=='returned' and result['values']==[r['expected']]
        ws,key=arena_sizes(len(raw),CORE_MAX_NODES,CORE_MAX_DEPTH);status,b,w,source=invoke('packet',raw,d/'source-packet',max(MAX_PACKET_BYTES,key),ws,0,0);assert status==len(wire) and b[:status]==wire
        actual=b[:status];(d/'actual.packet').write_bytes(actual)
        if raw_fixture is None:raw_fixture=actual
        status,b,w,lower=invoke('lowerer',actual,d/'lower',2480);assert status==0;size,frame=struct.unpack_from('<2Q',b);assert 0<size<=2464 and size%4==0 and frame in (16,32,48,64,80) and w==struct.pack('<Q',size+16) and b[size+16:]==b'\xa5'*(2480-size-16)
        text=b[16:16+size];(d/'actual.text').write_bytes(text);result=prove(f['document'],text);proofs.append({'fixture':name,**result})
        prev=(prior/'actual-generated'/(name+'.o')).read_bytes();ref=refs[name];assert sha(prev)==ref['actual_object_sha256'];prev_text=elf_function(prev,name,ref['actual_text_bytes']);assert sha(prev_text)==ref['actual_text_sha256'] and size<len(prev_text)
        framewire=struct.pack('<8Q',int.from_bytes(b'HIAA64O1','little'),1,len(name),size,0,0,0,0)+name.encode('ascii')+text;status,b,w,container=invoke('container',framewire,d/'container',4104);assert status==0;extent=struct.unpack_from('<Q',b)[0];obj=b[8:8+extent];assert w==struct.pack('<Q',extent+8) and b[8+extent:]==b'\xa5'*(4104-extent-8) and elf_function(obj,name,size)==text
        parsed=Elf(obj,1);assert len(parsed.defs)==1
        # Exact unchanged HIAA64O1 container format includes one empty RELA
        # section; previous stock object readback must prove the identical
        # topology. No additional relocation section or relocation entry.
        prior_elf=Elf(prev,1);rels=[(name,entry[0],entry[1][1],entry[1][5],entry[1][6],entry[1][7],entry[1][8],entry[1][9]) for name,entry in parsed.by_name.items() if entry[1][1] in (4,9)];old_rels=[(name,entry[0],entry[1][1],entry[1][5],entry[1][6],entry[1][7],entry[1][8],entry[1][9]) for name,entry in prior_elf.by_name.items() if entry[1][1] in (4,9)];assert rels==old_rels==[('.rela.text',2,4,0,3,1,8,24)] and parsed.relocs('.rela.text',parsed.symbols)==prior_elf.relocs('.rela.text',prior_elf.symbols)=={};assert [x[1] for x in parsed.sections]==[x[1] for x in prior_elf.sections]==[0,1,4,2,3,3,1]
        (d/'actual.o').write_bytes(obj);rows.append({'fixture':name,'core_sha256':core.sha256,'actual_packet_sha256':sha(actual),'actual_text_sha256':sha(text),'actual_object_sha256':sha(obj),'actual_text_bytes':size,'actual_object_bytes':len(obj),'actual_max_frame':frame,'prior_text_sha256':sha(prev_text),'prior_text_bytes':len(prev_text),'prior_object_sha256':sha(prev),'actual_source_packet':source,'actual_lowerer':lower,'actual_container':container,'independent_oracle_cases':len(f['cases'])});print(json.dumps(rows[-1],sort_keys=True),flush=True)
    nf=struct.unpack_from('<Q',raw_fixture,8)[0];base=32+nf*32;call=base+128
    controls=[('wrong-magic',0,0),('bad-rank',32+24,nf),('wrong-block-count',32+8,2),('bad-call-target',call+32,nf),('recursive-call',call+32,0),('bad-call-argc',call+40,4),('bad-call-arg',call+8,99),('invalid-call-reserved',call+24,1),('comparison-in-leaf-profile',call,5),('nonret-term',base+16,2),('unreachable-body',call+32,1)]
    refusals=[]
    for name,at,value in controls:
        b=bytearray(raw_fixture);old=struct.unpack_from('<Q',b,at)[0];assert old!=value;struct.pack_into('<Q',b,at,value);status,q,w,row=invoke('lowerer',bytes(b),out/('refuse-'+name),2480);assert status==0xfffffffd and q==b'\xa5'*2480 and w==b'\x5a'*8;refusals.append({'name':name,**row,'actual_no_write':True})
    report={'actual_rows':rows,'actual_direct_proof':proofs,'actual_refusals':refusals,'actual_helper_calls':len(observations),'actual_old_target_bytes':sum(r['prior_text_bytes'] for r in rows),'actual_new_target_bytes':sum(r['actual_text_bytes'] for r in rows),'actual_target_execution':False,'physical_execution':False,'production':False};(out/'summary.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in report.items() if not isinstance(v,list)},sort_keys=True))
if __name__=='__main__':main()
