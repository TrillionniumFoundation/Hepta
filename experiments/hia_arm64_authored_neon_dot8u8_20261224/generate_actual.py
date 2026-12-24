"""Exact ordinary Core packet, HIA native 128-bit widening dot, stock ELF."""
import argparse,copy,hashlib,json,os,platform,shutil,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE.parent/'hia_aarch64_stock_pure_cfg_20261224'));sys.path.insert(0,str(HERE))
from qualify import caprun
from profile import admit,fixtures,MAX_DOT
from prove import prove
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import execute_program
from tools.qualify_hia_android_arm64_scalar import elf_function
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest();PIN={'lowerer':'c79a824ede24d7064edbf19e937d5897fe26c8e35f8fceefbb72dbe4db7552a7','container':'7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374','observer':'36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f','qemu':'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943','libc':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac','loader':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e','as':'4e623869baaf4e0e165573b095f0aedaf47fe26f000ea8f3288e1c1a582cc644'}
def main():
    p=argparse.ArgumentParser()
    for n in ('tool-root','helpers','lowerer-build','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();root=a.tool_root.resolve();h=a.helpers.resolve();out=a.out.resolve();cross=root/'usr/aarch64-linux-gnu';assert platform.machine()=='x86_64' and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024>=1<<30
    paths={'lowerer':a.lowerer_build.resolve()/'lowerer.so','container':h/'arm64_object_container.so','observer':h/'observer','qemu':root/'usr/bin/qemu-aarch64','libc':cross/'lib/libc.so.6','loader':cross/'lib/ld-linux-aarch64.so.1','as':root/'usr/bin/aarch64-linux-gnu-as'};assert {k:sha(v.read_bytes()) for k,v in paths.items()}==PIN;out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};calls=[]
    ref_env=dict(os.environ,LD_LIBRARY_PATH=str(root/'usr/lib/x86_64-linux-gnu'));r=subprocess.run([str(paths['as']),'-march=armv8.2-a+dotprod','-o',str(out/'reference.o'),str(HERE/'reference.S')],capture_output=True,env=ref_env,timeout=30);(out/'reference.stdout').write_bytes(r.stdout);(out/'reference.stderr').write_bytes(r.stderr);assert r.returncode==0 and not r.stdout and not r.stderr;ref=(out/'reference.o').read_bytes();assert sha(ref)=='ef613728aa571c7b94976272702c3ecdcf2a038d6d12918b79dec682fc3aee50';reference=Elf(ref,1);bad=subprocess.run([str(paths['as']),'-march=armv8-a','-o',str(out/'no-dotprod.o'),str(HERE/'reference.S')],capture_output=True,env=ref_env,timeout=30);(out/'no-dotprod.stdout').write_bytes(bad.stdout);(out/'no-dotprod.stderr').write_bytes(bad.stderr);assert bad.returncode!=0 and not bad.stdout and b'processor does not support' in bad.stderr and not (out/'no-dotprod.o').exists()
    def invoke(role,b,folder,cap,w=8,fill=90,outfill=165):
        assert 0<len(b)<=1<<20 and 0<cap<=1<<20 and 0<w<=1<<20;folder.mkdir();source=folder/'input.bin';source.write_bytes(b);raw=folder/'output.bin';ws=folder/'workspace.bin';o,g=caprun([str(paths['qemu']),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(paths['observer']),str(paths[role]),str(source),str(raw),str(ws),str(cap),str(w),str(fill),str(outfill),str(paths['libc'])],folder,env);q=json.loads(o);b_out=raw.read_bytes();scratch=ws.read_bytes();assert source.read_bytes()==b and len(b_out)==cap and len(scratch)==w and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds'];row={'role':role,'status':q['core_u32'],'input_sha256':sha(b),'output_sha256':sha(b_out),'workspace_sha256':sha(scratch),'stdout_sha256':g['stdout_sha256'],'exact_original_caps':True};calls.append(row);return q['core_u32'],b_out,scratch,row
    f=fixtures()[0];n=f['name'];d=out/n;d.mkdir();raw=(HERE/(n+'.hepta')).read_bytes();assembled=assemble_program(raw);core,wire=admit(f['document']);assert assembled.canonical_bytes==core.canonical_bytes;(d/'core.json').write_bytes(core.canonical_bytes);(d/'source-packet.bin').write_bytes(wire)
    for v in f['cases']:
        ans=execute_program(core,n,v['arguments'],max_steps=4096);assert ans['status']=='returned' and ans['values']==[v['expected']]
    source_refusals=[]
    for label in ('changed-shift-literal','removed-declared-trap','changed-scalar-product'):
        doc=copy.deepcopy(f['document']);fn=doc['functions'][0]
        if label=='changed-shift-literal':next(x for x in fn['blocks'][0]['ops'] if x['out'][0]['name']=='k1')['attrs']['value']=16
        elif label=='removed-declared-trap':fn['effects']=[]
        else:next(x for x in fn['blocks'][0]['ops'] if x['out'][0]['name']=='product0')['op']='int.add.wrap'
        try:admit(doc)
        except (AssertionError,ValueError,KeyError):source_refusals.append({'control':label,'no_native_packet':True})
        else:raise AssertionError('different source shape admitted')
    status,b,w,lower=invoke('lowerer',wire,d/'lower',2480);assert status==0;size,frame=struct.unpack_from('<2Q',b);assert size==28 and frame==0 and w==struct.pack('<Q',size+16) and b[size+16:]==b'\xa5'*(2480-size-16);text=b[16:16+size];(d/'actual.text').write_bytes(text);assert text==reference.body(n);pf=prove(f['document'],text)
    wireobj=struct.pack('<8Q',int.from_bytes(b'HIAA64O1','little'),1,len(n),size,0,0,0,0)+n.encode()+text;status,b,w,container=invoke('container',wireobj,d/'container',4104);assert status==0;extent=struct.unpack_from('<Q',b)[0];obj=b[8:8+extent];assert w==struct.pack('<Q',extent+8) and b[extent+8:]==b'\xa5'*(4104-extent-8) and elf_function(obj,n,size)==text;e=Elf(obj,1);assert len(e.defs)==1 and [z[1] for z in e.sections]==[0,1,4,2,3,3,1] and e.by_name['.rela.text'][1][5:10]==(0,3,1,8,24) and e.relocs('.rela.text',e.symbols)=={};(d/'actual.o').write_bytes(obj)
    row={'fixture':n,'actual_source_sha256':sha(raw),'core_sha256':core.sha256,'source_representation_packet_sha256':sha(wire),'actual_lowerer':lower,'actual_container':container,'actual_text_bytes':size,'actual_text_sha256':sha(text),'actual_object_bytes':extent,'actual_object_sha256':sha(obj),'actual_frame':frame,'actual_reference_text_equal':True,'actual_proof':pf,'independent_oracle_cases':len(f['cases']),'independent_cases_above_u16':sum(v['expected']>0xffff for v in f['cases']),'max_dot':MAX_DOT};print(json.dumps(row,sort_keys=True),flush=True)
    controls=[('wrong-magic',0,0),('wrong-version',8,2),('wrong-lane-width',16,16),('wrong-lane-count',24,4),('wrong-operation',32,2),('wrong-digest-0',40,0),('wrong-digest-1',48,0),('wrong-digest-2',56,0),('wrong-digest-3',64,0)];refusals=[]
    for n,at,v in controls:
        b=bytearray(wire);assert struct.unpack_from('<Q',b,at)[0]!=v;struct.pack_into('<Q',b,at,v);status,q,w,r=invoke('lowerer',bytes(b),out/('refuse-'+n),2480);assert status==0xfffffffd and q==b'\xa5'*2480 and w==b'\x5a'*8;refusals.append({'name':n,**r,'actual_no_write':True})
    for n,b in [('truncated',wire[:-1]),('trailing',wire+b'\x00')]:
        status,q,w,r=invoke('lowerer',b,out/('refuse-'+n),2480);assert status==0xfffffffd and q==b'\xa5'*2480 and w==b'\x5a'*8;refusals.append({'name':n,**r,'actual_no_write':True})
    data={'actual_row':row,'actual_refusals':refusals,'actual_source_admission_refusals':source_refusals,'actual_helper_calls':len(calls),'actual_reference_object_sha256':sha(ref),'actual_baseline_assembler_feature_refusal':{'exit':bad.returncode,'stderr_sha256':sha(bad.stderr),'target_object_absent':True},'host_packet_representation_only':True,'native_source_parser_claimed':False,'actual_target_code_executed':False,'physical_arm64':False, 'requires_explicit_guest_hwcap_mask':0x100003,'production':False};(out/'summary.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in data.items() if not isinstance(v,(list,dict))},sort_keys=True))
if __name__=='__main__':main()
