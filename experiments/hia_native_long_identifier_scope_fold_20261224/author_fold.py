"""Separate full-length lexical-scope fold over exact #1707 no-hash pair equality."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
old=Path(sys.argv[1]).read_text();s=old.replace('native_ascii_identifier_stream','native_ascii_long_scope_fold').replace('exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish)','exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,fold_start,fold_request,fold_step,fold_finish)')
MARK=0xa800000000000000;COUNT=48;MODE=51;PROG=52;MATCH=56;MM=7<<MATCH;PM=15<<PROG
def extract(name,pos,width):
 global s
 s+=f'fn {name}(state:u64) -> (u64) effects() entry(entry)\nblock entry(state:u64)\n  z:u64 = const() {{"value":0}}\n';p='z'
 for i in range(width):
  s+=f'  m{i}:u64 = const() {{"value":{1<<(pos+i)}}}\n  b{i}:u64 = const() {{"value":{1<<i}}}\n  a{i}:u64 = bit.and(state,m{i})\n  hit{i}:bool = compare.ne(a{i},z)\n  chosen{i}:u64 = select(hit{i},b{i},z)\n  o{i}:u64 = bit.or({p},chosen{i})\n';p=f'o{i}'
 s+=f'  ret({p})\nend\n'
extract('fold_count',COUNT,3);extract('fold_progress',PROG,4);extract('fold_match',MATCH,3)
for name,fn in [('fold_total',lambda n:n*(n+1)//2),('fold_prelude',lambda n:n*(n-1)//2)]:
 s+=f'fn {name}(count:u64) -> (u64) effects() entry(entry)\nblock entry(count:u64)\n  z:u64 = const() {{"value":0}}\n';p='z'
 for i in range(1,6):
  s+=f'  c{i}:u64 = const() {{"value":{i}}}\n  v{i}:u64 = const() {{"value":{fn(i)}}}\n  hit{i}:bool = compare.eq(count,c{i})\n  o{i}:u64 = select(hit{i},v{i},{p})\n';p=f'o{i}'
 s+=f'  ret({p})\nend\n'
s+=f'''fn fold_state_ok(state:u64) -> (bool) effects() entry(entry)
block entry(state:u64)
  mark:u64 = const() {{"value":{MARK}}}
  highmask:u64 = const() {{"value":{((1<<64)-1)^((1<<59)-1)}}}
  zero:u64 = const() {{"value":0}}
  max:u64 = const() {{"value":5}}
  high:u64 = bit.and(state,highmask)
  mh:bool = compare.eq(high,mark)
  count:u64 = call(state) {{"function":"fold_count"}}
  progress:u64 = call(state) {{"function":"fold_progress"}}
  match:u64 = call(state) {{"function":"fold_match"}}
  total:u64 = call(count) {{"function":"fold_total"}}
  prelude:u64 = call(count) {{"function":"fold_prelude"}}
  cap:bool = compare.le(count,max)
  pgood:bool = compare.le(progress,total)
  mgood:bool = compare.le(match,count)
  zero_match:bool = compare.eq(match,zero)
  after_pre:bool = compare.gt(progress,prelude)
  seen:u64 = int.sub.wrap(progress,prelude)
  match_seen:bool = compare.le(match,seen)
  later:bool = bool.and(after_pre,match_seen)
  plausible:bool = bool.or(zero_match,later)
  a:bool = bool.and(mh,cap)
  b:bool = bool.and(pgood,mgood)
  c:bool = bool.and(a,b)
  base:bool = bool.and(c,plausible)
'''
prev='base'
for i in range(6):
 scale=1<<(8*i);s+=f'''  mask{i}:u64 = const() {{"value":{255*scale}}}
  max{i}:u64 = const() {{"value":{128*scale}}}
  l{i}:u64 = bit.and(state,mask{i})
  lo{i}:bool = compare.ne(l{i},zero)
  hi{i}:bool = compare.le(l{i},max{i})
  valid{i}:bool = bool.and(lo{i},hi{i})
'''
 if i<5:s+=f'  ix{i}:u64 = const() {{"value":{i}}}\n  active{i}:bool = compare.gt(count,ix{i})\n  empty{i}:bool = compare.eq(l{i},zero)\n  slot{i}:bool = select(active{i},valid{i},empty{i})\n'
 else:s+=f'  slot{i}:bool = bool.and(valid{i},valid{i})\n'
 s+=f'  check{i}:bool = bool.and({prev},slot{i})\n';prev=f'check{i}'
s+=f'  ret({prev})\nend\n'
s+=f'''fn fold_start(tag:u64,mode:u64,count:u64,candidate:u64,s0:u64,s1:u64,s2:u64,s3:u64,s4:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,mode:u64,count:u64,candidate:u64,s0:u64,s1:u64,s2:u64,s3:u64,s4:u64)
  wanted:u64 = const() {{"value":23}}
  oldtag:u64 = const() {{"value":21}}
  zero:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  max:u64 = const() {{"value":5}}
  mark:u64 = const() {{"value":{MARK}}}
  cscale:u64 = const() {{"value":{1<<COUNT}}}
  mscale:u64 = const() {{"value":{1<<MODE}}}
  tg:bool = compare.eq(tag,wanted)
  mg:bool = compare.le(mode,one)
  cg:bool = compare.le(count,max)
  candlen:u64 = call(oldtag,candidate) {{"function":"lex_finish"}}
  candok:bool = compare.ne(candlen,zero)
  a:bool = bool.and(tg,mg)
  b:bool = bool.and(cg,candok)
  basic:bool = bool.and(a,b)
  scaledcount:u64 = int.mul.wrap(count,cscale)
  scaledmode:u64 = int.mul.wrap(mode,mscale)
  hdr1:u64 = bit.or(mark,scaledcount)
  hdr:u64 = bit.or(hdr1,scaledmode)
  candscale:u64 = const() {{"value":{1<<40}}}
  packedcand:u64 = int.mul.wrap(candlen,candscale)
  initial:u64 = bit.or(hdr,packedcand)
'''
p='basic';packed='initial'
for i in range(5):
 s+=f'''  ix{i}:u64 = const() {{"value":{i}}}
  scale{i}:u64 = const() {{"value":{1<<(8*i)}}}
  len{i}:u64 = call(oldtag,s{i}) {{"function":"lex_finish"}}
  active{i}:bool = compare.gt(count,ix{i})
  valid{i}:bool = compare.ne(len{i},zero)
  empty{i}:bool = compare.eq(s{i},zero)
  slot{i}:bool = select(active{i},valid{i},empty{i})
  check{i}:bool = bool.and({p},slot{i})
  scaled{i}:u64 = int.mul.wrap(len{i},scale{i})
  p{i}:u64 = bit.or({packed},scaled{i})
''';p=f'check{i}';packed=f'p{i}'
s+=f'  result:u64 = select({p},{packed},zero)\n  ret(result)\nend\n'
s+='''fn fold_request(tag:u64,state:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64)
  wanted:u64 = const() {"value":23}
  zero:u64 = const() {"value":0}
  tg:bool = compare.eq(tag,wanted)
  shape:bool = call(state) {"function":"fold_state_ok"}
  ok:bool = bool.and(tg,shape)
  branch ok scan(state) deny()
block deny()
  bad:u64 = const() {"value":0}
  ret(bad)
block scan(st:u64)
  z:u64 = const() {"value":0}
  ct:u64 = call(st) {"function":"fold_count"}
  pg:u64 = call(st) {"function":"fold_progress"}
'''
p='z';rows=[]
for n in range(1,6):
 pairs=[(i,j) for i in range(n) for j in range(i+1,n)]+[(i,5) for i in range(n)]
 for i,(l,r) in enumerate(pairs):
  val=(l+1)|((r+1)<<4);k=len(rows);rows.append((n,i,l,r,val))
  s+=f'  n{k}:u64 = const() {{"value":{n}}}\n  i{k}:u64 = const() {{"value":{i}}}\n  val{k}:u64 = const() {{"value":{val}}}\n  nc{k}:bool = compare.eq(ct,n{k})\n  pc{k}:bool = compare.eq(pg,i{k})\n  mt{k}:bool = bool.and(nc{k},pc{k})\n  out{k}:u64 = select(mt{k},val{k},{p})\n';p=f'out{k}'
s+=f'  ret({p})\nend\n'
s+='''fn fold_pair_lengths(state:u64,pair:u64,code:u64) -> (bool) effects() entry(entry)
block entry(state:u64,pair:u64,code:u64)
  lm:u64 = const() {"value":255}
  rm:u64 = const() {"value":65280}
  z:bool = const() {"value":false}
  left:u64 = bit.and(pair,lm)
  right:u64 = bit.and(pair,rm)
'''
p='z'
for k,(i,j) in enumerate((i,j) for i in range(5) for j in range(i+1,6)):
 val=(i+1)|((j+1)<<4)
 s+=f'''  code{k}:u64 = const() {{"value":{val}}}
  lm{k}:u64 = const() {{"value":{255<<(8*i)}}}
  rm{k}:u64 = const() {{"value":{255<<(8*j)}}}
  ls{k}:u64 = const() {{"value":{1<<(8*i)}}}
  rs{k}:u64 = const() {{"value":{1<<(8*(j-1))}}}
  l{k}:u64 = bit.and(state,lm{k})
  r{k}:u64 = bit.and(state,rm{k})
  pl{k}:u64 = int.mul.wrap(left,ls{k})
  pr{k}:u64 = int.mul.wrap(right,rs{k})
  le{k}:bool = compare.eq(l{k},pl{k})
  re{k}:bool = compare.eq(r{k},pr{k})
  both{k}:bool = bool.and(le{k},re{k})
  ec{k}:bool = compare.eq(code,code{k})
  hit{k}:bool = bool.and(ec{k},both{k})
  out{k}:bool = bool.or({p},hit{k})
''';p=f'out{k}'
s+=f'  ret({p})\nend\n'
s+=f'''fn fold_step(tag:u64,state:u64,pair:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,pair:u64)
  wanted:u64 = const() {{"value":23}}
  pairtag:u64 = const() {{"value":22}}
  zero:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  two:u64 = const() {{"value":2}}
  rm:u64 = const() {{"value":240}}
  cand:u64 = const() {{"value":96}}
  code:u64 = call(tag,state) {{"function":"fold_request"}}
  value:u64 = call(pairtag,pair) {{"function":"pair_finish"}}
  tg:bool = compare.eq(tag,wanted)
  reqgood:bool = compare.ne(code,zero)
  lens:bool = call(state,pair,code) {{"function":"fold_pair_lengths"}}
  eq:bool = compare.eq(value,one)
  ne:bool = compare.eq(value,two)
  valid:bool = bool.or(eq,ne)
  right:u64 = bit.and(code,rm)
  candidate:bool = compare.eq(right,cand)
  record_match:bool = bool.and(candidate,eq)
  match:u64 = call(state) {{"function":"fold_match"}}
  vacant:bool = compare.eq(match,zero)
  freshmatch:bool = bool.and(record_match,vacant)
  outcome:bool = bool.or(ne,freshmatch)
  a:bool = bool.and(tg,reqgood)
  b:bool = bool.and(lens,valid)
  c:bool = bool.and(a,b)
  ok:bool = bool.and(c,outcome)
  branch ok advance(state,code,freshmatch) deny()
block deny()
  bad:u64 = const() {{"value":0}}
  ret(bad)
block advance(st:u64,ac:u64,do_match:bool)
  prog_unit:u64 = const() {{"value":{1<<PROG}}}
  match_unit:u64 = const() {{"value":{1<<MATCH}}}
  lm:u64 = const() {{"value":15}}
  zero2:u64 = const() {{"value":0}}
  slot:u64 = bit.and(ac,lm)
  matched:u64 = select(do_match,slot,zero2)
  newbit:u64 = int.mul.wrap(matched,match_unit)
  next:u64 = int.add.wrap(st,prog_unit)
  result:u64 = bit.or(next,newbit)
  ret(result)
end
fn fold_finish(tag:u64,state:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64)
  wanted:u64 = const() {{"value":23}}
  mm:u64 = const() {{"value":{1<<MODE}}}
  z:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  max:u64 = const() {{"value":5}}
  tg:bool = compare.eq(tag,wanted)
  shape:bool = call(state) {{"function":"fold_state_ok"}}
  ct:u64 = call(state) {{"function":"fold_count"}}
  pg:u64 = call(state) {{"function":"fold_progress"}}
  match:u64 = call(state) {{"function":"fold_match"}}
  total:u64 = call(ct) {{"function":"fold_total"}}
  complete:bool = compare.eq(pg,total)
  mode:u64 = bit.and(state,mm)
  resolve:bool = compare.ne(mode,z)
  missing:bool = compare.eq(match,z)
  space:bool = compare.lt(ct,max)
  defok:bool = bool.and(missing,space)
  next:u64 = int.add.wrap(ct,one)
  def:u64 = select(defok,next,z)
  val:u64 = select(resolve,match,def)
  a:bool = bool.and(tg,shape)
  ok:bool = bool.and(a,complete)
  result:u64 = select(ok,val,z)
  ret(result)
end
'''
(H/'long_scope.hepta').write_text(s);print('source bytes',len(s.encode()),'request rows',len(rows))
