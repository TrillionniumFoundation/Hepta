"""Actual AArch64 HIA native planner -> guest words -> supplied proof -> ABI."""
from pathlib import Path
import argparse,gzip,hashlib,itertools,json,os,platform,random,select,shutil,struct,subprocess,sys,time
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE.parent/'hia_aarch64_stock_pure_cfg_20261224'))
from qualify import caprun,host_limits,setup

from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct,compile_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from author import document
MASK=(1<<64)-1;EMPTY=(1<<54)-1;BAD=MASK;BATCH=96
sha=lambda b:hashlib.sha256(b).hexdigest()
PIN_SOURCE='f5c830094e990aeff17ed325b9ff630da640aeb5183ab10eed007c40c5fd5c7d'
PIN_CORE='2d579a706b3d08e2471021b300cb24fdcd63b32b767dbd429925e433877216be'
PIN_OBJECT='ce1ea14053b7ce4ce9dbf6a15f46fd6bcfc5af2a694c838c2383d9663207c4e1'
PIN_TOOL={'usr/bin/aarch64-linux-gnu-gcc-14':'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',
 'usr/bin/aarch64-linux-gnu-ld.bfd':'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',
 'usr/aarch64-linux-gnu/lib/libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',
 'usr/lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',
 'usr/bin/qemu-aarch64':'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'}
PIN_PRIOR={'observe.c':'ec995f610a0ffcfb15159b2a8cef65daa98e493a01967cc0b60b65f79022f018',
 'abi.S':'06f81b061752809e9937785a05c615eb4c866397c762642cb330c1f933dfe118',
 'verify_link.py':'3587724308e3bc3ffb938093089503857e7107910f9974a7773bde1048cd5bab'}
PINS_CORPUS={'stream':{'commit':'beb1fcb6898db8ddb7627ab3ce01d1e5e31ebb0b','blob':'bf54342a2828ab94c4f2145f2683987314e32ca7','gzip':'2382e108b0dd948b6715ca2df1de297346a771b11d7f9b1ede720f6299551ec0','raw':'a496d34f5864cc00ebd4b7fdf8d28c3e6840bf7456141e79119e63e2aea92f1e','bytes':8398881},
 'register':{'commit':'87cfd1366aaf13127898133010f4fb62444a8e60','tree':'0b6c7bcfa30817347c402fdfebdc00840a08187b','blob':'ca91b24f2e7edd55877733830e8bb468efb0135c','gzip':'d16b7b83ae75775de4ad25342b62daaa6cddaf2ee461326afbaabb4be20cba13','raw':'172bc52bf1f2e657ea2505fcadc29c1744c87eca4e03befef7811eac29746265','bytes':5814212}}
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}

def resource_ok(out):
    assert shutil.disk_usage(out).free>=int(3.5*(1<<30))
    assert int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024>=1<<30

def load_corpus(path,kind):
    pin=PINS_CORPUS[kind];b=path.read_bytes();assert sha(b)==pin['gzip'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==pin['blob'];raw=gzip.decompress(b);assert len(raw)==pin['bytes'] and sha(raw)==pin['raw'];return json.loads(raw)

def core_source(name,ops,ret):
    params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))]
    return verify_program({'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':OP[op],'args':[names[a],names[b]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)],'term':{'op':'ret','values':[names[ret]]}}]}]})

def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def expected(ops,ret,a,b):
    v=[a,b]
    for op,x,y in ops:v.append(calc(op,v[x],v[y])&MASK)
    return v[ret]
def enc(op,a,b):return op|(a<<3)|(b<<9)
def map_fields(lo,hi):
    assert lo>>54==hi>>54==0
    return [(m>>(6*i))&63 for m in (lo,hi) for i in range(9)]
def map_pack(fields):
    assert len(fields)==18
    return tuple(sum(v<<(6*i) for i,v in enumerate(fields[j:j+9])) for j in (0,9))
def mask(values):return sum(1<<v for v in values)
def decode_one(w,regs,tail=False):
    assert 0<=w<1<<32
    op=BASE[w&0xffe0fc00];dst=w&31;a=(w>>5)&31;b=(w>>16)&31
    assert dst<18 and b<18 and b in regs
    if tail:
        assert op==5 and dst==0 and a==31
        assert isinstance(regs[b],z3.BitVecRef)
        regs[0]=regs[b]
    else:
        assert a<18 and a in regs
        regs[dst]=calc(op,regs[a],regs[b])
    return op,dst,a,b
