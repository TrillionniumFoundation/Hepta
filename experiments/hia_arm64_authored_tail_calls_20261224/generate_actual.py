"""Native HCFG6402 source packet, prior compact BL and new tail B actual comparison."""
import argparse,hashlib,importlib.util,json,os,platform,shutil,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE.parent/'hia_aarch64_stock_pure_cfg_20261224'));sys.path.insert(0,str(HERE))
from qualify import caprun
from profile import admit,fixtures,old
from prove import prove
from hepta.hia_program import execute_program
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_arm64_scalar_packet_native import CORE_MAX_NODES,CORE_MAX_DEPTH,MAX_PACKET_BYTES
from tools.qualify_hia_android_arm64_scalar import elf_function
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest()
PIN={'packet':'997b1c94e300178b9743f5753a49a26364751585ffc971998826067db9a03b44','old':'89bcb357157a5c2e33d1d29adaa9fb8a1cae748ac51d74f345d0c735f3b85702','tail':'c441cb239eb5c14fcb754329e60c191a6a3f1ab12eda69bfc032c9d3359d2c37','container':'7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374','observer':'36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f','qemu':'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943','libc':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac','loader':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e'}
def prior_proof(doc,text):
    # Exact immutable previous verifier and its prior source admission, not a
    # reimplementation. Scope module binding for importing it only.
    path=HERE.parent/'hia_arm64_authored_compact_calls_20261224/prove.py';saved=sys.modules['profile']
    try:
        sys.modules['profile']=old;spec=importlib.util.spec_from_file_location('immutable_compact_proof',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m.prove(doc,text)
    finally:sys.modules['profile']=saved

def main():
    p=argparse.ArgumentParser()
    for n in ('tool-root','helpers','packet-build','old-build','tail-build','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();root=a.tool_root.resolve();h=a.helpers.resolve();out=a.out.resolve();cross=root/'usr/aarch64-linux-gnu';assert platform.machine()=='x86_64' and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024>=1<<30
    paths={'packet':a.packet_build.resolve()/'lowerer.so','old':a.old_build.resolve()/'lowerer.so','tail':a.tail_build.resolve()/'lowerer.so','container':h/'arm64_object_container.so','observer':h/'observer','qemu':root/'usr/bin/qemu-aarch64','libc':cross/'lib/libc.so.6','loader':cross/'lib/ld-linux-aarch64.so.1'};assert {k:sha(v.read_bytes()) for k,v in paths.items()}==PIN;out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};calls=[]
    def invoke(role,b,folder,cap,w=8,fill=90,outfill=165):
        assert 0<len(b)<=1<<20 and 0<cap<=1<<20 and 0<w<=1<<20;folder.mkdir();source=folder/'input.bin';source.write_bytes(b);raw=folder/'output.bin';ws=folder/'workspace.bin';o,g=caprun([str(paths['qemu']),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(paths['observer']),str(paths[role]),str(source),str(raw),str(ws),str(cap),str(w),str(fill),str(outfill),str(paths['libc'])],folder,env)
        q=json.loads(o);b_out=raw.read_bytes();scratch=ws.read_bytes();assert source.read_bytes()==b and len(b_out)==cap and len(scratch)==w and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds'];r={'role':role,'status':q['core_u32'],'input_sha256':sha(b),'output_sha256':sha(b_out),'workspace_sha256':sha(scratch),'stdout_sha256':g['stdout_sha256'],'exact_original_caps':True};calls.append(r);return q['core_u32'],b_out,scratch,r
    rows=[];first=None
    for f in fixtures():
        n=f['name'];d=out/n;d.mkdir();core,wire=admit(f['document']);raw=core.canonical_bytes;(d/'core.json').write_bytes(raw)
        for v in f['cases']:
            ans=execute_program(core,n,v['arguments'],max_steps=4096);assert ans['status']=='returned' and ans['values']==[v['expected']]
        ws,key=arena_sizes(len(raw),CORE_MAX_NODES,CORE_MAX_DEPTH);status,b,w,packet=invoke('packet',raw,d/'source-packet',max(MAX_PACKET_BYTES,key),ws,0,0);assert status==len(wire) and b[:status]==wire;actual=b[:status];(d/'actual.packet').write_bytes(actual)
        if first is None:first=actual
        outputs={}
        for role in ('old','tail'):
            status,b,w,lower=invoke(role,actual,d/role,2480);assert status==0;size,frame=struct.unpack_from('<2Q',b);assert 0<size<=2464 and size%4==0 and ((frame==0) if role=='tail' else frame in (16,32,48,64,80)) and w==struct.pack('<Q',size+16) and b[size+16:]==b'\xa5'*(2480-size-16);text=b[16:16+size];(d/(role+'.text')).write_bytes(text);proof=prove(f['document'],text) if role=='tail' else prior_proof(f['document'],text)
            framewire=struct.pack('<8Q',int.from_bytes(b'HIAA64O1','little'),1,len(n),size,0,0,0,0)+n.encode()+text;status,b,w,container=invoke('container',framewire,d/(role+'-container'),4104);assert status==0;extent=struct.unpack_from('<Q',b)[0];obj=b[8:8+extent];assert w==struct.pack('<Q',extent+8) and b[extent+8:]==b'\xa5'*(4104-extent-8) and elf_function(obj,n,size)==text;e=Elf(obj,1);assert len(e.defs)==1 and [x[1] for x in e.sections]==[0,1,4,2,3,3,1] and e.by_name['.rela.text'][1][5:10]==(0,3,1,8,24) and e.relocs('.rela.text',e.symbols)=={};(d/(role+'.o')).write_bytes(obj)
            outputs[role]={'actual_text_bytes':size,'actual_text_sha256':sha(text),'actual_object_bytes':extent,'actual_object_sha256':sha(obj),'actual_frame':frame,'actual_lowerer':lower,'actual_container':container,'actual_proof':proof}
        assert outputs['tail']['actual_text_bytes']<outputs['old']['actual_text_bytes'];rows.append({'fixture':n,'core_sha256':core.sha256,'actual_packet_sha256':sha(actual),'actual_source_packet':packet,'outputs':outputs,'independent_oracle_cases':len(f['cases'])});print(json.dumps(rows[-1],sort_keys=True),flush=True)
    nf=struct.unpack_from('<Q',first,8)[0];base=32+nf*32;rec=base+128
    controls=[('wrong-magic',0,0),('wrong-block-count',40,2),('wrong-rank',56,nf),('recursive-target',rec+32,0),('wrong-arity',rec+40,2),('invalid-arg',rec+8,99),('nonterminal-result',base+24,0),('wrong-reserved',rec+24,1),('nonreturn-term',base+16,2)]
    refusals=[]
    for n,at,v in controls:
        b=bytearray(first);assert struct.unpack_from('<Q',b,at)[0]!=v;struct.pack_into('<Q',b,at,v);status,q,w,r=invoke('tail',bytes(b),out/('refuse-'+n),2480);assert status==0xfffffffd and q==b'\xa5'*2480 and w==b'\x5a'*8;refusals.append({'name':n,**r,'actual_no_write':True})
    # Exact valid prior nonterminal ordinary alpha Core packet is genuinely
    # accepted by old compact profile but refused by terminal-tail scope.
    original=old.fixtures()[0];_,not_tail=old.admit(original['document']);status,q,w,r=invoke('tail',not_tail,out/'refuse-nonterminal-original-alpha',2480);assert status==0xfffffffd and q==b'\xa5'*2480 and w==b'\x5a'*8;refusals.append({'name':'nonterminal-original-alpha',**r,'actual_no_write':True})
    data={'actual_rows':rows,'actual_refusals':refusals,'actual_helper_calls':len(calls),'actual_old_text_bytes':sum(r['outputs']['old']['actual_text_bytes'] for r in rows),'actual_tail_text_bytes':sum(r['outputs']['tail']['actual_text_bytes'] for r in rows),'actual_target_code_executed':False,'physical_arm64':False,'production':False};(out/'summary.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in data.items() if not isinstance(v,list)},sort_keys=True))
if __name__=='__main__':main()
