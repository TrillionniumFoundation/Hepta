"""Author exact bounded native provenance event and canonical span tables."""
from pathlib import Path
import json,sys
H=Path(__file__).resolve().parent
prior=Path(sys.argv[1]).read_text();s=prior.replace('x64_native_v1_canonical_renderer','x64_native_v2_provenance_events').replace('exports(token_start,token_step,token_finish,canonical_byte)','exports(token_start,token_step,token_finish,canonical_byte,source_event,canonical_span)')
g=json.loads((H/'grammar.json').read_bytes());lookup={r['source_position']:r for r in g['state_rows'] if r['mode'] not in (4,5,6)}
raw=(H/'internal-v2.hepta').read_bytes();at=raw.index(b'17\n');pattern=raw[:at]+b'\0'+raw[at+2:];assert at==165
stars=[i for i,b in enumerate(pattern) if b==42];calls=[i+5 for i in range(len(pattern)) if pattern[i:i+11]==b'call helper'];assert len(stars)==len(calls)==2
events=[(1,3,lookup[stars[0]]['id'],42),(2,3,lookup[stars[1]]['id'],42),(4,1,lookup[calls[0]]['id'],104),(4,2,lookup[calls[0]+5]['id'],114),(5,1,lookup[calls[1]]['id'],104),(5,2,lookup[calls[1]+5]['id'],114)]
# Ordinary canonical v1 baseline factor17, offsets derived from exact fixed admitted text structure.
# dynamic start/end coordinate subtract baseline digit count2 before adding actual native decimal count.
spans=[(141,142,False,False,1,'/functions/0/blocks/0/params/0'),(147,148,False,False,1,'/functions/0/blocks/0/params/1'),(354,355,True,True,2,'/functions/1/blocks/0/params/0'),(360,361,True,True,2,'/functions/1/blocks/0/params/1'),(366,367,True,True,2,'/functions/1/blocks/0/params/2'),(177,189,False,True,3,'/functions/0/blocks/0/ops/0/attrs'),(397,418,True,True,4,'/functions/1/blocks/0/ops/0/attrs'),(448,469,True,True,5,'/functions/1/blocks/0/ops/1/attrs'),(186,188,False,True,3,'canonical_literal_digits'),(410,416,True,True,4,'canonical_first_callee_symbol'),(461,467,True,True,5,'canonical_second_callee_symbol')]
(H/'provenance-table.json').write_text(json.dumps({'schema':'hepta.experimental.bounded-v2-five-source-events.v1','event_encoding':'id bits0..7; kind bits8..9 begin1/end2/both3; start bits10..20; end bits21..31. zero no marker, UINT64_MAX refusal','fixed_events':events,'decimal_event_id':3,'decimal_entry':60000,'decimal_last':60010,'canonical_span_encoding':'low16 start; next16 exclusive end; zero refusal','canonical_span_selectors':spans},sort_keys=True,indent=2)+'\n')
s+='fn source_offset(state:u64) -> (u64) effects() entry(entry)\nblock entry(state:u64)\n  z:u64 = const() {"value":0}\n';prev='z'
for k in range(11):
 s+=f'  m{k}:u64 = const() {{"value":{1<<(47+k)}}}\n  b{k}:u64 = const() {{"value":{1<<k}}}\n  a{k}:u64 = bit.and(state,m{k})\n  yes{k}:bool = compare.ne(a{k},z)\n  v{k}:u64 = select(yes{k},b{k},z)\n  out{k}:u64 = bit.or({prev},v{k})\n';prev=f'out{k}'
s+=f'  ret({prev})\nend\n'
s+='''fn source_event(tag:u64,state:u64,byte:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,byte:u64)
  expected:u64 = const() {"value":13}
  g:bool = compare.eq(tag,expected)
  branch g check(state,byte) deny()
block deny()
  bad:u64 = const() {"value":18446744073709551615}
  ret(bad)
block check(cs:u64,cb:u64)
  oldtag:u64 = const() {"value":11}
  zero:u64 = const() {"value":0}
  next:u64 = call(oldtag,cs,cb) {"function":"token_step"}
  ok:bool = compare.ne(next,zero)
  branch ok classify(cs,cb) deny()
block classify(ss:u64,sb:u64)
  mask:u64 = const() {"value":65535}
  pos:u64 = bit.and(ss,mask)
  off:u64 = call(ss) {"function":"source_offset"}
  none:u64 = const() {"value":0}
'''
prev='none'
for k,(id,kind,pos,b) in enumerate(events):
 code=id+(kind<<8);s+=f'  p{k}:u64 = const() {{"value":{pos}}}\n  b{k}:u64 = const() {{"value":{b}}}\n  c{k}:u64 = const() {{"value":{code}}}\n  ep{k}:bool = compare.eq(pos,p{k})\n  eb{k}:bool = compare.eq(sb,b{k})\n  em{k}:bool = bool.and(ep{k},eb{k})\n  v{k}:u64 = select(em{k},c{k},{prev})\n';prev=f'v{k}'
