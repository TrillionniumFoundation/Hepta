47200 47200 184
  ctrl:usize = const() {"value":780000}
  control_bytes:usize = const() {"value":100000}
  empty_byte:u8 = const() {"value":0}
  _ = buffer.fill_range(t,ctrl,control_bytes,empty_byte)
47728 47728 418
  task_kind:u64 = const() {"value":5}
  task_active:bool = compare.eq(k1,task_kind)
  step_position:usize = const() {"value":780064}
  value_position:usize = const() {"value":16}
  previous_step:u64 = buffer.load.u64.le(t1,step_position)
  issued_step:u64 = buffer.load.u64.le(d1,value_position)
  active_step:u64 = select(task_active,issued_step,previous_step)
  _ = buffer.store.u64.le(t1,step_position,active_step)
50762 50804 147
  formed6:bool = compare.gt(length6,zero6)
  saved6:bool = call(t6,d6,length6,k6) {"function":"preserve"}
  valid6:bool = bool.and(formed6,saved6)
104468 106908 258
  branch ok begin(p,o,t,s,d,nil,f,w,r,pos) reject()
block begin(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,d1:mutbuf,e1:readbuf,f1:mutbuf,w1:mutbuf,r1:mutbuf,i1:usize)
  status:u32 = call(p1,o1,t1,s1,d1,e1,f1,w1,r1,i1) {"function":"orchestrate"}
  ret(status)
107209 107274 378
  initial_id:usize = const() {"value":48}
  initial_serial:usize = const() {"value":32}
  initial_slots:usize = const() {"value":40}
  previous_id:u64 = buffer.load.u64.le(r,initial_id)
  previous_serial:u64 = buffer.load.u64.le(r,initial_serial)
  previous_slots:u64 = buffer.load.u64.le(r,initial_slots)
  jump step(p,o,t,s,d,f,r,i,previous_id,previous_serial,previous_slots)
123979 124020 168
  basic:u64 = select(final,six,choice5)
  take:bool = bool.and(mode2,service)
  extra:u64 = call(phase) {"function":"extended"}
  result:u64 = select(take,extra,basic)
124835 124876 155
  basic:bool = bool.or(partial,simple)
  seven:u64 = const() {"value":7}
  advanced:bool = compare.ge(move,seven)
  request:bool = bool.or(basic,advanced)
125412 126626 240
fn lower(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize)
126889 127060 183
  jump step(p,o,t,s,d,f,r,w,i,first,serial,slots,id)
block step(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,d1:mutbuf,f1:mutbuf,r1:mutbuf,w1:mutbuf,i1:usize,k1:u64,a1:u64,b1:u64,q1:u64)
127474 127674 213
  branch ok1 check(p1,o1,t1,s1,d1,f1,r1,w1,after1,move1,fresh1,b1,next1) reject()
block check(p2:readbuf,o2:mutbuf,t2:mutbuf,s2:mutbuf,d2:mutbuf,f2:mutbuf,r2:mutbuf,w2:mutbuf,i2:usize,k2:u64,a2:u64,b2:u64,q2:u64)
127747 127987 256
  branch dispatch step(p2,o2,t2,s2,d2,f2,r2,w2,i2,k2,a2,b2,q2) check_service(p2,o2,t2,s2,d2,f2,r2,w2,i2,k2,a2,b2,q2)
block check_service(p3:readbuf,o3:mutbuf,t3:mutbuf,s3:mutbuf,d3:mutbuf,f3:mutbuf,r3:mutbuf,w3:mutbuf,i3:usize,k3:u64,a3:u64,b3:u64,q3:u64)
128053 128243 203
  branch final done(i3) render(p3,o3,t3,s3,d3,f3,r3,w3,i3,k3,a3,b3,q3)
block render(p4:readbuf,o4:mutbuf,t4:mutbuf,s4:mutbuf,d4:mutbuf,f4:mutbuf,r4:mutbuf,w4:mutbuf,i4:usize,k4:u64,a4:u64,b4:u64,q4:u64)
128600 128816 1043
  branch room4 choose(p4,o4,t4,s4,d4,f4,r4,w4,after4,k4,a4,b4,q4,phase4,n4) reject()
block choose(pa:readbuf,oa:mutbuf,ta:mutbuf,sa:mutbuf,da:mutbuf,fa:mutbuf,ra:mutbuf,wa:mutbuf,ia:usize,ka:u64,aa:u64,ba:u64,qa:u64,ha:u64,na:u32)
  seven:u64 = const() {"value":7}
  advanced:bool = compare.ge(ka,seven)
  branch advanced extra(pa,oa,ta,sa,da,fa,ra,wa,ia,ka,aa,ba,qa,ha,na) query(pa,oa,ta,sa,da,fa,ra,wa,ia,ka,aa,ba,qa,ha,na)
block extra(px:readbuf,ox:mutbuf,tx:mutbuf,sx:mutbuf,dx:mutbuf,fx:mutbuf,rx:mutbuf,wx:mutbuf,ix:usize,kx:u64,ax:u64,bx:u64,qx:u64,hx:u64,nx:u32)
  afterx:usize = call(px,ox,tx,sx,dx,fx,rx,wx,ix,kx,ax,bx,qx,hx,nx) {"function":"extra"}
  fieldx:usize = const() {"value":32}
  serialx:u64 = buffer.load.u64.le(rx,fieldx)
  two_x:u64 = const() {"value":2}
  validx:bool = compare.gt(afterx,ix)
  branch validx step(px,ox,tx,sx,dx,fx,rx,wx,afterx,two_x,serialx,bx,qx) reject()
block query(p5:readbuf,o5:mutbuf,t5:mutbuf,s5:mutbuf,d5:mutbuf,f5:mutbuf,r5:mutbuf,w5:mutbuf,i5:usize,k5:u64,a5:u64,b5:u64,q5:u64,h5:u64,n5:u32)
129234 129453 232
  branch ok5 types(p5,o5,t5,s5,d5,f5,r5,w5,after5,kind5,a5,b5,q5,h5,len5) reject()
block types(p6:readbuf,o6:mutbuf,t6:mutbuf,s6:mutbuf,d6:mutbuf,f6:mutbuf,r6:mutbuf,w6:mutbuf,i6:usize,k6:u64,a6:u64,b6:u64,q6:u64,h6:u64,len6:usize)
129798 130009 224
  branch valid6 reply(p6,o6,t6,s6,d6,f6,r6,w6,after6,a6,b6,q6,h6,bytes6) reject()
block reply(p7:readbuf,o7:mutbuf,t7:mutbuf,s7:mutbuf,d7:mutbuf,f7:mutbuf,r7:mutbuf,w7:mutbuf,i7:usize,a7:u64,b7:u64,q7:u64,h7:u64,len7:usize)
130649 130723 77
  branch valid7 step(p7,o7,t7,s7,d7,f7,r7,w7,after7,mode7,a7,b7,q7) reject()
132972 139044 0
