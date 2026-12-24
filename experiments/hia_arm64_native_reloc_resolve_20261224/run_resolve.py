"""Actual bounded native multi-CALL26 resolver over exact #1762 objects."""
from pathlib import Path
import argparse,hashlib,io,json,os,platform,shutil,struct,subprocess,sys,zipfile
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
LIFT=HERE.parent/'hia_arm64_native_reloc_lift_20261224';sys.path.insert(0,str(LIFT))
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha((LIFT/'run_lift.py').read_bytes())=='ea0cba68e96fc41a22a14bd4afe514ada8ca980e03b75010a11b3e73384e92a5'
from run_lift import (prior,candidates as lift_candidates,wire as lift_wire,exact_object as lift_exact,prove,gates,READY,REFUSAL,caprun,resource_ok,PIN_TOOL,PIN_PRIOR,Elf,audit_link,write_elf_object,exact_link,validate_android_observer,_fixture_include,EVID)
MAGIC=int.from_bytes(b'HIAA64S1','little')
PINS={'actual-summary.json':'e2018818705a3b2ef89b3a1bf8f8d3b75270d5827f61f14b4826f82fa549c76f','independent-readback.json':'11e9e001c1e9bfd0e4dc7fab593713aca76cef66bed993e0ccc31c0bfe7edc6c','ACTUAL_RETAINED_EVIDENCE.zip':'a2b1d828f1e403690d622922ae47887915807ebe71f53c7138309cf33a687244'}
HELPERS={'container':'6b1c9150a1cf75191e88f27626c0207b68dd97a2eed4f7e61837b52455aa8551','object':'bbdb7d9044e57b7c030e66adc0edbd8b46d6dcf6a447a338e5d558a473e1c90c','observer':'36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f','libc':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac','loader':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e'}
def candidates(rows,parent_lift):
    e=LIFT/'evidence';assert all(sha((e/k).read_bytes())==h for k,h in PINS.items())
    v=json.loads((e/'actual-summary.json').read_bytes());idx=json.loads((e/'archive-index.json').read_bytes())['actual_archive_members'];result=[]
    assert (parent_lift/'summary.json').read_bytes()==(e/'actual-summary.json').read_bytes() and (parent_lift/'readback.json').read_bytes()==(e/'independent-readback.json').read_bytes()
    with zipfile.ZipFile(io.BytesIO((e/'ACTUAL_RETAINED_EVIDENCE.zip').read_bytes())) as z:
        assert len(z.namelist())==len(idx)==len(set(z.namelist())) and set(z.namelist())==set(idx) and all(len(z.read(n))==r['bytes'] and sha(z.read(n))==r['sha256'] for n,r in idx.items())
        for (name,r,pub,al),rec in zip(lift_candidates(rows),v['actual_rows']):
            assert name==rec['name'];d=parent_lift/name;s=d/'serialize';obj=z.read(name+'/actual-native-lifted.o');assert obj==(d/'actual-native-lifted.o').read_bytes() and lift_exact(obj,r,pub,al)==rec['actual_object']
            p=lift_wire(r,pub,al);assert p==z.read(name+'/serialize/input.bin')==(s/'input.bin').read_bytes()
            b=z.read(name+'/serialize/output.bin');w=z.read(name+'/serialize/workspace.bin');rr=rec['serializer'];assert (sha(p),sha(b),sha(w))==(rr['input_sha256'],rr['output_sha256'],rr['workspace_sha256']) and rr['status']==0 and b[8:8+len(obj)]==obj and w==struct.pack('<Q',len(obj)+8)
            assert json.loads(z.read(name+'/serialize/gate.json'))==rr['actual_gate']
            q=json.loads(gates(z.read(name+'/serialize/guest.stdout'),z.read(name+'/serialize/guest.stderr'),rr['actual_gate'],READY));assert q['core_u32']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
            l=rec['actual_link'];u,x=exact_link(obj,(d/'observer.elf').read_bytes(),l,r['fixture']['name']);text=b''.join(x.body(fr['function']) for fr in r['proof']['actual_complete_function_ranges']);assert text==r['text'] and prove(r['fixture']['document'],text)==r['proof']==rec['actual_linked_source_proof']
            result.append((name,{**r,'lifted_object':obj,'lifted_object_receipt':rec['actual_object']},pub,al))
    assert len(result)==4
    return result
