"""Corrected native raw frontend receipts -> exact A64 planner -> native singleton object."""
from pathlib import Path
import argparse,base64,gzip,hashlib,importlib.util,io,itertools,json,os,platform,random,re,struct,subprocess,sys
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sha=lambda b:hashlib.sha256(b).hexdigest()
PARENT=HERE.parent/'hia_arm64_authored_stream_register_dag_20261224'
sys.path.insert(0,str(PARENT))
assert sha((PARENT/'run_actual.py').read_bytes())=='6ba2b20e764d3bf0774939dadf202fa9ff9e56436ff54ab33e5eb525200cac27'
from run_actual import PIN_SOURCE,PIN_CORE,PIN_OBJECT,PIN_TOOL,PIN_PRIOR,MASK,OP,caprun,run_subject,resource_ok,parse_guest,expected
assert sha((PARENT/'readback.py').read_bytes())=='aff8eb7e871ff194a52e86a7c8c40dad9c5051529ce797523cdab9cef8186855'
spec=importlib.util.spec_from_file_location('exact_prior_stream_readback_chain',PARENT/'readback.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);exact_link=m.exact_link
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from hepta.hia_program import execute_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from experiments.hia_arm64_host_scalar_codegen_20261224.audit_link import audit
from hepta.hia_machine_aarch64_elf import write_elf_object
FRONT='3d2f5ae757b59b3dc2d5cc8408801efbae0adb76';X64='efefeb3159921aea59979079cb3385163d07b776';CROSS='66773bb1414935cecc80c6293160f66315ee555a'
PINS={'output/report.json':'83ba86ed42c0dc29ca9be8869e10b7ebf072d97f2dac6b72b31192c361f7ef0c','output/controls.json':'1b240f41b06ab5a077fea8992e08c0fd83b134093eb1395ecd6b509b88b3d900','output/all-traces.json.gz':'9cb8c669c2ebda6182b082b9b0360900971cd2c7d821911a1e1632fcd7c5800b','publish/fixture-manifest.json':'cc500299da14c8e2179a6c360817d26e310a014f8bbbfc5b293dd5c2c52c7a7d','publish/fixtures.json.gz':'ca55284d2f2db0861d916480d883ba61451cf1d3438a08afbe71a2b842a128f6'}
TRACE_RAW='d9df002b9656c066f5ecc8ce78af75004b7ac5b96b2bb7c9594daba2400d2734'
CROSS_PINS={'publish/ACTUAL.json.gz':'eecfd8ce59e932f59016003c526272f05842ed46d9e18c96ac38bd1b012f4a93','publish/PUBLIC_SUMMARY.json':'4a45c84334a22616f04e5acb8b974b611faf29aa19e3a67d1cea680c2125a364','ACTUAL.json':'522950b65d1d5af7e0f51b894719dc82a923ff63ee8c8f3c38680701d8b72565'}
PLANNER_PINS={'planner.elf':'c12dd9c7e54b4920e8cae2e89b4cdd1416bbd88b83ba4762672d83873ea716fe','planner.o':PIN_OBJECT,'planner.link.json':'89fb3cf56a6080afb673a531c98de562c199668ddf38c5af30ee42caf9a6141c','planner_guest.c':'54d6c0e9aad1144defdc91766eae887f4d379ff5d6858813b7ad8458bf48ffa3'}
HELPERS={'container':'7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374','object':'1384502644942a8bb290b3d12679a91b8edd24e0f549d444daa8fdc39a9b67a2','observer':'36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f','libc':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac','loader':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e'}
SOURCE='bd5c8eeaa9afd8bcea54049acc9c0474bd63f5d4c44485c742d30bc5837736c6';CORE='fd156c076f04adfa4a6df382193aae175bcbb25e022144e60a16ec74bbe4d589';MAGIC=int.from_bytes(b'HIAA64O1','little')
def load_sources(front,cross):
    assert all(sha((front/k).read_bytes())==v for k,v in PINS.items()) and all(sha((cross/k).read_bytes())==v for k,v in CROSS_PINS.items())
    rep=json.loads((front/'output/report.json').read_bytes());ctrl=json.loads((front/'output/controls.json').read_bytes());raw=gzip.decompress((front/'output/all-traces.json.gz').read_bytes());assert sha(raw)==TRACE_RAW==rep['raw_trace_sha256'];trace=json.loads(raw)
    man=json.loads((front/'publish/fixture-manifest.json').read_bytes());encoded=gzip.decompress((front/'publish/fixtures.json.gz').read_bytes());assert sha(encoded)==man['raw_sha256'];files=json.loads(encoded)
    assert set(files)=={x['path'] for x in man['files']} and all(len(base64.b64decode(files[x['path']]))==x['bytes'] and sha(base64.b64decode(files[x['path']]))==x['sha256'] and base64.b64decode(files[x['path']])==(front/'output'/x['path']).read_bytes() for x in man['files'])
    xraw=gzip.decompress((cross/'publish/ACTUAL.json.gz').read_bytes());assert xraw==(cross/'ACTUAL.json').read_bytes();xr=json.loads(xraw);assert xr['exact_corrected_frontend_commit']==FRONT and xr['exact_corrected_target_commit']==X64 and xr['exact_corrected_target_report_sha256']=='dc7ed300fac9092880577477f5f19b4b2a8b3fc164c081ccfe416a5f1cd66866' and xr['exact_corrected_trace_sha256']==TRACE_RAW and xr['actual_raw_sources']==41
    result=[];cores={};names=[]
    for z in ctrl['sources']:
        rr=trace['raw'][z['raw_id']];body=bytes.fromhex(rr['raw_hex']);name=z['name'];assert body==(front/'output'/(name+'.hepta')).read_bytes() and sha(body)==z['source_sha256']==rr['source_sha256'] and not rr['partial_discarded']
        tt=rr['trace'];assert len(tt)==len(body) and all(x[0]==i and x[1]==body[i] for i,x in enumerate(tt)) and all(x[3]==y[2] for x,y in zip(tt,tt[1:]))
        ev=rr['name_events']['3'];a,b=ev['start'],ev['end'];symbol=body[a:b];assert ev['word']==3|(1<<8)|(a<<16)|(b<<32) and [x[0] for x in tt if x[4]==ev['word']]==[b]
        assert 1<=len(symbol)<=192 and re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]*',symbol) is not None
        symbol=symbol.decode('ascii');c,mp=assemble_program_with_map(body);doc=c.as_dict();assert mp==z['ordinary_source_map'] and c.sha256==z['core_sha256'] and c.canonical_bytes==(front/'output'/(name+'.core.json')).read_bytes()
        assert doc['exports']==[symbol] and len(doc['functions'])==1;f=doc['functions'][0];assert f['name']==symbol and [p['type'] for p in f['params']]==['u64','u64'] and f['returns']==['u64'] and f['effects']==[] and len(f['blocks'])==1
        bl=f['blocks'][0];assert bl['params']==f['params'];slots={p['name']:i for i,p in enumerate(f['params'])};ops=[]
        for o in bl['ops']:
            assert len(o['args'])==2 and len(o['out'])==1 and o['out'][0]['type']=='u64' and o['attrs']=={} and o['op'] in OP.values();ox=next(k for k,v in OP.items() if v==o['op']);ops.append([ox,*[slots[v] for v in o['args']]]);slots[o['out'][0]['name']]=len(slots)
        term=bl['term'];assert term['op']=='ret' and len(term['values'])==1;ret=slots[term['values'][0]];native=z['native_descriptor'];nr=native['native_rows'];head=native['native_header']
        assert 1<=len(ops)<=32 and rr['actual_rows']==len(ops)==native['actual_row_count'] and native['actual_return_slot']==ret+1 and head==len(ops)|(ret<<6) and native['actual_words']==[head,*nr]==z['ordinary_descriptor_oracle']
        assert nr==[op|(x<<3)|(y<<9) for op,x,y in ops]
        # Source name is the actual native role 3 event and is exactly the
        # ordinary source export; compare the existing x64/MS independent chain.
        matches=[x for x in xr['actual_objects'] if x['source']==name];assert matches and all(x['public_symbol']==symbol and x['native_name_event']==ev and x['raw_sha256']==z['source_sha256'] and x['actual_core_sha256']==c.sha256 for x in matches)
        for x in z['actual_header_equality']:
            pair=trace['pairs'][x['pair_id']];assert pair['actual_result']==1 and x['actual_equal']
        for x in z['actual_bindings']:
            tok=rr['name_events'][str(x['role'])];rawname=body[tok['start']:tok['end']];binding=trace['bindings'][x['lookup_id']]
            assert rawname==bytes.fromhex(x['raw_hex'])==bytes.fromhex(trace['lexical'][binding['candidate_lex_id']]['raw_hex']) and binding['result']==x['actual_slot']
        result.append({'name':name,'source_symbol':symbol,'native_public_name_event':ev,'raw_id':z['raw_id'],'source_sha256':z['source_sha256'],'core_sha256':c.sha256,'ops':ops,'result':ret,'actual_native_descriptor':native,'same_prior_x64_MS_source_rows':len(matches)})
        cores[name]=c;names.append(symbol)
    assert len(result)==len(cores)==41 and max(map(len,names))==128 and len(ctrl['negative_raw'])==13 and len(ctrl['semantic_controls'])==8 and all(x['no_descriptor'] for x in ctrl['semantic_controls']) and len(ctrl['explicit_invalid'])==29
    return result,cores
