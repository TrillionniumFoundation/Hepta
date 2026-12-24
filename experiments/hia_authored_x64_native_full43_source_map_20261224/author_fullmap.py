"""Generate exact finite 43-path native source event table from immutable ordinary baseline map."""
from pathlib import Path
import hashlib,json,sys
H=Path(__file__).resolve().parent
old=Path(sys.argv[1]).read_text();base=Path(sys.argv[2]).read_bytes();assert hashlib.sha256(base).hexdigest()=='de0b9160f8b910398b4419f010236e9cbebdbdddf3650d76a630b25957f87e0a'
p=json.loads(base);nodes=p['migration']['normalization_provenance']['nodes'];assert len(nodes)==43 and len({x['path'] for x in nodes})==43
s=old.replace('x64_native_v2_provenance_events','x64_native_v2_fullmap').replace('exports(token_start,token_step,token_finish,canonical_byte,source_event,canonical_span)','exports(token_start,token_step,token_finish,canonical_byte,source_event,canonical_span,full_map_event,full_map_span)')
raw=(H/'internal-v2.hepta').read_bytes();at=raw.index(b'17\n');assert at==165
v1=(H/'internal.hepta').read_bytes();g=json.loads((H/'grammar.json').read_bytes());lookup={r['source_position']:r for r in g['state_rows'] if r['mode'] not in (4,5,6)}
events={};dbeg=dend=0;roster=[]
for k,n in enumerate(nodes):
 a=n['source'];b=n['canonical'];start,end=a['byte_start'],a['byte_end'];assert 0<=start<end<=len(raw)
 for role,offset in [(0,start),(1,end-1)]:
  if role==0 and offset==at:dbeg|=1<<k;continue
  if role==1 and offset==at+1:dend|=1<<k;continue
  assert offset not in (at,at+1)
  mapped=offset-(offset>at+1);r=lookup[mapped];assert r['expected']==raw[offset]
  key=(r['id'],r['expected']);pair=events.setdefault(key,[0,0]);pair[role]|=1<<k
 bs,be=b['byte_start'],b['byte_end'];assert 0<=bs<be<=len(v1)
 # The rendered decimal starts at186; all endpoints at or after its baseline exclusive end188 shift by actual count-2.
 assert bs not in (187,) and be not in (187,)
 roster.append({'id':k,'path':n['path'],'kind':n['kind'],'source_start':start,'source_end':end,'canonical_start':bs,'canonical_end':be,'canonical_start_dynamic':bs>=188,'canonical_end_dynamic':be>=188})
assert sum(x.bit_count() for x in [dbeg]+[v[0] for v in events.values()])==43 and sum(x.bit_count() for x in [dend]+[v[1] for v in events.values()])==43
files={'schema':'hepta.experimental.exact-v2-full-43-path-map.v1','base_projection_sha256':hashlib.sha256(base).hexdigest(),'paths':roster,'fixed_event_rows':[{'position':k[0],'byte':k[1],'begin_mask':v[0],'end_mask':v[1]} for k,v in sorted(events.items())],'decimal_begin_mask':dbeg,'decimal_end_mask':dend,'event_encoding':'low43 path mask; bits43..53 native actual raw offset. zero no event, UINT64_MAX refusal. Begin selector0 offset start; end selector1 exclusive end.'}
(H/'fullmap-table.json').write_text(json.dumps(files,sort_keys=True,indent=2)+'\n')
s+='''fn full_map_event(tag:u64,state:u64,byte:u64,selector:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,byte:u64,selector:u64)
  wanted:u64 = const() {"value":15}
  maxsel:u64 = const() {"value":1}
  tgood:bool = compare.eq(tag,wanted)
  sg:bool = compare.le(selector,maxsel)
  good:bool = bool.and(tgood,sg)
  branch good check(state,byte,selector) deny()
block deny()
  bad:u64 = const() {"value":18446744073709551615}
  ret(bad)
block check(cs:u64,cb:u64,cq:u64)
  oldtag:u64 = const() {"value":11}
  zero:u64 = const() {"value":0}
  next:u64 = call(oldtag,cs,cb) {"function":"token_step"}
  ok:bool = compare.ne(next,zero)
  branch ok classify(cs,cb,cq) deny()
block classify(rs:u64,rb:u64,rq:u64)
  mask:u64 = const() {"value":65535}
  pos:u64 = bit.and(rs,mask)
  off:u64 = call(rs) {"function":"source_offset"}
  none:u64 = const() {"value":0}
  begin:bool = compare.eq(rq,none)
'''
prev='none'
for i,((pos,byte),(a,b)) in enumerate(sorted(events.items())):
 s+=f'  pos{i}:u64 = const() {{"value":{pos}}}\n  byte{i}:u64 = const() {{"value":{byte}}}\n  beg{i}:u64 = const() {{"value":{a}}}\n  end{i}:u64 = const() {{"value":{b}}}\n  eqp{i}:bool = compare.eq(pos,pos{i})\n  eqb{i}:bool = compare.eq(rb,byte{i})\n  match{i}:bool = bool.and(eqp{i},eqb{i})\n  sel{i}:u64 = select(begin,beg{i},end{i})\n  result{i}:u64 = select(match{i},sel{i},{prev})\n';prev=f'result{i}'
