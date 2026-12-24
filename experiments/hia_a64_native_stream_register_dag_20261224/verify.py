"""Execute native streaming planner on pinned pure graphs; independent supplied-word proof."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
import base64,ctypes,gzip,hashlib,json,os,random,struct,subprocess,sys,itertools
CORE,D=map(Path,sys.argv[1:3]);CORE=CORE.resolve();D=D.resolve();sys.path.insert(0,str(CORE));sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
assert not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ)
from hepta.hia_native_helpers import native_helpers_scope_active
from hepta.hia_producer_scope_state import COMPILER_PRODUCER,HOSTED_SCALAR_PRODUCER,MODULE_CORE_JSON_OWNER,MODULE_CORE_JSON_INTAKE
def owner_guard():
    assert not native_helpers_scope_active() and all(x.get() is None for x in (COMPILER_PRODUCER,HOSTED_SCALAR_PRODUCER,MODULE_CORE_JSON_OWNER,MODULE_CORE_JSON_INTAKE))
def source_guard():
    owner_guard()
    h=subprocess.check_output(["git","-C",str(CORE),"rev-parse","HEAD","HEAD^{tree}"],timeout=10).decode().splitlines()
    assert h==["5eeb378bf008d70921eef9cae3702146a9a755a6","ac8903994ea8e0fb5646b56dea26416c9cecf88b"]
    contract=(CORE/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()
    assert sha(contract)=="44adb9b08d025712a4a17048790dd91bfde4b32c753c00b89dcd3e6847d555f2"
    files=json.loads(contract)["source_identity"]["files"]
    assert all(sha((CORE/k).read_bytes())==v for k,v in files.items())
    return {"head":h[0],"tree":h[1],"support_sha256":sha(contract),"source_files":len(files)}
identity=source_guard()
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
p=assemble_program((D/'stream_register_a64.hepta').read_bytes());owner_guard()
planner_x64=emit_program_machine(p).object_bytes;planner_a64=emit_program_aarch64_direct(p).object_bytes
(D/'planner.x64.o').write_bytes(planner_x64);(D/'planner.a64.o').write_bytes(planner_a64)
subprocess.run(['cc','-shared','-Wl,-z,noexecstack,-z,relro,-z,now','-o',str(D/'planner.so'),str(D/'planner.x64.o')],check=True,timeout=20)
raw=(D/'planner.so').read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
names=['frontier','initial','step','finish'];f={n:getattr(dll,n) for n in names};verify_loaded_symbols(fd,f)
arities=[4,0,5,4]
for name,arity in zip(names,arities):f[name].argtypes=[ctypes.c_uint64]*arity;f[name].restype=ctypes.c_uint64
queries=[];counts={n:0 for n in names}
def ask(name,*args):
    assert len(args)==arities[names.index(name)]
    result=f[name](*args);counts[name]+=1
    queries.append((names.index(name),*args,*([0]*(5-len(args))),result))
    return result

OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'};MASK=(1<<64)-1;REGS=(0,1,9,10,11,12,13,14,15)
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
def core_source(name,ops,ret):
    params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];ns=['a','b']+['v'+str(i) for i in range(len(ops))]
    return verify_program({'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':OP[op],'args':[ns[a],ns[b]],'out':[{'name':ns[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)],'term':{'op':'ret','values':[ns[ret]]}}]}]})
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()&MASK
def expected(ops,ret,a,b):
    vals=[a,b]
    for op,x,y in ops:vals.append(calc(op,vals[x],vals[y]))
    return vals[ret]
def fields(m):return [(m>>(6*i))&63 for i in range(9)]
def bits(s):return sum(1<<x for x in s)
def wire(op,a,b):return op|(a<<3)|(b<<9)
# Exact syntactic DAG identity is a constructive proof for all inputs, no
# SMT timeout or sample-based inference. Intern ordered expression nodes so
# repeated squaring/sharing does not expand exponentially.
class Algebra:
    def __init__(self):self.nodes={('input',0):0,('input',1):1}
    def op(self,k,a,b):
        key=(k,a,b)
        if key not in self.nodes:self.nodes[key]=len(self.nodes)
        return self.nodes[key]
def decode_word(w,regs,algebra,*,final_move=False):
    assert 0<=w<=0xffffffff
    if final_move:
        assert w&0xffe0ffff==0xaa0003e0 and ((w>>16)&31) in REGS
        src=(w>>16)&31;assert src in regs;regs[0]=regs[src]
        return ('mov',0,src)
    op=BASE[w&0xffe0fc00];dst=w&31;left=(w>>5)&31;right=(w>>16)&31
    assert dst in REGS and left in REGS and right in REGS and left in regs and right in regs
    regs[dst]=algebra.op(op,regs[left],regs[right])
    return (op,dst,left,right)
def decode_all(words,algebra):
    regs={0:0,1:1}
    assert 1<=len(words)<=34 and words[-1]==0xd65f03c0 and 0xd65f03c0 not in words[:-1]
    for i,w in enumerate(words[:-1]):
        final_move=(w&0xffe0ffff)==0xaa0003e0
        assert not final_move or i==len(words)-2
        decode_word(w,regs,algebra,final_move=final_move)
    return regs[0]
def decoded_eval(words,a,b):
    regs={0:a,1:b}
    for i,w in enumerate(words[:-1]):
        if (w&0xffe0ffff)==0xaa0003e0:
            assert i==len(words)-2;regs[0]=regs[(w>>16)&31];continue
        op=BASE[w&0xffe0fc00];dst=w&31;left=(w>>5)&31;right=(w>>16)&31
        assert dst in REGS and left in regs and right in regs
        regs[dst]=calc(op,regs[left],regs[right])
    assert words[-1]==0xd65f03c0
    return regs[0]

compressed=base64.b64decode((D/'source-x64-1715.b64').read_bytes())
assert hashlib.sha1(b'blob '+str(len(compressed)).encode()+b'\0'+compressed).hexdigest()=='ca91b24f2e7edd55877733830e8bb468efb0135c'
assert sha(compressed)=='d16b7b83ae75775de4ad25342b62daaa6cddaf2ee461326afbaabb4be20cba13'
original=json.loads(gzip.decompress(compressed));assert len(original['actual_cases'])==1114 and len(original['actual_refusals'])==8
cases=[(r['name'],[tuple(op) for op in r['ops']],r['result'],r['core_sha256'],len(bytes.fromhex(r['machine_hex'])) if 'machine_hex'in r else None) for r in original['actual_cases']+original['actual_refusals']]
assert len({x[0] for x in cases})==1122
reports=[];data=[];refusals=[];mutants=[];neg=0;sub_right_reuse=0
for name,ops,ret,corepin,xbytes in cases:
    n=len(ops);assert 1<=n<=32 and core_source(name,ops,ret).sha256==corepin
    assert all(c.isalnum() or c=='_' for c in name)
    desc=[wire(*r) for r in ops];afters={};needed={ret};mask=bits(needed)
    for slot in range(n,0,-1):
        afters[slot]=mask
        if slot+1 in needed:needed.remove(slot+1);needed.update(ops[slot-1][1:])
        got=ask('frontier',n,slot,desc[slot-1],mask);assert got==bits(needed);mask=got
        assert ask('frontier',n,slot,desc[slot-1]|(1<<15),afters[slot])==MASK;neg+=1
    m=ask('initial');assert fields(m)==[0,1]+[63]*7
    algebra=Algebra();vals=[0,1];regs={0:0,1:1};words=[];trace=[];refusal=None
    for slot in range(1,n+1):
        op,x,y=ops[slot-1];vals.append(algebra.op(op,vals[x],vals[y]));after=afters[slot]
        old=fields(m);ctrl=n|(slot<<6);row=desc[slot-1]
        length=ask('step',ctrl,row,m,after,0);nm=ask('step',ctrl,row,m,after,256)
        for badrow,badm,badafter in ((row&~7,m,after),(row|(1<<15),m,after),(row,m|(1<<54),after),(row,m,after|(1<<63))):
            assert ask('step',ctrl,badrow,badm,badafter,0)==MASK;neg+=1
        if length==MASK:
            assert nm==MASK and (after>>(slot+1))&1
            ia,ib=old.index(x),old.index(y)
            reusable=(not ((after>>x)&1)) or (not ((after>>y)&1))
            free=[i for i,v in enumerate(old) if i not in (ia,ib) and (v==63 or not ((after>>v)&1))]
            assert not reusable and not free,(name,slot)
            refusal={'slot':slot,'after_live':after,'before_map':old,'left':x,'right':y,'op':op,'reason':'all nine slots occupied by required live values','partial_words_not_executed':len(words)};break
        assert nm!=MASK and length in (0,1)
        assert ask('step',ctrl,row,m,after,length+1)==MASK;neg+=1
        if length:
            w=ask('step',ctrl,row,m,after,1)
            decoded=decode_word(w,regs,algebra);assert decoded[0]==op and decoded[2:]==(REGS[old.index(x)],REGS[old.index(y)])
            if op==2 and decoded[1]==decoded[3] and decoded[1]!=decoded[2]:sub_right_reuse+=1
            words.append(w)
        else:
            assert not ((after>>(slot+1))&1) and nm==m
            decoded=None
        new=fields(nm);assert len([v for v in new if v!=63])==len({v for v in new if v!=63})
        for v in range(slot+2):
            if (after>>v)&1:
                assert v in new and REGS[new.index(v)] in regs and regs[REGS[new.index(v)]]==vals[v],(name,slot,v)
        trace.append((slot,after,old,new,decoded));m=nm
    if refusal:
        refusals.append({'name':name,'core_sha256':corepin,'ops':ops,'result':ret,'actual_refusal':refusal});continue
    tailn=ask('finish',n,ret,m,0);assert tailn in (1,2)
    tail=[ask('finish',n,ret,m,i) for i in range(1,tailn+1)]
    assert ask('finish',n,ret,m,tailn+1)==MASK;neg+=1
    words.extend(tail)
    assert decode_all(words,algebra)==vals[ret],name
    # Concrete counterexamples independently disprove mutated arithmetic,
    # never execute mutated machine code.
    if len(ops)==1 and ret==2 and len(mutants)<16:
        w=words[0];bad=list(words);bad[0]=(w&0x001f03ff)|(0xca000000 if ops[0][0]!=6 else 0x8b000000)
        for a,b in ((1,1),(2,3),(0,MASK),(MASK,2),(17,9)):
            try:got=decoded_eval(bad,a,b)
            except (AssertionError,KeyError):break
            if got!=expected(ops,ret,a,b):
                mutants.append({'name':name,'word':f'{bad[0]:08x}','a':a,'b':b,'reference':expected(ops,ret,a,b),'mutant':got,'executed':False});break
    reports.append({'name':name,'core_sha256':corepin,'ops':ops,'result':ret,'words':[f'{w:08x}' for w in words],'ordered_expression_dag_identity_all_inputs':True,'live_frontier_trace_sha256':sha(repr(trace).encode()),'x64_prior_bytes':xbytes})
    data.append((name,ops,ret,words))
assert len(reports)+len(refusals)==1122 and len(mutants)>=4 and sub_right_reuse>0
# Generate bounded exact real A64 ELF modules and independent input rows.
modules=[];rng=random.Random(202612241737)
for start in range(0,len(data),96):
    part=data[start:start+96];blob=bytearray();syms=[];fixtures=[]
    for idx,(name,ops,ret,words) in enumerate(part):
        code=struct.pack('<'+'I'*len(words),*words);syms.append({'name':name,'offset':len(blob),'size':len(code),'global':True});blob.extend(code)
        for a,b in list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]:
            fixtures.append((idx,a,b,0,0,0,expected(ops,ret,a,b)))
    obj=write_elf_object(bytes(blob),syms,[]);stem=f'dag_module_{start}';(D/(stem+'.o')).write_bytes(obj)
    fixture=b'HIASDAG1'+struct.pack('<QQ',len(fixtures),len(part))+b''.join(struct.pack('<7Q',*r) for r in fixtures)
    (D/(stem+'.fixture')).write_bytes(fixture)
    header='\n'.join('extern uint64_t '+r[0]+'(uint64_t,uint64_t);' for r in part)+'\nstatic const uintptr_t funcs[]={'+','.join('(uintptr_t)'+r[0] for r in part)+'};\n'
    (D/(stem+'.h')).write_text(header)
    modules.append({'name':stem,'object_sha256':sha(obj),'fixture_sha256':sha(fixture),'calls':len(fixtures),'anchor':part[0][0],'text_bytes':len(blob),'symbols':len(part)})
# Separate original-cap guest process for each bounded planner input chunk.
planner_batches=[]
for start in range(0,len(queries),2048):
    rows=queries[start:start+2048];stem=f'planner_{start}'
    fixture=b'HIASPLN1'+struct.pack('<QQ',len(rows),4)+b''.join(struct.pack('<7Q',*r) for r in rows)
    (D/(stem+'.fixture')).write_bytes(fixture);planner_batches.append({'name':stem,'fixture_sha256':sha(fixture),'calls':len(rows),'anchor':'frontier'})
verify_loaded_symbols(fd,f);assert os.pread(fd,len(raw)+1,0)==raw and source_guard()==identity
report={'source_identity':identity,'source_sha256':sha((D/'stream_register_a64.hepta').read_bytes()),'planner_core_sha256':p.sha256,'planner_x64_object_sha256':sha(planner_x64),'planner_a64_object_sha256':sha(planner_a64),'prior_exact_graph_artifact_git_blob':'ca91b24f2e7edd55877733830e8bb468efb0135c','prior_exact_graph_artifact_sha256':sha(compressed),'source_graphs':len(cases),'accepted':len(data),'pressure_refusals':len(refusals),'all_input_ordered_expression_DAG_refinement':len(data),'native_x64_planner_queries':len(queries),'queries_by_export':counts,'actual_invalid_rows_or_state_controls':neg,'dead_right_SUB_register_reuses':sub_right_reuse,'proof_method':'structural induction on ordered pure word expression DAG, exact live frontier and supplied actual instruction decode; no commutative rewrite, SMT not used','actual_nonexecuted_mutants_with_concrete_counterexample':mutants,'actual_cases':reports,'actual_refusals':refusals,'modules':modules,'planner_batches':planner_batches,'actual_generated_text_bytes':sum(m['text_bytes'] for m in modules),'physical_execution':False,'production':False}
(D/'generation.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('actual_cases','actual_refusals','modules','planner_batches','actual_nonexecuted_mutants_with_concrete_counterexample')},sort_keys=True))