def payload(part):
    data=b'HIAASIN1'+struct.pack('<2Q',len(part),1)
    for r in part:
        nr=r['actual_native_descriptor']['native_rows'];head=r['actual_native_descriptor']['native_header'];data+=struct.pack('<34Q',head&63,head>>6,*nr,*([0]*(32-len(nr))))
    return data
def packet(name,text):
    return struct.pack('<8Q',MAGIC,1,len(name),len(text),0,0,0,0)+name+text
def exact_object(obj,name,text):
    assert obj==write_elf_object(text,[{'name':name,'offset':0,'size':len(text),'global':True}],[])
    e=Elf(obj,1);assert e.body(name)==text and set(e.defs)=={name} and e.relocs('.rela.text',e.symbols)=={} and e.symbols==[('',0,0,0,0,0),('',3,0,1,0,0),('$x',0,0,1,0,0),(name,18,0,1,0,len(text))]
    assert e.data(e.by_name['.strtab'][1])==b'\0$x\0'+name.encode()+b'\0'
    return {'object_sha256':sha(obj),'object_bytes':len(obj),'text_sha256':sha(text),'text_bytes':len(text),'public_symbol':name,'stock_complete_byte_equality':True}
def fixture(r,c,rng):
    pairs=list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)];out=[]
    for a,b in pairs:
        q=execute_program(c,r['source_symbol'],[a,b],max_steps=256);val=expected(r['ops'],r['result'],a,b);assert q['status']=='returned' and q['values']==[val];out.append(struct.pack('<5Q',0,a,b,0x123456789abcdef0,val))
    return b'HIAWDAG1'+struct.pack('<2Q',57,1)+b''.join(out)
