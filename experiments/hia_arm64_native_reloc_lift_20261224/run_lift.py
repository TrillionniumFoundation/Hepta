"""Actual bounded native lift of prior resolved compact-call AArch64 words."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,platform,shutil,struct,subprocess,sys
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
PARENT=HERE.parent/'hia_arm64_authored_compact_calls_20261224';EVID=PARENT/'evidence'
sys.path.insert(0,str(PARENT))
from profile import fixtures,admit
from prove import prove
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from experiments.hia_arm64_host_scalar_codegen_20261224 import audit_link
from hepta.hia_machine_aarch64_elf import write_elf_object
from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
from tools.qualify_hia_macos_arm64_scalar import _fixture_include
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={'actual-generation.json':'00c6ad9b11745258edbcb74cf649625dceabce7d49edc60e5a7747f9df615118','actual-execution.json':'0b2fa1fc2f65ea0f1c7d09570c19d7a485d756bd5989d61389a05c9759ba87ed','independent-readback.json':'2eb322da48eda8f46f6d3000958c801f8e5e331235d640463a10d43dc70529cd','actual-generated/alpha.o':'b840de1bf348ea4786bc8b8037927f36d12d48ba49ee9e642685dffe70066f5e','actual-generated/zeta.o':'521c6f5de31934fb73c227b34ff85fff8d3c22e3ad4bd1e0466254cf54399d69'}
MAGIC=int.from_bytes(b'HIAA64L1','little');REFUSAL=0xfffffffd;READY=b'ORIGINAL_RESOURCE_GATES_READY\n';NAME_ID={'alpha':1,'beta':2,'gamma':3,'zeta':4}
wide=HERE.parent/'hia_arm64_authored_stream_register_dag_20261224'
assert sha((wide/'run_actual.py').read_bytes())=='6ba2b20e764d3bf0774939dadf202fa9ff9e56436ff54ab33e5eb525200cac27'
sys.path.insert(0,str(wide))
from run_actual import PIN_TOOL,PIN_PRIOR,caprun,resource_ok
assert sha((wide/'readback.py').read_bytes())=='aff8eb7e871ff194a52e86a7c8c40dad9c5051529ce797523cdab9cef8186855'
spec=importlib.util.spec_from_file_location('exact_wide_readback',wide/'readback.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);exact_link=m.exact_link
HELPERS={'container':'b7d7441f7a162bbba9964efec66ff74aa4c3aa5735bb9c719b29afb957d6958d','object':'789412708509e1ba929e79df2b6f5663ad71dbfa4ea87a008e2ad9cf4ad05f23','observer':'36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f','libc':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac','loader':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e'}
def gates(raw,err,g,ready):
    want={'Max address space':'268435456','Max core file size':'0','Max cpu time':'10','Max file size':'16777216','Max open files':'32','Max stack size':'8388608'}
    assert raw.startswith(ready) and not err and g['stdout_sha256']==sha(raw) and g['stderr_sha256']==sha(err)
    assert g['actual_exit']==0 and g['actual_guest_ready'] and g['released'] and g['actual_host_limits']=={k:{'exact':True,'soft':v,'hard':v} for k,v in want.items()}
    return raw[len(ready):]
def prior(actual,linked):
    assert all(sha((EVID/k).read_bytes())==h for k,h in PINS.items())
    g=json.loads((EVID/'actual-generation.json').read_bytes());x=json.loads((EVID/'actual-execution.json').read_bytes());elf=(linked/'observer.elf').read_bytes()
    assert sha(elf)==x['actual_linked_elf_sha256']=='1c2a74e746d78831255183215b3298b7d862ccbb3d8d4500bc51de49d4411b09' and (actual/'summary.json').read_bytes()==(EVID/'actual-generation.json').read_bytes() and (linked/'summary.json').read_bytes()==(EVID/'actual-execution.json').read_bytes()
    result=[]
    def call(d,r):
        i,b,w=[(d/k).read_bytes() for k in ('input.bin','output.bin','workspace.bin')];assert (sha(i),sha(b),sha(w))==(r['input_sha256'],r['output_sha256'],r['workspace_sha256'])
        gt=json.loads((d/'gate.json').read_bytes());q=json.loads(gates((d/'guest.stdout').read_bytes(),(d/'guest.stderr').read_bytes(),gt,READY))
        assert q['core_u32']==r['status'] and gt['stdout_sha256']==r['actual_stdout_sha256'] and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
        return i,b,w
    for f,r,pp in zip(fixtures(),g['actual_rows'],g['actual_direct_proof']):
        n=f['name'];folder=actual/n;core,packet=admit(f['document']);assert core.sha256==r['core_sha256'] and core.canonical_bytes==(folder/'core.json').read_bytes()
        i,b,w=call(folder/'source-packet',r['actual_source_packet']);assert i==core.canonical_bytes and r['actual_source_packet']['status']==len(packet) and b[:len(packet)]==packet==(folder/'actual.packet').read_bytes()
        i,b,w=call(folder/'lower',r['actual_lowerer']);assert i==packet;size,frame=struct.unpack_from('<2Q',b);text=b[16:16+size];assert size==r['actual_text_bytes'] and frame==r['actual_max_frame']==48 and w==struct.pack('<Q',size+16) and b[16+size:]==b'\xa5'*(2480-size-16) and text==(folder/'actual.text').read_bytes() and sha(text)==r['actual_text_sha256']
        i,b,w=call(folder/'container',r['actual_container']);extent=struct.unpack_from('<Q',b)[0];obj=b[8:8+extent];assert i[64+len(n):]==text and w==struct.pack('<Q',extent+8) and obj==(EVID/'actual-generated'/(n+'.o')).read_bytes()==(folder/'actual.o').read_bytes()==(linked/(n+'.o')).read_bytes()
        q=Elf(obj,1);assert q.body(n)==text and not q.relocs('.rela.text',q.symbols) and elf_function(elf,n,len(text),executable=True)==text
        proof=prove(f['document'],text);assert {'fixture':n,**proof}==pp
        entries=proof['actual_complete_function_ranges'];rank=[struct.unpack_from('<4Q',packet,32+32*i)[3] for i in range(len(entries))]
        records=[(NAME_ID[e['function']],e['actual_end']-e['actual_start'],rank[i]) for i,e in enumerate(entries)]
        edges=[(z['actual_pc'],z['callee'],z['actual_target']) for e in entries for z in e['actual_call_targets']]
        assert [e['actual_start'] for e in entries]==[sum(r[1] for r in records[:i]) for i in range(len(entries))]
        result.append({'fixture':f,'source_sha256':core.sha256,'records':records,'proof':proof,'edges':edges,'text':text,'old_object_sha256':sha(obj)})
    assert len(result)==2 and sum(len(r['edges']) for r in result)==7 and sum(r['proof']['all_input_UNSAT'] for r in result)==112
    return result
def wire(r,pub,al):
    records=r['records'];text=r['text'];return struct.pack('<8Q',MAGIC,1,len(records),len(text),al,pub,0,0)+b''.join(struct.pack('<3Q',*x) for x in records)+text
def candidates(rows):
    return [(r['fixture']['name']+'-pub'+str(pub),r,pub,al) for r in rows for pub,al in [(1,16),(3,64)]]
def exact_object(obj,r,pub,al):
    original=r['text'];expected=bytearray(original);defs=[];rel=[];ranges=r['proof']['actual_complete_function_ranges']
    for i,fr in enumerate(ranges):defs.append({'name':fr['function'],'offset':fr['actual_start'],'size':fr['actual_end']-fr['actual_start'],'global':bool((pub>>i)&1)})
    for pc,callee,target in r['edges']:
        w=struct.unpack_from('<I',original,pc)[0];delta=(w&0x3ffffff);delta=delta-(1<<26) if delta&(1<<25) else delta
        assert w>>26==37 and pc+4*delta==target and any(f['name']==callee and f['offset']==target for f in defs)
        struct.pack_into('<I',expected,pc,0x94000000);rel.append({'offset':pc,'symbol':callee,'type':283,'addend':0})
    assert obj==write_elf_object(bytes(expected),defs,rel,text_alignment=al)
    e=Elf(obj,1);assert e.data(e.by_name['.text'][1])==bytes(expected) and e.relocs('.rela.text',e.symbols)=={x['offset']:(283,x['symbol'],0) for x in rel}
    local=sorted([x for x in defs if not x['global']],key=lambda x:x['name']);glob=sorted([x for x in defs if x['global']],key=lambda x:x['name'])
    assert e.symbols==[('',0,0,0,0,0),('',3,0,1,0,0),('$x',0,0,1,0,0)]+[(x['name'],2,2,1,x['offset'],x['size']) for x in local]+[(x['name'],18,0,1,x['offset'],x['size']) for x in glob]
    assert e.by_name['.symtab'][1][7]==3+len(local) and e.data(e.by_name['.strtab'][1])==b'\0$x\0'+b''.join(x['name'].encode()+b'\0' for x in sorted(defs,key=lambda x:x['name']))
    return {'object_sha256':sha(obj),'object_bytes':len(obj),'text_sha256':sha(bytes(expected)),'original_resolved_text_sha256':sha(original),'symbol_definitions':defs,'relocations':rel,'stock_full_byte_equality':True,'public_mask':pub,'alignment':al}
def controls(r):
    b=wire(r,1,16);start=64+24*len(r['records']);pc=r['edges'][0][0]
    def change(off,q):
        a=bytearray(b);struct.pack_into('<Q',a,off,q);return bytes(a)
    def insn(off,w):
        a=bytearray(b);struct.pack_into('<I',a,start+off,w);return bytes(a)
    return [(k,change(off,q),4104,8) for k,off,q in [('magic',0,0),('version',8,2),('count0',16,0),('count5',16,5),('text0',24,0),('unaligned-text',24,7),('alignment',32,8),('private-first',40,2),('all-public',40,7),('mask-overflow',40,9),('reserved0',48,1),('reserved1',56,1),('name0',64,0),('name5',64,5),('size0',72,0),('size-unaligned',72,3),('rank-invalid',80,4),('rank-no-descend',80,0),('duplicate-name',88,r['records'][0][0])]]+[
        ('unresolved-zero-BL',insn(pc,0x94000000),4104,8),('target-mid-instruction-range',insn(pc,0x94000001),4104,8),('target-outside-text',insn(pc,0x97ffff00),4104,8),('trailing',b+b'x',4104,8),('truncated',b[:-1],4104,8),('output-cap',b,4103,8),('workspace-cap',b,4104,7)]
def geometry():
    n,t,r,i=z3.Ints('n t r i');rela=(64+t+7)/8*8;sym=rela+24*r;st=sym+24*(n+3);name=st+4+6*n;hdr=(name+60+7)/8*8
    q=z3.Solver();q.set(timeout=10000);q.add(n>=2,n<=4,t>=4,t<=2464,t%4==0,r>=1,r<=8,i>=0,i<r,z3.Not(z3.And(64+24*n+t<=2624,rela%8==0,64+t<=rela,rela+24*i+24<=sym,sym+24*(n+3)==st,hdr+448<=4096)));assert q.check()==z3.unsat
    return {'actual_result':'UNSAT','query_sha256':sha(q.sexpr().encode()),'scope':'bounded packet, symbol/relocation layout and object extent'}
def main():
    p=argparse.ArgumentParser()
    for k in ('tool-root','helpers','build','prior-harness','parent-actual','parent-linked','out'):p.add_argument('--'+k,type=Path,required=True)
    args=p.parse_args();root=args.tool_root.resolve();h=args.helpers.resolve();build=args.build.resolve();prior_h=args.prior_harness.resolve();out=args.out.resolve()
    assert platform.machine()=='x86_64' and not out.exists();resource_ok(out.parent)
    assert all(sha((root/k).read_bytes())==v for k,v in PIN_TOOL.items()) and all(sha((prior_h/k).read_bytes())==v for k,v in PIN_PRIOR.items())
    usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';qemu=usr/'bin/qemu-aarch64';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';ld=usr/'bin/aarch64-linux-gnu-ld'
    paths={'container':build/'lowerer.so','object':build/'lowerer.o','observer':h/'observer','libc':lib/'libc.so.6','loader':lib/'ld-linux-aarch64.so.1'};assert {k:sha(v.read_bytes()) for k,v in paths.items()}==HELPERS
    audit_link.INVENTORIES['native_reloc_lift']=(16,89,14);build_report=json.loads((build/'build.json').read_bytes());assert audit_link.audit(paths['object'].read_bytes(),paths['container'].read_bytes(),'native_reloc_lift')==build_report['actual_independent_link_audit']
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
        size=struct.unpack_from('<Q',b)[0];assert 0<size<=4096 and w==struct.pack('<Q',size+8) and b[size+8:]==b'\xa5'*(4104-size-8);obj=b[8:8+size];m=exact_object(obj,r,pub,al);(folder/'actual-native-lifted.o').write_bytes(obj)
        outputs.append({'name':name,'actual_object':m,'serializer':record,'actual_parent_source_sha256':r['source_sha256'],'actual_parent_object_sha256':r['old_object_sha256']})
        print('native lifted CALL26 object',name,len(obj),len(m['relocations']),flush=True)
    refuses=[]
    for label,b,cap,w in controls(rows[0]):
        st,ob,wb,rec=invoke(b,out/('refusal-'+label),cap,w);assert st==REFUSAL and ob==b'\xa5'*cap and wb==b'\x5a'*w,label;refuses.append({'control':label,'actual_no_write':True,**rec})
    old=json.loads((EVID/'actual-execution.json').read_bytes());source={k:(ROOT/'tools'/k).read_bytes() for k in old['source_observer_sha256']};assert {k:sha(b) for k,b in source.items()}==old['source_observer_sha256']
    original=source['android_arm64_scalar_observer.c'];assembly=source['android_arm64_scalar_observer.S'];assert assembly.count(b'\n.endmacro\n')==1
    gate=HERE.parent/'hia_arm64_guest_scalar_execution_20261224/resource_gate.c';assert sha(gate.read_bytes())=='af74436a8f572939d9e047ef78ff103ca6de6f268e72586b9f9f0cb6983bffec'
    base=[str(gcc),'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/']
    flags=['-ffixed-x18','-mgeneral-regs-only','-ffreestanding','-nostdinc','-fno-builtin','-fno-stack-protector','-fno-pie','-fno-asynchronous-unwind-tables','-fno-unwind-tables','-O2','-Wall','-Wextra','-Werror','-std=c11']
    def run(cmd,folder,tag,timeout=35):
        r=subprocess.run(cmd,capture_output=True,cwd=folder,env=host,timeout=timeout);(folder/(tag+'.stdout')).write_bytes(r.stdout);(folder/(tag+'.stderr')).write_bytes(r.stderr);assert r.returncode==0 and not r.stderr,(tag,r.returncode,r.stderr.decode(errors='replace'));return r.stdout
    for k in ('hia_linux_proc_maps.h','hia_linux_proc_maps_controls.c'):(out/k).write_bytes(source[k])
    cc=shutil.which('cc');assert cc
    run([cc,'-std=c11','-O2','-Wall','-Wextra','-Werror','hia_linux_proc_maps_controls.c','-o','mapping-controls'],out,'maps-compile')
    assert run([str(out/'mapping-controls')],out,'maps-controls',5)==b'HIA_PROC_MAPS_CONTROLS_PASS 24\n'
    for row,(name,r,pub,al) in zip(outputs,chosen):
        resource_ok(out);folder=out/name;objpath=folder/'actual-native-lifted.o';obj=objpath.read_bytes();assert sha(obj)==row['actual_object']['object_sha256']
        work=[r['fixture']];texts=[r['text']];count=len(work[0]['cases']);(folder/'fixture.inc').write_text(_fixture_include(work,texts))
        for k,b in source.items():(folder/k).write_bytes(b)
        needle=b'COUNT(targets) == 11 && COUNT(cases) == 868';assert original.count(needle)==1;adapt=original.replace(needle,f'COUNT(targets) == 1 && COUNT(cases) == {count}'.encode());(folder/'cfg-observer.c').write_bytes(adapt);(folder/'gnu-observer.S').write_bytes(assembly.replace(b'\n.endmacro\n',b'\n.endm\n'))
        run(base+flags+['-Dobserver_main=stock_observer_main','-c','cfg-observer.c','-o','observer-c.o'],folder,'observer-c')
        run(base+['-c','gnu-observer.S','-o','observer-s.o'],folder,'observer-s')
        run(base+flags+['-c',str(gate),'-o','resource-gate.o'],folder,'resource-gate')
        exe=folder/'observer.elf';run([str(ld),'-m','aarch64linux','-static','-z','noexecstack','-z','max-page-size=65536','-T','android_arm64_scalar_link.ld','observer-c.o','observer-s.o','resource-gate.o',str(objpath),'-o',str(exe)],folder,'link')
        n=work[0]['name'];lf=folder/'link.json';run([sys.executable,'-B',str(out/'verify_link.py'),str(objpath),str(exe),str(lf),sha(obj),n],folder,'target-audit',15);li=json.loads(lf.read_bytes())
        assert li['relocations']==li['internal_CALL26']==len(r['edges']) and li['all_exact_function_spans']==len(r['records']);u,x=exact_link(obj,exe.read_bytes(),li,n)
        linked=b''.join(x.body(e['function']) for e in r['proof']['actual_complete_function_ranges']);assert linked==r['text'] and prove(work[0]['document'],linked)==r['proof']
        td=folder/'target';td.mkdir();body,gt=caprun([str(qemu),'-cpu','max',str(exe)],td,env);ob=validate_android_observer(body.decode(),work,texts);assert ob.pop('android_integer_abi_observed');ob['linux_aarch64_integer_abi_observed']=True;assert ob['cases']==count and sha(exe.read_bytes())==li['linked_executable_sha256'] and objpath.read_bytes()==obj
        row.update(actual_link=li,actual_linked_source_proof=r['proof'],actual_target_gate=gt,actual_target_observation=ob,actual_target_calls=count,fixture_sha256=sha((folder/'fixture.inc').read_bytes()),adapted_observer_sha256=sha(adapt))
        print('native lifted CALL26 ABI',name,count,flush=True)
    v={'schema':'hepta.audit.hia-arm64-native-reloc-lift.v1','exact_prior_evidence_pins':PINS,'prior_original_native_source_graphs_replayed':2,'prior_all_input_proof_results_replayed':112,'prior_exact_direct_calls_replayed':7,'new_geometry_proof':geo,'build':build_report,'actual_helper_pins':HELPERS,'actual_tool_pins':PIN_TOOL,'prior_harness_pins':PIN_PRIOR,'actual_native_objects':len(outputs),'actual_native_serializer_calls':len(outputs)+len(refuses),'actual_atomic_refusals':len(refuses),'actual_lifted_relocations':sum(len(r['actual_object']['relocations']) for r in outputs),'actual_target_ABI_calls':sum(r['actual_target_calls'] for r in outputs),'actual_target_linked_source_proof_count':sum(r['actual_linked_source_proof']['all_input_UNSAT'] for r in outputs),'actual_rows':outputs,'actual_refusals':refuses,'actual_observer_source_pins':old['source_observer_sha256'],'actual_mapping_parser_controls':24,'native_relocation_lifting_not_direct_placeholder_lowering':True,'physical_execution':False,'production':False}
    (out/'summary.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print({k:x for k,x in v.items() if type(x) in (int,bool)})
if __name__=='__main__':main()
