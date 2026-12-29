717 748 326
  product:bool = bool.and(a,b)
  prefix_head:u64 = const() {"value":8386109803858062437}
  prefix_tail:u64 = const() {"value":749132874907607649}
  starts:bool = compare.eq(left,prefix_head)
  ends:bool = compare.eq(right,prefix_tail)
  inspect_core:bool = bool.and(starts,ends)
  selected:bool = bool.or(product,inspect_core)2133 2172 284
  tag:u8 = buffer.load(s7,start)
  letter:u8 = const() {"value":101}
  want:bool = compare.eq(tag,letter)
  check_mode:u32 = const() {"value":2}
  emit_mode:u32 = const() {"value":1}
  operation:u32 = select(want,check_mode,emit_mode)
  status:u32 = call(source,image,arena,operation)3055 3084 38
(s:readbuf,o:mutbuf,w:mutbuf,mode:u32)3149 3178 38
(s:readbuf,o:mutbuf,w:mutbuf,mode:u32)3281 3298 22
emit(s,o,scratch,mode)3322 3358 46
emit(s1:readbuf,o1:mutbuf,b1:buffer,mode1:u32)3524 3542 24
call(s1,o1,policy,mode1)3755 3784 38
(s:readbuf,o:mutbuf,w:mutbuf,mode:u32)3849 3878 38
(s:readbuf,o:mutbuf,w:mutbuf,mode:u32)4175 4194 24
allocate(o,w,count,mode)4215 4253 48
allocate(o1:mutbuf,w1:mutbuf,n1:usize,mode1:u32)4394 4418 30
expand(o1,w1,n1,request,mode1)4442 4488 56
expand(o2:mutbuf,w2:mutbuf,n2:usize,b2:buffer,mode2:u32)5281 5298 23
exact(o2,w2,size,mode2)5320 5355 45
exact(o3:mutbuf,w3:mutbuf,n3:usize,mode3:u32)5417 5437 26
check(o3,w3,n3,core,mode3)5458 5503 55
check(o4:mutbuf,w4:mutbuf,n4:usize,b4:buffer,mode4:u32)5710 5728 24
call(source,o4,w4,mode4)11712 11746 85
  standard:bool = const() {"value":false}
  status:u32 = call(s3,state,json,standard)15882 15909 73
  ordinary:u32 = const() {"value":0}
  json:u32 = call(s4,o4,w4,ordinary)23304 23337 79
  ordinary:u32 = const() {"value":0}
  status:u32 = call(source,o5,w5,ordinary)25557 25586 38
(s:readbuf,o:mutbuf,w:mutbuf,mode:u32)25651 25680 38
(s:readbuf,o:mutbuf,w:mutbuf,mode:u32)25782 25800 23
arena(s,o,w,cells,mode)25821 25872 61
arena(s1:readbuf,o1:mutbuf,w1:mutbuf,cells1:buffer,mode1:u32)25985 26011 32
run(s1,o1,w1,cells1,nodes,mode1)26237 26300 73
run(s3:readbuf,o3:mutbuf,w3:mutbuf,cells3:buffer,nodes3:buffer,mode3:u32)26387 26412 31
call(s3,o3,w3,state,json,mode3)26559 26606 56
(s:readbuf,o:mutbuf,w:mutbuf,c:mutbuf,d:mutbuf,mode:u32)26671 26718 56
(s:readbuf,o:mutbuf,w:mutbuf,c:mutbuf,d:mutbuf,mode:u32)26719 26796 124
  zero:u32 = const() {"value":0}
  bounded:bool = compare.gt(mode,zero)
  status:u32 = call(s,c,d,bounded) {"function":"a0"}26839 26889 456
  branch admitted choose(s,o,w,c,d,mode,bounded) reject(status)
block choose(s0:readbuf,o0:mutbuf,w0:mutbuf,c0:mutbuf,d0:mutbuf,m0:u32,b0:bool)
  query:u32 = const() {"value":2}
  report:bool = compare.eq(m0,query)
  branch report publish(s0,o0) render(s0,o0,w0,c0,d0,b0)
block publish(accepted:readbuf,reply:mutbuf)
  count:usize = buffer.len(accepted)
  _ = buffer.copy(reply,accepted,count)
  written:u32 = int.cast(count) {"mode":"wrap"}
  ret(written)26896 26954 72
render(s1:readbuf,o1:mutbuf,w1:mutbuf,c1:mutbuf,d1:mutbuf,bounded1:bool)27107 27146 159
  public_nodes:u64 = const() {"value":262144}
  development_nodes:u64 = const() {"value":1048576}
  nodes:u64 = select(bounded1,public_nodes,development_nodes)28398 28430 45
(v0:readbuf,v1:mutbuf,v2:mutbuf,bounded:bool)28483 28515 45
(v0:readbuf,v1:mutbuf,v2:mutbuf,bounded:bool)28527 28541 22
call(v0,v1,v2,bounded)32857 32889 45
(v0:readbuf,v1:mutbuf,v2:mutbuf,bounded:bool)32942 32974 45
(v0:readbuf,v1:mutbuf,v2:mutbuf,bounded:bool)33118 33133 23
b2(v0,v1,v2,v6,bounded)33134 33146 20
b1(v0,v1,v2,bounded)33153 33187 46
b1(v7:readbuf,v8:mutbuf,v9:mutbuf,bound1:bool)33333 33349 23
b2(v7,v8,v9,v18,bound1)33356 33402 58
b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool,bound2:bool)33432 33447 22
b4(v11,v12,v13,bound2)33592 33629 49
b4(v22:readbuf,v23:mutbuf,v24:mutbuf,bound4:bool)33663 33700 145
  program_nodes:u64 = const() {"value":262144}
  large_nodes:u64 = const() {"value":1048576}
  v28:u64 = select(bound4,program_nodes,large_nodes)305477 305511 33
  v277:u64 = const() {"value":64}