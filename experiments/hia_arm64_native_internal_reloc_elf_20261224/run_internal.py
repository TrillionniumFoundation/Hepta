"""Distinct native local/public internal CALL26 serializer, exact modular parent."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,platform,struct,subprocess,sys
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
PARENT=HERE.parent/'hia_arm64_authored_modular_pure_20261224';EVID=PARENT/'evidence'
sys.path.insert(0,str(PARENT))
from profile import fixtures,admit
from validate import bind,link_bind
from execute import prove
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from experiments.hia_arm64_host_scalar_codegen_20261224 import audit_link
from hepta.hia_machine_aarch64_elf import write_elf_object
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={'actual-generation.json':'4032c5c20d4c78a40e8a27f73fdcbd44eb3bcb8678739c55e4ca4fb72ddeb182','actual-linked-proof.json':'b6802eac3ebe77e908138adba8d8da8bcfbbe2237281d190c32d4ebdb1411486','actual-execution.json':'a9c9c387c410c5b4b78cc1cc5277c8de0c5854347eaca07436487d83a72474a9','independent-readback.json':'5069b04bbe3bf9824eb89830a64a232f10ad87a7287ab8fa9ed04c4cd04df902','actual-generated/hia_mod_a_entry.o':'c5b966adee75ca6fdb4e1557a5ff81147a85e52d7f218fd262f513954f634e87','actual-generated/hia_mod_a_helper.o':'c9be21068bb82d99110c8ce71155bbc3b6eeb449774784d91259fe477b4b0372','actual-generated/hia_mod_b_entry.o':'d7bbd3fcc6af970ef2c3d9768341bfb477642710ea805e930645bc2987348818','actual-generated/hia_mod_b_helper.o':'634fd7525895c7d53c5244986d88ad019c48d20d305d1c6dc56c4be9741dec3b'}
MAGIC=int.from_bytes(b'HIAA64I1','little');REFUSAL=0xfffffffd;READY=b'ORIGINAL_RESOURCE_GATES_READY\n'
# Explicit source module loading prevents colliding profile/readback modules.
wide=HERE.parent/'hia_arm64_authored_stream_register_dag_20261224'
assert sha((wide/'run_actual.py').read_bytes())=='6ba2b20e764d3bf0774939dadf202fa9ff9e56436ff54ab33e5eb525200cac27'
sys.path.insert(0,str(wide))
from run_actual import PIN_TOOL,PIN_PRIOR,caprun,run_subject,resource_ok
assert sha((wide/'readback.py').read_bytes())=='aff8eb7e871ff194a52e86a7c8c40dad9c5051529ce797523cdab9cef8186855'
spec=importlib.util.spec_from_file_location('exact_wide_readback',wide/'readback.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);exact_link=m.exact_link
HELPERS={'container':'bf4e6a4a2f3d842a9715f39ae5c8c1d55d1bd48a0b018cc72d9efb2f91d677d3','object':'aa07599962d8b2ff7efc977d35d1d8e08ffed942d72fbb89e5965417623fc872','observer':'36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f','libc':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac','loader':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e'}
def gates(raw,err,g,ready):
    want={'Max address space':'268435456','Max core file size':'0','Max cpu time':'10','Max file size':'16777216','Max open files':'32','Max stack size':'8388608'}
    assert raw.startswith(ready) and not err and g['stdout_sha256']==sha(raw) and g['stderr_sha256']==sha(err)
    assert g['actual_exit']==0 and g['actual_guest_ready'] and g['released'] and g['actual_host_limits']=={k:{'exact':True,'soft':v,'hard':v} for k,v in want.items()}
    return raw[len(ready):]
def prior(actual,linked):
    assert all(sha((EVID/k).read_bytes())==h for k,h in PINS.items())
    g=json.loads((EVID/'actual-generation.json').read_bytes());p=json.loads((EVID/'actual-linked-proof.json').read_bytes());x=json.loads((EVID/'actual-execution.json').read_bytes());elf=(linked/'observer.elf').read_bytes()
    assert sha(elf)==x['actual_linked_elf_sha256']=='4519ecd5340cc8bbe9701c4f21d3fa9f2fd6e47070f2b02614daba0e6b3b873c' and (actual/'summary.json').read_bytes()==(EVID/'actual-generation.json').read_bytes() and (linked/'proof.json').read_bytes()==(EVID/'actual-linked-proof.json').read_bytes()
    result=[]
    for f,r,pp,lr in zip(fixtures(),g['actual_accepted_rows'],p['actual_proof_rows'],p['actual_link_relocations']):
        n,m=[v['name'] for v in f['cases']];folder=actual/n;core,packet=admit(f['workspace']);assert core.sha256==r['canonical_core_sha256'] and core.canonical_bytes==(folder/'core.json').read_bytes()
        source=folder/'source-packet';lower=folder/'lower';objs=[(EVID/'actual-generated'/(s+'.o')).read_bytes() for s in (n,m)]
        assert packet==(folder/'actual.packet').read_bytes() and packet==(source/'output.bin').read_bytes()[:len(packet)] and (source/'input.bin').read_bytes()==core.canonical_bytes and (lower/'input.bin').read_bytes()==packet
        for d,key in ((source,'actual_source_packet'),(lower,'actual_lowerer'),(folder/'caller-container','actual_caller_container'),(folder/'callee-container','actual_callee_container')):
            old=r[key];assert (sha((d/'input.bin').read_bytes()),sha((d/'output.bin').read_bytes()),sha((d/'workspace.bin').read_bytes()))==(old['input_sha256'],old['actual_output_sha256'],old['actual_workspace_sha256'])
            gt=json.loads((d/'gate.json').read_bytes());q=json.loads(gates((d/'guest.stdout').read_bytes(),(d/'guest.stderr').read_bytes(),gt,READY));assert q['core_u32']==old['actual_status']==(len(packet) if key=='actual_source_packet' else 0) and gt['stdout_sha256']==old['actual_stdout_sha256'] and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
        raw=(lower/'output.bin').read_bytes();site=r['actual_objects'][0]['relocation']['site'];assert struct.unpack_from('<4Q',raw)==(288,288,site,80)
        texts=[raw[32:320],raw[320:608]]
        for i,k in enumerate(('caller-container','callee-container')):
            q=(folder/k/'output.bin').read_bytes();size=struct.unpack_from('<Q',q)[0];assert q[8:8+size]==objs[i] and (folder/k/'input.bin').read_bytes().endswith(texts[i])
        assert bind(*objs,n,m,site,texts)==r['actual_objects'];lt,rr=link_bind(elf,*objs,n,m,site);assert rr==lr and prove(core.as_dict(),b''.join(lt))==pp
        result.append({'fixture':f,'source':core.as_dict(),'source_sha256':core.sha256,'root':n,'callee':m,'texts':texts,'site':site,'parent_proof':pp,'parent_linked_texts':lt,'parent_objects':[sha(b) for b in objs]})
    assert len(result)==2
    return result
def packet(n,m,a,b,site,public,al=16,addend=0):
    return struct.pack('<10Q',MAGIC,1,al,len(n),len(m),len(a),len(b),site,public,addend)+n+m+a+b
def wire(r,pub,al):
    return packet(r['root'].encode(),r['callee'].encode(),*r['texts'],r['site'],pub,al)
def exact_object(obj,r,pub,al):
    n,m=r['root'],r['callee'];a,b=r['texts'];site=r['site'];defs=[{'name':n,'offset':0,'size':len(a),'global':True},{'name':m,'offset':len(a),'size':len(b),'global':bool(pub)}];rel=[{'offset':site,'symbol':m,'type':283,'addend':0}]
    assert obj==write_elf_object(a+b,defs,rel,text_alignment=al)
    e=Elf(obj,1);assert e.body(n)==a and e.body(m)==b and set(e.defs)=={n,m} and e.relocs('.rela.text',e.symbols)=={site:(283,m,0)} and e.by_name['.symtab'][1][7]==(3 if pub else 4)
    indices={v[0]:i for i,v in enumerate(e.symbols)};assert (len(e.symbols),e.symbols[indices[m]],e.symbols[indices[n]])==(5,(m,18 if pub else 2,0 if pub else 2,1,len(a),len(b)),(n,18,0,1,0,len(a)))
    assert e.data(e.by_name['.rela.text'][1])==struct.pack('<QQq',site,(indices[m]<<32)|283,0)
    assert e.data(e.by_name['.strtab'][1])==b'\0$x\0'+b''.join(x.encode()+b'\0' for x in sorted((n,m)))
    return {'object_sha256':sha(obj),'object_bytes':len(obj),'text_sha256':sha(a+b),'public_callee':bool(pub),'alignment':al,'caller':n,'callee':m,'actual_relocation_offset':site,'actual_relocation_type':283,'actual_relocation_target_index':indices[m],'actual_stock_full_object_equal':True}
def controls(r):
    b=wire(r,0,16);n,m=r['root'].encode(),r['callee'].encode();a,c=r['texts'];start=80+len(n)+len(m);site=r['site']
    def change(off,q):
        x=bytearray(b);struct.pack_into('<Q',x,off,q);return bytes(x)
    def wordmut(off,val):
        x=bytearray(b);struct.pack_into('<I',x,off,val);return bytes(x)
    return [(k,change(off,q),4104,8) for k,off,q in [('magic',0,0),('version',8,2),('alignment',16,8),('caller-name-empty',24,0),('callee-name-129',32,129),('caller-len-0',40,0),('callee-len-unaligned',48,7),('site-unaligned',56,site+1),('site-past-caller',56,len(a)),('bad-visibility',64,2),('nonzero-addend',72,1)]]+[
        ('duplicate-name',packet(n,n,a,c,site,0),4104,8),('invalid-name',packet(b'1bad',m,a,c,site,0),4104,8),('non-BL-placeholder',wordmut(start+site,0xd503201f),4104,8),('nonzero-BL-placeholder',wordmut(start+site,0x94000001),4104,8),('extra-BL-site',wordmut(start+len(a),0x94000000),4104,8),('trailing',b+b'x',4104,8),('truncated',b[:-1],4104,8),('output-cap',b,4103,8),('workspace-cap',b,4104,7)]
def geometry():
    n,m,a,b,site=z3.Ints('n m a b site');t=a+b;rel=(64+t+7)/8*8;sy=rel+24;st=sy+120;names=st+6+n+m;note=names+60;hdr=(note+7)/8*8;ext=hdr+448
    q=z3.Solver();q.set(timeout=10000);q.add(n>=1,n<=128,m>=1,m<=128,a>=4,b>=4,t<=2464,a%4==0,b%4==0,site>=0,site<=a-4,site%4==0,z3.Not(z3.And(80+n+m+t<=2800,64+t<=rel,rel%8==0,rel+24==sy,sy+120==st,site+4<=a,t<=2464,ext<=4096)))
    assert q.check()==z3.unsat;return {'actual_result':'UNSAT','query_sha256':sha(q.sexpr().encode()),'scope':'bounded complete geometry and caller site'}
def fixture(r,pub):
    work=r['fixture']['cases'][:(2 if pub else 1)];f=[]
    for i,c in enumerate(work):
        for v in c['cases']:f.append(struct.pack('<5Q',i,*v['arguments'],0x123456789abcdef0,v['expected']))
    return b'HIAWDAG1'+struct.pack('<2Q',len(f),len(work))+b''.join(f),[x['name'] for x in work],len(f)
def candidates(rows):
    result=[]
    for r in rows:
        for reverse in (False,True):
            q=r if not reverse else {**r,'root':'ZInternal_'+r['root'],'callee':'AInternal_'+r['callee']}
            for pub in (0,1):result.append((r['root']+'-rev'+str(int(reverse))+'-pub'+str(pub),q,pub,64 if reverse else 16))
    return result
def main():
    p=argparse.ArgumentParser()
    for k in ('tool-root','helpers','build','prior-harness','parent-actual','parent-linked','out'):p.add_argument('--'+k,type=Path,required=True)
    args=p.parse_args();root=args.tool_root.resolve();h=args.helpers.resolve();build=args.build.resolve();prior_h=args.prior_harness.resolve();out=args.out.resolve()
    assert platform.machine()=='x86_64' and not out.exists();resource_ok(out.parent)
    assert all(sha((root/k).read_bytes())==v for k,v in PIN_TOOL.items()) and all(sha((prior_h/k).read_bytes())==v for k,v in PIN_PRIOR.items())
    usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';qemu=usr/'bin/qemu-aarch64';gcc=usr/'bin/aarch64-linux-gnu-gcc-14'
    paths={'container':build/'lowerer.so','object':build/'lowerer.o','observer':h/'observer','libc':lib/'libc.so.6','loader':lib/'ld-linux-aarch64.so.1'}
    assert {k:sha(v.read_bytes()) for k,v in paths.items()}==HELPERS
    audit_link.INVENTORIES['native_internal_reloc_elf']=(12,70,11);build_report=json.loads((build/'build.json').read_bytes());assert audit_link.audit(paths['object'].read_bytes(),paths['container'].read_bytes(),'native_internal_reloc_elf')==build_report['actual_independent_link_audit']
    rows=prior(args.parent_actual,args.parent_linked);geo=geometry();chosen=candidates(rows);out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};host=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'))
    for k in PIN_PRIOR:(out/k).write_bytes((prior_h/k).read_bytes())
    def invoke(body,folder,cap=4104,w=8):
        resource_ok(out);assert 0<len(body)<=1<<20 and 0<cap<=1<<20 and 0<w<=1<<20;folder.mkdir();source=folder/'input.bin';source.write_bytes(body);raw=folder/'output.bin';ws=folder/'workspace.bin'
        o,g=caprun([str(qemu),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(paths['observer']),str(paths['container']),str(source),str(raw),str(ws),str(cap),str(w),'90','165',str(paths['libc'])],folder,env);q=json.loads(o);b=raw.read_bytes();scratch=ws.read_bytes()
        assert source.read_bytes()==body and len(b)==cap and len(scratch)==w and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
        return q['core_u32'],b,scratch,{'status':q['core_u32'],'input_sha256':sha(body),'output_sha256':sha(b),'workspace_sha256':sha(scratch),'actual_gate':g,'output_cap':cap,'workspace_cap':w}
    outputs=[]
    for name,r,pub,al in chosen:
        folder=out/name;folder.mkdir();st,b,w,record=invoke(wire(r,pub,al),folder/'serialize');assert st==0
        size=struct.unpack_from('<Q',b)[0];assert 0<size<=4096 and w==struct.pack('<Q',size+8) and b[size+8:]==b'\xa5'*(4104-size-8);obj=b[8:8+size];m=exact_object(obj,r,pub,al);(folder/'actual-native-serialized.o').write_bytes(obj)
        f,ns,count=fixture(r,pub);(folder/'fixture.bin').write_bytes(f)
        outputs.append({'name':name,'actual_object':m,'serializer':record,'actual_parent_source_sha256':r['source_sha256'],'actual_parent_object_shas':r['parent_objects'],'fixture_sha256':sha(f)})
        print('native internal CALL26 object',name,len(obj),flush=True)
    refuses=[]
    for label,b,cap,w in controls(rows[0]):
        st,ob,wb,rec=invoke(b,out/('refusal-'+label),cap,w);assert st==REFUSAL and ob==b'\xa5'*cap and wb==b'\x5a'*w,label;refuses.append({'control':label,'actual_no_write':True,**rec})
    flags=[str(gcc),'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax']
    def run(cmd,folder,tag,timeout=35):
        r=subprocess.run(cmd,capture_output=True,cwd=out,env=host,timeout=timeout);(folder/(tag+'.stdout')).write_bytes(r.stdout);(folder/(tag+'.stderr')).write_bytes(r.stderr);assert r.returncode==0 and not r.stderr,(tag,r.returncode,r.stderr.decode(errors='replace'));return r.stdout
    for row,(name,r,pub,al) in zip(outputs,chosen):
        resource_ok(out);folder=out/name;objpath=folder/'actual-native-serialized.o';obj=objpath.read_bytes();assert sha(obj)==row['actual_object']['object_sha256']
        f,_,count=fixture(r,pub);ns=[r['root'],r['callee']][:1+pub];header=out/(name+'.h');header.write_text(''.join('extern uint64_t '+n+'(uint64_t,uint64_t);\n' for n in ns)+'static const leaf_fn funcs[]={'+','.join(ns)+'};\n')
        exe=folder/'observer.elf';assert not run(flags+[f'-DSUBJECT_HEADER="{header.name}"','observe.c','abi.S',str(objpath),'-o',str(exe)],folder,'target-link')
        lf=folder/'link.json';run([sys.executable,'-B',str(out/'verify_link.py'),str(objpath),str(exe),str(lf),sha(obj),ns[0]],folder,'target-audit',timeout=15);li=json.loads(lf.read_bytes())
        assert li['relocations']==1 and li['internal_CALL26']==1 and li['all_exact_function_spans']==2
        u,x=exact_link(obj,exe.read_bytes(),li,ns[0]);lt=[x.body(r['root']),x.body(r['callee'])];assert lt==r['parent_linked_texts']
        pp=prove(r['source'],b''.join(lt));assert pp==r['parent_proof']
        fp=folder/'fixture.bin';assert f==fp.read_bytes() and sha(f)==row['fixture_sha256'];td=folder/'target';td.mkdir()
        command=[str(qemu),'-cpu','max',str(exe),str(fp),str(li['linked_text_file_offset']),str(li['text_bytes']),str(li['tree_symbol_offset']),str(count)]
        body,gate=run_subject(command,td,env);assert body==f'PASS rows={count} native_calls={count} full_loaded_text_equal=1 ABI=1\n'.encode()
        assert sha(exe.read_bytes())==li['linked_executable_sha256'] and objpath.read_bytes()==obj
        row.update(actual_link=li,actual_linked_source_proof=pp,actual_target_gate=gate,actual_target_calls=count)
        print('native internal CALL26 ABI',name,count,flush=True)
    data={'schema':'hepta.audit.hia-arm64-native-internal-reloc-elf.v1','exact_prior_evidence_pins':PINS,'prior_native_module_pair_graphs_replayed':2,'prior_all_input_proof_results_replayed':4,'new_geometry_proof':geo,'build':build_report,'actual_helper_pins':HELPERS,'actual_tool_pins':PIN_TOOL,'prior_harness_pins':PIN_PRIOR,'actual_native_objects':len(outputs),'actual_native_serializer_calls':len(outputs)+len(refuses),'actual_atomic_refusals':len(refuses),'actual_target_ABI_calls':sum(r['actual_target_calls'] for r in outputs),'actual_target_linked_source_proof_count':sum(len(r['actual_linked_source_proof']['function_results']) for r in outputs),'actual_rows':outputs,'actual_refusals':refuses,'actual_local_or_public_callee_link':True,'actual_exact_one_internal_CALL26_per_object':True,'physical_execution':False,'production':False}
    (out/'summary.json').write_text(json.dumps(data,sort_keys=True,indent=2)+'\n');print({k:v for k,v in data.items() if type(v) in (int,bool)})
if __name__=='__main__':main()