def main():
    p=argparse.ArgumentParser()
    for k in ('tool-root','helpers','planner','prior-harness','front','cross','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();root=a.tool_root.resolve();h=a.helpers.resolve();pl=a.planner.resolve();prior=a.prior_harness.resolve();out=a.out.resolve()
    assert platform.machine()=='x86_64' and not out.exists();resource_ok(out.parent)
    assert all(sha((root/k).read_bytes())==v for k,v in PIN_TOOL.items()) and all(sha((prior/k).read_bytes())==v for k,v in PIN_PRIOR.items()) and all(sha((pl/k).read_bytes())==v for k,v in PLANNER_PINS.items())
    usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';qemu=usr/'bin/qemu-aarch64'
    paths={'container':h/'arm64_object_container.so','object':h/'arm64_object_container.o','observer':h/'observer','libc':lib/'libc.so.6','loader':lib/'ld-linux-aarch64.so.1'}
    assert {k:sha(v.read_bytes()) for k,v in paths.items()}==HELPERS
    src=(ROOT/'examples/hia_bootstrap/arm64_object_container.hepta').read_bytes();c=assemble_program(src);assert sha(src)==SOURCE and c.sha256==CORE and emit_program_aarch64_direct(c,foreign_buffer_exports=(('f0',1<<20),)).object_bytes==paths['object'].read_bytes()
    helper_audit=audit(paths['object'].read_bytes(),paths['container'].read_bytes(),'arm64_object_container');hist=(HERE.parent/'hia_arm64_host_scalar_codegen_20261224'/'evidence/arm64_object_container-link-audit.json');assert sha(hist.read_bytes())=='665938b58b6a4fd3b9586c636d04a114d5a7e58f32ee156523f05a7f20c83441' and helper_audit==json.loads(hist.read_bytes())
    raw=(PARENT/'stream_register_a64.hepta').read_bytes();c=assemble_program(raw);assert sha(raw)==PIN_SOURCE and c.sha256==PIN_CORE and emit_program_aarch64_direct(c).object_bytes==(pl/'planner.o').read_bytes()
    link=json.loads((pl/'planner.link.json').read_bytes());assert link['all_exact_function_spans']==13 and link['internal_CALL26']==15 and link['external_abort_CALL26']==9
    exact_link((pl/'planner.o').read_bytes(),(pl/'planner.elf').read_bytes(),link,'frontier')
    parent_raw=gzip.decompress((PARENT/'evidence/ACTUAL.json.gz').read_bytes());assert sha(parent_raw)=='f51700fd76f72ea944e19bb15343caf9f19b52712024e4540cb8b4e5cf8f3c99' and json.loads(parent_raw)['actual_planner_link']==link
    sources,cores=load_sources(a.front,a.cross);out.mkdir();for_write=(out/'corpus.json');for_write.write_text(json.dumps(sources,sort_keys=True,indent=2)+'\n')
    for k in PIN_PRIOR:(out/k).write_bytes((prior/k).read_bytes())
    env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};host=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'));bd=out/'plan';bd.mkdir();fp=bd/'fixture.bin';fp.write_bytes(payload(sources))
    report={'schema':'hepta.audit.hia-aarch64-corrected-native-raw-to-singleton.v1','exact_corrected_frontend_commit':FRONT,'exact_corrected_target_commit':X64,'same_x64_MS_source_report_commit':CROSS,'front_pins':PINS,'raw_trace_sha256':TRACE_RAW,'cross_pins':CROSS_PINS,'actual_source_rows':len(sources),'actual_source_corpus_sha256':sha(for_write.read_bytes()),'actual_planner_pins':PLANNER_PINS,'actual_planner_link':link,'actual_serializer_helper_pins':HELPERS,'actual_serializer_helper_link_audit':helper_audit,'actual_tool_pins':PIN_TOOL,'prior_harness_pins':PIN_PRIOR,'actual_rows':[],'actual_planner_completed':False,'actual_target_calls':0,'current_stage':'planner','physical_execution':False,'ordinary_default':False,'production':False}
    def checkpoint(): (out/'summary.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    checkpoint()
    try:
        body,gate=caprun([str(qemu),'-cpu','max',str(pl/'planner.elf'),str(fp),str(link['linked_text_file_offset']),str(link['text_bytes']),str(link['tree_symbol_offset']),str(len(sources))],bd,env)
        za,zb=z3.BitVecs('a b',64);planned,neg,counts,mut=parse_guest(body,sources,1,za,zb);assert len(planned)==41 and counts['frontier']==sum(len(x['ops']) for x in sources)+5
        report.update(actual_planner_completed=True,actual_planner_gate=gate,actual_planner_fixture_sha256=sha(fp.read_bytes()),actual_planner_body_sha256=sha(body),actual_planner_queries=counts,actual_planner_raw_controls_refused=neg,actual_planner_nonexecuted_mutants=mut,actual_complete_machine_source_proofs=len(planned),actual_planned_cases=planned);checkpoint()
        flags=[str(gcc),'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax']
        def run(cmd,folder,tag,timeout=35):
            r=subprocess.run(cmd,capture_output=True,cwd=out,env=host,timeout=timeout);(folder/(tag+'.stdout')).write_bytes(r.stdout);(folder/(tag+'.stderr')).write_bytes(r.stderr);assert r.returncode==0 and not r.stderr,(tag,r.returncode,r.stderr.decode(errors='replace'));return r.stdout
        rng=random.Random(202612241846)
        for g in planned:
            resource_ok(out);name=g['name'];symbol=g['source_symbol'];text=struct.pack('<'+'I'*len(g['actual_guest_words']),*(int(z,16) for z in g['actual_guest_words']));assert 4<=len(text)<=2464 and len(text)%4==0 and 1<=len(symbol)<=192
            folder=out/name;folder.mkdir();stage=folder/'serialize';stage.mkdir();report['current_stage']=name+':serializer';checkpoint()
            wire=packet(symbol.encode(),text);source=stage/'input.bin';source.write_bytes(wire);ob=stage/'output.bin';wb=stage/'workspace.bin'
            o,gt=caprun([str(qemu),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(paths['observer']),str(paths['container']),str(source),str(ob),str(wb),'4104','8','90','165',str(paths['libc'])],stage,env)
            q=json.loads(o);b=ob.read_bytes();w=wb.read_bytes();assert source.read_bytes()==wire and len(b)==4104 and len(w)==8 and q['core_u32']==0 and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
            n=struct.unpack_from('<Q',b)[0];assert 0<n<=4096 and w==struct.pack('<Q',n+8) and b[n+8:]==b'\xa5'*(4104-n-8);obj=b[8:8+n];m=exact_object(obj,symbol,text);objpath=folder/'actual-native-singleton.o';objpath.write_bytes(obj)
            rec={'name':name,'actual_native_public_symbol':symbol,'actual_source_sha256':g['source_sha256'],'actual_core_sha256':g['core_sha256'],'actual_native_name_event':g['native_public_name_event'],'actual_machine_proof_query_sha256':g['query_sha256'],'actual_serializer':{'input_sha256':sha(wire),'output_sha256':sha(b),'workspace_sha256':sha(w),'actual_gate':gt},'actual_object':m,'actual_target_completed':False}
            report['actual_rows'].append(rec);report['current_stage']=name+':target';checkpoint()
            f=fixture(g,cores[name],rng);fp=folder/'fixture.bin';fp.write_bytes(f);header=out/(name+'.h');header.write_text('extern uint64_t '+symbol+'(uint64_t,uint64_t);\nstatic const leaf_fn funcs[]={'+symbol+'};\n')
            exe=folder/'observer.elf';assert not run(flags+[f'-DSUBJECT_HEADER="{header.name}"','observe.c','abi.S',str(objpath),'-o',str(exe)],folder,'target-link')
            lf=folder/'link.json';run([sys.executable,'-B',str(out/'verify_link.py'),str(objpath),str(exe),str(lf),sha(obj),symbol],folder,'target-audit',15);li=json.loads(lf.read_bytes());assert li['relocations']==0 and li['all_exact_function_spans']==1;exact_link(obj,exe.read_bytes(),li,symbol)
            td=folder/'target';td.mkdir();o,gp=run_subject([str(qemu),'-cpu','max',str(exe),str(fp),str(li['linked_text_file_offset']),str(li['text_bytes']),str(li['tree_symbol_offset']),'57'],td,env);assert o==b'PASS rows=57 native_calls=57 full_loaded_text_equal=1 ABI=1\n'
            assert sha(exe.read_bytes())==li['linked_executable_sha256'] and objpath.read_bytes()==obj
            rec.update(actual_target_completed=True,actual_target_calls=57,actual_target_gate=gp,actual_link=li,fixture_sha256=sha(f));report['actual_target_calls']+=57;checkpoint()
            print('actual native raw->A64->singleton->ABI',name,symbol[:20],len(text),flush=True)
        assert len(report['actual_rows'])==41 and report['actual_target_calls']==41*57;report['current_stage']='complete';checkpoint()
    except BaseException as ex:
        report['actual_stopped_exception']=type(ex).__name__;checkpoint();raise
    print({k:v for k,v in report.items() if type(v) in (int,bool,str) and k not in ('schema',)})
if __name__=='__main__':main()
