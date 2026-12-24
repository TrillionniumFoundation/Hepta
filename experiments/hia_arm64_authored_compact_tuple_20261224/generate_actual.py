"""Actual original native HCFG6403 packet, new register tuple machine, stock container."""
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
sha=lambda b:hashlib.sha256(b).hexdigest();PIN={'packet':'d8b7b18eea7e757a91c5d2160b5ba94362e4fbc7b2788b2b1a0e587727bdcb64','lowerer':'72334d9b05647a821aae1771e3783d4e444800a2f2d70531160e6c9344f3cf28','container':'7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374','observer':'36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f','qemu':'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943','libc':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac','loader':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e'}
def main():
    p=argparse.ArgumentParser()
    for n in ('tool-root','helpers','packet-build','lowerer-build','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();root=a.tool_root.resolve();h=a.helpers.resolve();out=a.out.resolve();cross=root/'usr/aarch64-linux-gnu';assert platform.machine()=='x86_64' and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024>=1<<30
    paths={'packet':a.packet_build.resolve()/'lowerer.so','lowerer':a.lowerer_build.resolve()/'lowerer.so','container':h/'arm64_object_container.so','observer':h/'observer','qemu':root/'usr/bin/qemu-aarch64','libc':cross/'lib/libc.so.6','loader':cross/'lib/ld-linux-aarch64.so.1'};assert {k:sha(v.read_bytes()) for k,v in paths.items()}==PIN;out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};calls=[]
    def invoke(role,b,folder,cap,w=8,fill=90,outfill=165):
        assert 0<len(b)<=1<<20 and 0<cap<=1<<20 and 0<w<=1<<20;folder.mkdir();source=folder/'input.bin';source.write_bytes(b);raw=folder/'output.bin';ws=folder/'workspace.bin';o,g=caprun([str(paths['qemu']),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(paths['observer']),str(paths[role]),str(source),str(raw),str(ws),str(cap),str(w),str(fill),str(outfill),str(paths['libc'])],folder,env);q=json.loads(o);b_out=raw.read_bytes();scratch=ws.read_bytes();assert source.read_bytes()==b and len(b_out)==cap and len(scratch)==w and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds'];r={'role':role,'status':q['core_u32'],'input_sha256':sha(b),'output_sha256':sha(b_out),'workspace_sha256':sha(scratch),'stdout_sha256':g['stdout_sha256'],'exact_original_caps':True};calls.append(r);return q['core_u32'],b_out,scratch,r
    rows=[];first=None;prev=HERE.parent/'hia_arm64_authored_tuple_calls_20261224/evidence';refs={r['fixture']:r for r in json.loads((prev/'actual-generation.json').read_bytes())['actual_accepted_rows']}
    for f in fixtures():
        n=f['name'];d=out/n;d.mkdir();core,wire=admit(f['document']);raw=core.canonical_bytes;(d/'core.json').write_bytes(raw)
        for v in f['cases']:
            ans=execute_program(core,n,v['arguments'],max_steps=4096);assert ans['status']=='returned' and ans['values']==[v['expected']]
        ws,key=arena_sizes(len(raw),CORE_MAX_NODES,CORE_MAX_DEPTH);status,b,w,packet=invoke('packet',raw,d/'source-packet',max(MAX_PACKET_BYTES,key),ws,0,0);assert status==len(wire) and b[:status]==wire;actual=b[:status];(d/'actual.packet').write_bytes(actual)
        if first is None:first=actual
        status,b,w,lower=invoke('lowerer',actual,d/'lower',2480);assert status==0;size,frame=struct.unpack_from('<2Q',b);assert 0<size<=2464 and size%4==0 and frame in (16,32,48,64,80) and w==struct.pack('<Q',size+16) and b[size+16:]==b'\xa5'*(2480-size-16);text=b[16:16+size];(d/'actual.text').write_bytes(text);proof=prove(f['document'],text)
        ref=refs[n];oldobj=(prev/'actual-generated'/(n+'.o')).read_bytes();assert sha(oldobj)==ref['actual_object_sha256'] and core.sha256==ref['canonical_core_sha256'];oldtext=elf_function(oldobj,n,ref['actual_text_bytes']);assert sha(oldtext)==ref['actual_text_sha256'] and size<len(oldtext)
        wireobj=struct.pack('<8Q',int.from_bytes(b'HIAA64O1','little'),1,len(n),size,0,0,0,0)+n.encode()+text;status,b,w,container=invoke('container',wireobj,d/'container',4104);assert status==0;extent=struct.unpack_from('<Q',b)[0];obj=b[8:8+extent];assert w==struct.pack('<Q',extent+8) and b[extent+8:]==b'\xa5'*(4104-extent-8) and elf_function(obj,n,size)==text;e=Elf(obj,1);assert len(e.defs)==1 and [x[1] for x in e.sections]==[0,1,4,2,3,3,1] and e.by_name['.rela.text'][1][5:10]==(0,3,1,8,24) and e.relocs('.rela.text',e.symbols)=={};(d/'actual.o').write_bytes(obj)
        row={'fixture':n,'core_sha256':core.sha256,'actual_packet_sha256':sha(actual),'actual_source_packet':packet,'actual_lowerer':lower,'actual_container':container,'actual_text_bytes':size,'actual_text_sha256':sha(text),'actual_object_bytes':extent,'actual_object_sha256':sha(obj),'actual_frame':frame,'prior_text_bytes':len(oldtext),'prior_text_sha256':sha(oldtext),'prior_object_sha256':sha(oldobj),'actual_proof':proof,'independent_oracle_cases':len(f['cases'])};rows.append(row);print(json.dumps(row,sort_keys=True),flush=True)
    nf=struct.unpack_from('<Q',first,8)[0];base=32+nf*48;void=base+128;pair=void+64;pairbase=base+384;voidbase=base+768
    controls=[('wrong-magic',0,0),('wrong-root-return-count',64,2),('wrong-void-call-result',void+24,1),('wrong-pair-call-result',pair+24,1),('wrong-pair-target',pair+32,0),('wrong-pair-argc',pair+40,1),('wrong-pair-return-arity',32+48+32,1),('undefined-pair-second-return',pairbase+32,99),('wrong-void-return-slot',voidbase+24,1),('unsupported-comparison',void+128,5)]
    refusals=[]
    for n,at,v in controls:
        b=bytearray(first);assert struct.unpack_from('<Q',b,at)[0]!=v;struct.pack_into('<Q',b,at,v);status,q,w,r=invoke('lowerer',bytes(b),out/('refuse-'+n),2480);assert status==0xfffffffd and q==b'\xa5'*2480 and w==b'\x5a'*8;refusals.append({'name':n,**r,'actual_no_write':True})
    data={'actual_rows':rows,'actual_refusals':refusals,'actual_helper_calls':len(calls),'actual_old_text_bytes':sum(r['prior_text_bytes'] for r in rows),'actual_new_text_bytes':sum(r['actual_text_bytes'] for r in rows),'actual_target_code_executed':False,'physical_arm64':False,'production':False};(out/'summary.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in data.items() if not isinstance(v,list)},sort_keys=True))
if __name__=='__main__':main()
