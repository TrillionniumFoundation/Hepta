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
MAGIC=int.from_bytes(b'HIAA64O1','little');REFUSAL=0xfffffffd;READY=b'ORIGINAL_RESOURCE_GATES_READY\n'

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
    z.close();picked={}
    def add(c,reason):picked.setdefault(c['name'],(c,[]))[1].append(reason)
    orig=rows[:1114]
    for n in sorted({len(c['ops']) for c in orig}):
        add(max((c for c in orig if len(c['ops'])==n),key=lambda x:len(x['actual_guest_words'])),'max-emitted-length-at-source-size-'+str(n))
    for c in rows[1114:]:add(c,'prior-x64-pressure-control')
    for k in (0,1):add(next(c for c in orig if c['result']==k),'direct-param-'+str(k))
    for op in range(1,7):add(next(c for c in orig if len(c['ops'])==1 and c['result']==2 and c['ops'][0][0]==op),'single-op-'+str(op))
    assert len(picked)==29 and sum(k.startswith('pressure_') for k in picked)==8
    return [(c,reasons,*cases[c['name']]) for c,reasons in picked.values()]

def packet(name,text,cmd=1,reserved=(0,0,0,0)):
    assert type(name) is bytes and type(text) is bytes
    return struct.pack('<8Q',MAGIC,cmd,len(name),len(text),*reserved)+name+text

def controls(name,text):
    wire=packet(name,text)
    def changed(at,n):
        b=bytearray(wire);struct.pack_into('<Q',b,at,n);return bytes(b)
    return [
      ('magic',changed(0,0),4104,8),('unsupported-command',changed(8,3),4104,8),
      ('empty-name',packet(b'',text),4104,8),('name-193',packet(b'n'*193,text),4104,8),
      ('NUL-name',packet(b'n\x00x',text),4104,8),('numeric-start',packet(b'1name',text),4104,8),
      ('empty-text',packet(name,b''),4104,8),('unaligned-text',packet(name,text[:-1]),4104,8),
      ('oversize-text',packet(name,bytes(2468)),4104,8),('oversize-input',wire+bytes(2721-len(wire)),4104,8),
      ('reserved-0',changed(32,1),4104,8),('reserved-1',changed(40,1),4104,8),
      ('reserved-2',changed(48,1),4104,8),('reserved-3',changed(56,1),4104,8),
      ('trailing',wire+b'\x00',4104,8),('truncated',wire[:-1],4104,8),
      ('unreviewed-second-symbol-extension',packet(name,text,reserved=(2,0,0,0))+b'second',4104,8),
      ('unreviewed-relocation-extension',packet(name,text,reserved=(0,1,0,0))+struct.pack('<3Q',0,283,0),4104,8),
      ('wrong-output-cap',wire,4103,8),('wrong-workspace-cap',wire,4104,7)]
def exact_object(obj,name,text):
    # Independent stock Linux ET_REL writer is an oracle, not the target
    # producer. The existing Native HIAA64O1 command 1 ELF format emits the
    # same neutral relocatable bytes for these pure no-import A64 leaves.
    n=name.decode('ascii');reference=write_elf_object(text,[{'name':n,'offset':0,'size':len(text),'global':True}],[])
    assert obj==reference
    q=Elf(obj,1);assert q.body(n)==text and set(q.defs)=={n} and q.defs[n][0]==0
    names=[q.string(q.data(q.sections[5]),x[0]) for x in q.sections]
    assert names==['','.text','.rela.text','.symtab','.strtab','.shstrtab','.note.GNU-stack'] and [x[1] for x in q.sections]==[0,1,4,2,3,3,1] and q.relocs('.rela.text',q.symbols)=={}
    assert q.by_name['.rela.text'][1][5:10]==(0,3,1,8,24)
    assert q.symbols==[('',0,0,0,0,0),('',3,0,1,0,0),('$x',0,0,1,0,0),(n,0x12,0,1,0,len(text))]
    assert q.data(q.by_name['.strtab'][1])==b'\0$x\0'+name+b'\0'
    assert q.raw[:8]==b'\x7fELF\x02\x01\x01\0' and struct.unpack_from('<HH',q.raw,16)==(1,183) and struct.unpack_from('<I',q.raw,48)[0]==0
    return {'actual_stock_full_object_equal':True,'object_sha256':sha(obj),'object_bytes':len(obj),'text_sha256':sha(text),'text_bytes':len(text),'sections':names,
        'strtab_sha256':sha(q.data(q.by_name['.strtab'][1])),'symtab_sha256':sha(q.data(q.by_name['.symtab'][1])),'one_export':n,'relocations':0,'header_OSABI':0,'e_flags':0}

