fn choose_core_size(w:mutbuf,d:mutbuf,bounded:bool) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf,d:mutbuf,bounded:bool)
  saved:usize = const() {"value":15728640}
  encoded:u64 = buffer.load.u64.le(w,saved)
  first:u64 = const() {"value":1}
  plain:bool = compare.eq(encoded,first)
  general:bool = bool.not(bounded)
  count:bool = bool.and(plain,general)
  branch count module(w,d,encoded) skip(encoded)
block skip(unchanged:u64)
  ret(unchanged)
block module(m:mutbuf,data:mutbuf,mode:u64)
  root:u64 = const() {"value":0}
  functions_key:u64 = const() {"value":4}
  functions:u64 = call(data,root,functions_key) {"function":"modulea0_f17"}
  n:u64 = call(data,functions) {"function":"modulea0_f15"}
  head:u64 = call(data,functions) {"function":"modulea0_f16"}
  jump functions_loop(m,data,mode,n,head,root,root)
block functions_loop(m1:mutbuf,d1:mutbuf,e1:u64,n1:u64,f1:u64,b1:u64,o1:u64)
  none:u64 = const() {"value":18446744073709551615}
  has_fn:bool = compare.ne(f1,none)
  branch has_fn count_blocks(m1,d1,e1,n1,f1,b1,o1) select_size(m1,e1,n1,b1,o1)
block count_blocks(m2:mutbuf,d2:mutbuf,e2:u64,n2:u64,f2:u64,b2:u64,o2:u64)
  blocks_key:u64 = const() {"value":512}
  blocks:u64 = call(d2,f2,blocks_key) {"function":"modulea0_f17"}
  quantity:u64 = call(d2,blocks) {"function":"modulea0_f15"}
  total:u64 = int.add.checked(b2,quantity)
  cursor:u64 = call(d2,blocks) {"function":"modulea0_f16"}
  later:u64 = call(d2,f2) {"function":"modulea0_f26"}
  jump blocks_loop(m2,d2,e2,n2,later,total,o2,cursor)
block blocks_loop(m3:mutbuf,d3:mutbuf,e3:u64,n3:u64,f3:u64,b3:u64,o3:u64,k3:u64)
  end_id:u64 = const() {"value":18446744073709551615}
  has_block:bool = compare.ne(k3,end_id)
  branch has_block count_ops(m3,d3,e3,n3,f3,b3,o3,k3) functions_loop(m3,d3,e3,n3,f3,b3,o3)
block count_ops(m4:mutbuf,d4:mutbuf,e4:u64,n4:u64,f4:u64,b4:u64,o4:u64,k4:u64)
  ops_key:u64 = const() {"value":4096}
  ops:u64 = call(d4,k4,ops_key) {"function":"modulea0_f17"}
  length:u64 = call(d4,ops) {"function":"modulea0_f15"}
  sum:u64 = int.add.checked(o4,length)
  next:u64 = call(d4,k4) {"function":"modulea0_f26"}
  jump blocks_loop(m4,d4,e4,n4,f4,b4,sum,next)
block select_size(m5:mutbuf,e5:u64,n5:u64,b5:u64,o5:u64)
  choice:u64 = call(m5,e5,n5,b5,o5) {"function":"choose_counted"}
  ret(choice)
end
