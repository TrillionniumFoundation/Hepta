"""Immutable #1818 native output handoff, independent ordinary and source-map readback."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import base64,gzip,hashlib,json,subprocess,sys
from semantics import sha,OP
from hepta.hia_agent_assembly import assemble_program_with_map
HEAD='ecccdc2245322324d731655ff988446c4b73724e'
P='experiments/hia_native_conditional_pressure_raw_4_8_20261224/'
P1820='experiments/hia_a64_native_conditional_pressure_4_8_20261224/'
def load(git):
 def get(path,head=HEAD):return subprocess.check_output(['git','-C',str(git),'show',head+':'+path],timeout=20)
 report=get(P+'output/report.json');assert sha(report)=='d230a8a81def901caa52028f386228fb677fe3473542dc14e6ef0817c38339c9';r=json.loads(report)
 fm=json.loads(get(P+'publish/fixture-manifest.json'));gz=get(P+'publish/fixtures.json.gz');assert sha(gz)==fm['gzip_sha256']=='17e896a2a471ee7b298c60b2e8d694aef133dd76c0f12e579c29eca7f9b6259c'
 raw=gzip.decompress(gz);assert sha(raw)==fm['raw_sha256'];files={k:base64.b64decode(v,validate=True) for k,v in json.loads(raw).items()};assert len(files)==123
 assert {x['path'] for x in fm['files']}==set(files)
 for x in fm['files']:assert len(files[x['path']])==x['bytes'] and sha(files[x['path']])==x['sha256']
 assert sha(files['controls.json'])==r['controls_sha256'];ctrl=json.loads(files['controls.json'])
 tm=json.loads(get(P+'trace-chunks/manifest.json'));tr={}
 for m in tm['chunks']:
  gz=get(P+'trace-chunks/'+m['path']);assert sha(gz)==m['gzip_sha256'] and len(gz)==m['gzip_bytes'];raw=gzip.decompress(gz);assert sha(raw)==m['raw_sha256'] and len(raw)==m['raw_bytes'];lst=tr.setdefault(m['key'],[]);assert len(lst)==m['first'];lst.extend(json.loads(raw));assert len(lst)==m['end']
 wire=json.dumps(tr,separators=(',',':')).encode();assert sha(wire)==r['raw_trace_sha256']==tm['original_raw_sha256']=='2fc896de8b10bf37b17016b229a1af7584e8625017d8d761864659d31d7cb49c'
 oldraw=gzip.decompress(get(P1820+'REPORT.json.gz','3fc098394df81683ecc1c44c6c3df6ece656a1a2'));assert sha(oldraw)=='0960d49bc415f167335d6320a1e8a4aef5be8a12b4c370cae455e9afabf1623e';old=json.loads(oldraw)
 cases=[]
 for s in ctrl['sources']:
  name=s['name'];src=files[name+'.hepta'];rr=tr['raw'][s['raw_id']];assert sha(src)==s['source_sha256']==rr['source_sha256'] and src==bytes.fromhex(rr['raw_hex']) and not rr['partial_discarded']
  d=s['native_descriptor'];native=d['native_rows'];header=d['actual_header'];n=header&15;ret=header>>4;assert n==len(native)==d['actual_row_count']==rr['actual_rows']
  typed=s['actual_typed_queries'];assert [x['actual_result'] for x in typed if x['query'] in ('arith_row','select_row')]==native and typed[-1]['query']=='stream_header' and typed[-1]['actual_result']==header
  assert len(src)==len(rr['trace']) and [v[1] for v in rr['trace']]==list(src)
  co,mp=assemble_program_with_map(src);assert co.sha256==s['core_sha256'] and co.canonical_bytes==files[name+'.core.json'] and mp==s['ordinary_source_map']
  obj=co.as_dict();fun=obj['functions'][0];b=fun['blocks'][0];assert obj['schema']=='hepta.hia.program.v8' and len(obj['functions'])==1 and not fun['effects'] and fun['returns']==['u64'] and len(fun['params'])==4 and all(v['type']=='u64' for v in fun['params']) and len(fun['blocks'])==1 and b['params']==fun['params'] and b['term']['op']=='ret'
  ne=rr['name_events'];tok=lambda k: src[ne[str(k)]['start']:ne[str(k)]['end']].decode()
  assert tok(2)==obj['exports'][0]==tok(3)==fun['name'] and tok(8)==tok(9)==fun['entry']==b['id']
  m={x['path']:x for x in mp['nodes']};pre='/functions/0';blk=pre+'/blocks/0';short=bool(rr['actual_terminal']&(1<<46));paths=['/module']+[pre+f'/params/{j}' for j in range(4)]+([] if short else [blk+f'/params/{j}' for j in range(4)])
  for j,o in enumerate(b['ops']):paths += [blk+f'/ops/{j}/out/0']+[blk+f'/ops/{j}/args/{k}' for k in range(len(o['args']))]
  paths += [blk+'/term/values/0'];assert sorted((m[p]['byte_start'],m[p]['byte_end']) for p in paths)==sorted((x['start'],x['end']) for role,x in ne.items() if int(role) not in (2,3,8,9))
  ids=[x['name'] for x in fun['params']];rows=[];z=b['ops'];i=0
  def ck(v,k,t,argc,attrs={}):assert v['op']==k and v['attrs']==attrs and len(v['args'])==argc and len(v['out'])==1 and v['out'][0]['type']==t
  while i<len(z):
   x=z[i]
   if x['op'] in OP.values():
    k=next(k for k,v in OP.items() if x['op']==v);ck(x,x['op'],'u64',2);a,bv=map(ids.index,x['args']);rows.append([k,a,bv,0,0]);ids.append(x['out'][0]['name']);i+=1;continue
   if x['op']=='int.cast':
    ca,cb,cmp,sel=z[i:i+4];ck(ca,'int.cast','i64',1,{'mode':'wrap'});ck(cb,'int.cast','i64',1,{'mode':'wrap'});ck(cmp,'compare.lt','bool',2);ck(sel,'select','u64',3);assert cmp['args']==[ca['out'][0]['name'],cb['out'][0]['name']] and sel['args'][0]==cmp['out'][0]['name'];a,bv=ids.index(ca['args'][0]),ids.index(cb['args'][0]);k=8;i+=4
   else:
    cmp,sel=z[i:i+2];ck(cmp,'compare.lt','bool',2);ck(sel,'select','u64',3);assert sel['args'][0]==cmp['out'][0]['name'];a,bv=map(ids.index,cmp['args']);k=7;i+=2
   c,dv=map(ids.index,sel['args'][1:]);rows.append([k,a,bv,c,dv]);ids.append(sel['out'][0]['name'])
  assert ret==ids.index(b['term']['values'][0]) and n==len(rows) and [header]+native==s['ordinary_descriptor_oracle']==[n|(ret<<4)]+[k|(a<<4)|(bv<<8)|(c<<12)|(dv<<16) for k,a,bv,c,dv in rows]
  live={ret};back=[]
  for slot in range(n,0,-1):
   after=sum(1<<v for v in live);out=slot+3
   if out in live:
    live.remove(out);k,a,bv,c,dv=rows[slot-1];live.update((a,bv) if k<=6 else (a,bv,c,dv))
   back.append({'after':after,'before':sum(1<<v for v in live),'row':native[slot-1],'slot':slot})
  assert back==s['actual_native_planner_backward']
  cases.append({'name':name,'source_sha256':s['source_sha256'],'core_sha256':co.sha256,'ops':rows,'ret':ret,'original_native_rows':native,'original_backward':back,'native_header':header,'raw_id':s['raw_id'],'function_name':tok(2),'historical':s['historical_1804_exact']})
 assert len(cases)==61 and sum(x['historical'] for x in cases)==59 and len(ctrl['negative_raw'])==13 and len(ctrl['semantic_controls'])==13
 return cases,old