def main():
    p=argparse.ArgumentParser()
    for k in ('tool-root','helpers','prior-harness','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();root=a.tool_root.resolve();h=a.helpers.resolve();prior=a.prior_harness.resolve()
    assert platform.machine()=='x86_64' and not out.exists();resource_ok(out.parent)
    assert all(sha((root/k).read_bytes())==v for k,v in PIN_TOOL.items()) and all(sha((prior/k).read_bytes())==v for k,v in PIN_PRIOR.items()) and all(sha((HIST/k).read_bytes())==v for k,v in HIST_PIN.items())
    usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';qemu=usr/'bin/qemu-aarch64'
    paths={'container':h/'arm64_object_container.so','object':h/'arm64_object_container.o','observer':h/'observer','libc':lib/'libc.so.6','loader':lib/'ld-linux-aarch64.so.1'}
    assert {k:sha(v.read_bytes()) for k,v in paths.items()}==HELPERS
    src=(ROOT/'examples/hia_bootstrap/arm64_object_container.hepta').read_bytes();c=assemble_program(src);assert sha(src)==SOURCE and c.sha256==CORE
    direct=emit_program_aarch64_direct(c,foreign_buffer_exports=(('f0',1<<20),));assert direct.object_bytes==paths['object'].read_bytes()
    helper_audit=audit(paths['object'].read_bytes(),paths['container'].read_bytes(),'arm64_object_container');assert helper_audit==json.loads((HIST/'arm64_object_container-link-audit.json').read_bytes())
    chosen=select_source();out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};host=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'))
    for k in PIN_PRIOR:(out/k).write_bytes((prior/k).read_bytes())
    def invoke(body,folder,cap=4104,w=8):
        resource_ok(out);assert 0<len(body)<=1<<20 and 0<cap<=1<<20 and 0<w<=1<<20;folder.mkdir();source=folder/'input.bin';source.write_bytes(body);raw=folder/'output.bin';ws=folder/'workspace.bin'
        o,g=caprun([str(qemu),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(paths['observer']),str(paths['container']),str(source),str(raw),str(ws),str(cap),str(w),'90','165',str(paths['libc'])],folder,env);q=json.loads(o);b=raw.read_bytes();scratch=ws.read_bytes()
        assert source.read_bytes()==body and len(b)==cap and len(scratch)==w and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
        row={'actual_status':q['core_u32'],'input_sha256':sha(body),'output_sha256':sha(b),'workspace_sha256':sha(scratch),'actual_gate':g,'actual_original_helper_abi_and_loaded_text':True,'output_cap':cap,'workspace_cap':w}
        return q['core_u32'],b,scratch,row
    outputs=[]
    for c,reasons,rows,text,prior_start,prior_obj in chosen:
        name=c['name'].encode('ascii');assert 4<=len(text)<=2464 and len(text)%4==0 and 1<=len(name)<=192
        folder=out/c['name'];folder.mkdir();body=packet(name,text);status,b,w,call=invoke(body,folder/'serialize');assert status==0
        n=struct.unpack_from('<Q',b)[0];assert 0<n<=4096 and w==struct.pack('<Q',n+8) and b[n+8:]==b'\xa5'*(4104-n-8)
        obj=b[8:n+8];m=exact_object(obj,name,text);(folder/'actual-native-serialized.o').write_bytes(obj)
        f=b'HIAWDAG1'+struct.pack('<2Q',57,1)+b''.join(struct.pack('<5Q',0,*r) for r in rows);(folder/'fixture.bin').write_bytes(f)
        outputs.append({'name':c['name'],'core_sha256':c['core_sha256'],'source_ops':len(c['ops']),'reasons':reasons,'prior_guest_module_start':prior_start,'prior_guest_module_object_sha256':prior_obj,'actual_parent_proof_query_sha256':c['query_sha256'],'actual_source_word_sha256':sha(text),'actual_serializer':call,'actual_object':m,'fixture_sha256':sha(f)})
        print('actual native ELF serialize',c['name'],m['object_bytes'],flush=True)
    repeats=[]
    for c0 in (chosen[0],chosen[-1],next(x for x in chosen if x[0]['name']=='pressure_16')):
        c,reasons,rows,text,_,_=c0;n=c['name'];status,b,w,call=invoke(packet(n.encode(),text),out/n/'repeat')
        extent=struct.unpack_from('<Q',b)[0];assert status==0 and b[8:8+extent]==(out/n/'actual-native-serialized.o').read_bytes() and w==struct.pack('<Q',extent+8) and b[extent+8:]==b'\xa5'*(4104-extent-8);repeats.append({'name':n,'actual_repeat_object_equal':True,**call})
    refuses=[]
    n0=chosen[0][0]['name'].encode();t0=chosen[0][3]
    for label,body,cap,w in controls(n0,t0):
        status,b,ws,r=invoke(body,out/('refusal-'+label),cap,w);assert status==REFUSAL and b==b'\xa5'*cap and ws==b'\x5a'*w;refuses.append({'control':label,'actual_no_write':True,**r})
    assert len(outputs)==29 and len(repeats)==3 and len(refuses)==20
    flags=[str(gcc),'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax']
    def run(cmd,folder,tag,timeout=35):
        r=subprocess.run(cmd,capture_output=True,cwd=out,env=host,timeout=timeout);(folder/(tag+'.stdout')).write_bytes(r.stdout);(folder/(tag+'.stderr')).write_bytes(r.stderr);assert r.returncode==0 and not r.stderr,(tag,r.returncode,r.stderr.decode(errors='replace'));return r.stdout
    for row in outputs:
        resource_ok(out);n=row['name'];folder=out/n;objpath=folder/'actual-native-serialized.o';obj=objpath.read_bytes();assert sha(obj)==row['actual_object']['object_sha256']
        header=out/(n+'.h');header.write_text('extern uint64_t '+n+'(uint64_t,uint64_t);\nstatic const leaf_fn funcs[]={'+n+'};\n')
        exe=folder/'observer.elf';assert not run(flags+[f'-DSUBJECT_HEADER="{header.name}"','observe.c','abi.S',str(objpath),'-o',str(exe)],folder,'target-link')
        lf=folder/'link.json';run([sys.executable,'-B',str(out/'verify_link.py'),str(objpath),str(exe),str(lf),sha(obj),n],folder,'target-audit',timeout=15)
        li=json.loads(lf.read_bytes());assert li['relocations']==0 and li['all_exact_function_spans']==1 and sha(exe.read_bytes())==li['linked_executable_sha256'];exact_link(obj,exe.read_bytes(),li,n)
        fp=folder/'fixture.bin';assert sha(fp.read_bytes())==row['fixture_sha256']
        command=[str(qemu),'-cpu','max',str(exe),str(fp),str(li['linked_text_file_offset']),str(li['text_bytes']),str(li['tree_symbol_offset']),'57']
        td=folder/'target';td.mkdir();body,gate=run_subject(command,td,env);assert body==b'PASS rows=57 native_calls=57 full_loaded_text_equal=1 ABI=1\n'
        assert sha(exe.read_bytes())==li['linked_executable_sha256'] and objpath.read_bytes()==obj;row.update(actual_link=li,actual_target_gate=gate,actual_target_calls=57)
        print('actual native serialized ABI',n,57,flush=True)
    data={'schema':'hepta.audit.hia-arm64-native-leaf-container-relay.v1','parent_commit':HEAD,'parent_tree':TREE,'parent_evidence_pins':PARENT_PINS,'parent_original_actual_graphs_replayed':1122,'parent_actual_raw_sha256':PARENT_RAW,'actual_original_container_source_sha256':SOURCE,'actual_original_container_core_sha256':CORE,'actual_original_container_helper_pins':HELPERS,'actual_original_helper_link_audit':helper_audit,'original_helper_source_receipt_pins':HIST_PIN,'actual_native_serializer_main_calls':len(outputs),'actual_native_serializer_repeat_calls':len(repeats),'actual_native_serializer_negative_calls':len(refuses),'actual_native_serializer_total_calls':len(outputs)+len(repeats)+len(refuses),'actual_serialized_object_count':len(outputs),'actual_target_calls':sum(x['actual_target_calls'] for x in outputs),'actual_target_integer_ABI_and_loaded_identity':True,'actual_native_serializer_rows':outputs,'actual_repeat_rows':repeats,'actual_refusals':refuses,'actual_tool_pins':PIN_TOOL,'prior_harness_pins':PIN_PRIOR,'stock_writer_only_independent_reference':True,'parent_guest_words_only_actual_input':True,'neutral_ELF_command_1_exact_stock_Linux_ET_REL_equal':True,'single_export_no_reloc_only':True,'multi_export_or_relocation_serialization':False,'physical_execution':False,'production':False}
    (out/'summary.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in data.items() if k not in ('actual_native_serializer_rows','actual_repeat_rows','actual_refusals')},sort_keys=True))
if __name__=='__main__':main()
