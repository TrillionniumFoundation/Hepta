"""Separate native per-byte canonical v1 renderer author table; no target machine code."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
v2=Path(sys.argv[1]).read_text();decimal=Path(sys.argv[2]).read_text()
prefix=v2.replace('x64_native_v2_convenience_skeleton','x64_native_v1_canonical_renderer').replace('exports(token_start,token_step,token_finish)','exports(token_start,token_step,token_finish,canonical_byte)')
dec=decimal[decimal.index('fn decimal_take('):decimal.index('fn decimal_render(')]
raw=(H/'internal.hepta').read_bytes();at=raw.index(b'17}');assert at==186 and len(raw)==488
fixed=raw[:at]+raw[at+2:];assert len(fixed)==486
s=prefix+dec+'fn fixed_canonical(index:u64) -> (u64) effects() entry(entry)\nblock entry(index:u64)\n  zero:u64 = const() {"value":0}\n';prev='zero'
for i,b in enumerate(fixed):
 s+=f'  i{i}:u64 = const() {{"value":{i}}}\n  c{i}:u64 = const() {{"value":{b}}}\n  e{i}:bool = compare.eq(index,i{i})\n  r{i}:u64 = select(e{i},c{i},{prev})\n';prev=f'r{i}'
s+=f'  ret({prev})\nend\n'
s+='''fn canonical_byte(tag:u64,state:u64,selector:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,selector:u64)
  wanted:u64 = const() {"value":12}
  mx:u64 = const() {"value":288230376151711743}
  pmask:u64 = const() {"value":65535}
  cmask:u64 = const() {"value":288089638663356416}
  lim:u64 = const() {"value":144115188075855872}
  zero:u64 = const() {"value":0}
  endpos:u64 = const() {"value":61000}
  tg:bool = compare.eq(tag,wanted)
  sm:bool = compare.le(state,mx)
  pos:u64 = bit.and(state,pmask)
  count:u64 = bit.and(state,cmask)
  cn:bool = compare.gt(count,zero)
  cl:bool = compare.le(count,lim)
  ce:bool = bool.and(cn,cl)
  end:bool = compare.eq(pos,endpos)
  a:bool = bool.and(tg,sm)
  b:bool = bool.and(ce,end)
  ok:bool = bool.and(a,b)
  branch ok render(state,selector) deny()
block deny()
  refusal:u64 = const() {"value":0}
  ret(refusal)
block render(rs:u64,rq:u64)
  factor:u64 = call(rs) {"function":"token_factor"}
  dcount:u64 = call(factor) {"function":"decimal_count"}
  fixed:u64 = const() {"value":486}
  len:u64 = int.add.wrap(fixed,dcount)
  z:u64 = const() {"value":0}
  islen:bool = compare.eq(rq,z)
  branch islen length(len) bound(factor,dcount,len,rq)
block length(l:u64)
  ret(l)
block bound(bf:u64,bc:u64,bl:u64,bq:u64)
  within:bool = compare.le(bq,bl)
  branch within classify(bf,bc,bq) deny()
block classify(cf:u64,cc:u64,cq:u64)
  one:u64 = const() {"value":1}
  ix:u64 = int.sub.wrap(cq,one)
  begin:u64 = const() {"value":186}
  endpos2:u64 = int.add.wrap(begin,cc)
  before:bool = compare.lt(ix,begin)
  branch before fixedbyte(ix) after(cf,cc,ix,endpos2)
block after(af:u64,ac:u64,ai:u64,ae:u64)
  in_digits:bool = compare.lt(ai,ae)
  branch in_digits digit(af,ac,ai) suffix(ac,ai)
block digit(df:u64,dc:u64,di:u64)
  first:u64 = const() {"value":186}
  ord:u64 = int.sub.wrap(di,first)
  out:u64 = call(df,dc,ord) {"function":"decimal_ascii"}
  ret(out)
block suffix(sc:u64,si:u64)
  offset:u64 = int.sub.wrap(si,sc)
  jump fixedbyte(offset)
block fixedbyte(fi:u64)
  fb:u64 = call(fi) {"function":"fixed_canonical"}
  ret(fb)
end
'''
(H/'token_text.hepta').write_text(s)
print('native author source bytes',len(s.encode()),'fixed canonical table',len(fixed),'decimal start',at)
