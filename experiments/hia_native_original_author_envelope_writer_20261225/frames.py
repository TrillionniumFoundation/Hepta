"""Exact original source/descriptor packet transfer; ordered JSON reference independent."""
import gzip,hashlib,json,struct,sys
from pathlib import Path
from collections import defaultdict
from schema import frame,numeric,TYPES
sha=lambda b:hashlib.sha256(b).hexdigest()
ordered=lambda x:json.dumps(x,separators=(',',':'),ensure_ascii=True).encode('ascii')
D,ORACLE,SOURCE,LEX,PRIOR16=map(lambda p:Path(p).resolve(),sys.argv[1:6]);rraw=gzip.decompress(ORACLE.read_bytes())
assert sha(rraw)=='761029e571d812f239da29673f9bbb965c1d71f8b0d1705d43c09ed217646c22'
r=json.loads(rraw);rawcore=r['actual_raw_core_ordered_json'].encode('ascii');assert sha(rawcore)=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95' and len(rawcore)==1434188
core=json.loads(rawcore);assert ordered(core)==rawcore
source=SOURCE.read_bytes();lex=gzip.decompress(LEX.read_bytes());header=bytes.fromhex(r['header_capture']['header_raw_hex']);assert sha(source)==r['header_capture']['source_sha256'] and sha(lex)==r['header_capture']['lex_sha256'] and sha(header)==r['header_capture']['header_sha256']
priorraw=gzip.decompress(PRIOR16.read_bytes());assert sha(priorraw)==r['prior16_raw_sha256'];prior=json.loads(priorraw)
projection={x['core_name']:x for x in r['header_capture']['ordered_projection']};layout=defaultdict(list);context=defaultdict(list)
for item in r['actual_native_layout_entries']:
 layout[item['function']].append(item)
 if 'envelope_coordinate' in item:context[item['envelope_coordinate']].append(item)
fresh={};term={}
for e in r['actual_envelope_observations']:
 k=(e['function'],e['actual_block_envelope']['id'] if e['kind']=='block' else e['source_block'])
 if e['kind']=='block':fresh[k]=e
 else:term[k]=e
actions={(x['function'],x['statement']):bytes.fromhex(x['actual_output_hex']) for x in prior['actual_statement_action_receipt']['records'] if x['mode']==1}
def layout_raw(x):return bytes.fromhex(x['actual_output_hex'])
def lex_table(m):
 ts=sorted(set([m[1],m[2],*m[16:16+2*m[8]]]))
 return b''.join(struct.pack('<Q',i)+lex[64+32*i:64+32*(i+1)] for i in ts)
def actual_frames():
 """Yield neutral input and exact original raw-byte fragments separately."""
 yield 'module-open',frame('module_open'),b'{"schema":"hepta.hia.program.v9","module":"selfhost","functions":[',None
 for fi,f in enumerate(core['functions']):
  p=projection[f['name']];name=p['name'];ordinal=p['ordinal']+1
  m=struct.unpack_from('<48Q',header,64+(ordinal-1)*384);count=m[8]
  # First/formal and last/final native op2 outputs actual exact vectors.
  e2=[layout_raw(x) for x in layout[name] if x['actual_receipt']['op']==2];initial=e2[:count];final=e2[-count:] if count else []
  expected=ordered({k:f[k] for k in ('name','params','returns','effects','entry')})[:-1]+b',"blocks":['
  if fi:yield f'{name}:function-comma',frame('comma'),b',',None
  yield f'{name}:function',frame('function',ordinal=ordinal,source=source,headers=header,tokens=lex_table(m),params=tuple(final)),expected,None
  types={}
  for v in f['params']:types[v['name']]=v['type']
  for b in f['blocks']:
   for v in b['params']:types[v['name']]=v['type']
   for op in b['ops']:
    for v in op['out']:types[v['name']]=v['type']
  for bi,b in enumerate(f['blocks']):
   if bi:yield f'{name}:{b["id"]}:block-comma',frame('comma'),b',',None
   prefix=ordered({k:b[k] for k in ('id','params')})[:-1]+b',"ops":['
   if bi==0:packet=frame('initial',ordinal=ordinal,block=1,params=tuple(initial))
   else:
    observed=fresh[(name,b['id'])];dep=context[observed['coordinate']];assert len(dep)==1;packet=frame('fresh',ordinal=ordinal,a=layout_raw(dep[0]))
   # Existing actual operation rows travel as one unchanged byte segment.
   ops=ordered(b['ops'])[1:-1]
   yield f'{name}:{b["id"]}:block',packet,prefix,ops
   t=b['term'];e=term[(name,b['id'])]
   if t['op']=='jump':
    dep=context[e['coordinate']];assert len(dep)==1;packet=frame('jump',ordinal=ordinal,block=bi+1,a=layout_raw(dep[0]))
   elif t['op']=='branch':
    dep=context[e['coordinate']];assert len(dep)==2;packet=frame('branch',ordinal=ordinal,block=bi+1,slot=numeric(t['cond'],'v'),typ=TYPES[types[t['cond']]],a=layout_raw(dep[0]),b=layout_raw(dep[1]))
   else:
    assert t['op']=='ret' and len(t['values'])==1;v=t['values'][0];q=e['native_statement_action']['statement'];packet=frame('ret',ordinal=ordinal,block=bi+1,slot=numeric(v,'v'),typ=TYPES[types[v]],a=actions[(name,q)],return_type=p['return_type'].encode('ascii'),stmt=q)
   yield f'{name}:{b["id"]}:term',packet,b'],"term":'+ordered(t)+b'}',None
  yield f'{name}:function-close',frame('function_close'),b']}',None
 yield 'module-close',frame('module_close'),b']}',None

if __name__=='__main__':
 from collections import Counter
 output=[];counts=Counter();maxp=0;maxo=0;ids=[]
 for label,p,expected,opbytes in actual_frames():
  output.append(expected)
  if opbytes is not None:output.append(opbytes)
  mode=struct.unpack_from('<Q',p,8)[0];counts[mode]+=1;maxp=max(maxp,len(p));maxo=max(maxo,len(expected));ids.append((label,sha(p),sha(expected)))
 assert b''.join(output)==rawcore
 print(json.dumps({'status':'SOURCE_ONLY_NEUTRAL_ENVELOPE_FRAME_AND_ORDERED_ORACLE_PASS_NO_NATIVE_OUTPUT','frame_modes':dict(sorted(counts.items())),'frames':len(ids),'max_frame_bytes':maxp,'max_fragment_bytes':maxo,'ordered_raw_core_bytes':len(rawcore),'ordered_raw_core_sha256':sha(rawcore),'packet_reference_identity_sha256':sha(ordered(ids))},sort_keys=True,indent=2))
