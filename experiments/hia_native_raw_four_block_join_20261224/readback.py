"""Independent exact source transitions, scopes, ordinary map and descriptor evidence."""
from pathlib import Path
import hashlib,json,gzip,sys,re,struct,collections,z3
from hepta.hia_agent_assembly import assemble_program_with_map
from qualify import ordinary_desc
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
MASK=(1<<64)-1;LEX=0x4c45580000000000;PAIR=0x4551000000000000
def req(x,m):
 if not x:raise ValueError(m)
def lexical(x):return bool(re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]{0,127}',x))
def alpha(ch,first):return ch==95 or 65<=ch<=90 or 97<=ch<=122 or not first and 48<=ch<=57
g=json.loads((H/'grammar.json').read_bytes());table={}
for x in g['rows']:table.setdefault(x['id'],[]).append(x)
def lookup(pos,ch):return next((r for r in table.get(pos,[]) if r['mode'] not in (6,7) or r['byte']==ch),None)
def fields(st):return st&65535,(st>>16)&255,(st>>24)&65535,st>>40
def model(st,ch):
 pos,n,c,f=fields(st)
 if not st or st>>43 or ch>127 or c>=16384 or n>128:return 0
 r=lookup(pos,ch)
 if not r:return 0
 mode=r['mode'];nx=r['next'];op=r['op']
 def pack(p,l=0,flags=f):return p|(l<<16)|((c+1)<<24)|(flags<<40)
 if mode==2:
  if alpha(ch,n==0):return pack(pos,n+1) if n<128 else 0
  return pack(nx) if n!=0 and ch==r['byte'] else 0
 if mode==5:
  if alpha(ch,n==0):
   kw=b'jump' if op==1 else b'ret';ok=n<len(kw) and ch==kw[n] and (n==0 or bool(f&4))
   return pack(pos,n+1,(f&3)|(4 if ok else 0)) if n<128 else 0
  if not n:return 0
  if ch==58:return pack(nx,0,f&3)
  if f&4 and ((op==1 and n==4 and ch==32) or (op==2 and n==3 and ch==40)):return pack(g['special_targets'][str(pos)],0,f&3)
  return 0
 if n or f&4:return 0
 if mode==3:return pack(nx,0,f|(ch==50)) if ch in (49,50) else 0
 if mode==4:
  if ch==42 and f&1:return pack(g['star_state'],0,f|2)
  return pack(nx,1) if alpha(ch,True) else 0
 return pack(nx) if mode in (1,6,7) and ch==r['byte'] else 0
def event(st,ch,nx):
 if not nx:return MASK
 pos,n,c,f=fields(st);r=lookup(pos,ch);mode=r['mode'];op=r['op']
 if mode==7:
  size={1:12,2:12,3:12,4:7,5:6,6:7,7:10,8:10,9:10,10:8}[op]
  return r['role']|512|((c-size)<<16)|(c<<32)|(op<<48)
 if (mode==2 and n and not alpha(ch,False)) or (mode==5 and ch==58):return r['role']|256|((c-n)<<16)|(c<<32)
 return 0
def typed(k,a):
 tag,*v=a
 if tag!=53:return 5 if k=='slot4' else 0 if k=='pair_guard' else MASK
 if k=='pair_guard':return int(v[1] in (1,2) and v[0]==v[1])
 if k=='slot4':
  if any(x not in (1,2) for x in v) or v.count(1)>1:return 5
  return v.index(1) if 1 in v else 4
 if k=='kind_word':
  p,q,r=v
  return p-7 if p in (7,8) and q==r==0 else 2 if (p,q,r)==(10,10,9) else MASK
 if k=='pack_head':
  k,x,y=v;return k|(x<<2)|(y<<4) if k<=2 and x<=3 and y<=3 else MASK
 if k=='pack_arm':
  which,op,x,y=v;return (op|(x<<3)|(y<<5))<<(6+7*which) if which<=1 and op<=6 and x<=3 and y<=3 and (op!=0 or y==0) else MASK
 if k=='pack_tail':
  op,x,y=v;return (op<<20)|(x<<23) if op<=6 and x<=3 and x==y and (op!=0 or x==0) else MASK
 if k=='pack_desc':
  h,t,f,j=v;d=h|t|f|j
  if h>>6 or t&~(127<<6) or f&~(127<<13) or j&~(31<<20) or d>>25:return MASK
  return d if typed('pack_head',[53,d&3,(d>>2)&3,(d>>4)&3])==h and typed('pack_arm',[53,0,(d>>6)&7,(d>>9)&3,(d>>11)&3])==t and typed('pack_arm',[53,1,(d>>13)&7,(d>>16)&3,(d>>18)&3])==f and typed('pack_tail',[53,(d>>20)&7,(d>>23)&3,(d>>23)&3])==j else MASK
 raise ValueError(k)
