"""Independent persisted Win64 conditional source/byte/COFF/Linux ABI receipt readback."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
import gzip,itertools,json,random,struct,sys
from custody import source_guard
C,D=map(Path,sys.argv[1:3]);identity=source_guard(C)
from semantics import load,expected,flags,guard,MASK,SIGN,sha
from win_decode import structural,numeric,parse_coff
cases,prior=load(D/'input');rawreport=(D/'REPORT.json').read_bytes() if (D/'REPORT.json').exists() else gzip.decompress((D/'REPORT.json.gz').read_bytes());r=json.loads(rawreport);assert r['source_identity']==identity
rawq=gzip.decompress((D/'native_queries.bin.gz').read_bytes());assert sha(rawq)==r['native_query_raw_sha256'] and sha((D/'native_queries.bin.gz').read_bytes())==r['native_query_gzip_sha256']
stream=iter(struct.iter_unpack('<8Q',rawq));cnt=neg=0
def ask(fn,args,want=None):
 global cnt
 row=next(stream);cnt+=1;assert row[:7]==(fn,*args,*([0]*(6-len(args))))
 if want is not None:assert row[7]==want
 return row[7]
def bad(fn,args):
 global neg
 ask(fn,args,MASK);neg+=1
def pack(f):return sum(v<<(4*i) for i,v in enumerate(f))
def physical(i):return (1,2,8,9,0,10,11)[i]
for n in (0,1,3,9,10):bad(1,(n,1,1|(1<<8),16))
for b in (0,1,6,8,9,10,15,MASK):bad(2,(b,))
for n in (0,9):bad(0,(n,1,0,1,0,0))
for k in (0,9,15,MASK):bad(0,(1,k,0,1,0,0))
bad(0,(1,1,0,4,0,0));bad(0,(1,1,0,1,1,0));bad(0,(1,8,0,1,4,3))
init=pack([0,1,2,3,15,15,15]);ask(2,(7,),init);row=1|(1<<8);ctl=4|(1<<4)|(7<<8)
bad(3,(ctl|(1<<12),row,init,16,0));bad(3,(ctl,row,init|(1<<28),16,0));bad(3,(ctl,row,pack([0,1,2,3,0,15,15]),16,0));bad(3,(ctl,row,init,16,258));bad(3,(ctl,row,init,1<<12,0));bad(3,(4|(1<<4)|(9<<8),row,init,16,0));bad(4,(4,8,7,init,0));bad(4,(4,4,7,init,0))
A={x['name']:x for x in r['actual_cases']};R={x['name']:x for x in r['actual_pressure_refusals']};assert len(A)==53 and len(R)==6
blob=(D/'actual_win64_words.bin').read_bytes();assert sha(blob)==r['actual_win64_code_sha256'];cursor=0;good=refused=0;aliases=[];all_words={}
for case in cases:
 n=len(case['ops']);ret=case['ret'];native=[]
 for slot,(k,a,b,c,d) in enumerate(case['ops'],1):
  wanted=k|(a<<4)|(b<<8)|(c<<12)|(d<<16);native.append(ask(0,(slot,k,a,b,c,d),wanted));bad(0,(slot,0,a,b,c,d));bad(0,(slot,k,slot+3,b,c,d));bad(0,(slot,k,a,slot+3,c,d))
 after={}
 for t in case['original_backward']:
  slot=t['slot'];w=native[slot-1];af=t['after'];after[slot]=af;ask(1,(n,slot,w,af),t['before']);bad(1,(n,slot,w|(1<<20),af));bad(1,(n,slot,w,af|(1<<(slot+4))))
 f=list(range(4))+[15]*3;m=ask(2,(7,),pack(f));code=bytearray();trace=[];pressure=False
 for slot,(k,a,b,c,d) in enumerate(case['ops'],1):
  ctl=n|(slot<<4)|(7<<8);af=after[slot];w=native[slot-1]
  ln=ask(3,(ctl,w,m,af,0));nm=ask(3,(ctl,w,m,af,256));st=ask(3,(ctl,w,m,af,257))
  bad(3,(ctl,w|(1<<20),m,af,0));bad(3,(ctl,w,m|(1<<28),af,0));bad(3,(ctl|(1<<12),w,m,af,0));bad(3,(ctl,w,m,af,258));out=slot+3;dest=None;strategy=0
  if not af>>out&1:
   assert ln==0 and nm==m and st==0;emitted=b'';bad(3,(ctl,w,m,af,1))
  else:
   ia=f.index(a);ib=f.index(b)
   if k<=6:
    if not af>>a&1:dest=ia;strategy=1
    elif k!=2 and not af>>b&1:dest=ib;strategy=2
    else:dest=next((j for j,v in enumerate(f) if j not in (ia,ib) and (v==15 or not af>>v&1)),None);strategy=3
   else:
    ic=f.index(c);idd=f.index(d)
    if not af>>d&1:dest=idd;strategy=4
    elif not af>>c&1:dest=ic;strategy=5
    else:dest=next((j for j,v in enumerate(f) if j not in (ic,idd) and (v==15 or not af>>v&1)),None);strategy=6
   if dest is None:
    assert ln==nm==st==MASK and R[case['name']]['actual_pressure']=={'slot':slot,'before_map':f,'after_live':af,'partial_bytes_not_executed':len(code)}
    bad(3,(ctl,w,m,af,1));refused+=1;pressure=True;break
   assert st==strategy;f[dest]=out;assert nm==pack(f);emitted=bytes(ask(3,(ctl,w,m,af,i)) for i in range(1,ln+1));bad(3,(ctl,w,m,af,ln+1))
   if k>=7:
    assert emitted[1]==57 and emitted[-3]==15 and emitted[-2] in (66,67,76,77)
    if dest in (ia,ib):aliases.append({'name':case['name'],'slot':slot,'mode':'unsigned' if k==7 else 'signed','physical_reg':physical(dest),'strategy':st,'actual_bytes':emitted.hex()})
  trace.append([slot,af,m,nm,st,emitted.hex()]);m=nm;code.extend(emitted)
 if pressure:continue
 t=ask(4,(n,ret,7,m,0),1 if physical(f.index(ret))==0 else 4);code.extend(ask(4,(n,ret,7,m,i)) for i in range(1,t+1));bad(4,(n,ret,7,m,t+1));code=bytes(code)
 rr=A[case['name']];assert rr['source_core_sha256']==case['core_sha256'] and native==rr['native_rows'] and code.hex()==rr['actual_code_hex'] and sha(repr(trace).encode())==rr['trace_sha256']
 dec=structural(case,code);assert json.loads(json.dumps(dec))==rr['actual_decoded']
 name=rr['export'];nb=name.encode();ln=ask(5,(len(code),len(nb),0));obj=bytearray()
 for i in range(1,ln+1):
  q=ask(5,(len(code),len(nb),i));tag=q>>32
  if tag==0:v=q
  elif tag==1:v=code[q&0xffffffff]
  else:assert tag==2;j=q&0xffffffff;v=ask(6,(len(nb),j,nb[j]))
  assert 0<=v<=255;obj.append(v)
 bad(5,(len(code),len(nb),ln+1));ob=bytes(obj);assert ob.hex()==rr['actual_coff_hex'] and sha(ob)==rr['actual_coff_sha256'] and parse_coff(ob,code,name)==rr['geometry']
 assert ob[60:60+len(code)]==blob[cursor:cursor+len(code)];cursor+=len(code);good+=1;all_words[case['name']]=(case,code)
for fn,args in [(5,(0,1,0)),(5,(16385,1,0)),(5,(1,0,0)),(5,(1,129,0)),(6,(1,0,48)),(6,(9,9,97)),(6,(129,0,97))]:bad(fn,args)
assert next(stream,None) is None and cnt==r['actual_native_queries'] and neg==r['actual_invalid_controls'] and good==53 and refused==6 and cursor==len(blob) and aliases==r['actual_cmp_before_overwrite_aliases']
rng=random.Random(202612241804);vectors=list(itertools.product((0,1,SIGN-1,SIGN,MASK),repeat=4))+[tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(128)];numeric_count=0
for case,code in all_words.values():
 for v in vectors:assert numeric(code,v)==expected(case,v);numeric_count+=1
assert numeric_count==r['independent_numeric_decode_rows_NOT_execution']
for x in r['sign_mutant_witnesses_NOT_executed']:
 case,code=all_words[x['name']];c=bytearray(code);assert c[x['offset']]==x['actual'];c[x['offset']]=x['mutated'];assert expected(case,x['witness'])==x['expected'] and numeric(bytes(c),x['witness'])==x['mutant']!=x['expected'] and not x['executed']
for x in r['sign_mutants_no_finite_witness_NOT_proved']:
 case,code=all_words[x['name']];c=bytearray(code);assert c[x['offset']]==x['actual'];c[x['offset']]=x['mutated'];assert x['unproved'] and all(numeric(bytes(c),v)==expected(case,v) for v in vectors)
abi_raw=gzip.decompress((D/'actual_ABI.json.gz').read_bytes());assert sha(abi_raw)==r['actual_ABI_raw_sha256'];abi=json.loads(abi_raw);assert len(abi)==r['actual_linux_MS_ABI_calls']==53*57
gpr=[0x13579bdf24680000+i for i in range(1,9)];xmmsha=sha(b''.join(struct.pack('<QQ',0x1234567800000000+i,0x89abcdef00000000+i) for i in range(6,16)));counts={}
for x in abi:
 case,code=all_words[x['name']];assert x['result']==expected(case,x['args'])==numeric(code,x['args']) and x['sp_equal'] and x['nonvolatile_gpr']==gpr and x['nonvolatile_xmm_sha256']==xmmsha and x['mx0']==x['mx1'] and x['fp0']==x['fp1'] and x['direction_clear'] and x['guard']==1;counts[x['name']]=counts.get(x['name'],0)+1
assert set(counts)==set(all_words) and all(v==57 for v in counts.values())
assert source_guard(C)==identity
out={'report_sha256':sha(rawreport),'source_identity':identity,'actual_native_query_rows_rechecked':cnt,'actual_malformed_queries_rechecked':neg,'independent_all_input_structural_word_proofs':good,'true_pressure_refusals':refused,'native_COFF_objects_rechecked':good,'actual_machine_bytes_rechecked':cursor,'numeric_decode_NOT_execution':numeric_count,'actual_Linux_MS_ABI_rows_rechecked':len(abi),'cmp_alias_controls':len(aliases),'sign_mutant_witnesses_NOT_executed':len(r['sign_mutant_witnesses_NOT_executed']),'sign_mutants_unwitnessed_unproved':len(r['sign_mutants_no_finite_witness_NOT_proved']),'Windows_execution':False,'physical_Windows':False,'production':False}
(D/'READBACK.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
