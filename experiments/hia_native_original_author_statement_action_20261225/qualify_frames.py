"""Original trace oracle used only after neutral frames have been materialized."""
import gzip,hashlib,json,struct,sys
from pathlib import Path
from schema import structural,frame,receipt,MAGIC
sha=lambda b:hashlib.sha256(b).hexdigest()
D,ORACLE,SOURCE,LEX,MOD=map(lambda p:Path(p).resolve(),sys.argv[1:6])
r=json.loads(gzip.decompress(ORACLE.read_bytes()));source=SOURCE.read_bytes();lex=gzip.decompress(LEX.read_bytes());header=gzip.decompress(MOD.read_bytes())
assert sha(gzip.decompress(ORACLE.read_bytes()))=='f5e642d4982098a4ff56c89637ee2614f944a8b8ee7e6e607627094a5f0df514'
assert sha(source)==r['source_sha256'] and len(source)==109674 and sha(lex)=='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e' and sha(header)=='58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b'
flags=bytes.fromhex(r['native_totality']['flags_hex']);structs={};graphs={};bindings={}
for rec in r['native_expression_rows_by_statement']:
 _,f,i=rec['label'].split(':');graphs.setdefault(f,{})[int(i)]=rec
for rec in r['native_expr_bindings']:
 bindings.setdefault(rec['function'],{})[(rec['statement_row'],rec['node'])]=rec['totality_node']
for f,raw in r['native_statement_rows_by_function'].items():structs[f]=structural(source,lex,header,bytes.fromhex(raw),graphs[f],bindings[f],flags)

def independent(p):
 magic,mode,fn,current,terminated,sl,tn,mn,sn,cn,gl,fl,en,el,z1,z2=struct.unpack_from('<16Q',p);assert magic==MAGIC and not z1 and not z2
 off=128;src=p[off:off+sl];off+=sl;tt={}
 for j in range(tn):
  tid,a,b,c,v=struct.unpack_from('<5Q',p,off+40*j);assert tid not in tt;tt[tid]=(a,b,c,v)
 off+=40*tn
 def name(t):
  a,b,c,v=tt[t];assert a==1;return src[b&0xffffffff:b>>32].decode('ascii')
 ms=[struct.unpack_from('<48Q',p,off+384*j) for j in range(mn)];off+=384*mn
 rows=[None]+[struct.unpack_from('<16Q',p,off+128*j) for j in range(sn)];off+=128*sn
 cs=[struct.unpack_from('<4Q',p,off+32*j) for j in range(cn)];off+=32*cn
 graphbytes=p[off:off+gl];off+=gl;ff=p[off:off+fl];off+=fl
 envrows=[struct.unpack_from('<6Q',p,off+48*j) for j in range(en)];off+=48*en;pool=p[off:off+el];assert off+el==len(p)
 env={}
 for a,b,c,d,e,f in envrows:env[pool[a:a+b].decode('ascii')]=(pool[c:c+d].decode('ascii'),pool[e:e+f].decode('ascii'))
 catalog={}
 for i,a,b,t in cs:
  raw=graphbytes[a:a+b];_,n,rt,*_=struct.unpack_from('<8Q',raw);ds=[None]+[struct.unpack_from('<32Q',raw,64+256*j) for j in range(n)];catalog[i]=(rt,ds,t)
 def kind(i):return rows[i][0] if i else 0
 def children(i,branch):return [j for j in range(1,len(rows)) if rows[j][0]!=6 and rows[j][7:9]==(i,branch)]
 def one(xs):return xs[0] if len(xs)==1 else 0
 def flag(i):return ff[catalog[i][2]-1]==1
 def qs(i):return (catalog[i][2],flag(i))
 def guard(i):
  if kind(i)!=3:return False
  if name(ms[fn-1][1])=='guard_failure':return False
  candidates=[m for m in ms if name(m[1])=='guard_failure']
  if len(candidates)!=1:return False
  m=candidates[0]
  if m[8]!=3 or name(m[2])!='u64' or [name(m[17+2*j]) for j in range(3)]!=['bool','mutbuf','u64']:return False
  rt,ds,_=catalog[i];n=ds[rt]
  if n[0]!=6 or n[5]!=3:return False
  f,a,b=(ds[x] for x in n[6:9])
  return f[0]==1 and name(f[4])=='fail' and a[0]==1 and b[0]==2 and b[1] in (1,2) and env[name(a[4])][1]=='mutbuf'
 q=[]
 if mode==2:
  assert kind(current)==5;return ('WHILE_DONE' if terminated else 'WHILE_BACKEDGE',q)
 if terminated:return 'STOP',q
 k=kind(current)
 if k in (1,2,3,5):return {1:'ASSIGN',2:'RETURN',3:'EXPR',5:'WHILE'}[k],q
 assert k==4
 arm=one(children(current,1));other=one(children(current,2));has_else=any(x[0]==6 and x[10]==current for x in rows[1:])
 if not has_else and arm and guard(arm):return 'IF_GUARD_HELPER',q
 if kind(arm)==1 and name(rows[arm][5]) in env:
  q.append(qs(arm))
  if flag(arm):
   if not has_else:return 'IF_ASSIGN_SELECT',q
   if kind(other)==1 and name(rows[other][5])==name(rows[arm][5]):
    q.append(qs(other))
    if flag(other):return 'IF_ASSIGN_SELECT',q
  return 'IF_BRANCH',q
 fallback=other
 if not has_else:
  fallback=next((j for j in range(current+1,len(rows)) if kind(j)!=6 and rows[j][7:9]==rows[current][7:9]),0)
 if kind(arm)==2 and kind(fallback)==2:
  q.append(qs(arm))
  if flag(arm):
   q.append(qs(fallback))
   if flag(fallback):return 'IF_RETURN_SELECT',q
 return 'IF_BRANCH',q

