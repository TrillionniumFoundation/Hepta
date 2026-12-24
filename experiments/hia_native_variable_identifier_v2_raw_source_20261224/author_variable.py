"""Author finite variable-identifier v2 raw grammar with native name byte-span events."""
from pathlib import Path
import hashlib,json,sys
H=Path(__file__).resolve().parent
prior=Path(sys.argv[1]).read_text();base=Path(sys.argv[2]).read_bytes();tab=json.loads(base);nodes=tab['paths']
roles=[n for n in nodes if n['kind'] in ('value_definition','value_use') and '/blocks/0/params/' not in n['path']];assert len(roles)==20
raw=(H/'internal-v2.hepta').read_bytes();factor=raw.index(b'17\n');at=0;parts=[];slotpos={}
for pos,end,i in sorted([(n['source_start'],n['source_end'],i) for i,n in enumerate(roles)]+[(factor,factor+2,20)]):
 parts.append(raw[at:pos]);slotpos[sum(len(p) for p in parts)]=i;parts.append(bytes([1 if i==20 else 0]));at=end
parts.append(raw[at:]);pattern=b''.join(parts)
# Native grammar rows: required HWS, optional HWS at token-start, fixed byte,
# EOL LF/CRLF, pending LF, variable identifier (consumes its fixed delimiter), decimal.
rows=[];i=0;line_start=True;need_any=True
while i<len(pattern):
 b=pattern[i]
 if b in (32,9):
  j=i
  while j<len(pattern) and pattern[j] in (32,9):j+=1
  if not line_start and j<len(pattern) and pattern[j]!=10:rows.append({'mode':2,'expected':0,'source_pos':i});need_any=True
  i=j;continue
 if b==10:
  rows.append({'mode':4,'expected':10,'source_pos':i});rows.append({'mode':5,'expected':10,'source_pos':i});line_start=True;need_any=True;i+=1;continue
 if b==0:
  slot=slotpos[i];delim=pattern[i+1];assert delim in (58,44,41)
  rows.append({'mode':6 if not need_any else 7,'expected':delim,'source_pos':i,'id':50000+slot,'slot':slot})
  i+=2;need_any=False;line_start=False;continue
 if b==1:
  assert slotpos[i]==20 and pattern[i+1]==10
  rows.append({'mode':8,'expected':0,'source_pos':i,'id':60000});i+=1;need_any=False;line_start=False;continue
 rows.append({'mode':3 if need_any else 1,'expected':b,'source_pos':i});i+=1;need_any=False;line_start=False
j=1
for r in rows:
 if 'id' not in r:r['id']=j;j+=1
for k,r in enumerate(rows):
 r['next']=rows[k+1]['id'] if k+1<len(rows) else 61000
 if r['mode']==4:
  assert rows[k+1]['mode']==5 and rows[k+1]['id']==r['id']+1
  r['next']=rows[k+2]['id'] if k+2<len(rows) else 61000
metadata={'schema':'hepta.experimental.variable-identifier-v2-skeleton.v1','base_map_table_sha256':hashlib.sha256(base).hexdigest(),'raw_original_sha256':hashlib.sha256(raw).hexdigest(),'roles':[{'id':i+1,'path':n['path'],'kind':n['kind'],'original_start':n['source_start'],'original_end':n['source_end']} for i,n in enumerate(roles)],'raw_cap':4096,'name_cap':128,'decimal_cap':2147483647,'rows':rows,'event_encoding':'low8 native role id 1..20, kind bits8..9 begin=1/end=2, raw physical offset bits16..28. 0 no event, UINT64_MAX transition refusal.'}
(H/'grammar.json').write_text(json.dumps(metadata,sort_keys=True,indent=2)+'\n')
s=prior.replace('native_ascii_long_scope_fold','native_variable_identifier_v2').replace('exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,fold_start,fold_request,fold_step,fold_finish)','exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,fold_start,fold_request,fold_step,fold_finish,raw_start,raw_step,raw_finish,raw_name_event)')
s+='fn raw_lookup(pos:u64) -> (u64) effects() entry(entry)\nblock entry(pos:u64)\n  z:u64 = const() {"value":0}\n';prev='z'
for k,r in enumerate(x for x in rows if x['mode']!=8):
 val=r['next']+(r['expected']<<16)+(r['mode']<<24);s+=f'  p{k}:u64 = const() {{"value":{r["id"]}}}\n  b{k}:u64 = const() {{"value":{val}}}\n  eq{k}:bool = compare.eq(pos,p{k})\n  a{k}:u64 = select(eq{k},b{k},{prev})\n';prev=f'a{k}'
