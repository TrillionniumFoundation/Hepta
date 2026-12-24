"""Actual #1723 guest machine words -> original HIA ELF container -> ABI."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,io,itertools,json,os,platform,random,shutil,struct,subprocess,sys,zipfile
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
PARENT=HERE.parent/'hia_arm64_authored_stream_register_dag_20261224'
sys.path.insert(0,str(PARENT))
from run_actual import (PIN_PRIOR,PIN_TOOL,MASK,BATCH,caprun,run_subject,resource_ok,parse_guest,core_source,expected,enc)
assert hashlib.sha256((PARENT/'readback.py').read_bytes()).hexdigest()=='aff8eb7e871ff194a52e86a7c8c40dad9c5051529ce797523cdab9cef8186855'
spec=importlib.util.spec_from_file_location('exact_parent_stream_readback',PARENT/'readback.py');parent_readback=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent_readback);exact_link=parent_readback.exact_link
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from experiments.hia_arm64_host_scalar_codegen_20261224.audit_link import audit
sha=lambda b:hashlib.sha256(b).hexdigest()
HEAD='a05f6a0ab86d98badf9e8d93ca9d2f48089849b7';TREE='508c019154cc4a2c08917b9d6f7df8367d167f4c'
PARENT_PINS={'evidence/PUBLIC_SUMMARY.json':'0f9de86fdd64e87018055e11409a7b35d689411a4e15308ff337b37516a02c4e','evidence/ACTUAL.json.gz':'7ea2712427f968b3e1d40db7232a810fcf15ba9540725f987c4d5c327bd1cd29','evidence/ACTUAL_RETAINED_EVIDENCE.zip':'a9f6055f08172f199670107d76810bb88cec0515d0f2230e7139073092ac621e','run_actual.py':'6ba2b20e764d3bf0774939dadf202fa9ff9e56436ff54ab33e5eb525200cac27','readback.py':'aff8eb7e871ff194a52e86a7c8c40dad9c5051529ce797523cdab9cef8186855'}
PARENT_RAW='f51700fd76f72ea944e19bb15343caf9f19b52712024e4540cb8b4e5cf8f3c99'
HELPERS={'container':'7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374','object':'1384502644942a8bb290b3d12679a91b8edd24e0f549d444daa8fdc39a9b67a2','observer':'36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f','libc':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac','loader':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e'}
SOURCE='bd5c8eeaa9afd8bcea54049acc9c0474bd63f5d4c44485c742d30bc5837736c6';CORE='fd156c076f04adfa4a6df382193aae175bcbb25e022144e60a16ec74bbe4d589'
HIST=HERE.parent/'hia_arm64_host_scalar_codegen_20261224'/'evidence'
HIST_PIN={'stock-host-build.json':'7aaa74ee81295c13fb7aea0bb06b060c65d420dd5f3b69bf24d3dacf4dfd262b','arm64_object_container-link-audit.json':'665938b58b6a4fd3b9586c636d04a114d5a7e58f32ee156523f05a7f20c83441'}
MAGIC=int.from_bytes(b'HIAA64M2','little');REFUSAL=0xfffffffd;READY=b'ORIGINAL_RESOURCE_GATES_READY\n'

def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()

def prior_gates(raw,err,g,ready):
    want={'Max address space':'268435456','Max core file size':'0','Max cpu time':'10','Max file size':'16777216','Max open files':'32','Max stack size':'8388608'}
    assert raw.startswith(ready) and not err and g['stdout_sha256']==sha(raw) and g['stderr_sha256']==sha(err)
    assert g['actual_exit']==0 and g['actual_guest_ready'] and g['released'] and g['actual_host_limits']=={k:{'exact':True,'soft':v,'hard':v} for k,v in want.items()}
    return raw[len(ready):]

def select_source():
    # Read exact historical public parent archive, not regenerate target bytes.
    assert all(sha((PARENT/k).read_bytes())==h for k,h in PARENT_PINS.items())
    summary=json.loads((PARENT/'evidence/PUBLIC_SUMMARY.json').read_bytes())
    generation=gzip.decompress((PARENT/'evidence/ACTUAL.json.gz').read_bytes());assert sha(generation)==PARENT_RAW
    g=json.loads(generation);assert g['actual_source_graphs']==1122 and g['actual_direct_all_input_UNSAT']==1122 and g['actual_target_ABI_calls']==63954
    z=zipfile.ZipFile(io.BytesIO((PARENT/'evidence/ACTUAL_RETAINED_EVIDENCE.zip').read_bytes()))
    manifest=summary['actual_archive_members'];assert len(z.namelist())==len(set(z.namelist()))==len(manifest) and set(z.namelist())==set(manifest)
    for k,v in manifest.items():
        q=z.read(k);assert len(q)==v['bytes'] and sha(q)==v['sha256']
    corpus=json.loads(z.read('corpus.json'));assert sha(z.read('corpus.json'))==g['actual_target_source_corpus_sha256'] and len(corpus)==1122
    for c in corpus:assert core_source(c['name'],c['ops'],c['result']).sha256==c['core_sha256']
    # Independently parse all actual native planner transcripts. The resulting
    # native guest words are the only inputs to the new container packet.
    a,b=z3.BitVecs('a b',64);rows=[];neg=0
    for p in g['actual_planner_batches']:
        start=p['start'];folder=f'plan-{start}/';part=corpus[start:start+BATCH];payload=b'HIAASIN1'+struct.pack('<2Q',len(part),int(start==0))
        for c in part:
            ws=[enc(*t) for t in c['ops']];payload+=struct.pack('<34Q',len(ws),c['result'],*ws,*([0]*(32-len(ws))))
        assert payload==z.read(folder+'fixture.bin') and sha(payload)==p['actual_fixture_sha256']
        gt=json.loads(z.read(folder+'gate.json'));assert gt==p['actual_guest_gate']
        body=prior_gates(z.read(folder+'guest.stdout'),z.read(folder+'guest.stderr'),gt,READY)
        assert sha(body)==p['actual_guest_body_sha256']
        rs,nn,counts,mutants=parse_guest(body,part,int(start==0),a,b)
        assert nn==p['actual_negative_controls'] and counts==p['actual_native_queries'];rows+=rs;neg+=nn
    assert len(rows)==1122 and canonical(rows)==canonical(g['actual_cases']) and neg==57140
    # Exact same prior 57-case sequences, independent original fixture hash
    # verification; selected single export rows are simply reindexed to 0.
    rng=random.Random(202612241846);cases={}
    for m in g['actual_complete_modules']:
        start=m['start'];part=rows[start:start+BATCH];obj=Elf(z.read(f'target-{start}/actual-generated.o'),1);assert sha(obj.raw)==m['object_sha256'] and len(obj.defs)==len(part) and obj.relocs('.rela.text',obj.symbols)=={}
        fixture=bytearray()
        for i,c in enumerate(part):
            words=struct.pack('<'+'I'*len(c['actual_guest_words']),*(int(w,16) for w in c['actual_guest_words']))
            assert words==obj.body(c['name'])
            pairs=list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]
            rows_i=[(x,y,0x123456789abcdef0,expected(c['ops'],c['result'],x,y)) for x,y in pairs]
            for x in rows_i:fixture.extend(struct.pack('<5Q',i,*x))
            cases[c['name']]=(rows_i,words,start,m['object_sha256'])
        assert sha(b'HIAWDAG1'+struct.pack('<2Q',len(part)*57,len(part))+fixture)==m['fixture_sha256']
    z.close();return rows,cases
def groups(rows,cases):
    by={c['name']:c for c in rows}
    original=['dag_100','pressure_16','dag_1','dag_1000','dag_10','pressure_9','dag_0','dag_2','dag_11','dag_111','pressure_10','dag_1110','dag_101','pressure_15','dag_99','dag_9']
    aliases=['Q','_','HiaAudit','HiaAudit_A','HiaAudit_a','HiaAudit_0','HiaAudit_00','HiaAudit_9','HiaAudit_7','HiaAudit_','HiaAudit_a0','HiaAudit_Z','HiaAudit_'+('x'*119),'HiaAudit_'+('x'*118),'HiaAudit_ab','HiaAudit_aB']
    # Exactly 128 bytes for the long names. Different name spellings are
    # explicit export labels on exact prior native leaf bodies, not claims
    # that the original source graph had those labels.
    assert max(map(len,aliases))==128
    long=['HiaLong_'+('z'*max(0,119-i))+chr(65+i) for i in range(16)]
    assert max(map(len,long))==128
    small=sorted(rows[:1114],key=lambda c:(len(c['actual_guest_words']),c['name']))[:16]
    families=[[(by[n],n) for n in original],[(by[n],alias) for n,alias in zip(original,aliases)],[(c,name) for c,name in zip(small,long)]]
    result=[]
    for g,f in enumerate(families):
        for count in (1,2,4,8,16):
            part=[({**c,'export_name':name},*cases[c['name']]) for c,name in f[:count]]
            for al in (16,32,64):result.append((f'g{g}-n{count}-a{al}',g,al,part))
    assert len(result)==45;return result
def packet(al,records,name_pool,text,reserved=(0,0)):
    return struct.pack('<8Q',MAGIC,1,len(records),al,len(text),len(name_pool),*reserved)+b''.join(struct.pack('<2Q',*r) for r in records)+name_pool+text
def wire(g,al,part):
    return packet(al,[(len(c['export_name']),len(t)) for c,rs,t,*_ in part],b''.join(c['export_name'].encode() for c,*_ in part),b''.join(t for c,rs,t,*_ in part))
def controls():
    text=bytes(8);records=[(2,4),(3,4)];b=packet(16,records,b'aAaAb',text)
    def change(off,q):
        a=bytearray(b);struct.pack_into('<Q',a,off,q);return bytes(a)
    return [(label,change(off,q),4104,8) for label,off,q in (
       ('magic',0,0),('version',8,2),('zero-count',16,0),('count17',16,17),('alignment',24,8),('empty-text',32,0),('unaligned-text',32,7),('over-text',32,2468),('empty-name-pool',40,0),('oversize-name-pool',40,257),('reserved',48,1),('relocation-extension',56,1),('name-empty',64,0),('name129',64,129),('name-over-pool',64,6),('name-sum-short',80,2),('text-size0',72,0),('text-size-unaligned',72,3),('text-size-over',72,12))]+[
       ('duplicate',packet(16,[(2,4),(2,4)],b'aAaA',text),4104,8),('numeric-start',packet(16,records,b'1AaAb',text),4104,8),('invalid-nul',packet(16,records,b'a\x00aAb',text),4104,8),('invalid-hyphen',packet(16,records,b'a-aAb',text),4104,8),('invalid-nonascii',packet(16,records,b'a\xffaAb',text),4104,8),('literal-dollar-mapping',packet(16,records,b'$xaAb',text),4104,8),
       ('truncated',b[:-1],4104,8),('trailing',b+b'x',4104,8),('oversize-packet',b+bytes(4833-len(b)),4104,8),('output-cap',b,4103,8),('workspace-cap',b,4104,7),
       ('text-sum-short',packet(16,records,b'aAaAb',bytes(12)),4104,8),
       ('object-extent-overflow',packet(16,[(128,152)]*15+[(128,184)],b''.join(('N'+str(i).zfill(2)+'x'*125).encode() for i in range(16)),bytes(2464)),4104,8)]
def geometry_proof():
    n,t,nb=z3.Ints('n t nb');sym=(64+t+7)/8*8;st=sym+24*(n+3);names=st+4+n+nb;note=names+60;hdr=(note+7)/8*8;extent=hdr+448
    constraints=[n>=1,n<=16,t>=4,t<=2464,t%4==0,nb>=n,nb<=128*n]
    def prove(label,formula,assumptions=()):
        q=z3.Solver();q.set(timeout=10000);q.add(*constraints,*assumptions,z3.Not(formula));assert q.check()==z3.unsat,label;return {'obligation':label,'query_sha256':sha(q.sexpr().encode()),'actual_result':'UNSAT'}
    r=[prove('packet-and-layout-bound-after-explicit-extent-guard',z3.And(64+16*n+nb+t<=4832,64+t<=sym,sym%8==0,sym+24*(n+3)==st,st<names,names<note,note<=hdr,hdr%8==0,extent+8<=4104),[extent<=4096])]
    i,at,size,nl,na,rank,k=z3.Ints('i at size nl na rank k')
    r+=[prove('input-contiguous-row-bounds',z3.And(64+16*i+16<=64+16*n,na+nl<=nb,at+size<=t),[i>=0,i<n,na>=0,nl>=1,nl<=128,nl<=nb-na,at>=0,size>=4,size<=t-at]),
        prove('output-ranked-symbol-and-name-bounds',z3.And(sym+24*(rank+3)+24<=st,st+4+k+nl+1<=names),[rank>=0,rank<n,nl>=1,nl<=128,k>=0,k+nl+1<=nb+n])]
    # Compare short prefix vs longer string: NUL padding has smaller byte
    # than every admitted ASCII continuation; no special lexical ordering.
    c=z3.Int('continuation_byte')
    r.append(prove('ASCII-prefix-order',0<c,[z3.Or(c==95,z3.And(c>=65,c<=90),z3.And(c>=97,c<=122),z3.And(c>=48,c<=57))]))
    return r
def exact_object(obj,al,part):
    text=b''.join(x[2] for x in part);definitions=[];off=0
    for c,rows,raw,*_ in part:
        definitions.append({'name':c['export_name'],'offset':off,'size':len(raw),'global':True});off+=len(raw)
    ref=write_elf_object(text,definitions,[],text_alignment=al);assert obj==ref
    q=Elf(obj,1);ns=[q.string(q.data(q.sections[5]),s[0]) for s in q.sections]
    assert ns==['','.text','.rela.text','.symtab','.strtab','.shstrtab','.note.GNU-stack'] and [s[1] for s in q.sections]==[0,1,4,2,3,3,1]
    sorted_defs=sorted(definitions,key=lambda r:r['name'])
    syms=[('',0,0,0,0,0),('',3,0,1,0,0),('$x',0,0,1,0,0)]+[(r['name'],18,0,1,r['offset'],r['size']) for r in sorted_defs]
    assert q.by_name['.text'][1][4:6]==(64,len(text)) and q.by_name['.text'][1][8]==al and q.symbols==syms and q.relocs('.rela.text',q.symbols)=={}
    assert q.by_name['.rela.text'][1][5:10]==(0,3,1,8,24) and q.by_name['.symtab'][1][6:10]==(4,3,8,24)
    assert q.data(q.by_name['.strtab'][1])==b'\0$x\0'+b''.join(r['name'].encode()+b'\0' for r in sorted_defs)
    assert set(q.defs)=={r['name'] for r in definitions} and all(q.body(c['export_name'])==raw for c,rows,raw,*_ in part)
    assert obj[:8]==b'\x7fELF\x02\x01\x01\0' and struct.unpack_from('<HH',obj,16)==(1,183) and struct.unpack_from('<I',obj,48)[0]==0
    return {'object_sha256':sha(obj),'object_bytes':len(obj),'text_sha256':sha(text),'text_bytes':len(text),'exports_in_physical_code_order':definitions,'exports_in_native_lexical_order':[r['name'] for r in sorted_defs],'alignment':al,'actual_stock_full_object_equal':True,'relocations':0}
def fixture(part):
    return b'HIAWDAG1'+struct.pack('<2Q',57*len(part),len(part))+b''.join(struct.pack('<5Q',i,*r) for i,(c,rows,*_) in enumerate(part) for r in rows)
def main():
    p=argparse.ArgumentParser()
    for k in ('tool-root','helpers','build','prior-harness','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();root=a.tool_root.resolve();h=a.helpers.resolve();prior=a.prior_harness.resolve();build=a.build.resolve()
    assert platform.machine()=='x86_64' and not out.exists();resource_ok(out.parent)
    assert all(sha((root/k).read_bytes())==v for k,v in PIN_TOOL.items()) and all(sha((prior/k).read_bytes())==v for k,v in PIN_PRIOR.items())
    usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';qemu=usr/'bin/qemu-aarch64'
    paths={'container':build/'lowerer.so','object':build/'lowerer.o','observer':h/'observer','libc':lib/'libc.so.6','loader':lib/'ld-linux-aarch64.so.1'}
    pins={**HELPERS,'container':'bb91b61a9e621bb1f8a72a4f11ff7fbd408ac5b5d3bbff010d68d57f95263526','object':'70b72eb9f4aa1667eec538081d0f4ec11f62b0e07be46f1312236049053eb7d4'}
    assert {k:sha(v.read_bytes()) for k,v in paths.items()}==pins
    from experiments.hia_arm64_host_scalar_codegen_20261224 import audit_link
    audit_link.INVENTORIES['native_named_multiexport_elf']=(10,67,9)
    build_report=json.loads((build/'build.json').read_bytes());assert audit(paths['object'].read_bytes(),paths['container'].read_bytes(),'native_named_multiexport_elf')==build_report['actual_independent_link_audit']
    rows,cases=select_source();proof=geometry_proof();chosen=groups(rows,cases);out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};host=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'))
    for k in PIN_PRIOR:(out/k).write_bytes((prior/k).read_bytes())
    def invoke(body,folder,cap=4104,w=8):
        resource_ok(out);assert 0<len(body)<=1<<20 and 0<cap<=1<<20 and 0<w<=1<<20;folder.mkdir();source=folder/'input.bin';source.write_bytes(body);raw=folder/'output.bin';ws=folder/'workspace.bin'
        o,g=caprun([str(qemu),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(paths['observer']),str(paths['container']),str(source),str(raw),str(ws),str(cap),str(w),'90','165',str(paths['libc'])],folder,env);q=json.loads(o);b=raw.read_bytes();scratch=ws.read_bytes()
        assert source.read_bytes()==body and len(b)==cap and len(scratch)==w and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
        return q['core_u32'],b,scratch,{'actual_status':q['core_u32'],'input_sha256':sha(body),'output_sha256':sha(b),'workspace_sha256':sha(scratch),'actual_gate':g,'actual_original_helper_abi_and_loaded_text':True,'output_cap':cap,'workspace_cap':w}
    outputs=[]
    for name,d,al,part in chosen:
        folder=out/name;folder.mkdir();status,b,w,call=invoke(wire(d,al,part),folder/'serialize');assert status==0,name
        n=struct.unpack_from('<Q',b)[0];assert 0<n<=4096 and w==struct.pack('<Q',n+8) and b[n+8:]==b'\xa5'*(4104-n-8)
        obj=b[8:n+8];m=exact_object(obj,al,part);(folder/'actual-native-serialized.o').write_bytes(obj);f=fixture(part);(folder/'fixture.bin').write_bytes(f)
        outputs.append({'name':name,'group_family':d,'actual_parent_rows':[{'name':c['name'],'export_name':c['export_name'],'core_sha256':c['core_sha256'],'actual_guest_text_sha256':sha(t),'prior_module_start':start,'prior_module_object_sha256':parent_obj,'query_sha256':c['query_sha256']} for c,rs,t,start,parent_obj in part],'actual_serializer':call,'actual_object':m,'fixture_sha256':sha(f)})
        print('native serialize',name,len(part),len(obj),flush=True)
    repeats=[]
    for name,d,al,part in (chosen[0],chosen[-1],chosen[len(chosen)//2]):
        st,b,w,call=invoke(wire(d,al,part),out/name/'repeat');n=struct.unpack_from('<Q',b)[0];assert st==0 and b[8:8+n]==(out/name/'actual-native-serialized.o').read_bytes() and w==struct.pack('<Q',n+8) and b[n+8:]==b'\xa5'*(4104-n-8);repeats.append({'name':name,**call})
    refuses=[]
    for label,b,cap,w in controls():
        st,ob,wb,call=invoke(b,out/('refusal-'+label),cap,w);assert st==REFUSAL and ob==b'\xa5'*cap and wb==b'\x5a'*w,label;refuses.append({'control':label,**call,'actual_no_write':True})
    flags=[str(gcc),'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax']
    def run(cmd,folder,tag,timeout=35):
        r=subprocess.run(cmd,capture_output=True,cwd=out,env=host,timeout=timeout);(folder/(tag+'.stdout')).write_bytes(r.stdout);(folder/(tag+'.stderr')).write_bytes(r.stderr);assert r.returncode==0 and not r.stderr,(tag,r.returncode,r.stderr.decode(errors='replace'));return r.stdout
    for row,(name,d,al,part) in zip(outputs,chosen):
        resource_ok(out);folder=out/name;objpath=folder/'actual-native-serialized.o';obj=objpath.read_bytes();assert sha(obj)==row['actual_object']['object_sha256']
        ns=[c['export_name'] for c,*_ in part];header=out/(name+'.h');header.write_text(''.join('extern uint64_t '+n+'(uint64_t,uint64_t);\n' for n in ns)+'static const leaf_fn funcs[]={'+','.join(ns)+'};\n')
        exe=folder/'observer.elf';assert not run(flags+[f'-DSUBJECT_HEADER="{header.name}"','observe.c','abi.S',str(objpath),'-o',str(exe)],folder,'target-link')
        lf=folder/'link.json';run([sys.executable,'-B',str(out/'verify_link.py'),str(objpath),str(exe),str(lf),sha(obj),ns[0]],folder,'target-audit',timeout=15);li=json.loads(lf.read_bytes())
        assert li['relocations']==0 and li['all_exact_function_spans']==len(ns);exact_link(obj,exe.read_bytes(),li,ns[0]);fp=folder/'fixture.bin';assert sha(fp.read_bytes())==row['fixture_sha256'];count=57*len(ns)
        command=[str(qemu),'-cpu','max',str(exe),str(fp),str(li['linked_text_file_offset']),str(li['text_bytes']),str(li['tree_symbol_offset']),str(count)]
        td=folder/'target';td.mkdir();body,gate=run_subject(command,td,env);assert body==f'PASS rows={count} native_calls={count} full_loaded_text_equal=1 ABI=1\n'.encode()
        assert sha(exe.read_bytes())==li['linked_executable_sha256'] and objpath.read_bytes()==obj;row.update(actual_link=li,actual_target_gate=gate,actual_target_calls=count)
        print('native serialized ABI',name,count,flush=True)
    report={'schema':'hepta.audit.hia-arm64-native-named-multiexport-elf.v1','parent_commit':HEAD,'parent_tree':TREE,'parent_evidence_pins':PARENT_PINS,'actual_parent_graphs_replayed':len(rows),'actual_geometry_queries':proof,'build':build_report,'actual_tool_pins':PIN_TOOL,'prior_harness_pins':PIN_PRIOR,'actual_helper_pins':pins,'actual_native_objects':len(outputs),'actual_export_occurrences':sum(len(x['actual_object']['exports_in_physical_code_order']) for x in outputs),'actual_target_calls':sum(x['actual_target_calls'] for x in outputs),'actual_repeat_calls':len(repeats),'actual_atomic_refusals':len(refuses),'actual_total_native_serializer_calls':len(outputs)+len(repeats)+len(refuses),'actual_rows':outputs,'actual_repeats':repeats,'actual_refusals':refuses,'parent_words_only_actual_input':True,'independent_stock_writer_reference_only':True,'ordinary_ASCII_names_1_to_128_count_1_to_16_no_relocations':True,'native_lexical_rank_and_input_code_order':True,'local_symbols_or_relocation_serialization':False,'physical_execution':False,'production':False}
    (out/'summary.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print({k:v for k,v in report.items() if k.startswith('actual_') and type(v)is int},flush=True)
if __name__=='__main__':main()
