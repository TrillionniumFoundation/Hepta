"""Actual native ASCII identifier stream lexical and exact pairwise equality; independent host oracle."""
from pathlib import Path
import ctypes,hashlib,json,sys,re,random,struct,gzip
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import build_program_machine
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
LEX=0x4c45580000000000;PAIR=0x4551000000000000;END=256
def req(ok,m):
 if not ok:raise ValueError(m)
def ascii_name(b,first):
 return 65<=b<=90 or 97<=b<=122 or b==95 or (not first and 48<=b<=57)
def lexical(raw):return bool(re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]{0,127}',raw))
def ordinary(raw):
 src=b'hia-asm.v2 hepta.hia.program.v8 symbol_probe\nexports(probe)\nfn probe('+raw+b':u64) -> (u64) effects() entry(entry)\nblock entry(*)\nret('+raw+b')\nend\n'
 try:c=assemble_program(src);return {'accepted':True,'core_sha256':c.sha256}
 except ValueError as e:return {'accepted':False,'error':str(e).split('\n')[0]}
def pair_parts(st):return st&255,(st>>8)&255,bool(st&65536),bool(st&131072),bool(st&262144)
def pair_shape(st):
 l,r,le,re,m=pair_parts(st)
 return st&~((1<<19)-1)==PAIR and l<=128 and r<=128 and (not le or l>0) and (not re or r>0) and (m or (l==r and le==re))
def model_pair(st,a,b):
 if not pair_shape(st):return 0
 l,r,le,re,m=pair_parts(st)
 if le and re:return 0
 def ok(ch,count,ended):return (ch==END) if ended else ((count>0) if ch==END else count<128 and ascii_name(ch,count==0))
 if not ok(a,l,le) or not ok(b,r,re):return 0
 return PAIR|(l+(a!=END))|((r+(b!=END))<<8)|(int(le or a==END)<<16)|(int(re or b==END)<<17)|(int(m or a!=b)<<18)
