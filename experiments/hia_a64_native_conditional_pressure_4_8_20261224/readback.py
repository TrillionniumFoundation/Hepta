"""Independent complete persisted native conditional transcript and pure word readback."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
import gzip,hashlib,itertools,json,random,struct,sys
from custody import source_guard
C,D=map(Path,sys.argv[1:3]);identity=source_guard(C)
from semantics import load,structural,numeric,expected,flags,guard,MASK,SIGN,BASE,sha
cases,prior=load(D/'input');report_raw=(D/'REPORT.json').read_bytes() if (D/'REPORT.json').exists() else gzip.decompress((D/'REPORT.json.gz').read_bytes());r=json.loads(report_raw);assert r['source_identity']==identity
raw=gzip.decompress((D/'native_queries.bin.gz').read_bytes());assert sha(raw)==r['native_query_raw_sha256'] and sha((D/'native_queries.bin.gz').read_bytes())==r['native_query_gzip_sha256']
stream=iter(struct.iter_unpack('<8Q',raw));count=neg=0
def ask(fn,args,want=None):
 global count
 row=next(stream);count+=1;assert row[:7]==(fn,*args,*([0]*(6-len(args))))
 if want is not None:assert row[7]==want
 return row[7]
def bad(fn,args):
 global neg
 ask(fn,args,MASK);neg+=1
def pack(f):return sum(v<<(4*i) for i,v in enumerate(f))
def physical(i):return i if i<4 else i+5
# Explicit control receipts, original exact sequence.
for n in (0,1,3,9,10):bad(1,(n,1,1|(1<<8),16))
for b in (0,1,6,8,10,15,MASK):bad(2,(b,))
for n in (0,9):bad(0,(n,1,0,1,0,0))
for k in (0,9,15,MASK):bad(0,(1,k,0,1,0,0))
bad(0,(1,1,0,4,0,0));bad(0,(1,1,0,1,1,0));bad(0,(1,8,0,1,4,3))
init=pack([0,1,2,3,15,15,15]);ask(2,(7,),init);row=1|(1<<8);ctl=4|(1<<4)|(7<<8)
bad(3,(ctl|(1<<12),row,init,16,0));bad(3,(ctl,row,init|(1<<28),16,0));bad(3,(ctl,row,pack([0,1,2,3,0,15,15]),16,0));bad(3,(ctl,row,init,16,257));bad(3,(ctl,row,init,1<<12,0));bad(4,(4,8,7,init,0));bad(4,(4,4,7,init,0))
A={(x['name'],x['budget']):x for x in r['actual_cases']};R={(x['name'],x['budget']):x for x in r['actual_pressure_refusals']};assert len(A)==112 and len(R)==6
blob=(D/'actual_A64_words.bin').read_bytes();assert sha(blob)==r['actual_A64_word_stream_sha256'];cursor=0;all_alias=[];accepted=refused=0;all_words={}
for case in cases:
 n=len(case['ops']);ret=case['ret'];native=[]
 for slot,(k,a,b,c,d) in enumerate(case['ops'],1):
  wanted=k|(a<<4)|(b<<8)|(c<<12)|(d<<16);native.append(ask(0,(slot,k,a,b,c,d),wanted));bad(0,(slot,0,a,b,c,d));bad(0,(slot,k,slot+3,b,c,d));bad(0,(slot,k,a,slot+3,c,d))
 after={}
 for t in case['original_backward']:
  s=t['slot'];w=native[s-1];af=t['after'];after[s]=af;ask(1,(n,s,w,af),t['before']);bad(1,(n,s,w|(1<<20),af));bad(1,(n,s,w,af|(1<<(s+4))))
 for budget in (7,9):
  key=(case['name'],budget);f=list(range(4))+[15]*(budget-4);m=ask(2,(budget,),pack(f));words=[];trace=[];pressure=False
  for slot,(k,a,b,c,d) in enumerate(case['ops'],1):
   ctl=n|(slot<<4)|(budget<<8);af=after[slot];w=native[slot-1]
   ln=ask(3,(ctl,w,m,af,0));nm=ask(3,(ctl,w,m,af,256))
   bad(3,(ctl,w|(1<<20),m,af,0));bad(3,(ctl,w,m|(1<<(4*budget)),af,0));bad(3,(ctl|(1<<12),w,m,af,0));bad(3,(ctl,w,m,af,257))
   out=slot+3;dest=None
   if not af>>out&1:
    assert ln==0 and nm==m;bad(3,(ctl,w,m,af,1));emitted=[]
   else:
    vs=[a,b] if k<7 else [a,b,c,d];ix=[f.index(x) for x in vs]
    for v,j in zip(vs,ix):
     if not af>>v&1:dest=j;break
    if dest is None:dest=next((j for j,v in enumerate(f) if v==15 or not af>>v&1),None)
    if dest is None:
     assert ln==nm==MASK and R[key]['actual_pressure']=={'slot':slot,'before_map':f,'after_live':af,'partial_words_not_executed':len(words)}
     bad(3,(ctl,w,m,af,1));refused+=1;pressure=True;break
    f[dest]=out;assert nm==pack(f)
    if k<7:
     assert ln==1;word=ask(3,(ctl,w,m,af,1));assert BASE[word&0xffe0fc00]==k and (word&31,(word>>5)&31,(word>>16)&31)==(physical(dest),physical(ix[0]),physical(ix[1]))
     emitted=[word];bad(3,(ctl,w,m,af,2))
    else:
     assert ln==2;cmp=ask(3,(ctl,w,m,af,1));sel=ask(3,(ctl,w,m,af,2))
     assert cmp==0xeb00001f|(physical(ix[1])<<16)|(physical(ix[0])<<5)
     assert sel==0x9a800000|(physical(ix[3])<<16)|((3 if k==7 else 11)<<12)|(physical(ix[2])<<5)|physical(dest)
     emitted=[cmp,sel];bad(3,(ctl,w,m,af,3))
     if dest in ix[:2]:all_alias.append({'name':case['name'],'budget':budget,'slot':slot,'mode':'unsigned' if k==7 else 'signed','physical_reg':physical(dest),'actual_cmp':f'{cmp:08x}','actual_csel':f'{sel:08x}'})
   trace.append([slot,af,m,nm,[f'{x:08x}' for x in emitted]]);words+=emitted;m=nm
  if pressure:continue
  ln=1 if f.index(ret)==0 else 2;ask(4,(n,ret,budget,m,0),ln)
  if ln==2:words.append(ask(4,(n,ret,budget,m,1),0xaa0003e0|(physical(f.index(ret))<<16)))
  words.append(ask(4,(n,ret,budget,m,ln),0xd65f03c0));bad(4,(n,ret,budget,m,ln+1))
  x=A[key];assert x['source_core_sha256']==case['core_sha256'] and x['native_rows']==native and x['actual_words']==[f'{w:08x}' for w in words] and x['trace_sha256']==sha(repr(trace).encode())
  structural(case,words);b=b''.join(struct.pack('<I',w) for w in words);assert b==blob[cursor:cursor+len(b)];cursor+=len(b);accepted+=1;all_words[key]=(case,words)
assert next(stream,None) is None and count==r['actual_native_queries']==8199 and neg==r['actual_invalid_controls']==5210 and cursor==len(blob)==2836 and sha(blob)==r['actual_A64_word_stream_sha256'] and accepted==112 and refused==6 and all_alias==r['actual_compare_before_overwrite_alias_controls']
rng=random.Random(202612241804);vectors=list(itertools.product((0,1,SIGN-1,SIGN,MASK),repeat=4))+[tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(128)];nv=0
boundary=(0,1,2,SIGN-1,SIGN,SIGN+1,MASK-1,MASK)
for a,b in itertools.product(boundary,repeat=2):assert flags(a,b)==(guard(a,b,7),guard(a,b,8))
for case,words in all_words.values():
 for v in vectors:assert numeric(words,v)==expected(case,v);nv+=1
assert nv==r['independent_numeric_decode_rows_NOT_execution']
for x in r['sign_mode_mutants_concrete_counterexamples_NOT_executed']:
 case,words=all_words[(x['name'],x['budget'])];i=x['index'];assert f'{words[i]:08x}'==x['actual_word'];changed=words[:];changed[i]^=8<<12;assert f'{changed[i]:08x}'==x['mutated_word'];v=x['witness'];assert expected(case,v)==x['expected'] and numeric(changed,v)==x['mutant']!=x['expected'] and not x['executed']
for x in r['sign_mode_mutants_no_finite_witness_NOT_proved_equivalent']:
 case,words=all_words[(x['name'],x['budget'])];changed=words[:];changed[x['index']]^=8<<12;assert x['no_finite_witness_not_proved_equivalent'] and all(numeric(changed,v)==expected(case,v) for v in vectors)
# Four malformed decoder-only controls using exact actual conditional body.
case,words=next((c,w) for c,w in all_words.values() if any(x&0xffe0fc1f==0xeb00001f for x in w));i=next(i for i,w in enumerate(words) if w&0xffe0fc1f==0xeb00001f)
mut=[];w=words[:];w[i],w[i+1]=w[i+1],w[i];mut.append(('csel_before_cmp',w));w=words[:];w[i+1]=(w[i+1]&~(15<<12));mut.append(('unsupported_condition',w));mut.append(('missing_ret',words[:-1]));w=words[:];w[i]=0;mut.append(('unsupported_opcode',w))
for label,w in mut:
 try:structural(case,w)
 except (AssertionError,KeyError):continue
 raise AssertionError(label)
assert source_guard(C)==identity
out={'report_sha256':sha(report_raw),'source_identity':identity,'actual_native_query_rows_rechecked':count,'actual_invalid_rows_rechecked':neg,'source_Core_cases':59,'all_input_structural_proofs':accepted,'pressure_refusals':refused,'actual_exact_word_bytes':cursor,'numeric_decode_rows_NOT_execution':nv,'compare_before_csel_alias_controls':len(all_alias),'sign_mutant_witnesses_NOT_executed':len(r['sign_mode_mutants_concrete_counterexamples_NOT_executed']),'sign_mutants_no_finite_witness_NOT_proved_equivalent':len(r['sign_mode_mutants_no_finite_witness_NOT_proved_equivalent']),'malformed_decoder_controls_NOT_executed':[x[0] for x in mut],'A64_guest_or_target_execution':False,'physical':False,'production':False}
(D/'READBACK.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
