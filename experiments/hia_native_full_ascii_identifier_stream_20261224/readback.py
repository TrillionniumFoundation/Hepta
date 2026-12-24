"""Independent persisted full lexical and equality stream raw prefix oracle/readback."""
from pathlib import Path
import hashlib,json,gzip,re
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
LEX=0x4c45580000000000;PAIR=0x4551000000000000
def req(x,m):
 if not x:raise ValueError(m)
def lexical(x):return bool(re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]{0,127}',x))
checks=steps=0;results=[]
for o in (H/'output',H/'output-repeat'):
 q=json.loads((o/'report.json').read_bytes());c=json.loads((o/'controls.json').read_bytes());raw=gzip.decompress((o/'traces.json.gz').read_bytes());tr=json.loads(raw)
 req(q['native_source_sha256']==h(H/'stream.hepta') and q['native_object_sha256']==h(o/'stream.o') and q['native_linked_sha256']==h(o/'stream.so') and q['controls_sha256']==h(o/'controls.json') and q['actual_trace_gzip_sha256']==h(o/'traces.json.gz') and q['actual_raw_trace_sha256']==sha(raw),'exact persisted native source/object/linked/control/raw trace identity');checks+=6
 req(len(c['lexical'])==652 and len(c['pairs'])==1032 and len(tr)==652+1032,'exact complete lexical/pair trace roster');checks+=1
 lengths=set()
 for z in c['lexical']:
  name=bytes.fromhex(z['name_hex']);t=tr[z['key']];req(sha(wire(t))==z['trace_sha256'] and bytes(x[1] for x in t)==name[:len(t)] and (not t or t[0][2]==LEX) and all(a[3]==b[2] for a,b in zip(t,t[1:])),'actual raw lexical trace continuity');checks+=1
  for i,ch,st,nxt in t:req(name[i]==ch and (nxt==LEX+i+1 if lexical(name[:i+1]) else nxt==0),'independent complete raw prefix lexical state');steps+=1
  want=len(name) if lexical(name) else 0;req(z['actual_length']==want and (not want or z['ordinary']['accepted']),'exact native complete lexical and ordinary fixture on valid name');checks+=1
  if want:lengths.add(want)
 req(lengths==set(range(1,129)),'every ordinary identifier length1..128 actual accepted');checks+=1
 for z in c['pairs']:
  a=bytes.fromhex(z['left_hex']);b=bytes.fromhex(z['right_hex']);t=tr[z['key']]
  req(sha(wire(t))==z['trace_sha256'] and t[0][3]==PAIR and all(x[4]==y[3] for x,y in zip(t,t[1:])),'actual pair trace continuity and digest');checks+=1
  for i,x,y,st,nxt in t:
   req(x==(a[i] if i<len(a) else 256) and y==(b[i] if i<len(b) else 256),'exact raw bytes not hash');
   left=a[:i+1];right=b[:i+1]
   if lexical(left) and lexical(right):
    expected=PAIR|len(left)|(len(right)<<8)|(int(i>=len(a))<<16)|(int(i>=len(b))<<17)|(int(left!=right)<<18)
   else:expected=0
   req(nxt==expected,'独立 complete-prefix oracle equals actual native packed state');steps+=1
  want=(1 if a==b else 2) if lexical(a) and lexical(b) else 0
  req(z['actual_result']==want and (not want or z['actual_terminal_state']==t[-1][4]) and (want or z['actual_terminal_state']==0),'exact final native lexical/equality/refusal');checks+=1
 req(len(c['negative'])==34 and all(x['actual_result']==0 for x in c['negative']) and [(x['length'],bool(x['actual_old_result'])) for x in c['prior_packed']]==[(7,True),(8,False),(128,False)],'exact invalid-state controls and existing old packed cutoff unchanged');checks+=1
 results.append({'report_sha256':h(o/'report.json'),'controls_sha256':h(o/'controls.json'),'raw_trace_sha256':sha(raw),'trace_gzip_sha256':h(o/'traces.json.gz'),'actual_native_calls':q['actual_native_calls'],'lexical_cases':q['lexical_cases'],'pair_cases':q['pair_cases']})
req(results[0]==results[1],'two exact actual repeated complete receipts')
print(json.dumps({'status':'INDEPENDENT_COMPLETE_PREFIX_STREAM_LEXICAL_EQUALITY_READBACK_PASS','identity_checks':checks,'actual_raw_step_rows_independently_checked':steps,'runs':results,'ordinary_admission_change':False,'state_not_admission_authority':True,'production':False},indent=2,sort_keys=True))
