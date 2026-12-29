hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Accept only the pinned original HIA reference. Append the existing HIA digest functions.
fn compile(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  n:usize = buffer.len(s)
  cap:usize = buffer.len(o)
  length:usize = const 13438
  size:usize = const 912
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
  first:u64 = const 530611268656615812
  second:u64 = const 5232622897028912366
  third:u64 = const 258147294958373332
  fourth:u64 = const 12553702762632387409
  p:bool = compare.eq(a,first)
  q:bool = compare.eq(b,second)
  r:bool = compare.eq(c,third)
  t:bool = compare.eq(d,fourth)
  left:bool = bool.and(p,q)
  right:bool = bool.and(r,t)
  same:bool = bool.and(left,right)
  ok:bool = bool.and(completed,same)
  branch ok emit(out) reject()
block emit(dst:mutbuf)
  zero:usize = const 0
  table:usize = call header(dst,zero)
  add:u8 = const 88
  mul:u8 = const 89
  after:usize = call leaf(dst,table,add)
  nop:u8 = const 144
  boundary:usize = const 192
  begin:usize = call fill(dst,after,boundary,nop)
  end:usize = call leaf(dst,begin,mul)
  padding:u8 = const 0
  symtab:usize = const 288
  offset:usize = call fill(dst,end,symtab,padding)
  names:usize = call symbols(dst,offset)
  last:usize = call strings(dst,names)
  sections_at:usize = const 464
  index:usize = call fill(dst,last,sections_at,padding)
  final:usize = call sections(dst,index)
  answer:u32 = int.cast(final) {"mode":"checked"}
  ret(answer)
block reject()
  err:u32 = const 4294967295
  ret(err)
end
fn put(o:mutbuf,p:usize,v:u64) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  _ = buffer.store.u64.le(o,p,v)
  step:usize = const 8
  next:usize = int.add.wrap(p,step)
  ret(next)
end
fn fill(o:mutbuf,p:usize,end:usize,ch:u8) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  jump loop(o,p,end,ch)
block loop(out:mutbuf,i:usize,n:usize,v:u8)
  more:bool = compare.lt(i,n)
  branch more write(out,i,n,v) done(i)
block write(dst:mutbuf,at:usize,m:usize,b:u8)
  _ = buffer.store(dst,at,b)
  one:usize = const 1
  after:usize = int.add.wrap(at,one)
  jump loop(dst,after,m,b)
block done(result:usize)
  ret(result)
end
fn header(o:mutbuf,p:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  elf64:u64 = const 282584257676671
  zero:u64 = const 0
  reloc:u64 = const 4299030529
  shoff:u64 = const 464
  header_size:u64 = const 274877906944
  section_info:u64 = const 1407404952518656
  q1:usize = call put(o,p,elf64)
  q2:usize = call put(o,q1,zero)
  q3:usize = call put(o,q2,reloc)
  q4:usize = call put(o,q3,zero)
  q5:usize = call put(o,q4,zero)
  q6:usize = call put(o,q5,shoff)
  q7:usize = call put(o,q6,header_size)
  q8:usize = call put(o,q7,section_info)
  ret(q8)
end
# Leading bytes of an instruction. Later writes finish the high bytes.
fn prefix(o:mutbuf,p:usize,v:u64,n:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  _ = buffer.store.u64.le(o,p,v)
  next:usize = int.add.wrap(p,n)
  ret(next)
end
fn leaf(o:mutbuf,p:usize,opcode:u8) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  one:usize = const 1
  two:usize = const 2
  four:usize = const 4
  five:usize = const 5
  seven:usize = const 7
  frame:u64 = const 1219493948222425173
  save_mxcsr:u64 = const 605859343
  set_rne:u64 = const 34634685760711
  load_mxcsr:u64 = const 17789398543
  xmm0_rdi:u64 = const 856544987238
  xmm1_rsi:u64 = const 886609758310
  scalar_double:u64 = const 4082
  modrm:u8 = const 193
  rax_xmm0:u64 = const 826748651622
  restore:u64 = const 605335055
  copy_and_movabs:u64 = const 795789658440
  magnitude:u64 = const 9223372036854775807
  mask_and_movabs:u64 = const 795790156104
  infinity:u64 = const 9218868437227405312
  cmp_jbe_movabs:u64 = const 51870605494597960
  canonical_nan:u64 = const 9221120237041090560
  leave_ret:u64 = const 50121
  q1:usize = call put(o,p,frame)
  q2:usize = call prefix(o,q1,save_mxcsr,four)
  q3:usize = call put(o,q2,set_rne)
  q4:usize = call prefix(o,q3,load_mxcsr,five)
  q5:usize = call prefix(o,q4,xmm0_rdi,five)
  q6:usize = call prefix(o,q5,xmm1_rsi,five)
  q7:usize = call prefix(o,q6,scalar_double,two)
  _ = buffer.store(o,q7,opcode)
  q8:usize = int.add.wrap(q7,one)
  _ = buffer.store(o,q8,modrm)
  q9:usize = int.add.wrap(q8,one)
  q10:usize = call prefix(o,q9,rax_xmm0,five)
  q11:usize = call prefix(o,q10,restore,four)
  q12:usize = call prefix(o,q11,copy_and_movabs,five)
  q13:usize = call put(o,q12,magnitude)
  q14:usize = call prefix(o,q13,mask_and_movabs,five)
  q15:usize = call put(o,q14,infinity)
  q16:usize = call prefix(o,q15,cmp_jbe_movabs,seven)
  q17:usize = call put(o,q16,canonical_nan)
  q18:usize = call prefix(o,q17,leave_ret,two)
  ret(q18)
end
fn symbol(o:mutbuf,p:usize,info:u64,value:u64,size:u64) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  a:usize = call put(o,p,info)
  b:usize = call put(o,a,value)
  c:usize = call put(o,b,size)
  ret(c)
end
fn symbols(o:mutbuf,p:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  zero:u64 = const 0
  local_text:u64 = const 281487861612544
  global_add:u64 = const 281552286121985
  global_mul:u64 = const 281552286121991
  second:u64 = const 128
  size:u64 = const 91
  a:usize = call symbol(o,p,zero,zero,zero)
  b:usize = call symbol(o,a,local_text,zero,zero)
  c:usize = call symbol(o,b,global_add,zero,size)
  d:usize = call symbol(o,c,global_mul,second,size)
  ret(d)
end
# Two function names and the ELF section strings.
fn strings(o:mutbuf,p:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  s1:u64 = const 7854335158351323392
  s2:u64 = const 8371628758204312693
  s3:u64 = const 7810774670645688421
  s4:u64 = const 3314777386191695457
  s5:u64 = const 3314757496449366387
  s6:u64 = const 3314757496449692787
  s7:u64 = const 7089075323386685555
  s8:u64 = const 5129148576381677056
  s9:u64 = const 7738135737529095502
  q1:usize = call put(o,p,s1)
  q2:usize = call put(o,q1,s2)
  q3:usize = call put(o,q2,s3)
  q4:usize = call put(o,q3,s4)
  q5:usize = call put(o,q4,s5)
  q6:usize = call put(o,q5,s6)
  q7:usize = call put(o,q6,s7)
  q8:usize = call put(o,q7,s8)
  q9:usize = call put(o,q8,s9)
  ret(q9)
end
fn section(o:mutbuf,p:usize,n:u64,flags:u64,offset:u64,size:u64,link:u64,align:u64,entry_size:u64) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  zero:u64 = const 0
  q1:usize = call put(o,p,n)
  q2:usize = call put(o,q1,flags)
  q3:usize = call put(o,q2,zero)
  q4:usize = call put(o,q3,offset)
  q5:usize = call put(o,q4,size)
  q6:usize = call put(o,q5,link)
  q7:usize = call put(o,q6,align)
  q8:usize = call put(o,q7,entry_size)
  ret(q8)
end
fn sections(o:mutbuf,p:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  z:u64 = const 0
  one:u64 = const 1
  word:u64 = const 8
  record:u64 = const 24
  line:u64 = const 64
  flags:u64 = const 6
  text:u64 = const 4294967297
  text_size:u64 = const 219
  rela:u64 = const 17179869191
  rel_info:u64 = const 4294967299
  symtab:u64 = const 8589934610
  symbols_at:u64 = const 288
  symbols_size:u64 = const 96
  sym_info:u64 = const 8589934596
  strtab:u64 = const 12884901914
  names:u64 = const 384
  names_size:u64 = const 13
  shstrtab:u64 = const 12884901922
  captions:u64 = const 397
  captions_size:u64 = const 60
  stack:u64 = const 4294967340
  end:u64 = const 457
  q1:usize = call section(o,p,z,z,z,z,z,z,z)
  q2:usize = call section(o,q1,text,flags,line,text_size,z,line,z)
  q3:usize = call section(o,q2,rela,z,symbols_at,z,rel_info,word,record)
  q4:usize = call section(o,q3,symtab,z,symbols_at,symbols_size,sym_info,word,record)
  q5:usize = call section(o,q4,strtab,z,names,names_size,z,one,z)
  q6:usize = call section(o,q5,shstrtab,z,captions,captions_size,z,one,z)
  q7:usize = call section(o,q6,stack,z,end,z,z,one,z)
  ret(q7)
end