s+=f'''  startpos:u64 = const() {{"value":60000}}
  lastpos:u64 = const() {{"value":60010}}
  digitlo:u64 = const() {{"value":48}}
  digithi:u64 = const() {{"value":57}}
  atstart:bool = compare.eq(pos,startpos)
  digitmin:bool = compare.ge(sb,digitlo)
  digitmax:bool = compare.le(sb,digithi)
  digit:bool = bool.and(digitmin,digitmax)
  firstdigit:bool = bool.and(atstart,digit)
  startcode:u64 = const() {{"value":259}}
  withstart:u64 = select(firstdigit,startcode,{prev})
  afterstart:bool = compare.gt(pos,startpos)
  beforelast:bool = compare.le(pos,lastpos)
  atdigit:bool = bool.and(afterstart,beforelast)
  notdigit:bool = bool.not(digit)
  lastdigit:bool = bool.and(atdigit,notdigit)
  endcode:u64 = const() {{"value":515}}
  code:u64 = select(lastdigit,endcode,withstart)
  nonzero:bool = compare.ne(code,none)
  branch nonzero pack(code,off) nomark()
block nomark()
  no:u64 = const() {{"value":0}}
  ret(no)
block pack(pc:u64,po:u64)
  kmask:u64 = const() {{"value":768}}
  kind:u64 = bit.and(pc,kmask)
  begin:u64 = const() {{"value":256}}
  end:u64 = const() {{"value":512}}
  both:u64 = const() {{"value":768}}
  isbegin:bool = compare.eq(kind,begin)
  isend:bool = compare.eq(kind,end)
  isboth:bool = compare.eq(kind,both)
  hasstart:bool = bool.or(isbegin,isboth)
  hasend:bool = bool.or(isend,isboth)
  zero2:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  descale:u64 = const() {{"value":1024}}
  endscale:u64 = const() {{"value":2097152}}
  decend:u64 = const() {{"value":515}}
  isdecend:bool = compare.eq(pc,decend)
  eplus:u64 = int.add.wrap(po,one)
  exclusive:u64 = select(isdecend,po,eplus)
  st:u64 = select(hasstart,po,zero2)
  en:u64 = select(hasend,exclusive,zero2)
  stscaled:u64 = int.mul.wrap(st,descale)
  enscaled:u64 = int.mul.wrap(en,endscale)
  x:u64 = bit.or(pc,stscaled)
  outword:u64 = bit.or(x,enscaled)
  ret(outword)
end
fn canonical_span(tag:u64,state:u64,selector:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,selector:u64)
  wanted:u64 = const() {{"value":14}}
  render_tag:u64 = const() {{"value":12}}
  zero:u64 = const() {{"value":0}}
  tag_ok:bool = compare.eq(tag,wanted)
  len:u64 = call(render_tag,state,zero) {{"function":"canonical_byte"}}
  valid:bool = compare.ne(len,zero)
  both:bool = bool.and(tag_ok,valid)
  branch both spans(len,selector) deny()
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
for i,(st,en,ds,de,id,path) in enumerate(spans):
 s+=f'  ix{i}:u64 = const() {{"value":{i}}}\n  base_st{i}:u64 = const() {{"value":{st-2 if ds else st}}}\n  base_en{i}:u64 = const() {{"value":{en-2 if de else en}}}\n'
 if ds:s+=f'  st{i}:u64 = int.add.wrap(base_st{i},digits)\n'
 if de:s+=f'  en{i}:u64 = int.add.wrap(base_en{i},digits)\n'
 s+=f'  endscaled{i}:u64 = int.mul.wrap({"en" if de else "base_en"}{i},scale)\n  packed{i}:u64 = bit.or({"st" if ds else "base_st"}{i},endscaled{i})\n  hit{i}:bool = compare.eq(sq,ix{i})\n  chosen{i}:u64 = select(hit{i},packed{i},{prev})\n';prev=f'chosen{i}'
s+=f'  ret({prev})\nend\n';(H/'token_text.hepta').write_text(s);print('actual authored source bytes',len(s.encode()),'fixed event rows',events,'canonical selectors',len(spans))