s+=f'''  startpos:u64 = const() {{"value":60000}}
  lastpos:u64 = const() {{"value":60010}}
  digitlo:u64 = const() {{"value":48}}
  digithi:u64 = const() {{"value":57}}
  atstart:bool = compare.eq(pos,startpos)
  digitmin:bool = compare.ge(rb,digitlo)
  digitmax:bool = compare.le(rb,digithi)
  digit:bool = bool.and(digitmin,digitmax)
  firstdigit:bool = bool.and(atstart,digit)
  db:bool = bool.and(firstdigit,begin)
  startmask:u64 = const() {{"value":{dbeg}}}
  withstart:u64 = select(db,startmask,{prev})
  afterstart:bool = compare.gt(pos,startpos)
  beforelast:bool = compare.le(pos,lastpos)
  atdigit:bool = bool.and(afterstart,beforelast)
  notdigit:bool = bool.not(digit)
  lastdigit:bool = bool.and(atdigit,notdigit)
  endquery:bool = bool.not(begin)
  de:bool = bool.and(lastdigit,endquery)
  endmask:u64 = const() {{"value":{dend}}}
  m:u64 = select(de,endmask,withstart)
  nonzero:bool = compare.ne(m,none)
  one:u64 = const() {{"value":1}}
  after:u64 = int.add.wrap(off,one)
  before:bool = bool.or(begin,de)
  actual:u64 = select(before,off,after)
  scale:u64 = const() {{"value":8796093022208}}
  scaled:u64 = int.mul.wrap(actual,scale)
  packed:u64 = bit.or(scaled,m)
  out:u64 = select(nonzero,packed,none)
  ret(out)
end
fn full_map_span(tag:u64,state:u64,selector:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,selector:u64)
  wanted:u64 = const() {{"value":16}}
  render_tag:u64 = const() {{"value":12}}
  zero:u64 = const() {{"value":0}}
  tg:bool = compare.eq(tag,wanted)
  len:u64 = call(render_tag,state,zero) {{"function":"canonical_byte"}}
  lv:bool = compare.ne(len,zero)
  ok:bool = bool.and(tg,lv)
  branch ok spans(len,selector) deny()
block deny()
  no:u64 = const() {{"value":0}}
  ret(no)
block spans(sl:u64,sq:u64)
  fixed:u64 = const() {{"value":486}}
  digits:u64 = int.sub.wrap(sl,fixed)
  z:u64 = const() {{"value":0}}
  scale:u64 = const() {{"value":65536}}
'''
prev='z'
for i,n in enumerate(roster):
 a=n['canonical_start'];b=n['canonical_end'];ds=n['canonical_start_dynamic'];de=n['canonical_end_dynamic']
 s+=f'  ix{i}:u64 = const() {{"value":{i}}}\n  base_st{i}:u64 = const() {{"value":{a-2 if ds else a}}}\n  base_en{i}:u64 = const() {{"value":{b-2 if de else b}}}\n'
 if ds:s+=f'  st{i}:u64 = int.add.wrap(base_st{i},digits)\n'
 if de:s+=f'  en{i}:u64 = int.add.wrap(base_en{i},digits)\n'
 s+=f'  endscaled{i}:u64 = int.mul.wrap({"en" if de else "base_en"}{i},scale)\n  packed{i}:u64 = bit.or({"st" if ds else "base_st"}{i},endscaled{i})\n  hit{i}:bool = compare.eq(sq,ix{i})\n  chosen{i}:u64 = select(hit{i},packed{i},{prev})\n';prev=f'chosen{i}'
s+=f'  ret({prev})\nend\n';(H/'token_text.hepta').write_text(s);print('source bytes',len(s.encode()),'fixed event rows',len(events),'paths',len(roster),'decimal masks',dbeg,dend)
