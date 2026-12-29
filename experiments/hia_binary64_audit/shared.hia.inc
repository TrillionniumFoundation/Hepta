hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Resolve this exact two-export ET_REL. All section numbers are for its fixed ABI.
fn link(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  n:usize = buffer.len(s)
  cap:usize = buffer.len(o)
  length:usize = const 912
  size:usize = const 13192
  fits:bool = compare.le(size,cap)
  exact:bool = compare.eq(n,length)
  limit:bool = bool.and(fits,exact)
  branch limit pin(s,o,w) reject()
block pin(src:readbuf,out:mutbuf,work:mutbuf)
  used:u32 = call f0(src,out,work)
  expected:u32 = const 32
  completed:bool = compare.eq(used,expected)
  off0:usize = const 0
  off1:usize = const 8
  off2:usize = const 16
  off3:usize = const 24
  a:u64 = buffer.load.u64.le(out,off0)
  b:u64 = buffer.load.u64.le(out,off1)
  c:u64 = buffer.load.u64.le(out,off2)
  d:u64 = buffer.load.u64.le(out,off3)
  first:u64 = const 9347944377403782588
  second:u64 = const 4803021320071381024
  third:u64 = const 15726998199493450076
  fourth:u64 = const 15811262842208300375
  p:bool = compare.eq(a,first)
  q:bool = compare.eq(b,second)
  r:bool = compare.eq(c,third)
  t:bool = compare.eq(d,fourth)
  left:bool = bool.and(p,q)
  right:bool = bool.and(r,t)
  same:bool = bool.and(left,right)
  ok:bool = bool.and(completed,same)
  branch ok emit(src,out) reject()
block emit(input:readbuf,dst:mutbuf)
  zero:u64 = const 0
  total:u64 = const 13192
  text:u64 = const 219
  table:u64 = const 12488
  dyn_names:u64 = const 13
  sym_names:u64 = const 22
  sh_names:u64 = const 12406
  extra_sym_and_names:u64 = const 37
  cleared:u64 = call clear(dst,zero,total)
  segments:u64 = call header(dst,table,text,extra_sym_and_names)
  lookup:u64 = call buckets(dst)
  exports:u64 = call symbols(dst)
  tags:u64 = call dynamic(dst,dyn_names)
  strings:u64 = call names(dst,sh_names)
  rows:u64 = call sections(dst,table,text,dyn_names,sym_names,sh_names)
  fixed:u64 = call adjust(dst)
  old_text:usize = const 64
  code:usize = const 4096
  width:usize = const 219
  _ = buffer.copy_range(dst,input,code,old_text,width)
  old_names:usize = const 384
  dynamic_names:usize = const 592
  count:usize = const 13
  _ = buffer.copy_range(dst,input,dynamic_names,old_names,count)
  old_mul:usize = const 391
  old_add:usize = const 385
  new_mul:usize = const 12394
  new_add:usize = const 12400
  word:usize = const 6
  _ = buffer.copy_range(dst,input,new_mul,old_mul,word)
  _ = buffer.copy_range(dst,input,new_add,old_add,word)
  answer:u32 = const 13192
  ret(answer)
block reject()
  err:u32 = const 4294967295
  ret(err)
end
# SysV chained bucket and GNU lookup for add64 and mul64.
fn buckets(o:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(*)
  a:usize = const 456
  b:usize = const 464
  c:usize = const 472
  d:usize = const 480
  e:usize = const 488
  f:usize = const 496
  g:usize = const 504
  h:usize = const 512
  counts:u64 = const 12884901889
  first:u64 = const 1
  next:u64 = const 2
  header_low:u64 = const 4294967298
  header_high:u64 = const 25769803777
  bits:u64 = const 2377901153007435776
  indices:u64 = const 8589934593
  hashes:u64 = const 1149941815463563129
  _ = buffer.store.u64.le(o,a,counts)
  _ = buffer.store.u64.le(o,b,first)
  _ = buffer.store.u64.le(o,c,next)
  _ = buffer.store.u64.le(o,d,header_low)
  _ = buffer.store.u64.le(o,e,header_high)
  _ = buffer.store.u64.le(o,f,bits)
  _ = buffer.store.u64.le(o,g,indices)
  _ = buffer.store.u64.le(o,h,hashes)
  ret(first)
end
fn sym(o:mutbuf,p:usize,info:u64,addr:u64,size:u64) -> (u64) effects(read,write,trap) entry(start)
block start(*)
  step:usize = const 8
  q:usize = int.add.wrap(p,step)
  r:usize = int.add.wrap(q,step)
  _ = buffer.store.u64.le(o,p,info)
  _ = buffer.store.u64.le(o,q,addr)
  _ = buffer.store.u64.le(o,r,size)
  ret(addr)
end
fn symbols(o:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(*)
  zero:u64 = const 0
  length:u64 = const 91
  add:u64 = const 4096
  mul:u64 = const 4224
  tag:u64 = const 12064
  a:usize = const 544
  b:usize = const 568
  c:usize = const 12312
  d:usize = const 12336
  e:usize = const 12360
  da:u64 = const 1407452192964609
  dm:u64 = const 1407452192964615
  dyn:u64 = const 1970329131941889
  sm:u64 = const 1407452192964618
  sa:u64 = const 1407452192964624
  t1:u64 = call sym(o,a,da,add,length)
  t2:u64 = call sym(o,b,dm,mul,length)
  t3:u64 = call sym(o,c,dyn,tag,zero)
  t4:u64 = call sym(o,d,sm,mul,length)
  t5:u64 = call sym(o,e,sa,add,length)
  symstr:usize = const 12384
  tail:usize = const 12392
  label:u64 = const 5281949742736367360
  last:u8 = const 67
  _ = buffer.store.u64.le(o,symstr,label)
  _ = buffer.store(o,tail,last)
  ret(zero)
end
# Two function symbols instead of one and 64-byte text alignment.
fn adjust(o:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(*)
  dyn_strtab:usize = const 12104
  sysv_size:usize = const 12584
  gnu_size:usize = const 12648
  dynsym_size:usize = const 12712
  dynstr_addr:usize = const 12760
  dynstr_offset:usize = const 12768
  text_align:usize = const 12856
  symtab_size:usize = const 13032
  strtab_offset:usize = const 13088
  str:u64 = const 592
  sysv:u64 = const 24
  gnu:u64 = const 40
  dynsym:u64 = const 72
  align:u64 = const 64
  symtab:u64 = const 96
  static_str:u64 = const 12384
  _ = buffer.store.u64.le(o,dyn_strtab,str)
  _ = buffer.store.u64.le(o,sysv_size,sysv)
  _ = buffer.store.u64.le(o,gnu_size,gnu)
  _ = buffer.store.u64.le(o,dynsym_size,dynsym)
  _ = buffer.store.u64.le(o,dynstr_addr,str)
  _ = buffer.store.u64.le(o,dynstr_offset,str)
  _ = buffer.store.u64.le(o,text_align,align)
  _ = buffer.store.u64.le(o,symtab_size,symtab)
  _ = buffer.store.u64.le(o,strtab_offset,static_str)
  ret(str)
end