def wire(r,pub,al):
    records=r['records'];obj=r['lifted_object'];return struct.pack('<8Q',MAGIC,1,len(records),len(r['text']),al,pub,len(r['edges']),len(obj))+b''.join(struct.pack('<3Q',*x) for x in records)+obj
def exact_object(obj,r,pub,al):
    ref=write_elf_object(r['text'],r['lifted_object_receipt']['symbol_definitions'],[],text_alignment=al);assert obj==ref
    src=Elf(r['lifted_object'],1);e=Elf(obj,1);assert e.data(e.by_name['.text'][1])==r['text'] and not e.relocs('.rela.text',e.symbols) and src.symbols==e.symbols and src.data(src.by_name['.strtab'][1])==e.data(e.by_name['.strtab'][1])
    assert e.by_name['.rela.text'][1][5:10]==(0,3,1,8,24)
    return {'object_sha256':sha(obj),'object_bytes':len(obj),'text_sha256':sha(r['text']),'exact_input_lifted_object_sha256':sha(r['lifted_object']),'resolved_relocation_count':len(r['edges']),'remaining_relocations':0,'actual_stock_full_object_equal':True,'actual_original_text_equal':True,'public_mask':pub,'alignment':al}
def controls(r,pub,al):
    body=wire(r,pub,al);base=64+24*len(r['records']);e=Elf(r['lifted_object'],1);text=e.data(e.by_name['.text'][1]);rela=e.by_name['.rela.text'][1][4];sym=e.by_name['.symtab'][1][4];st=e.by_name['.strtab'][1][4];names=e.by_name['.shstrtab'][1][4];hdr=struct.unpack_from('<Q',e.raw,40)[0];pc=r['edges'][0][0];info=struct.unpack_from('<Q',e.raw,rela+8)[0];rootidx=next(i for i,x in enumerate(e.symbols) if x[0]==r['fixture']['name'])
    def change(off,q,size=8):
        x=bytearray(body);x[off:off+size]=q.to_bytes(size,'little');return bytes(x)
    v=[(k,change(off,q),4104,8) for k,off,q in [('magic',0,0),('version',8,2),('count0',16,0),('text0',24,0),('alignment',32,8),('all-public',40,7),('relocations0',48,0),('relocations9',48,9),('object-size-mismatch',56,len(e.raw)-1),('duplicate-name',88,r['records'][0][0]),('rank-no-descend',80,0),('elf-flags',base+48,1),('elf-machine',base+16,0),('elf-header-offset',base+40,hdr-8),('section-null',base+hdr,1),('section-type',base+hdr+128,0),('section-alignment',base+hdr+64+48,8),('symtab-firstglobal',base+hdr+192+40,4),('symbol-null',base+sym,1),('symbol-section',base+sym+24,0),('symbol-mapping',base+sym+48,0),('symbol-size',base+sym+24*rootidx+16,4),('symbol-value',base+sym+24*rootidx+8,4),('symbol-undefined',base+sym+24*rootidx,1),('reloc-site',base+rela,pc+4),('reloc-type-other',base+rela+8,(info&0xffffffff00000000)|282),('reloc-undefined-symbol',base+rela+8,(99<<32)|283),('reloc-rank-self',base+rela+8,(rootidx<<32)|283),('reloc-addend',base+rela+16,1),('reloc-order-duplicate',base+rela+24,pc)]]
    v += [('string-mapping',change(base+st,0,4),4104,8),('string-name',change(base+st+4,0,1),4104,8),('section-name',change(base+names+1,0,1),4104,8),('nonzero-padding',change(base+64+len(text),1,1),4104,8),('already-resolved-BL',change(base+64+pc,0x94000001,4),4104,8),('missing-BL',change(base+64+pc,0xd503201f,4),4104,8),('extra-BL',change(base+64,0x94000000,4),4104,8),('trailing',body+b'x',4104,8),('truncated',body[:-1],4104,8),('output-cap',body,4103,8),('workspace-cap',body,4104,7)]
    return v