def direct_decode(words,a,b):
    regs={0:a,1:b};assert words and words[-1]==0xd65f03c0
    for i,w in enumerate(words[:-1]):
        isa_move=((w>>5)&31)==31
        assert not isa_move or i==len(words)-2
        decode_one(w,regs,isa_move)
    return regs[0]

class Reader:
    def __init__(self,raw):self.raw=raw;self.at=0
    def bytes(self,n):
        assert 0<=n<=len(self.raw)-self.at
        q=self.raw[self.at:self.at+n];self.at+=n;return q
    def words(self,n):return struct.unpack('<'+'Q'*n,self.bytes(8*n))

def parse_guest(raw,part,controls,a,b):
    r=Reader(raw);assert r.bytes(8)==b'HIAASO01' and r.words(2)==(len(part),controls)
    reports=[];invalid=0;counts={'frontier':0,'initial':0,'step':0,'finish':0};mutants=[]
    for g in part:
        name=g['name'];ops=g['ops'];ret=g['result'];n=len(ops)
        assert r.words(4)==(n,ret,18014398509477952,EMPTY);counts['initial']+=2
        actual_before={};actual_after={};needed={ret}
        for slot in range(n,0,-1):
            actual_after[slot]=mask(needed)
            if slot+1 in needed:needed.remove(slot+1);needed.update(ops[slot-1][1:])
            actual_before[slot]=mask(needed);counts['frontier']+=1
        fields=[0,1]+[63]*16;regs={0:a,1:b};vals=[a,b];words=[];trace=[];max_reg=1
        for slot,(op,x,y) in enumerate(ops,1):
            before,after,word,nl,nh,*negative=r.words(11);counts['step']+=9;assert negative==[BAD]*6;invalid+=6
            assert before==actual_before[slot] and after==actual_after[slot]
            assert all(v in fields for v in range(slot+1) if (before>>v)&1)
            vals.append(calc(op,vals[x],vals[y]));new=map_fields(nl,nh);old=fields[:]
            assert len({v for v in new if v!=63})==len([v for v in new if v!=63]) and all(v==63 or v<slot+2 for v in new)
            if ((after>>(slot+1))&1)==0:
                assert word==0 and new==fields
            else:
                ia=fields.index(x);ib=fields.index(y)
                if not (after>>x)&1:dest=ia
                elif not (after>>y)&1:dest=ib
                else:
                    free=[i for i,v in enumerate(fields) if i not in (ia,ib) and (v==63 or not (after>>v)&1)]
                    assert free,(name,slot,'independent pressure')
                    dest=free[0]
                assert word and decode_one(word,regs)==(op,dest,ia,ib)
                old[dest]=slot+1;assert new==old
                words.append(word);max_reg=max(max_reg,dest,ia,ib)
            for v in range(slot+2):
                if (after>>v)&1:
                    assert v in new and new.index(v) in regs and z3.eq(regs[new.index(v)],vals[v]),(name,slot,v)
            trace.append({'slot':slot,'before_live':before,'after_live':after,'before_map':map_pack(fields),'after_map':[nl,nh],
                          'actual_word':f'{word:08x}','six_raw_refusals':True})
            fields=new
        ln,w1,w2,bad=r.words(4);counts['finish']+=4;assert bad==BAD;invalid+=1
        fin=fields.index(ret)
        if fin==0:assert ln==1 and w1==0xd65f03c0 and w2==BAD;words.append(w1);invalid+=1
        else:
            assert ln==2 and w2==0xd65f03c0
            assert decode_one(w1,regs,True)==(5,0,31,fin)
            words += [w1,w2];max_reg=max(max_reg,fin)
        want=vals[ret];got=direct_decode(words,a,b)
        assert z3.eq(regs[0],want) and z3.eq(got,want),(name,'exact ordered expression')
        s=z3.Solver();s.set(timeout=1500);s.add(got!=want);assert s.check()==z3.unsat,(name,'direct proof refusal')
        if n==1 and ret==2:
            mutated=list(words);first=mutated[0];op=BASE[first&0xffe0fc00]
            mutated[0]=(first&0x001f03ff)|(0xca000000 if op!=6 else 0x8b000000)
            m=direct_decode(mutated,a,b);q=z3.Solver();q.set(timeout=1500);q.add(m!=want)
            if q.check()==z3.sat:mutants.append({'name':name,'words':[f'{w:08x}' for w in mutated],
                'a':q.model().eval(a,model_completion=True).as_long(),'b':q.model().eval(b,model_completion=True).as_long(),'not_executed':True})
        reports.append({**g,'actual_frontier_peak':max(x.bit_count() for x in actual_after.values()),'highest_physical_register':max_reg,
            'actual_guest_words':[f'{w:08x}' for w in words],'actual_trace':trace,'actual_finish_words':ln,
            'actual_all_input_UNSAT':True,'ordered_structural_equal':True,'query_sha256':sha(s.to_smt2().encode())})
    if controls:
        raw_controls=r.words(15);assert raw_controls==(BAD,)*15;invalid+=15
        counts['frontier']+=5;counts['initial']+=1;counts['step']+=6;counts['finish']+=3
    assert r.bytes(8)==b'TEXTOK01' and r.at==len(raw)
    return reports,invalid,counts,mutants