orig=Path(sys.argv[1]);oldlex=Path(sys.argv[2]);prior=json.loads((orig/'REPORT.json').read_bytes());old={x['source']:x for x in prior['actual_cases']['1']};old2={x['source']:x for x in prior['actual_cases']['2']}
new=(H/'raw_join.hepta').read_text();original=oldlex.read_text().replace('native_ascii_identifier_stream','detached_raw_join_cfg_frontend').replace('exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish)','exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,raw_start,raw_step,raw_event,raw_finish,pair_guard,slot4,kind_word,pack_head,pack_arm,pack_tail,pack_desc)')
req(new.startswith(original),'exact original full-length lexical and pair bodies unchanged')
checks=0;transitions=0;spans=0;results=[]
for o in (H/'output',H/'output-repeat'):
 p=json.loads((o/'report.json').read_bytes());raw=gzip.decompress((o/'traces.json.gz').read_bytes());tr=json.loads(raw);ctrl=json.loads((o/'controls.json').read_bytes())
 req(h(o/'controls.json')==p['controls_sha256'] and sha(raw)==p['raw_trace_sha256'] and h(o/'traces.json.gz')==p['trace_gzip_sha256'] and h(H/'raw_join.hepta')==p['native_source_sha256'] and h(o/'parser.o')==p['native_object_sha256'] and h(o/'parser.so')==p['native_linked_sha256'] and h(H/'grammar.json')==p['grammar_sha256'] and h(orig/'REPORT.json')==p['exact_prior_report_sha256'] and h(orig/'planner.so')==p['exact_prior_planner_sha256'],'exact report, native parser/grammar/object/trace/target prior identities');checks+=9
 for x in tr['raw']:
  src=bytes.fromhex(x['raw_hex']);req(sha(src)==x['source_sha256'],'actual raw source identity');st=1;ne={};oe={}
  for i,ch,before,nx,ev in x['trace']:
   req(before==st and ch==src[i] and nx==model(st,ch) and ev==event(st,ch,nx),'actual native raw grammar/role/opcode event independent model');st=nx;transitions+=1
   if ev not in (0,MASK):
    role=str(ev&255);typ=(ev>>8)&255;a=(ev>>16)&65535;b=(ev>>32)&65535;op=(ev>>48)&255
    if typ==1:ne[role]=[a,b,ev]
    else:oe[role]=[a,b,op,ev]
  pos,n,c,f=fields(st);done=int(st!=0 and st>>43==0 and pos==g['terminal'] and n==0 and 0<c<=16384 and not f&4)
  req(x['actual_terminal']==st and x['actual_finish']==done and x['name_events']==ne and x['opcode_events']==oe,'actual independent final raw source event roster');checks+=1
 for x in tr['lexical']:
  rawname=bytes.fromhex(x['raw_hex']);st=LEX
  for i,ch,b,nx in x['trace']:
   req(b==st and ch==rawname[i] and nx==(LEX+i+1 if lexical(rawname[:i+1]) else 0),'exact original lexical state trace');st=nx;transitions+=1
  req(x['result']==(len(rawname) if lexical(rawname) else 0),'actual lexical terminal');checks+=1
 for x in tr['pairs']:
  a=bytes.fromhex(x['left_hex']);b=bytes.fromhex(x['right_hex']);st=PAIR;dg=hashlib.sha256();steps=0
  for i in range(max(len(a),len(b))+1):
   aa=a[i] if i<len(a) else 256;bb=b[i] if i<len(b) else 256;lp=a[:i+1];rp=b[:i+1];nx=PAIR|len(lp)|(len(rp)<<8)|(int(i>=len(a))<<16)|(int(i>=len(b))<<17)|(int(lp!=rp)<<18) if lexical(lp) and lexical(rp) else 0
   dg.update(struct.pack('<IHHQQ',i,aa,bb,st,nx));steps+=1;st=nx;transitions+=1
   if not st:break
  req(x['trace_sha256']==dg.hexdigest() and x['steps']==steps and st==x['terminal'] and x['result']==((1 if a==b else 2) if lexical(a) and lexical(b) else 0),'exact actual native no-hash comparison trace digest and result re-read');checks+=1
 for x in ctrl['sources']+ctrl['semantic_refusals']:
  r=tr['raw'][x['raw_id']];src=bytes.fromhex(r['raw_hex'])
  def name(role):
   a,b,_=r['name_events'][str(role)];return src[a:b]
  for z in x['actual_bindings']:
   if z['mode']=='guard':
    a,b=z['roles'];pair=tr['pairs'][z['pair_ids'][0]];req(name(a)==bytes.fromhex(pair['left_hex']) and name(b)==bytes.fromhex(pair['right_hex']) and z['actual']==int(pair['result']==z['wanted']),'actual role guard and exact raw lexical-pair source');checks+=1
   else:
    pairs=[tr['pairs'][i] for i in z['pair_ids']];req(all(name(a)==bytes.fromhex(p['left_hex']) and name(z['role'])==bytes.fromhex(p['right_hex']) for a,p in zip(z['scope'],pairs)) and z['actual']==typed('slot4',[53]+[p['result'] for p in pairs]),'actual positional native slot from exact raw name slices');checks+=1
  for q in x['actual_native_queries']:req(q['actual']==typed(q['name'],q['args']),'actual independent typed descriptor query');checks+=1
  if 'native_descriptor' not in x:continue
  src2=(o/(x['name']+'.hepta')).read_bytes();c,mp=assemble_program_with_map(src2);desc,case=ordinary_desc(c)
  req(src2==src and sha(src2)==x['source_sha256'] and c.sha256==h(o/(x['name']+'.core.json'))==x['core_sha256'] and mp==x['ordinary_source_map'] and desc==x['native_descriptor'] and list(case)==x['ordinary_case'] and x['actual_native_queries'][-1]['actual']==desc,'actual exact ordinary independent source/Core/map and native descriptor25')
  d=c.as_dict();f=d['functions'][0];req(name(2).decode()==name(3).decode()==f['name']==d['exports'][0] and name(8).decode()==name(9).decode()==f['entry'] and all(name(k).decode()==b['id'] for k,b in zip((9,50,70,90),f['blocks'])),'actual header and structural labels exact ordinary Core')
  native=sorted(tuple(v[:2]) for k,v in r['name_events'].items() if int(k) not in (2,3,8,9,50,70,90));short=bool(r['actual_terminal']>>40&2);ordinary=sorted((v['byte_start'],v['byte_end']) for v in mp['nodes'] if v['kind'] in ('module','value_definition','value_use','block_reference') and not(short and v['path'].startswith('/functions/0/blocks/0/params/')))
  req(native==ordinary,'actual all native name positions exact ordinary value/branch/target source map');spans+=len(native);checks+=1
  for role,idx in x['lex_ids'].items():req(name(int(role))==bytes.fromhex(tr['lexical'][idx]['raw_hex']),'actual role-derived full original lexical stream');checks+=1
  if x['prior_exact']:req(desc==old[x['name']]['descriptor']==old2[x['name']]['descriptor'] and x['actual_target_length_metadata']==[len(bytes.fromhex(old[x['name']]['actual_code_hex'])),len(bytes.fromhex(old2[x['name']]['actual_code_hex']))],'actual exact original target metadata only');checks+=1
 req(len(ctrl['sources'])==242 and len(ctrl['negative_raw'])==10 and len(ctrl['semantic_refusals'])==10 and all(tr['raw'][x['raw_id']]['actual_finish']==0 for x in ctrl['negative_raw']) and len(ctrl['explicit_controls'])==18,'actual complete raw and semantic branch negative controls')
 for z in ctrl['explicit_controls']:
  if z['kind'] in ('slot4','pair_guard','kind_word','pack_head','pack_arm','pack_tail','pack_desc'):req(typed(z['kind'],z['args'])==z['actual'],'actual explicit malformed native pack control');checks+=1
 results.append({'report_sha256':h(o/'report.json'),'raw_trace_sha256':sha(raw),'actual_native_calls':p['actual_total_native_calls'],'actual_descriptors':p['actual_descriptors']})
req(results[0]==results[1],'exact complete actual repeated raw parser reports')
lm=json.loads((H/'lemma/lemma.json').read_bytes());lemmas=collections.Counter()
for nm,x in lm['queries'].items():
 f=H/'lemma'/(nm+'.smt2');req(h(f)==x['query_sha256'],'exact original finite geometry lemma');s=z3.Solver();s.set(timeout=10000);s.from_file(str(f));got=str(s.check());req(got==x['result'],'actual independent lemma replay');lemmas[got]+=1;checks+=1
print(json.dumps({'status':'INDEPENDENT_NATIVE_RAW_JOIN_DESCRIPTOR25_REPEAT_PASS','runs':results,'actual_transition_rows_checked':transitions,'independent_checks':checks,'ordinary_map_name_spans_checked':spans,'lemmas':lemmas,'no_target_codegen':True,'ordinary_default_changed':False,'production':False},sort_keys=True,indent=2))