def geometry():
    n,t,r=z3.Ints('n t r');rela=(64+t+7)/8*8;sym=rela+24*r;st=sym+24*(n+3);name=st+4+6*n;hdr=(name+60+7)/8*8;out_hdr=((name-24*r)+60+7)/8*8
    q=z3.Solver();q.set(timeout=10000);q.add(n>=2,n<=4,t>=4,t<=2464,t%4==0,r>=1,r<=8,z3.Not(z3.And(64+24*n+hdr+448<=4256,out_hdr+448<=4096,hdr-out_hdr==24*r,64+t<=rela,sym>=rela+24)));assert q.check()==z3.unsat
    return {'actual_result':'UNSAT','query_sha256':sha(q.sexpr().encode()),'scope':'bounded complete input/output object and relocation-table removal geometry'}
def main():
    p=argparse.ArgumentParser()
    for k in ('tool-root','helpers','build','prior-harness','parent-actual','parent-linked','parent-lift','out'):p.add_argument('--'+k,type=Path,required=True)
    args=p.parse_args();root=args.tool_root.resolve();h=args.helpers.resolve();build=args.build.resolve();prior_h=args.prior_harness.resolve();out=args.out.resolve()
    assert platform.machine()=='x86_64' and not out.exists();resource_ok(out.parent)
    assert all(sha((root/k).read_bytes())==v for k,v in PIN_TOOL.items()) and all(sha((prior_h/k).read_bytes())==v for k,v in PIN_PRIOR.items())
    usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';qemu=usr/'bin/qemu-aarch64';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';ld=usr/'bin/aarch64-linux-gnu-ld'
    paths={'container':build/'lowerer.so','object':build/'lowerer.o','observer':h/'observer','libc':lib/'libc.so.6','loader':lib/'ld-linux-aarch64.so.1'};assert {k:sha(v.read_bytes()) for k,v in paths.items()}==HELPERS
    audit_link.INVENTORIES['native_reloc_resolve']=(18,116,16);build_report=json.loads((build/'build.json').read_bytes());assert audit_link.audit(paths['object'].read_bytes(),paths['container'].read_bytes(),'native_reloc_resolve')==build_report['actual_independent_link_audit']
    rows=prior(args.parent_actual,args.parent_linked);geo=geometry();chosen=candidates(rows,args.parent_lift);out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};host=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'))
    for k in PIN_PRIOR:(out/k).write_bytes((prior_h/k).read_bytes())
    def invoke(body,folder,cap=4104,w=8):
        resource_ok(out);assert 0<len(body)<=1<<20 and 0<cap<=1<<20 and 0<w<=1<<20;folder.mkdir();source=folder/'input.bin';source.write_bytes(body);raw=folder/'output.bin';ws=folder/'workspace.bin'
        o,g=caprun([str(qemu),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(paths['observer']),str(paths['container']),str(source),str(raw),str(ws),str(cap),str(w),'90','165',str(paths['libc'])],folder,env);q=json.loads(o);b=raw.read_bytes();scratch=ws.read_bytes()
        assert source.read_bytes()==body and len(b)==cap and len(scratch)==w and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
        return q['core_u32'],b,scratch,{'status':q['core_u32'],'input_sha256':sha(body),'output_sha256':sha(b),'workspace_sha256':sha(scratch),'actual_gate':g,'output_cap':cap,'workspace_cap':w}
    outputs=[]
    for name,r,pub,al in chosen:
        folder=out/name;folder.mkdir();st,b,w,record=invoke(wire(r,pub,al),folder/'serialize');assert st==0
        size=struct.unpack_from('<Q',b)[0];assert 0<size<=4096 and w==struct.pack('<Q',size+8) and b[size+8:]==b'\xa5'*(4104-size-8);obj=b[8:8+size];m=exact_object(obj,r,pub,al);(folder/'actual-native-resolved.o').write_bytes(obj)
        outputs.append({'name':name,'actual_object':m,'serializer':record,'actual_parent_source_sha256':r['source_sha256'],'actual_parent_object_sha256':r['old_object_sha256'],'exact_1762_lifted_input_sha256':sha(r['lifted_object'])})
        print('native resolved CALL26 object',name,len(obj),m['resolved_relocation_count'],flush=True)
    refuses=[]
    for label,b,cap,w in controls(chosen[0][1],chosen[0][2],chosen[0][3]):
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
        resource_ok(out);folder=out/name;objpath=folder/'actual-native-resolved.o';obj=objpath.read_bytes();assert sha(obj)==row['actual_object']['object_sha256']
        work=[r['fixture']];texts=[r['text']];count=len(work[0]['cases']);(folder/'fixture.inc').write_text(_fixture_include(work,texts))
        for k,b in source.items():(folder/k).write_bytes(b)
        needle=b'COUNT(targets) == 11 && COUNT(cases) == 868';assert original.count(needle)==1;adapt=original.replace(needle,f'COUNT(targets) == 1 && COUNT(cases) == {count}'.encode());(folder/'cfg-observer.c').write_bytes(adapt);(folder/'gnu-observer.S').write_bytes(assembly.replace(b'\n.endmacro\n',b'\n.endm\n'))
        run(base+flags+['-Dobserver_main=stock_observer_main','-c','cfg-observer.c','-o','observer-c.o'],folder,'observer-c')
        run(base+['-c','gnu-observer.S','-o','observer-s.o'],folder,'observer-s')
        run(base+flags+['-c',str(gate),'-o','resource-gate.o'],folder,'resource-gate')
        exe=folder/'observer.elf';run([str(ld),'-m','aarch64linux','-static','-z','noexecstack','-z','max-page-size=65536','-T','android_arm64_scalar_link.ld','observer-c.o','observer-s.o','resource-gate.o',str(objpath),'-o',str(exe)],folder,'link')
        n=work[0]['name'];lf=folder/'link.json';run([sys.executable,'-B',str(out/'verify_link.py'),str(objpath),str(exe),str(lf),sha(obj),n],folder,'target-audit',15);li=json.loads(lf.read_bytes())
        assert li['relocations']==li['internal_CALL26']==0 and li['all_exact_function_spans']==len(r['records']);u,x=exact_link(obj,exe.read_bytes(),li,n)
        linked=b''.join(x.body(e['function']) for e in r['proof']['actual_complete_function_ranges']);assert linked==r['text'] and prove(work[0]['document'],linked)==r['proof']
        td=folder/'target';td.mkdir();body,gt=caprun([str(qemu),'-cpu','max',str(exe)],td,env);ob=validate_android_observer(body.decode(),work,texts);assert ob.pop('android_integer_abi_observed');ob['linux_aarch64_integer_abi_observed']=True;assert ob['cases']==count and sha(exe.read_bytes())==li['linked_executable_sha256'] and objpath.read_bytes()==obj
        row.update(actual_link=li,actual_linked_source_proof=r['proof'],actual_target_gate=gt,actual_target_observation=ob,actual_target_calls=count,fixture_sha256=sha((folder/'fixture.inc').read_bytes()),adapted_observer_sha256=sha(adapt))
        print('native resolved CALL26 ABI',name,count,flush=True)
    v={'schema':'hepta.audit.hia-arm64-native-reloc-resolve.v1','exact_prior_evidence_pins':PINS,'prior_original_native_source_graphs_replayed':2,'prior_all_input_proof_results_replayed':112,'prior_exact_direct_calls_replayed':7,'new_geometry_proof':geo,'build':build_report,'actual_helper_pins':HELPERS,'actual_tool_pins':PIN_TOOL,'prior_harness_pins':PIN_PRIOR,'actual_native_objects':len(outputs),'actual_native_serializer_calls':len(outputs)+len(refuses),'actual_atomic_refusals':len(refuses),'actual_resolved_relocations':sum(r['actual_object']['resolved_relocation_count'] for r in outputs),'actual_target_ABI_calls':sum(r['actual_target_calls'] for r in outputs),'actual_target_linked_source_proof_count':sum(r['actual_linked_source_proof']['all_input_UNSAT'] for r in outputs),'actual_rows':outputs,'actual_refusals':refuses,'actual_observer_source_pins':old['source_observer_sha256'],'actual_mapping_parser_controls':24,'native_resolution_from_complete_exact_lifted_objects':True,'zero_output_relocations':True,'physical_execution':False,'production':False}
    (out/'summary.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print({k:x for k,x in v.items() if type(x) in (int,bool)})
if __name__=='__main__':main()