def run_subject(command,out,env):
    # Previous wide-DAG observer source retained byte-for-byte. This wrapper
    # verifies the same six exact numeric limits and no live child on return.
    start=time.monotonic();p=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup);ready=b'';host=None;released=False
    try:
        rd,_,_=select.select([p.stdout],[],[],5)
        if rd:ready=p.stdout.readline()
        if ready==b'READY exact guest caps\n':
            host=host_limits(p.pid);released=all(g['exact'] for g in host.values())
        o,e=p.communicate(b'Y' if released else b'',timeout=max(0.1,20-(time.monotonic()-start)))
    except (subprocess.TimeoutExpired,FileNotFoundError,StopIteration):
        p.kill();o,e=p.communicate(timeout=5)
    finally:
        if p.poll() is None:p.kill();p.wait(timeout=5)
    (out/'guest.stdout').write_bytes(ready+o);(out/'guest.stderr').write_bytes(e)
    gate={'actual_exit':p.returncode,'actual_guest_ready':ready==b'READY exact guest caps\n','actual_host_limits':host,'released':released,'stdout_sha256':sha(ready+o),'stderr_sha256':sha(e)}
    (out/'gate.json').write_text(json.dumps(gate,indent=2,sort_keys=True)+'\n')
    assert p.returncode==0 and released and not e
    return o,gate

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('tool-root','prior-harness','stream-report','register-report','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();root=a.tool_root.resolve();prior=a.prior_harness.resolve()
    assert platform.machine()=='x86_64' and not out.exists();resource_ok(out.parent)
    assert all(sha((root/k).read_bytes())==v for k,v in PIN_TOOL.items()) and all(sha((prior/k).read_bytes())==v for k,v in PIN_PRIOR.items())
    stream=load_corpus(a.stream_report,'stream');reg=load_corpus(a.register_report,'register')
    assert stream['actual_source_graphs']==1114 and reg['actual_prior_stream_inputs']==1114 and reg['actual_pressure_controls']==reg['actual_explicit_register_pressure_refusals']==8
    cases=[];same=lambda x:{k:x[k] for k in ('name','ops','result','core_sha256')}
    assert [same(x) for x in stream['actual_graphs']]==[same(x) for x in reg['actual_cases']]
    for x in stream['actual_graphs']+reg['actual_refusals']:
        g=same(x);assert core_source(g['name'],g['ops'],g['result']).sha256==g['core_sha256'];cases.append(g)
    assert len(cases)==1122 and len({x['name'] for x in cases})==1122 and all(1<=len(x['ops'])<=32 for x in cases)
    out.mkdir();(out/'corpus.json').write_text(json.dumps(cases,indent=2,sort_keys=True)+'\n')
    raw=(HERE/'stream_register_a64.hepta').read_bytes();c=assemble_program(raw);assert raw==render_assembly(document()).encode() and sha(raw)==PIN_SOURCE and c.sha256==PIN_CORE
    o=emit_program_aarch64_direct(c);duplicate=emit_program_aarch64_direct(c);assert o.object_bytes==duplicate.object_bytes and sha(o.object_bytes)==PIN_OBJECT and len(o.object_bytes)==27752 and len(o.text_bytes)==25980
    e=Elf(o.object_bytes,1);rr=e.relocs('.rela.text',e.symbols);assert len(e.defs)==13 and sum(z[1] in e.defs for z in rr.values())==15 and sum(z[1]=='abort' for z in rr.values())==9
    compile_program_aarch64_direct(o,program=c,output=out/'planner.o');assert (out/'planner.o').read_bytes()==o.object_bytes
    for k in PIN_PRIOR:(out/k).write_bytes((prior/k).read_bytes())
    (out/'planner_guest.c').write_bytes((HERE/'planner_guest.c').read_bytes())
    usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';qemu=usr/'bin/qemu-aarch64'
    flags=[str(gcc),'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax']
    host_env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'));guest_env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))}
    def run(cmd,folder,tag,env=host_env,timeout=35):
        r=subprocess.run(cmd,capture_output=True,cwd=out,env=env,timeout=timeout);(folder/(tag+'.stdout')).write_bytes(r.stdout);(folder/(tag+'.stderr')).write_bytes(r.stderr);assert r.returncode==0 and not r.stderr,(tag,r.returncode,r.stderr.decode(errors='replace'));return r.stdout
    planner=out/'planner.elf'
    assert not run(flags+['planner_guest.c','planner.o','-o',str(planner)],out,'planner-link')
    run([sys.executable,'-B',str(out/'verify_link.py'),str(out/'planner.o'),str(planner),str(out/'planner.link.json'),PIN_OBJECT,'frontier'],out,'planner-audit',timeout=15)
    link=json.loads((out/'planner.link.json').read_bytes());assert sha(planner.read_bytes())==link['linked_executable_sha256'] and link['all_exact_function_spans']==13 and link['internal_CALL26']==15 and link['external_abort_CALL26']==9
    reports=[];batch_receipts=[];counts={'frontier':0,'initial':0,'step':0,'finish':0};invalid=0;mutants=[]
    za,zb=z3.BitVecs('a b',64)
    for start in range(0,len(cases),BATCH):
        resource_ok(out);part=cases[start:start+BATCH];bd=out/('plan-'+str(start));bd.mkdir();controls=int(start==0)
        payload=b'HIAASIN1'+struct.pack('<2Q',len(part),controls)
        for g in part:
            rows=[enc(*x) for x in g['ops']];payload+=struct.pack('<34Q',len(rows),g['result'],*rows,*([0]*(32-len(rows))))
        fixture=bd/'fixture.bin';fixture.write_bytes(payload)
        command=[str(qemu),'-cpu','max',str(planner),str(fixture),str(link['linked_text_file_offset']),str(link['text_bytes']),str(link['tree_symbol_offset']),str(len(part))]
        body,gate=caprun(command,bd,guest_env)
        rows,neg,q,ms=parse_guest(body,part,controls,za,zb);reports+=rows;invalid+=neg;mutants+=ms
        for k,v in q.items():counts[k]+=v
        batch_receipts.append({'start':start,'graphs':len(part),'actual_guest_gate':gate,'actual_fixture_sha256':sha(payload),'actual_guest_body_sha256':sha(body),'actual_negative_controls':neg,'actual_native_queries':q})
        assert sha(planner.read_bytes())==link['linked_executable_sha256'] and fixture.read_bytes()==payload
        print('actual planner batch',start,len(part),flush=True)
    assert len(reports)==len(cases) and len(mutants)>=4 and counts['frontier']==sum(len(g['ops']) for g in cases)+5
    # Target code comes from actual guest outputs and the independent complete
    # decoded proof just completed. No reference re-emission/split replacement.
    modules=[];rng=random.Random(202612241846);calls=0
    for start in range(0,len(reports),BATCH):
        resource_ok(out);part=reports[start:start+BATCH];blob=bytearray();symbols=[];fixtures=[];md=out/('target-'+str(start));md.mkdir()
        for i,g in enumerate(part):
            words=[int(w,16) for w in g['actual_guest_words']];code=struct.pack('<'+'I'*len(words),*words)
            symbols.append({'name':g['name'],'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
            pairs=list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]
            for x,y in pairs:fixtures.append((i,x,y,0x123456789abcdef0,expected(g['ops'],g['result'],x,y)))
        obj=write_elf_object(bytes(blob),symbols,[]);objpath=md/'actual-generated.o';objpath.write_bytes(obj);de=Elf(obj,1);assert set(de.defs)=={z['name'] for z in symbols} and de.relocs('.rela.text',de.symbols)=={} and all(de.body(z['name'])==bytes(blob[z['offset']:z['offset']+z['size']]) for z in symbols)
        fp=md/'fixture.bin';fp.write_bytes(b'HIAWDAG1'+struct.pack('<QQ',len(fixtures),len(part))+b''.join(struct.pack('<5Q',*z) for z in fixtures))
        header=out/('subject-'+str(start)+'.h');header.write_text('\n'.join('extern uint64_t '+g['name']+'(uint64_t,uint64_t);' for g in part)+'\nstatic const leaf_fn funcs[]={'+','.join(g['name'] for g in part)+'};\n')
        exe=md/'observer.elf';assert not run(flags+[f'-DSUBJECT_HEADER="{header.name}"','observe.c','abi.S',str(objpath),'-o',str(exe)],md,'link')
        lf=md/'link.json';run([sys.executable,'-B',str(out/'verify_link.py'),str(objpath),str(exe),str(lf),sha(obj),part[0]['name']],md,'audit',timeout=15)
        li=json.loads(lf.read_bytes());assert li['relocations']==0 and li['all_exact_function_spans']==len(part) and sha(exe.read_bytes())==li['linked_executable_sha256']
        command=[str(qemu),'-cpu','max',str(exe),str(fp),str(li['linked_text_file_offset']),str(li['text_bytes']),str(li['tree_symbol_offset']),str(len(fixtures))]
        body,gate=run_subject(command,md,guest_env);assert body==f'PASS rows={len(fixtures)} native_calls={len(fixtures)} full_loaded_text_equal=1 ABI=1\n'.encode()
        assert sha(exe.read_bytes())==li['linked_executable_sha256'] and objpath.read_bytes()==obj
        modules.append({'start':start,'actual_symbols':len(part),'actual_text_bytes':len(blob),'actual_calls':len(fixtures),'object_sha256':sha(obj),'fixture_sha256':sha(fp.read_bytes()),'actual_link':li,'actual_gate':gate});calls+=len(fixtures);print('actual generated batch',start,len(fixtures),flush=True)
    assert calls==1122*57
    result={'schema':'hepta.audit.hia-arm64-guest-stream-register-dag.v1','exact_prior_corpus':PINS_CORPUS,'source_sha256':PIN_SOURCE,'planner_core_sha256':PIN_CORE,'planner_object_sha256':PIN_OBJECT,'actual_planner_link':link,'actual_planner_batches':batch_receipts,'actual_source_graphs':len(cases),'actual_original_graphs':1114,'actual_x64_pressure_controls':8,'actual_a64_accepted':len(reports),'actual_a64_pressure_controls_accepted':sum(x['name'].startswith('pressure_') for x in reports),'actual_native_planner_queries':counts,'actual_native_invalid_controls':invalid,'actual_direct_all_input_UNSAT':len(reports),'actual_structural_ordered_equal':len(reports),'actual_nonexecuted_mutants_sat':mutants,'actual_target_ABI_calls':calls,'actual_complete_modules':modules,'actual_text_bytes':sum(m['actual_text_bytes'] for m in modules),'actual_max_register':max(g['highest_physical_register'] for g in reports),'actual_cases':reports,'actual_exact_guest_output_objects':True,'actual_target_source_corpus_sha256':sha((out/'corpus.json').read_bytes()),'prior_harness_source_sha256':PIN_PRIOR,'actual_tool_pins':PIN_TOOL,'physical_arm64':False,'ordinary_default':False,'production':False}
    (out/'generation.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('actual_cases','actual_planner_batches','actual_complete_modules','actual_nonexecuted_mutants_sat')},sort_keys=True))
if __name__=='__main__':main()
