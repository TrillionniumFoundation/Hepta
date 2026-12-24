"""Actual x64-host native HIA planner, static A64 emitted words with independent proof."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
import ctypes,gzip,hashlib,itertools,json,os,random,struct,subprocess,sys
from custody import source_guard,owner_guard
C,D=map(lambda s:Path(s).resolve(),sys.argv[1:3]);identity=source_guard(C)
from semantics import structural,numeric,expected,flags,guard,MASK,SIGN,BASE,sha
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from rawload import load
cases,prior=load(Path(sys.argv[3]));p=assemble_program((D/'conditional_pressure_a64.hepta').read_bytes());assert p.sha256=='108969a5f41249a6fb82a39956439eb87c30ec6e1261fca77ae1b8ecdcfe04bf';owner_guard()
xo=emit_program_machine(p);ao=emit_program_aarch64_direct(p);assert xo.object_bytes==emit_program_machine(p).object_bytes and ao.object_bytes==emit_program_aarch64_direct(p).object_bytes
(D/'planner.x64.o').write_bytes(xo.object_bytes);(D/'planner.a64.o').write_bytes(ao.object_bytes)
subprocess.run(['cc','-shared','-Wl,-z,noexecstack,-z,relro,-z,now','-o',str(D/'planner.so'),str(D/'planner.x64.o')],check=True,timeout=20)
native_raw=(D/'planner.so').read_bytes();fd,_=_sealed_executable(native_raw);assert os.pread(fd,len(native_raw)+1,0)==native_raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
names=['row_word','frontier','initial','step','finish'];func={n:getattr(dll,n) for n in names};mapped=verify_loaded_symbols(fd,func)
arity=[6,4,1,5,5]
for name,k in zip(names,arity):func[name].argtypes=[ctypes.c_uint64]*k;func[name].restype=ctypes.c_uint64
queries=[];neg=0;counts={n:0 for n in names}
def ask(name,*args):
 idx=names.index(name);assert len(args)==arity[idx];v=func[name](*args);counts[name]+=1;queries.append((idx,*args,*([0]*(6-len(args))),v));return v
def bad(name,*args):
 global neg
 assert ask(name,*args)==MASK;neg+=1
def pack(f):return sum(v<<(4*i) for i,v in enumerate(f))
def reg(i):return i if i<4 else i+5
def splitmap(m,budget):
 assert m>>(4*budget)==0;return [(m>>(4*i))&15 for i in range(budget)]
for n in (0,1,3,9,10):bad('frontier',n,1,1|(1<<8),16)
for b in (0,1,6,8,10,15,MASK):bad('initial',b)
for n in (0,9):
 bad('row_word',n,1,0,1,0,0)
for k in (0,9,15,MASK):bad('row_word',1,k,0,1,0,0)
bad('row_word',1,1,0,4,0,0);bad('row_word',1,1,0,1,1,0);bad('row_word',1,8,0,1,4,3)
init=pack([0,1,2,3,15,15,15]);assert ask('initial',7)==init
row=1|(1<<8);ctl=4|(1<<4)|(7<<8)
bad('step',ctl|(1<<12),row,init,16,0);bad('step',ctl,row,init|(1<<28),16,0)
bad('step',ctl,row,pack([0,1,2,3,0,15,15]),16,0)
bad('step',ctl,row,init,16,257);bad('step',ctl,row,init,1<<12,0)
bad('finish',4,8,7,init,0);bad('finish',4,4,7,init,0)
accept=[];refused=[];alias=[];maxreg=0;pressure_old={x['name'] for x in prior['actual_pressure_refusals']};wordstream=bytearray();mutants=[];mutation_no_witness=[]
boundary=(0,1,2,SIGN-1,SIGN,SIGN+1,MASK-1,MASK)
for a,b in itertools.product(boundary,repeat=2):assert flags(a,b)==(guard(a,b,7),guard(a,b,8))
rng=random.Random(202612241804);numeric_vectors=[tuple(x) for x in itertools.product((0,1,SIGN-1,SIGN,MASK),repeat=4)]+[tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(128)]
native_vectors=0
for case in cases:
 n=case['native_header']&15;ret=case['native_header']>>4;native=case['original_native_rows']
 for slot,(k,a,b,c,d) in enumerate(case['ops'],1):
  bad('row_word',slot,0,a,b,c,d);bad('row_word',slot,k,slot+3,b,c,d);bad('row_word',slot,k,a,slot+3,c,d)
 after={}
 for t in case['original_backward']:
  s=t['slot'];w=native[s-1];af=t['after'];assert ask('frontier',n,s,w,af)==t['before'];after[s]=af
  bad('frontier',n,s,w|(1<<20),af);bad('frontier',n,s,w,af|(1<<(s+4)))
 for budget in (7,9):
  m=ask('initial',budget);live=[0,1,2,3]+[15]*(budget-4);assert m==pack(live);words=[];trace=[];refusal=None
  for slot,(k,a,b,c,d) in enumerate(case['ops'],1):
   ctl=n|(slot<<4)|(budget<<8);af=after[slot];w=native[slot-1];old=splitmap(m,budget);assert old==live
   ln=ask('step',ctl,w,m,af,0);nm=ask('step',ctl,w,m,af,256)
   bad('step',ctl,w|(1<<20),m,af,0);bad('step',ctl,w,m|(1<<(4*budget)),af,0)
   bad('step',ctl|(1<<12),w,m,af,0);bad('step',ctl,w,m,af,257)
   out=slot+3;dest=None
   if not af>>out&1:
    assert ln==0 and nm==m;bad('step',ctl,w,m,af,1);emitted=[]
   else:
    refs=[a,b] if k<=6 else [a,b,c,d];ix=[old.index(v) for v in refs]
    for v,j in zip(refs,ix):
     if not af>>v&1:dest=j;break
    if dest is None:
     dest=next((j for j,v in enumerate(old) if v==15 or not af>>v&1),None)
    if dest is None:
     assert ln==nm==MASK;bad('step',ctl,w,m,af,1);refusal={'slot':slot,'before_map':old,'after_live':af,'partial_words_not_executed':len(words)};break
    live=old[:];live[dest]=out;assert nm==pack(live)
    if k<=6:
     assert ln==1;word=ask('step',ctl,w,m,af,1);assert BASE[word&0xffe0fc00]==k and (word&31,(word>>5)&31,(word>>16)&31)==(reg(dest),reg(ix[0]),reg(ix[1]));emitted=[word];bad('step',ctl,w,m,af,2)
    else:
     assert ln==2;cmp=ask('step',ctl,w,m,af,1);sel=ask('step',ctl,w,m,af,2)
     assert cmp&0xffe0fc1f==0xeb00001f and ((cmp>>5)&31,(cmp>>16)&31)==(reg(ix[0]),reg(ix[1]))
     assert sel&0xffe00c00==0x9a800000 and ((sel>>12)&15)==(3 if k==7 else 11) and (sel&31,(sel>>5)&31,(sel>>16)&31)==(reg(dest),reg(ix[2]),reg(ix[3]))
     if dest in ix[:2]:alias.append({'name':case['name'],'budget':budget,'slot':slot,'mode':'unsigned' if k==7 else 'signed','physical_reg':reg(dest),'actual_cmp':f'{cmp:08x}','actual_csel':f'{sel:08x}'})
     emitted=[cmp,sel];bad('step',ctl,w,m,af,3)
    maxreg=max(maxreg,reg(dest),*(reg(i) for i in ix))
   trace.append([slot,af,m,nm,[f'{x:08x}' for x in emitted]]);words+=emitted;m=nm
  if refusal is not None:
   assert budget==7;refused.append({'name':case['name'],'budget':budget,'actual_pressure':refusal});continue
  assert ask('finish',n,ret,budget,m,0)==(1 if live.index(ret)==0 else 2)
  tailn=1 if live.index(ret)==0 else 2;tail=[ask('finish',n,ret,budget,m,i) for i in range(1,tailn+1)];bad('finish',n,ret,budget,m,tailn+1);words+=tail
  structural(case,words)
  for v in numeric_vectors:assert numeric(words,v)==expected(case,v);native_vectors+=1
  # Sign-mode mutation controls: independently evaluate actual changed words
  # using explicit 64-bit subtract flags, never execute machine mutants.
  for i,w in enumerate(words):
   if w&0xffe00c00==0x9a800000:
    changed=words[:];cond=(w>>12)&15;assert cond in (3,11);changed[i]=w^(8<<12)
    witness=next((v for v in numeric_vectors if numeric(changed,v)!=expected(case,v)),None)
    if witness is not None:mutants.append({'name':case['name'],'budget':budget,'index':i,'actual_word':f'{w:08x}','mutated_word':f'{changed[i]:08x}','witness':witness,'expected':expected(case,witness),'mutant':numeric(changed,witness),'executed':False})
    else:mutation_no_witness.append({'name':case['name'],'budget':budget,'index':i,'no_finite_witness_not_proved_equivalent':True})
  b=b''.join(struct.pack('<I',w) for w in words);wordstream.extend(b);accept.append({'name':case['name'],'budget':budget,'source_core_sha256':case['core_sha256'],'native_rows':native,'actual_words':[f'{w:08x}' for w in words],'trace_sha256':sha(repr(trace).encode()),'ordered_structural_all_input':True,'independent_numeric_vectors':len(numeric_vectors)})
assert len(accept)+len(refused)==122 and len([x for x in accept if x['budget']==9])==61 and {x['name'] for x in refused}==pressure_old
priorA={(x['name'],x['budget']):x for x in prior['actual_cases']}
assert all(x==priorA[(x['name'],x['budget'])] for x in accept if (x['name'],x['budget']) in priorA) and len(priorA)==112
assert refused==prior['actual_pressure_refusals']
assert all(x['budget']==7 for x in refused) and len(alias)>0 and mutants and maxreg==13
assert any(x['name']=='cmp_dead_overwrite_u' for x in alias) and any(x['name']=='cmp_dead_overwrite_s' for x in alias)
assert verify_loaded_symbols(fd,func)==mapped and os.pread(fd,len(native_raw)+1,0)==native_raw;owner_guard();assert source_guard(C)==identity
rawq=b''.join(struct.pack('<8Q',*q) for q in queries);(D/'native_queries.bin.gz').write_bytes(gzip.compress(rawq,mtime=0));(D/'actual_A64_words.bin').write_bytes(wordstream)
report={'source_identity':identity,'historical_fixture_head':'ecccdc2245322324d731655ff988446c4b73724e','historical_report_sha256':'d230a8a81def901caa52028f386228fb677fe3473542dc14e6ef0817c38339c9','historical_1820_exact_complete_profiles':112,'raw_frontend_descriptors':[{'name':c['name'],'raw_id':c['raw_id'],'native_header':c['native_header'],'native_rows':c['original_native_rows'],'source_sha256':c['source_sha256'],'function_name':c['function_name']} for c in cases],'source_sha256':sha((D/'conditional_pressure_a64.hepta').read_bytes()),'core_sha256':p.sha256,'actual_x64_planner_object_sha256':sha((D/'planner.x64.o').read_bytes()),'actual_x64_linked_sha256':sha(native_raw),'static_only_A64_planner_object_sha256':sha((D/'planner.a64.o').read_bytes()),'actual_native_queries':len(queries),'actual_queries_by_export':counts,'actual_invalid_controls':neg,'actual_accepted_profiles':len(accept),'actual_pressure_refusals':refused,'actual_compare_before_overwrite_alias_controls':alias,'actual_A64_word_stream_sha256':sha(wordstream),'exact_actual_word_bytes':len(wordstream),'actual_max_physical_register':maxreg,'actual_cases':accept,'independent_numeric_decode_rows_NOT_execution':native_vectors,'sign_mode_mutants_concrete_counterexamples_NOT_executed':mutants,'sign_mode_mutants_no_finite_witness_NOT_proved_equivalent':mutation_no_witness,'native_query_raw_sha256':sha(rawq),'native_query_gzip_sha256':sha((D/'native_queries.bin.gz').read_bytes()),'actual_A64_guest_executed':False,'actual_target_executed':False,'physical':False,'production':False}
(D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('actual_cases','actual_compare_before_overwrite_alias_controls','sign_mode_mutants_concrete_counterexamples_NOT_executed','sign_mode_mutants_no_finite_witness_NOT_proved_equivalent')},sort_keys=True))