def main():
 out=Path(sys.argv[1]).resolve();old=Path(sys.argv[2]).resolve();out.mkdir()
 q=json.loads((old/'generate.json').read_bytes());req(h(old/'generate.json')=='94fec7fb7073b6169f791f9977ed09f36240b47be37be57e8e25224946a9579f' and h(old/'symbols.so')==q['native_linked_sha256'],'exact prior #1704 actual packed binder artifact')
 raw=(H/'stream.hepta').read_bytes();core=assemble_program(raw);req(core.sha256=='82f285e7b24b2b0016d1d82680d1ce3b32e756e97c2c2544ef3da1001f33a446','exact native stream Core')
 o=out/'stream.o';so=out/'stream.so';a=build_program_machine(core,o,kind='object');b=build_program_machine(core,so,kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(o) and b['artifact_sha256']==h(so),'actual native stream direct object')
 lib=ctypes.CDLL(str(so));oldlib=ctypes.CDLL(str(old/'symbols.so'));counts={}
 def fn(name,n,L=lib,label=''):
  f=getattr(L,name);f.argtypes=[ctypes.c_uint64]*n;f.restype=ctypes.c_uint64
  def call(*args):
   k=label+name;counts[k]=counts.get(k,0)+1;return f(*args)
  return call
 ls=fn('lex_start',1);lt=fn('lex_step',3);lf=fn('lex_finish',2);ps=fn('pair_start',1);pt=fn('pair_step',4);pf=fn('pair_finish',2)
 os=fn('symbol_start',1,oldlib,'old_');ot=fn('symbol_step',3,oldlib,'old_');of=fn('symbol_finish',2,oldlib,'old_')
 def lrun(name):
  st=ls(21);req(st==LEX,'actual native lexical start');trace=[]
  for i,ch in enumerate(name):
   nxt=lt(21,st,ch);want=st+1 if i<128 and ascii_name(ch,i==0) else 0
   req(nxt==want,'actual native lexical count and exact byte oracle')
   trace.append([i,ch,st,nxt])
   if not nxt:return 0,trace,i
   st=nxt
  val=lf(21,st);req(val==(len(name) if lexical(name) else 0),'actual native terminal length');return val,trace,None if val else len(name)
 def prun(left,right):
  st=ps(22);req(st==PAIR,'actual native pair start');trace=[]
  for i in range(max(len(left),len(right))+1):
   x=left[i] if i<len(left) else END;y=right[i] if i<len(right) else END
   nxt=pt(22,st,x,y);want=model_pair(st,x,y);req(nxt==want,'actual pair transition exact independent byte oracle')
   trace.append([i,x,y,st,nxt])
   if not nxt:return 0,trace,i,0
   st=nxt
  val=pf(22,st);want=1 if lexical(left) and lexical(right) and left==right else 2 if lexical(left) and lexical(right) else 0
  req(val==want,'actual native exact non-hashed equality and lexical validity')
  if val:req(pt(22,st,END,END)==0 and pf(21,st)==0,'actual replay beyond explicit end and wrong finish tag refusal')
  return val,trace,None if val else len(trace),st
 # Exhaustive first and continuation byte controls, all lengths, malformed final positions.
 rng=random.Random(20261224);chars=b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_0123456789';names={bytes([x]) for x in range(256)}|{b'A'+bytes([x]) for x in range(256)}
 names|={b'A'+bytes(rng.choice(chars) for _ in range(n-1)) for n in range(1,129)}
 names|={b'',b'A'*7,b'A'*8,b'A'*127,b'A'*128,b'A'*129,b'_'*128,b'0'+b'a'*127,b'A'*127+b'!',b'A'*126+b'\xff',b'A'*126+b'\xc3\xa9',b'\xc3\xa9',b'foo-bar',b'a.b'}
 names=sorted(names);lexrows=[];alltraces={}
 for i,name in enumerate(names):
  result,trace,ref=lrun(name);ord=ordinary(name);req(bool(result)==lexical(name),'actual complete native lexical exact ordinary lexical grammar')
  if result:req(ord['accepted'],'independent actual ordinary fixture for exact lexical name')
  key=f'lex{i}';alltraces[key]=trace;lexrows.append({'key':key,'name_hex':name.hex(),'actual_length':result,'refusal_offset':ref,'trace_sha256':sha(wire(trace)),'ordinary':ord})
 # Equal and unequal full-length streams, all lengths 1..128, first/middle/last differences,
 # adjacent prefix and length boundaries, case and same prefix through 127 bytes.
 pairs=set()
 for n in range(1,129):
  base=b'A'+bytes(rng.choice(chars) for _ in range(n-1));pairs.add((base,base))
  for pos in {0,n//2,n-1}:
   z=b'B' if base[pos]!=66 else b'C';mut=base[:pos]+z+base[pos+1:];pairs.add((base,mut))
  if n<128:pairs.add((base,base+b'Z'));pairs.add((base+b'Z',base))
 for x in range(256):pairs.add((b'A'*127+b'B',b'A'*127+bytes([x])))
 pairs|={(b'',b''),(b'',b'A'),(b'A',b''),(b'A'*129,b'A'*129),(b'A'*128,b'A'*129),(b'A'*129,b'A'*128),(b'a',b'A'),(b'_A',b'_a'),(b'a\x00',b'a\x00'),(b'A'*127+b'!',b'A'*128),(b'0a',b'0a'),(b'A'*7,b'A'*8),(b'A'*8,b'A'*7)}
 pairs=sorted(pairs);pairrows=[]
 for i,(left,right) in enumerate(pairs):
  result,trace,ref,st=prun(left,right);key=f'pair{i}';alltraces[key]=trace
  pairrows.append({'key':key,'left_hex':left.hex(),'right_hex':right.hex(),'actual_result':result,'actual_terminal_state':st,'refusal_offset':ref,'trace_sha256':sha(wire(trace))})
 # Explicit native invalid/framing states. State is never an authenticated history.
 negatives=[]
 tests=[('lex_start',(20,)),('lex_start',(22,)),('lex_step',(21,0,65)),('lex_step',(21,LEX-1,65)),('lex_step',(21,LEX+128,65)),('lex_step',(21,LEX+129,65)),('lex_step',(21,LEX,48)),('lex_step',(21,LEX,128)),('lex_step',(21,LEX,256)),('lex_step',(21,LEX,MASK)),('lex_finish',(21,LEX)),('lex_finish',(21,LEX+129)),('lex_finish',(22,LEX+1)),('pair_start',(21,)),('pair_start',(23,)),('pair_step',(22,0,65,65)),('pair_step',(22,PAIR+129,65,65)),('pair_step',(22,PAIR+(129<<8),65,65)),('pair_step',(22,PAIR+1,65,65)),('pair_step',(22,PAIR+65536,END,65)),('pair_step',(22,PAIR+131072,65,END)),('pair_step',(22,PAIR,END,END)),('pair_step',(22,PAIR,65,END)),('pair_step',(22,PAIR,END,65)),('pair_step',(22,PAIR,257,65)),('pair_step',(22,PAIR,65,MASK)),('pair_step',(22,PAIR|1<<19,65,65)),('pair_finish',(22,PAIR)),('pair_finish',(22,PAIR|196608)),('pair_finish',(22,PAIR|65536|1|256)),('pair_finish',(22,PAIR|196608|1|512)),('pair_finish',(21,PAIR|196608|1|256))]
 # Actual one side ended early cannot be restarted by a byte. Preserve unequal history.
 st=pt(22,ps(22),65,65);st=pt(22,st,END,66);req(st==PAIR|1|(2<<8)|65536|262144,'actual left-ended mismatch state');tests.extend([('pair_step',(22,st,67,67)),('pair_finish',(22,st))])
 fns={'lex_start':ls,'lex_step':lt,'lex_finish':lf,'pair_start':ps,'pair_step':pt,'pair_finish':pf}
 for name,args in tests:
  z=fns[name](*args);req(z==0,'actual malformed pair/lex state refusal '+name);negatives.append({'function':name,'args':args,'actual_result':z})
 prior=[]
 for name in (b'A'*7,b'A'*8,b'A'*128):
  st=os(17);steps=0
  for ch in name:
   st=ot(17,st,ch);steps+=1
   if not st:break
  z=of(17,st);req(bool(z)==(len(name)==7),'old exact #1704 packed boundary remains unchanged')
  prior.append({'length':len(name),'actual_old_steps':steps,'actual_old_result':z})
 ctrl={'lexical':lexrows,'pairs':pairrows,'negative':negatives,'prior_packed':prior}
 (out/'controls.json').write_bytes(wire(ctrl));trace=wire(alltraces);(out/'traces.json.gz').write_bytes(gzip.compress(trace,mtime=0,compresslevel=9));req(gzip.decompress((out/'traces.json.gz').read_bytes())==trace,'exact lossless raw state traces')
 summary={'status':'ACTUAL_HIA_FULL_ORDINARY_ASCII_IDENTIFIER_STREAM_AND_EXACT_PAIR_EQUALITY','source_commit':'0af7a975d998181bc655f9894766007a959dafed','source_tree':'66bc07ab69ce3603e3169a3a990239963f96ae95','native_source_sha256':h(H/'stream.hepta'),'native_core_sha256':core.sha256,'native_object_sha256':h(o),'native_linked_sha256':h(so),'prior_packed_receipt_sha256':h(old/'generate.json'),'prior_packed_linked_sha256':h(old/'symbols.so'),'actual_native_calls':sum(counts.values()),'native_calls':counts,'lexical_cases':len(lexrows),'lexical_accepted':sum(bool(z['actual_length']) for z in lexrows),'lexical_refused':sum(not z['actual_length'] for z in lexrows),'ordinary_fixture_accepted_but_raw_lexical_refused':sum(z['ordinary']['accepted'] and not z['actual_length'] for z in lexrows),'pair_cases':len(pairrows),'pair_equal':sum(z['actual_result']==1 for z in pairrows),'pair_unequal':sum(z['actual_result']==2 for z in pairrows),'pair_refused':sum(z['actual_result']==0 for z in pairrows),'explicit_invalid_controls':len(negatives),'controls_sha256':h(out/'controls.json'),'actual_raw_trace_sha256':sha(trace),'actual_trace_gzip_sha256':h(out/'traces.json.gz'),'ordinary_validation_required':True,'state_not_admission_authority':True,'no_hashed_equality':True,'generic_binder':False,'ordinary_admission_change':False,'native_B3':False,'production':False}
 (out/'report.json').write_bytes(wire(summary));print(json.dumps(summary,sort_keys=True))
if __name__=='__main__':main()
