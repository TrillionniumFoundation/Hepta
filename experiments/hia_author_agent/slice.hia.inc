hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Input: "slice FUNCTION VALUE" LF then one admitted HIA module.
# Bit zero is demand from the chosen definition. A higher bit j+1
# describes the dependency of return slot j in the containing function.
fn slice(source:readbuf,output:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(*)
  size:usize = buffer.len(source)
  minimum:usize = const 12
  room:bool = compare.ge(size,minimum)
  branch room command(source,output,work,size) fail()
block command(cs:readbuf,co:mutbuf,cw:mutbuf,cn:usize)
  start:usize = const 0
  prefix:u64 = buffer.load.u64.le(cs,start)
  mask:u64 = const 281474976710655
  tag:u64 = bit.and(prefix,mask)
  mark:u64 = const 35619831639155
  matched:bool = compare.eq(tag,mark)
  first:usize = const 6
  blank:u8 = const 32
  lf:u8 = const 10
  unit:usize = const 1
  fnend:usize = call scan_name(cs,first,blank)
  a:usize = int.add.wrap(fnend,unit)
  b:usize = call scan_name(cs,a,lf)
  base:usize = int.add.wrap(b,unit)
  valid1:bool = compare.ne(fnend,start)
  valid2:bool = compare.ne(b,start)
  names:bool = bool.and(valid1,valid2)
  checked:u64 = call f22(cs)
  zero:u64 = const 0
  ok:bool = compare.eq(checked,zero)
  preflight:bool = bool.and(matched,ok)
  valid:bool = bool.and(names,preflight)
  branch valid parse(cs,co,cw,cn,base,a,b) fail()
block parse(ps:readbuf,po:mutbuf,pw:mutbuf,pn:usize,pb:usize,pa:usize,pe:usize)
  low:usize = const 65536
  high:usize = const 65544
  ptr:usize = const 65552
  doc:usize = const 65560
  area:u64 = const 65568
  file:u64 = const 0
  from:u64 = int.cast(pb) {"mode":"wrap"}
  stop:u64 = int.cast(pn) {"mode":"wrap"}
  _ = buffer.store.u64.le(pw,low,from)
  _ = buffer.store.u64.le(pw,high,stop)
  _ = buffer.store.u64.le(pw,ptr,area)
  _ = buffer.store.u64.le(pw,doc,file)
  # f7 records JSON callee references only in position mode.
  positionFlag:usize = const 136
  enable:u64 = const 1
  _ = buffer.store.u64.le(pw,positionFlag,enable)
  status:u32 = call f0(ps,po,pw)
  success:u32 = const 0
  parsed:bool = compare.eq(status,success)
  limit:usize = call at(pw,ptr)
  branch parsed bind(ps,po,pw,pb,pa,pe,limit) fail()
block bind(bs:readbuf,bo:mutbuf,bw:mutbuf,bb:usize,ba:usize,be:usize,bn:usize)
  empty:u8 = const 0
  _ = buffer.fill(bo,empty)
  yes:bool = const true
  no:bool = const false
  labels:bool = call link(bs,bo,bw,bn,yes)
  values:bool = call link(bs,bo,bw,bn,no)
  linked:bool = bool.and(labels,values)
  branch linked select_value(bs,bo,bw,bb,ba,be,bn) fail()
block select_value(ss:readbuf,so:mutbuf,sw:mutbuf,sb:usize,sa:usize,se:usize,sn:usize)
  root:usize = call find_root(ss,sw,sn,sa,se)
  missing:usize = const 0
  present:bool = compare.ne(root,missing)
  branch present prepare(so,sw,sn,root,sb) fail()
block prepare(o:mutbuf,w:mutbuf,n:usize,i:usize,origin:usize)
  blankByte:u8 = const 0
  _ = buffer.fill(o,blankByte)
  one:u64 = const 1
  _ = buffer.store.u64.le(o,i,one)
  rounds:usize = const 65536
  jump solve(o,w,n,origin,rounds)
block solve(to:mutbuf,tw:mutbuf,tn:usize,tb:usize,left:usize)
  changed:bool = call sweep(to,tw,tn)
  branch changed again(to,tw,tn,tb,left) emit(to,tw,tn,tb)
block again(go:mutbuf,gw:mutbuf,gn:usize,gb:usize,remaining:usize)
  step:usize = const 1
  next:usize = int.sub.wrap(remaining,step)
  available:bool = compare.gt(remaining,step)
  branch available solve(go,gw,gn,gb,next) fail()
block emit(eo:mutbuf,ew:mutbuf,en:usize,eb:usize)
  result:u32 = call report(eo,ew,en,eb)
  ret(result)
block fail()
  error:u32 = const 4294967295
  ret(error)
end

# In addition to typed values retain function and block declarations
# (paths 3 and 4) and callee/edge references (20 through 23).
fn f21(w:mutbuf,kind:u64,path:u64,item:u64,start:u64,stop:u64,v1:u64,v2:u64,flags:u64) -> (u64) effects(read,write,trap) entry(begin)
block begin(*)
  three:u64 = const 3
  four:u64 = const 4
  twenty:u64 = const 20
  last:u64 = const 23
  seven:u64 = const 7
  zero:u64 = const 0
  fn:bool = compare.eq(path,three)
  block:bool = compare.eq(path,four)
  ref:bool = compare.ge(path,twenty)
  bound:bool = compare.le(path,last)
  symbol:bool = bool.and(ref,bound)
  decl:bool = bool.or(fn,block)
  special:bool = bool.or(decl,symbol)
  fstart:usize = const 160
  fend:usize = const 168
  bstart:usize = const 176
  bend:usize = const 184
  left:usize = select(fn,fstart,bstart)
  right:usize = select(fn,fend,bend)
  lo:u64 = buffer.load.u64.le(w,left)
  hi:u64 = buffer.load.u64.le(w,right)
  a:u64 = select(decl,lo,start)
  b:u64 = select(decl,hi,stop)
  k:u64 = select(special,seven,kind)
  index:u64 = select(special,zero,item)
  result:u64 = call pack_row(w,k,path,index,a,b,v1,v2,flags)
  ret(result)
end

fn role(word:u64) -> (u64) effects(trap) entry(get)
block get(*)
  shift:u64 = const 30
  mask:u64 = const 31
  bits:u64 = int.shr.checked(word,shift)
  id:u64 = bit.and(bits,mask)
  ret(id)
end

fn item(word:u64) -> (u64) effects(trap) entry(get)
block get(*)
  shift:u64 = const 35
  mask:u64 = const 255
  bits:u64 = int.shr.checked(word,shift)
  idx:u64 = bit.and(bits,mask)
  ret(idx)
end

# Record i lives at 65568+16*i. Its bit mask lives at 8+8*i.
fn address(position:usize) -> (usize) effects(trap) entry(get)
block get(*)
  offset:usize = const 65552
  delta:usize = int.sub.wrap(position,offset)
  one:usize = const 1
  result:usize = int.shr.checked(delta,one)
  ret(result)
end

fn pointer(word:u64) -> (usize) effects(trap) entry(get)
block get(*)
  shift:u64 = const 43
  bits:u64 = int.shr.checked(word,shift)
  index:usize = int.cast(bits) {"mode":"wrap"}
  ret(index)
end

fn next_slot(reference:usize,index:u64) -> (usize) effects() entry(get)
block get(*)
  base:usize = const 8
  id:usize = int.cast(index) {"mode":"wrap"}
  delta:usize = int.mul.wrap(id,base)
  offset:usize = int.add.wrap(delta,base)
  result:usize = int.add.wrap(reference,offset)
  ret(result)
end

# Function names use key 1. Block labels use (function << 8) | 2.
# SSA values use (function << 8). This keeps the three namespaces apart.
fn scope(context:u64,path:u64) -> (u64) effects() entry(get)
block get(*)
  mask:u64 = const 65280
  fn:u64 = bit.and(context,mask)
  three:u64 = const 3
  four:u64 = const 4
  twenty:u64 = const 20
  lower:u64 = const 21
  upper:u64 = const 23
  label:bool = compare.eq(path,four)
  edge1:bool = compare.ge(path,lower)
  edge2:bool = compare.le(path,upper)
  edge:bool = bool.and(edge1,edge2)
  block:bool = bool.or(label,edge)
  define:bool = compare.eq(path,three)
  reference:bool = compare.eq(path,twenty)
  function:bool = bool.or(define,reference)
  one:u64 = const 1
  two:u64 = const 2
  blk:u64 = bit.or(fn,two)
  local:u64 = select(block,blk,fn)
  key:u64 = select(function,one,local)
  ret(key)
end

# Store the source span, 16-bit namespace and 16-bit row number.
# Bind only admitted input. Entry parameters repeat a prior header.
fn resolve(src:readbuf,t:mutbuf,word:u64,context:u64,position:usize) -> (usize) effects(read,write,trap) entry(begin)
block begin(*)
  path:u64 = call role(word)
  key:u64 = call scope(context,path)
  a:usize = call left(word)
  b:usize = call right(word)
  slot:usize = call bucket(src,a,b,key)
  id:usize = call address(position)
  thirteen:u64 = const 13
  def:bool = compare.le(path,thirteen)
  jump search(src,t,key,a,b,slot,id,def,word)
block search(s:readbuf,m:mutbuf,k:u64,lo:usize,hi:usize,i:usize,own:usize,insert:bool,token:u64)
  entry:u64 = buffer.load.u64.le(m,i)
  zero:u64 = const 0
  empty:bool = compare.eq(entry,zero)
  branch empty vacant(m,k,i,own,insert,token) occupied(s,m,k,lo,hi,i,own,insert,token,entry)
block occupied(os:readbuf,om:mutbuf,ok:u64,oa:usize,ob:usize,oi:usize,od:usize,odef:bool,ot:u64,stored:u64)
  shift:u64 = const 30
  mask:u64 = const 65535
  bits:u64 = int.shr.checked(stored,shift)
  sig:u64 = bit.and(bits,mask)
  first:usize = call left(stored)
  last:usize = call right(stored)
  sameScope:bool = compare.eq(sig,ok)
  sameName:bool = call loan_equal(os,oa,ob,first,last)
  same:bool = bool.and(sameScope,sameName)
  step:usize = const 8
  after:usize = int.add.wrap(oi,step)
  limit:usize = const 1048575
  next:usize = bit.and(after,limit)
  branch same hit(stored) search(os,om,ok,oa,ob,next,od,odef,ot)
block hit(found:u64)
  high:u64 = const 46
  index:u64 = int.shr.checked(found,high)
  width:u64 = const 3
  off:u64 = int.shl.checked(index,width)
  known:usize = int.cast(off) {"mode":"wrap"}
  ret(known)
block vacant(vm:mutbuf,vk:u64,vi:usize,vp:usize,allowed:bool,vt:u64)
  branch allowed save(vm,vk,vi,vp,vt) fail()
block save(sm:mutbuf,sk:u64,si:usize,sp:usize,st:u64)
  spanMask:u64 = const 1073741823
  span:u64 = bit.and(st,spanMask)
  t30:u64 = const 30
  t43:u64 = const 43
  label:u64 = int.shl.checked(sk,t30)
  pointer:u64 = int.cast(sp) {"mode":"wrap"}
  encoded:u64 = int.shl.checked(pointer,t43)
  head:u64 = bit.or(span,label)
  record:u64 = bit.or(head,encoded)
  _ = buffer.store.u64.le(sm,si,record)
  ret(sp)
block fail()
  missing:usize = const 0
  ret(missing)
end

# Register all CFG/call labels first, then resolve the value and
# reference positions. The second word retains line and a direct
# pointer to the transfer's destination formal or enclosing function.
fn link(src:readbuf,table:mutbuf,w:mutbuf,end:usize,labels:bool) -> (bool) effects(read,write,trap) entry(begin)
block begin(*)
  first:usize = const 65568
  zero:usize = const 0
  jump next(src,table,w,first,end,labels,zero,zero)
block next(s:readbuf,t:mutbuf,m:mutbuf,i:usize,n:usize,islabel:bool,fn:usize,target:usize)
  done:bool = compare.eq(i,n)
  branch done finish() read(s,t,m,i,n,islabel,fn,target)
block read(rs:readbuf,rt:mutbuf,rm:mutbuf,ri:usize,rn:usize,pass:bool,rf:usize,rb:usize)
  word:u64 = buffer.load.u64.le(rm,ri)
  path:u64 = call role(word)
  four:u64 = const 4
  decl:bool = compare.le(path,four)
  visit:bool = compare.eq(pass,decl)
  three:u64 = const 3
  function:bool = compare.eq(path,three)
  addr:usize = call address(ri)
  current:usize = select(function,addr,rf)
  stride:usize = const 16
  after:usize = int.add.wrap(ri,stride)
  branch visit record(rs,rt,rm,ri,rn,pass,current,rb,word,path,after) next(rs,rt,rm,after,rn,pass,current,rb)
block record(qs:readbuf,qt:mutbuf,qw:mutbuf,qi:usize,qn:usize,qp:bool,qf:usize,qb:usize,raw:u64,tag:u64,following:usize)
  eight:usize = const 8
  pos:usize = int.add.wrap(qi,eight)
  context:u64 = buffer.load.u64.le(qw,pos)
  ref:usize = call resolve(qs,qt,raw,context,qi)
  none:usize = const 0
  valid:bool = compare.ne(ref,none)
  t43:u64 = const 43
  link:u64 = int.cast(ref) {"mode":"wrap"}
  bits:u64 = int.shl.checked(link,t43)
  packed:u64 = bit.or(raw,bits)
  _ = buffer.store.u64.le(qw,qi,packed)
  p13:u64 = const 13
  p15:u64 = const 15
  p21:u64 = const 21
  p23:u64 = const 23
  wide:u64 = const 63
  slot:u64 = call item(raw)
  result:bool = compare.eq(tag,p13)
  returned:bool = compare.eq(tag,p15)
  restricted:bool = bool.or(result,returned)
  tooLarge:bool = compare.ge(slot,wide)
  invalid:bool = bool.and(restricted,tooLarge)
  narrow:bool = bool.not(invalid)
  ok:bool = bool.and(valid,narrow)
  above:bool = compare.ge(tag,p21)
  below:bool = compare.le(tag,p23)
  edge:bool = bool.and(above,below)
  latest:usize = select(edge,ref,qb)
  parameter:usize = call next_slot(qb,slot)
  anchor:usize = select(returned,qf,parameter)
  index:u64 = int.cast(anchor) {"mode":"wrap"}
  top:u64 = const 18446726481523507200
  line:u64 = bit.and(context,top)
  metadata:u64 = bit.or(line,index)
  _ = buffer.store.u64.le(qw,pos,metadata)
  branch ok next(qs,qt,qw,following,qn,qp,qf,latest) fail()
block finish()
  yes:bool = const true
  ret(yes)
block fail()
  no:bool = const false
  ret(no)
end

fn find_root(src:readbuf,w:mutbuf,end:usize,a:usize,b:usize) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  origin:usize = const 65568
  no:bool = const false
  jump next(src,w,origin,end,a,b,no)
block next(s:readbuf,m:mutbuf,i:usize,n:usize,x:usize,y:usize,active:bool)
  done:bool = compare.eq(i,n)
  branch done fail() visit(s,m,i,n,x,y,active)
block visit(vs:readbuf,vm:mutbuf,vi:usize,vn:usize,vx:usize,vy:usize,state:bool)
  word:u64 = buffer.load.u64.le(vm,vi)
  tag:u64 = call role(word)
  lo:usize = call left(word)
  hi:usize = call right(word)
  first:usize = const 6
  unit:usize = const 1
  last:usize = int.sub.wrap(vx,unit)
  symbol:bool = call equal(vs,lo,hi,first,last)
  value:bool = call equal(vs,lo,hi,vx,vy)
  three:u64 = const 3
  eleven:u64 = const 11
  thirteen:u64 = const 13
  fn:bool = compare.eq(tag,three)
  local:bool = select(fn,symbol,state)
  above:bool = compare.ge(tag,eleven)
  below:bool = compare.le(tag,thirteen)
  definition:bool = bool.and(above,below)
  wanted:bool = bool.and(value,local)
  match:bool = bool.and(wanted,definition)
  target:usize = call pointer(word)
  step:usize = const 16
  advance:usize = int.add.wrap(vi,step)
  branch match found(target) next(vs,vm,advance,vn,vx,vy,local)
block found(index:usize)
  ret(index)
block fail()
  zero:usize = const 0
  ret(zero)
end

# Join one monotone demand. A use records its own evidence as well
# as the demand at the primary definition.
fn demand(o:mutbuf,slot:usize,mask:u64) -> (bool) effects(read,write,trap) entry(begin)
block begin(*)
  prior:u64 = buffer.load.u64.le(o,slot)
  updated:u64 = bit.or(prior,mask)
  changed:bool = compare.ne(updated,prior)
  _ = buffer.store.u64.le(o,slot,updated)
  ret(changed)
end

fn transfer(o:mutbuf,i:usize,word:u64,mask:u64) -> (bool) effects(read,write,trap) entry(begin)
block begin(*)
  target:usize = call pointer(word)
  source:usize = call address(i)
  used:bool = call demand(o,source,mask)
  marked:bool = call demand(o,target,mask)
  changed:bool = bool.or(used,marked)
  ret(changed)
end

fn return_bit(word:u64) -> (u64) effects(trap) entry(begin)
block begin(*)
  slot:u64 = call item(word)
  one:u64 = const 1
  shift:u64 = int.add.wrap(slot,one)
  bit:u64 = int.shl.checked(one,shift)
  ret(bit)
end

# Reverse sweeps propagate straight-line dependencies in one pass.
# Repetition handles back edges and recursive function summaries.
fn sweep(out:mutbuf,w:mutbuf,end:usize) -> (bool) effects(read,write,trap) entry(begin)
block begin(*)
  no:bool = const false
  jump previous(out,w,end,end,no)
block previous(o:mutbuf,m:mutbuf,k:usize,n:usize,changed:bool)
  first:usize = const 65568
  done:bool = compare.eq(k,first)
  stride:usize = const 16
  before:usize = int.sub.wrap(k,stride)
  branch done finish(changed) step(o,m,before,n,changed)
block step(so:mutbuf,sw:mutbuf,i:usize,sn:usize,dirty:bool)
  raw:u64 = buffer.load.u64.le(sw,i)
  tag:u64 = call role(raw)
  p13:u64 = const 13
  result:bool = compare.eq(tag,p13)
  branch result instruction(so,sw,i,sn,dirty,raw) check(so,sw,i,sn,dirty,raw,tag)
block check(co:mutbuf,cw:mutbuf,ci:usize,cn:usize,cd:bool,ct:u64,cp:u64)
  lower:u64 = const 15
  upper:u64 = const 18
  above:bool = compare.ge(cp,lower)
  below:bool = compare.le(cp,upper)
  edge:bool = bool.and(above,below)
  branch edge route(co,cw,ci,cn,cd,ct,cp) previous(co,cw,ci,cn,cd)
block route(ro:mutbuf,rw:mutbuf,ri:usize,rn:usize,rd:bool,rt:u64,rp:u64)
  eight:usize = const 8
  second:usize = int.add.wrap(ri,eight)
  metadata:u64 = buffer.load.u64.le(rw,second)
  link:usize = call left(metadata)
  pending:u64 = buffer.load.u64.le(ro,link)
  fifteen:u64 = const 15
  returned:bool = compare.eq(rp,fifteen)
  branch returned single(ro,rw,ri,rn,rd,rt,pending) apply(ro,rw,ri,rn,rd,rt,pending)
block single(to:mutbuf,tw:mutbuf,ti:usize,tn:usize,td:bool,tt:u64,set:u64)
  bit:u64 = call return_bit(tt)
  wanted:u64 = bit.and(set,bit)
  jump apply(to,tw,ti,tn,td,tt,wanted)
block apply(ao:mutbuf,aw:mutbuf,ai:usize,an:usize,ad:bool,at:u64,am:u64)
  updates:bool = call transfer(ao,ai,at,am)
  altered:bool = bool.or(ad,updates)
  jump previous(ao,aw,ai,an,altered)
block instruction(io:mutbuf,iw:mutbuf,ip:usize,in:usize,id:bool,it:u64)
  pos:usize = call address(ip)
  mask:u64 = buffer.load.u64.le(io,pos)
  zero:u64 = const 0
  live:bool = compare.ne(mask,zero)
  branch live select_args(io,iw,ip,in,id,it,mask) previous(io,iw,ip,in,id)
block select_args(vo:mutbuf,vw:mutbuf,vi:usize,vn:usize,vd:bool,vt:u64,vm:u64)
  update:bool = call operands(vo,vw,vi,vn,vt,vm)
  now:bool = bool.or(vd,update)
  jump previous(vo,vw,vi,vn,now)
block finish(answer:bool)
  ret(answer)
end

fn line(w:mutbuf,index:usize) -> (u64) effects(read,trap) entry(get)
block get(*)
  eight:usize = const 8
  pos:usize = int.add.wrap(index,eight)
  metadata:u64 = buffer.load.u64.le(w,pos)
  shift:u64 = const 44
  result:u64 = int.shr.checked(metadata,shift)
  ret(result)
end

# The source spelling of a call places the callee before the arguments
# or in trailing attributes. Collect the whole line before choosing.
fn operands(out:mutbuf,work:mutbuf,position:usize,end:usize,result:u64,demanded:u64) -> (bool) effects(read,write,trap) entry(begin)
block begin(*)
  row:u64 = call line(work,position)
  stride:usize = const 16
  start:usize = int.add.wrap(position,stride)
  zero:usize = const 0
  bit:u64 = call return_bit(result)
  jump scan(out,work,start,start,end,row,bit,demanded,zero)
block scan(o:mutbuf,w:mutbuf,i:usize,first:usize,n:usize,num:u64,slot:u64,mask:u64,ref:usize)
  final:bool = compare.eq(i,n)
  branch final process(o,w,first,i,slot,mask,ref) more(o,w,i,first,n,num,slot,mask,ref)
block more(mo:mutbuf,mw:mutbuf,mi:usize,mf:usize,mn:usize,mnum:u64,ms:u64,mm:u64,mr:usize)
  here:u64 = call line(mw,mi)
  same:bool = compare.eq(here,mnum)
  branch same inspect(mo,mw,mi,mf,mn,mnum,ms,mm,mr) process(mo,mw,mf,mi,ms,mm,mr)
block inspect(io:mutbuf,iw:mutbuf,ii:usize,ifirst:usize,in:usize,inum:u64,is:u64,im:u64,ir:usize)
  token:u64 = buffer.load.u64.le(iw,ii)
  tag:u64 = call role(token)
  twenty:u64 = const 20
  callsite:bool = compare.eq(tag,twenty)
  current:usize = select(callsite,ii,ir)
  width:usize = const 16
  next:usize = int.add.wrap(ii,width)
  jump scan(io,iw,next,ifirst,in,inum,is,im,current)
block process(po:mutbuf,pw:mutbuf,pf:usize,pe:usize,ps:u64,pm:u64,pr:usize)
  none:usize = const 0
  ordinary:bool = compare.eq(pr,none)
  no:bool = const false
  branch ordinary walk(po,pw,pf,pe,ps,pm,none,no) invoke(po,pw,pf,pe,ps,pm,pr)
block invoke(vo:mutbuf,vw:mutbuf,vf:usize,ve:usize,vs:u64,vm:u64,vr:usize)
  label:u64 = buffer.load.u64.le(vw,vr)
  callee:usize = call pointer(label)
  marker:usize = call address(vr)
  needReturn:bool = call demand(vo,callee,vs)
  needCall:bool = call demand(vo,marker,vm)
  update:bool = bool.or(needReturn,needCall)
  jump walk(vo,vw,vf,ve,vs,vm,callee,update)
block walk(ao:mutbuf,aw:mutbuf,ai:usize,ae:usize,as:u64,am:u64,af:usize,ad:bool)
  done:bool = compare.eq(ai,ae)
  branch done finish(ad) check(ao,aw,ai,ae,as,am,af,ad)
block check(co:mutbuf,cw:mutbuf,ci:usize,ce:usize,cs:u64,cm:u64,cf:usize,cd:bool)
  word:u64 = buffer.load.u64.le(cw,ci)
  kind:u64 = call role(word)
  fourteen:u64 = const 14
  arg:bool = compare.eq(kind,fourteen)
  step:usize = const 16
  after:usize = int.add.wrap(ci,step)
  branch arg test(co,cw,ci,ce,cs,cm,cf,cd,word,after) walk(co,cw,after,ce,cs,cm,cf,cd)
block test(to:mutbuf,tw:mutbuf,ti:usize,te:usize,ts:u64,tm:u64,tf:usize,td:bool,tt:u64,ta:usize)
  missing:usize = const 0
  basic:bool = compare.eq(tf,missing)
  branch basic apply(to,tw,ti,te,ts,tm,tf,td,tt,ta) formal(to,tw,ti,te,ts,tm,tf,td,tt,ta)
block formal(fo:mutbuf,fw:mutbuf,fi:usize,fe:usize,fs:u64,fm:u64,ff:usize,fd:bool,ft:u64,fa:usize)
  idx:u64 = call item(ft)
  header:usize = call next_slot(ff,idx)
  active:u64 = buffer.load.u64.le(fo,header)
  matching:u64 = bit.and(active,fs)
  empty:u64 = const 0
  needed:bool = compare.ne(matching,empty)
  branch needed apply(fo,fw,fi,fe,fs,fm,ff,fd,ft,fa) walk(fo,fw,fa,fe,fs,fm,ff,fd)
block apply(bo:mutbuf,bw:mutbuf,bi:usize,be:usize,bs:u64,bm:u64,bf:usize,bd:bool,bt:u64,ba:usize)
  marked:bool = call transfer(bo,bi,bt,bm)
  dirty:bool = bool.or(bd,marked)
  jump walk(bo,bw,ba,be,bs,bm,bf,dirty)
block finish(changed:bool)
  ret(changed)
end

# Report two equally sized arrays, one demand mask and one exact
# typed-index position descriptor per retained symbol or reference.
fn report(o:mutbuf,w:mutbuf,end:usize,base:usize) -> (u32) effects(read,write,trap) entry(begin)
block begin(*)
  zero:usize = const 0
  magic:u64 = const 734442209331464520
  _ = buffer.store.u64.le(o,zero,magic)
  pos:usize = call address(end)
  first:usize = const 65568
  offset:u64 = int.cast(base) {"mode":"wrap"}
  jump next(o,w,first,end,pos,offset)
block next(v:mutbuf,m:mutbuf,i:usize,n:usize,p:usize,b:u64)
  done:bool = compare.eq(i,n)
  branch done finish(p) copy(v,m,i,n,p,b)
block copy(co:mutbuf,cw:mutbuf,ci:usize,cn:usize,cp:usize,cb:u64)
  word:u64 = buffer.load.u64.le(cw,ci)
  low:u64 = const 8796093022207
  raw:u64 = bit.and(word,low)
  token:u64 = int.sub.wrap(raw,cb)
  shift:u64 = const 46
  top:u64 = int.shr.checked(word,shift)
  bits:u64 = const 43
  link:u64 = int.shl.checked(top,bits)
  record:u64 = bit.or(token,link)
  _ = buffer.store.u64.le(co,cp,record)
  eight:usize = const 8
  sixteen:usize = const 16
  later:usize = int.add.wrap(cp,eight)
  advance:usize = int.add.wrap(ci,sixteen)
  jump next(co,cw,advance,cn,later,cb)
block finish(total:usize)
  result:u32 = int.cast(total) {"mode":"wrap"}
  ret(result)
end