# Packet generation occurs from raw actual descriptors and state only, before oracle labels.
def original_packets():
 for v in r['actual_visits']:
  f=v['function'];state=v['before'];row=v['statement_ref']['row'];fn=r['native_function_headers'][f]['ordinal']
  p=frame(structs[f],fn,row,state['terminated'],state['ordered_env']);yield v['coordinate'],p
def while_packets():
 for v in r['actual_visits']:
  if 'while_continuation' not in v:continue
  f=v['function'];state=v['while_continuation']['state'];row=v['statement_ref']['row'];fn=r['native_function_headers'][f]['ordinal']
  yield v['coordinate'],frame(structs[f],fn,row,state['terminated'],state['ordered_env'],2)
if __name__=='__main__':
 from collections import Counter
 count=Counter();qs=0;maximum=0;hashes=[]
 for i,p in original_packets():
  a,q=independent(p);v=r['actual_visits'][i];expected=[(r['actual_global_totality_queries'][j]['node'],r['actual_global_totality_queries'][j]['expression_total']) for j in v['classifier_queries']]
  assert a==v['action'] and q==expected,(i,a,q,v['action'],expected);count[a]+=1;qs+=len(q);maximum=max(maximum,len(p));hashes.append((i,sha(p),len(p)))
 w=0
 for i,p in while_packets():
  a,q=independent(p);assert a=='WHILE_BACKEDGE' and not q;w+=1
 result={'status':'SOURCE_ONLY_NEUTRAL_PACKET_REFERENCE_PASS_NO_NATIVE_EXECUTION','actual_original_frames':len(hashes),'actions':dict(sorted(count.items())),'direct_queries':qs,'while_continuations':w,'max_frame_bytes':maximum,'actual_frame_identity_sha256':sha(json.dumps(hashes,separators=(',',':')).encode())}
 print(json.dumps(result,indent=2,sort_keys=True))