s+=f'  ret({prev})\nend\n'
s+='fn raw_offset(state:u64) -> (u64) effects() entry(entry)\nblock entry(state:u64)\n  z:u64 = const() {"value":0}\n';prev='z'
for k in range(13):
 s+=f'  mask{k}:u64 = const() {{"value":{1<<(47+k)}}}\n  bit{k}:u64 = const() {{"value":{1<<k}}}\n  v{k}:u64 = bit.and(state,mask{k})\n  ok{k}:bool = compare.ne(v{k},z)\n  t{k}:u64 = select(ok{k},bit{k},z)\n  a{k}:u64 = bit.or({prev},t{k})\n';prev=f'a{k}'
s+=f'  ret({prev})\nend\n'
CM=((1<<13)-1)<<47;VM=((1<<31)-1)<<16;MAX=(1<<60)-1;LIMIT=4096<<47;NUNIT=1<<16;UNIT=1<<47;dn=next(r['next'] for r in rows if r['mode']==8)
s+=f'''fn raw_start(tag:u64) -> (u64) effects() entry(entry)
block entry(tag:u64)
  wanted:u64 = const() {{"value":24}}
  initial:u64 = const() {{"value":1}}
  zero:u64 = const() {{"value":0}}
  hit:bool = compare.eq(tag,wanted)
  out:u64 = select(hit,initial,zero)
  ret(out)
end
fn raw_state(progress:u64,value:u64,count:u64) -> (u64) effects() entry(entry)
block entry(progress:u64,value:u64,count:u64)
  x:u64 = bit.or(progress,value)
  out:u64 = bit.or(x,count)
  ret(out)
end
fn raw_step(tag:u64,state:u64,byte:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,byte:u64)
  wanted:u64 = const() {{"value":24}}
  maxstate:u64 = const() {{"value":{MAX}}}
  maxbyte:u64 = const() {{"value":127}}
  zero:u64 = const() {{"value":0}}
  cm:u64 = const() {{"value":{CM}}}
  limit:u64 = const() {{"value":{LIMIT}}}
  count:u64 = bit.and(state,cm)
  tg:bool = compare.eq(tag,wanted)
  lo:bool = compare.gt(state,zero)
  hi:bool = compare.le(state,maxstate)
  cap:bool = compare.lt(count,limit)
  ascii:bool = compare.le(byte,maxbyte)
  a:bool = bool.and(tg,lo)
  b:bool = bool.and(hi,cap)
  c:bool = bool.and(a,b)
  ok:bool = bool.and(c,ascii)
  branch ok split(state,byte,count) deny()
block deny()
  refused:u64 = const() {{"value":0}}
  ret(refused)
block split(st:u64,ch:u64,ct:u64)
  pm:u64 = const() {{"value":65535}}
  vm:u64 = const() {{"value":{VM}}}
  unit:u64 = const() {{"value":{UNIT}}}
  dstart:u64 = const() {{"value":60000}}
  dend:u64 = const() {{"value":60010}}
  pos:u64 = bit.and(st,pm)
  val:u64 = bit.and(st,vm)
  newct:u64 = int.add.wrap(ct,unit)
  dm:bool = compare.ge(pos,dstart)
  dx:bool = compare.le(pos,dend)
  dec:bool = bool.and(dm,dx)
  branch dec decimal(pos,val,newct,ch) lookup(pos,val,newct,ch)
block lookup(pp:u64,pv:u64,pc:u64,pb:u64)
  row:u64 = call(pp) {{"function":"raw_lookup"}}
  nmask:u64 = const() {{"value":65535}}
  emask:u64 = const() {{"value":16711680}}
  mmask:u64 = const() {{"value":4278190080}}
  scale:u64 = const() {{"value":65536}}
  next:u64 = bit.and(row,nmask)
  expect:u64 = bit.and(row,emask)
  mode:u64 = bit.and(row,mmask)
  bs:u64 = int.mul.wrap(pb,scale)
  match:bool = compare.eq(bs,expect)
  space:u64 = const() {{"value":32}}
  tab:u64 = const() {{"value":9}}
  sp:bool = compare.eq(pb,space)
  tb:bool = compare.eq(pb,tab)
  hw:bool = bool.or(sp,tb)
  nm6:u64 = const() {{"value":{6<<24}}}
  nm7:u64 = const() {{"value":{7<<24}}}
  n6:bool = compare.eq(mode,nm6)
  n7:bool = compare.eq(mode,nm7)
  name:bool = bool.or(n6,n7)
  branch name namebyte(pp,pv,pc,pb,next,match,hw,n7) fixed(mode,match,hw,next,pp,pv,pc,pb)
block namebyte(np:u64,nv:u64,nc:u64,nb:u64,nn:u64,nmatch:bool,nhw:bool,noptional:bool)
  nz:u64 = const() {{"value":0}}
  bound:u64 = const() {{"value":{128<<16}}}
  first:bool = compare.eq(nv,nz)
  capok:bool = compare.le(nv,bound)
  lex:bool = call(nb,first) {{"function":"ascii_name"}}
  leading:bool = bool.and(first,nhw)
  skip:bool = bool.and(leading,noptional)
  branch capok namevalid(np,nv,nc,nn,nmatch,lex,skip,first) deny()
block namevalid(vp:u64,vv:u64,vc:u64,vn:u64,vmatch:bool,vlex:bool,vskip:bool,vfirst:bool)
  branch vskip advance(vp,vv,vc) nameclass(vp,vv,vc,vn,vmatch,vlex,vfirst)
block nameclass(cp:u64,cv:u64,cc:u64,cn:u64,cmatch:bool,clex:bool,cfirst:bool)
  branch clex nameadd(cp,cv,cc) nameclose(cv,cc,cn,cmatch,cfirst)
block nameadd(ap:u64,av:u64,ac:u64)
  maxlen:u64 = const() {{"value":{128<<16}}}
  inc:u64 = const() {{"value":{NUNIT}}}
  room:bool = compare.lt(av,maxlen)
  nv2:u64 = int.add.wrap(av,inc)
  branch room advance(ap,nv2,ac) deny()
block nameclose(xv:u64,xc:u64,xn:u64,xmatch:bool,xfirst:bool)
  zero2:u64 = const() {{"value":0}}
  nonempty:bool = bool.not(xfirst)
  ok2:bool = bool.and(nonempty,xmatch)
  branch ok2 advance(xn,zero2,xc) deny()
block fixed(fm:u64,fmatch:bool,fh:bool,fn:u64,fp:u64,fv:u64,fc:u64,fb:u64)
  z:u64 = const() {{"value":0}}
  clean:bool = compare.eq(fv,z)
  branch clean fdispatch(fm,fmatch,fh,fn,fp,fc,fb) deny()
block fdispatch(m:u64,mt:bool,hw2:bool,n:u64,p:u64,c2:u64,b2:u64)
  m1:u64 = const() {{"value":{1<<24}}}
  m2:u64 = const() {{"value":{2<<24}}}
  m3:u64 = const() {{"value":{3<<24}}}
  x1:bool = compare.eq(m,m1)
  x2:bool = compare.eq(m,m2)
  x3:bool = compare.eq(m,m3)
  branch x1 literal(mt,n,c2) rest(x2,x3,m,mt,hw2,n,p,c2,b2)
block literal(lm2:bool,ln:u64,lc:u64)
  z2:u64 = const() {{"value":0}}
  branch lm2 advance(ln,z2,lc) deny()
block rest(r2:bool,r3:bool,rm:u64,rmatch:bool,rh:bool,rn:u64,rp:u64,rc:u64,rb:u64)
  branch r2 required(rh,rn,rc) rest2(r3,rm,rmatch,rh,rn,rp,rc,rb)
block required(qh:bool,qn:u64,qc:u64)
  z3:u64 = const() {{"value":0}}
  branch qh advance(qn,z3,qc) deny()
block rest2(o3:bool,om:u64,omt:bool,oh:bool,on:u64,op:u64,oc:u64,ob:u64)
  branch o3 optional(omt,oh,on,op,oc) newline(om,oh,on,op,oc,ob)
block optional(am:bool,ah:bool,an:u64,ap2:u64,ac2:u64)
  z4:u64 = const() {{"value":0}}
  branch ah advance(ap2,z4,ac2) literal(am,an,ac2)
block newline(em:u64,eh:bool,en:u64,ep:u64,ec:u64,eb:u64)
  m4:u64 = const() {{"value":{4<<24}}}
  m5:u64 = const() {{"value":{5<<24}}}
  a4:bool = compare.eq(em,m4)
  a5:bool = compare.eq(em,m5)
  branch a4 eol(eh,en,ep,ec,eb) pending(a5,en,ec,eb)
block eol(eh2:bool,en2:u64,ep2:u64,ec2:u64,eb2:u64)
  z5:u64 = const() {{"value":0}}
  branch eh2 advance(ep2,z5,ec2) eolchar(en2,ep2,ec2,eb2)
block eolchar(gn:u64,gp:u64,gc:u64,gb:u64)
  lf:u64 = const() {{"value":10}}
  cr:u64 = const() {{"value":13}}
  z6:u64 = const() {{"value":0}}
  islf:bool = compare.eq(gb,lf)
  iscr:bool = compare.eq(gb,cr)
  branch islf advance(gn,z6,gc) crcheck(iscr,gp,gc)
block crcheck(cgood:bool,cp2:u64,cc2:u64)
  one:u64 = const() {{"value":1}}
  z7:u64 = const() {{"value":0}}
  pn:u64 = int.add.wrap(cp2,one)
  branch cgood advance(pn,z7,cc2) deny()
block pending(pgood:bool,pn2:u64,pc2:u64,pb2:u64)
  lf2:u64 = const() {{"value":10}}
  z8:u64 = const() {{"value":0}}
  lfok:bool = compare.eq(pb2,lf2)
  ok3:bool = bool.and(pgood,lfok)
  branch ok3 advance(pn2,z8,pc2) deny()
block decimal(dp:u64,dv:u64,dc:u64,db:u64)
  dfirst:u64 = const() {{"value":60000}}
  dlast:u64 = const() {{"value":60010}}
  z9:u64 = const() {{"value":0}}
  digitlo_const:u64 = const() {{"value":48}}
  digithi_const:u64 = const() {{"value":57}}
  ds:u64 = const() {{"value":32}}
  dt:u64 = const() {{"value":9}}
  firstd:bool = compare.eq(dp,dfirst)
  digitlo:bool = compare.ge(db,digitlo_const)
  digithi:bool = compare.le(db,digithi_const)
  digit:bool = bool.and(digitlo,digithi)
  sh:bool = compare.eq(db,ds)
  th:bool = compare.eq(db,dt)
  hspace:bool = bool.or(sh,th)
  empty:bool = compare.eq(dv,z9)
  firstempty:bool = bool.and(firstd,empty)
  skipd:bool = bool.and(firstempty,hspace)
  branch skipd advance(dp,dv,dc) dclass(dp,dv,dc,db,digit,hspace)
block dclass(dcp:u64,dcv:u64,dcc:u64,dcb:u64,dcd:bool,dch:bool)
  branch dcd dadd(dcp,dcv,dcc,dcb) dclose(dcp,dcv,dcc,dcb,dch)
block dadd(dap:u64,dav:u64,dac:u64,dab:u64)
  zero10:u64 = const() {{"value":0}}
  firstpos:u64 = const() {{"value":60000}}
  lastpos:u64 = const() {{"value":60010}}
  aone:u64 = const() {{"value":1}}
  ten:u64 = const() {{"value":10}}
  base:u64 = const() {{"value":48}}
  dscale:u64 = const() {{"value":65536}}
  maxfactor:u64 = const() {{"value":{VM}}}
  firsta:bool = compare.eq(dap,firstpos)
  empty2:bool = compare.eq(dav,zero10)
  firstok:bool = bool.and(firsta,empty2)
  latera:bool = compare.gt(dap,firstpos)
  nonzero:bool = compare.ne(dav,zero10)
  laterok:bool = bool.and(latera,nonzero)
  leadok:bool = bool.or(firstok,laterok)
  digitsok:bool = compare.lt(dap,lastpos)
  ordinalok:bool = bool.and(leadok,digitsok)
  digitval:u64 = int.sub.wrap(dab,base)
  scaledigit:u64 = int.mul.wrap(digitval,dscale)
  oldten:u64 = int.mul.wrap(dav,ten)
  newval:u64 = int.add.wrap(oldten,scaledigit)
  factorok:bool = compare.le(newval,maxfactor)
  finalok:bool = bool.and(ordinalok,factorok)
  newpos:u64 = int.add.wrap(dap,aone)
  branch finalok advance(newpos,newval,dac) deny()
block dclose(dxp:u64,dxv:u64,dxc:u64,dxb:u64,dxh:bool)
  firstpos2:u64 = const() {{"value":60000}}
  onepos:u64 = const() {{"value":60001}}
  zero11:u64 = const() {{"value":0}}
  decimalrow:u64 = const() {{"value":{dn}}}
  nonempty2:bool = compare.gt(dxp,firstpos2)
  nonzero2:bool = compare.ne(dxv,zero11)
  onezero:bool = compare.eq(dxp,onepos)
  leadingok:bool = bool.or(nonzero2,onezero)
  ok4:bool = bool.and(nonempty2,leadingok)
  branch ok4 deol(decimalrow,dxc,dxb,dxh) deny()
block deol(dep:u64,decnt:u64,deb:u64,deh:bool)
  erow:u64 = call(dep) {{"function":"raw_lookup"}}
  de_mask:u64 = const() {{"value":65535}}
  next2:u64 = bit.and(erow,de_mask)
  jump eol(deh,next2,dep,decnt,deb)
block advance(rp2:u64,rv2:u64,rc2:u64)
  stateout:u64 = call(rp2,rv2,rc2) {{"function":"raw_state"}}
  ret(stateout)
end
fn raw_finish(tag:u64,state:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64)
  wanted:u64 = const() {{"value":24}}
  mx:u64 = const() {{"value":{MAX}}}
  pm:u64 = const() {{"value":65535}}
  vm:u64 = const() {{"value":{VM}}}
  cm:u64 = const() {{"value":{CM}}}
  limit:u64 = const() {{"value":{LIMIT}}}
  zero:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  endpos:u64 = const() {{"value":61000}}
  goodtag:bool = compare.eq(tag,wanted)
  goodstate:bool = compare.le(state,mx)
  pos:u64 = bit.and(state,pm)
  val:u64 = bit.and(state,vm)
  count:u64 = bit.and(state,cm)
  cg:bool = compare.gt(count,zero)
  cb:bool = compare.le(count,limit)
  end:bool = compare.eq(pos,endpos)
  clear:bool = compare.eq(val,zero)
  a:bool = bool.and(goodtag,goodstate)
  b:bool = bool.and(cg,cb)
  c:bool = bool.and(end,clear)
  d:bool = bool.and(a,b)
  ok:bool = bool.and(c,d)
  result:u64 = select(ok,one,zero)
  ret(result)
end
fn raw_name_event(tag:u64,state:u64,byte:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,byte:u64)
  wanted:u64 = const() {{"value":25}}
  oldtag:u64 = const() {{"value":24}}
  zero:u64 = const() {{"value":0}}
  tgood:bool = compare.eq(tag,wanted)
  nxt:u64 = call(oldtag,state,byte) {{"function":"raw_step"}}
  sok:bool = compare.ne(nxt,zero)
  ok:bool = bool.and(tgood,sok)
  branch ok detect(state,byte) deny()
block deny()
  bad:u64 = const() {{"value":18446744073709551615}}
  ret(bad)
block detect(ds2:u64,db2:u64)
  pm:u64 = const() {{"value":65535}}
  vm:u64 = const() {{"value":{VM}}}
  begin:u64 = const() {{"value":50000}}
  last:u64 = const() {{"value":50019}}
  pos:u64 = bit.and(ds2,pm)
  val:u64 = bit.and(ds2,vm)
  lo:bool = compare.ge(pos,begin)
  hi:bool = compare.le(pos,last)
  name:bool = bool.and(lo,hi)
  branch name classify_event(ds2,db2,pos,val) nomark()
block nomark()
  no:u64 = const() {{"value":0}}
  ret(no)
block classify_event(es:u64,eb:u64,ep:u64,ev:u64)
  z:u64 = const() {{"value":0}}
  first:bool = compare.eq(ev,z)
  lex:bool = call(eb,first) {{"function":"ascii_name"}}
  start:bool = bool.and(first,lex)
  nonfirst:bool = bool.not(first)
  nonlex:bool = bool.not(lex)
  end:bool = bool.and(nonfirst,nonlex)
  event:bool = bool.or(start,end)
  branch event pack(es,ep,start) nomark()
block pack(ps:u64,pp2:u64,pstart:bool)
  base:u64 = const() {{"value":49999}}
  begin_kind:u64 = const() {{"value":256}}
  end_kind:u64 = const() {{"value":512}}
  scale:u64 = const() {{"value":65536}}
  id:u64 = int.sub.wrap(pp2,base)
  kind:u64 = select(pstart,begin_kind,end_kind)
  offset:u64 = call(ps) {{"function":"raw_offset"}}
  scaled:u64 = int.mul.wrap(offset,scale)
  head:u64 = bit.or(id,kind)
  word:u64 = bit.or(head,scaled)
  ret(word)
end
'''
(H/'variable.hepta').write_text(s);print('source bytes',len(s.encode()),'grammar rows',len(rows),'role slots',len(roles),'decimal next',dn)
