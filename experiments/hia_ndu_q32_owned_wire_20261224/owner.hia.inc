fn private_sizes(size:u64,nodes:u64,depth:u64) -> (usize,usize) effects(trap) entry(start)
block start(*)
  one:u64 = const 1
  two:u64 = const 2
  b56:u64 = const 56
  b64:u64 = const 64
  b128:u64 = const 128
  b32:u64 = const 32
  b48:u64 = const 48
  plus:u64 = int.add.wrap(size,one)
  half:u64 = int.shr.checked(plus,one)
  upper:u64 = int.add.wrap(half,one)
  above:bool = compare.gt(upper,nodes)
  bound:u64 = select(above,nodes,upper)
  rec:u64 = int.mul.wrap(bound,b56)
  rbase:u64 = int.add.wrap(rec,b64)
  raw_arena:u64 = int.add.wrap(rbase,size)
  dep:u64 = int.add.wrap(depth,one)
  state32:u64 = int.mul.wrap(dep,b32)
  amin:u64 = int.add.wrap(b128,state32)
  small:bool = compare.lt(raw_arena,amin)
  arena:u64 = select(small,amin,raw_arena)
  quarter:u64 = int.shr.checked(size,two)
  keyupper:u64 = int.add.wrap(quarter,one)
  kabove:bool = compare.gt(keyupper,nodes)
  keybound:u64 = select(kabove,nodes,keyupper)
  target:u64 = int.mul.wrap(keybound,two)
  state48:u64 = int.mul.wrap(dep,b48)
  wmin:u64 = int.add.wrap(b128,state48)
  jump loop(arena,wmin,target,two)
block loop(l_arena:u64,l_min:u64,l_target:u64,l_slots:u64)
  done:bool = compare.ge(l_slots,l_target)
  branch done finish(l_arena,l_min,l_slots) grow(l_arena,l_min,l_target,l_slots)
block grow(g_arena:u64,g_min:u64,g_target:u64,g_slots:u64)
  g_two:u64 = const 2
  g_next:u64 = int.mul.wrap(g_slots,g_two)
  jump loop(g_arena,g_min,g_target,g_next)
block finish(f_arena:u64,f_min:u64,f_slots:u64)
  f_eight:u64 = const 8
  f_keys:u64 = int.mul.wrap(f_slots,f_eight)
  f_small:bool = compare.lt(f_keys,f_min)
  f_workspace:u64 = select(f_small,f_min,f_keys)
  f_a:usize = int.cast(f_arena) {"mode":"wrap"}
  f_w:usize = int.cast(f_workspace) {"mode":"wrap"}
  ret(f_a,f_w)
end
fn decoded_project(source:readbuf,arena:readbuf,out:mutbuf,role:u64,ordinal:u64,decoded:u32) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  dec_threshold:u32 = const 4294967292
  dec_error:bool = compare.ge(decoded,dec_threshold)
  branch dec_error decoder_refusal(source,arena,out,decoded) check(source,arena,out,role,ordinal,decoded)
block decoder_refusal(dr_source:readbuf,dr_arena:readbuf,dr_out:mutbuf,dr_code:u32)
  ret(dr_code)
block check(c_source:readbuf,c_arena:readbuf,c_out:mutbuf,c_role:u64,c_ord:u64,c_code:u32)
  c_min:u32 = const 64
  c_ok:bool = compare.ge(c_code,c_min)
  branch c_ok used(c_source,c_arena,c_out,c_role,c_ord,c_code) invalid(c_source,c_arena,c_out)
block used(u_source:readbuf,u_arena:readbuf,u_out:mutbuf,u_role:u64,u_ord:u64,u_code:u32)
  u_p:usize = const 32
  u_header:u64 = buffer.load.u64.le(u_arena,u_p)
  u_val:u64 = int.cast(u_code) {"mode":"wrap"}
  u_same:bool = compare.eq(u_val,u_header)
  u_size:usize = buffer.len(u_arena)
  u_extent:u64 = int.cast(u_size) {"mode":"wrap"}
  u_within:bool = compare.le(u_val,u_extent)
  u_ok:bool = bool.and(u_same,u_within)
  branch u_ok select_role(u_source,u_arena,u_out,u_role,u_ord) invalid(u_source,u_arena,u_out)
block select_role(s_source:readbuf,s_arena:readbuf,s_out:mutbuf,s_role:u64,s_ord:u64)
  s_zero:u64 = const 0
  s_shape:bool = compare.eq(s_role,s_zero)
  branch s_shape run_shape(s_source,s_arena,s_out) role_header(s_source,s_arena,s_out,s_role,s_ord)
block role_header(h_source:readbuf,h_arena:readbuf,h_out:mutbuf,h_role:u64,h_ord:u64)
  h_one:u64 = const 1
  h_header:bool = compare.eq(h_role,h_one)
  branch h_header run_header(h_source,h_arena,h_out) role_candidate(h_source,h_arena,h_out,h_role,h_ord)
block role_candidate(a_source:readbuf,a_arena:readbuf,a_out:mutbuf,a_role:u64,a_ord:u64)
  a_two:u64 = const 2
  a_candidate:bool = compare.eq(a_role,a_two)
  branch a_candidate run_candidate(a_source,a_arena,a_out,a_ord) run_finish(a_source,a_arena,a_out)
block run_shape(rs_source:readbuf,rs_arena:readbuf,rs_out:mutbuf)
  rs_status:u32 = call(rs_source,rs_arena) {"function":"wire_shape"}
  ret(rs_status)
block run_header(rh_source:readbuf,rh_arena:readbuf,rh_out:mutbuf)
  rh_status:u32 = call(rh_source,rh_arena,rh_out) {"function":"header_project"}
  ret(rh_status)
block run_candidate(rc_source:readbuf,rc_arena:readbuf,rc_out:mutbuf,rc_ord:u64)
  rc_status:u32 = call(rc_source,rc_arena,rc_out,rc_ord) {"function":"candidate_project"}
  ret(rc_status)
block run_finish(rf_source:readbuf,rf_arena:readbuf,rf_out:mutbuf)
  rf_status:u32 = call(rf_source,rf_arena) {"function":"finish_candidates"}
  ret(rf_status)
block invalid(i_source:readbuf,i_arena:readbuf,i_out:mutbuf)
  i_code:u32 = const 4294967001
  ret(i_code)
end
fn owned_bind(source:readbuf,out:mutbuf,role:u64,ordinal:u64,budget:u64,profile:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  s_three:u64 = const 3
  s_one:u64 = const 1
  s_badrole:bool = compare.gt(role,s_three)
  s_badprofile:bool = compare.gt(profile,s_one)
  s_bad:bool = bool.or(s_badrole,s_badprofile)
  branch s_bad bad_profile(source,out) caps(source,out,role,ordinal,budget,profile)
block caps(c_source:readbuf,c_out:mutbuf,c_role:u64,c_ord:u64,c_budget:u64,c_profile:u64)
  c_zero:u64 = const 0
  c_full:bool = compare.ne(c_profile,c_zero)
  c_bound_wire:u64 = const 131072
  c_full_wire:u64 = const 1048576
  c_wirecap:u64 = select(c_full,c_full_wire,c_bound_wire)
  c_bound_nodes:u64 = const 8192
  c_full_nodes:u64 = const 524289
  c_nodes:u64 = select(c_full,c_full_nodes,c_bound_nodes)
  c_bound_depth:u64 = const 16
  c_full_depth:u64 = const 128
  c_depth:u64 = select(c_full,c_full_depth,c_bound_depth)
  c_bound_max:u64 = const 720960
  c_full_max:u64 = const 38797432
  c_max:u64 = select(c_full,c_full_max,c_bound_max)
  c_len:usize = buffer.len(c_source)
  c_size:u64 = int.cast(c_len) {"mode":"wrap"}
  c_wirebad:bool = compare.gt(c_size,c_wirecap)
  branch c_wirebad bad_scope(c_source,c_out) sizes(c_source,c_out,c_role,c_ord,c_budget,c_size,c_nodes,c_depth,c_max)
block sizes(z_source:readbuf,z_out:mutbuf,z_role:u64,z_ord:u64,z_budget:u64,z_size:u64,z_nodes:u64,z_depth:u64,z_max:u64)
  z_arena:usize,z_work:usize = call(z_size,z_nodes,z_depth) {"function":"private_sizes"}
  z_au:u64 = int.cast(z_arena) {"mode":"wrap"}
  z_wu:u64 = int.cast(z_work) {"mode":"wrap"}
  z_total:u64 = int.add.wrap(z_au,z_wu)
  z_bad1:bool = compare.gt(z_total,z_max)
  z_bad2:bool = compare.gt(z_total,z_budget)
  z_bad3:bool = compare.gt(z_budget,z_max)
  z_bad4:bool = bool.or(z_bad1,z_bad2)
  z_bad:bool = bool.or(z_bad4,z_bad3)
  branch z_bad bad_budget(z_source,z_out) allocate_arena(z_source,z_out,z_role,z_ord,z_nodes,z_depth,z_arena,z_work)
block allocate_arena(a_source:readbuf,a_out:mutbuf,a_role:u64,a_ord:u64,a_nodes:u64,a_depth:u64,a_size:usize,a_work:usize)
  a_owner:buffer,a_ok:bool = buffer.try_new(a_size)
  branch a_ok allocate_work(a_source,a_out,a_role,a_ord,a_nodes,a_depth,a_owner,a_work) drop_failed_arena(a_source,a_out,a_owner)
block drop_failed_arena(f_source:readbuf,f_out:mutbuf,f_owner:buffer)
  _ = owner.drop(f_owner)
  f_code:u32 = const 4294966984
  ret(f_code)
block allocate_work(w_source:readbuf,w_out:mutbuf,w_role:u64,w_ord:u64,w_nodes:u64,w_depth:u64,w_arena:buffer,w_size:usize)
  w_owner:buffer,w_ok:bool = buffer.try_new(w_size)
  branch w_ok decode(w_source,w_out,w_role,w_ord,w_nodes,w_depth,w_arena,w_owner) drop_failed_work(w_source,w_out,w_arena,w_owner)
block drop_failed_work(df_source:readbuf,df_out:mutbuf,df_arena:buffer,df_work:buffer)
  _ = owner.drop(df_work)
  _ = owner.drop(df_arena)
  df_code:u32 = const 4294966984
  ret(df_code)
block decode(d_source:readbuf,d_out:mutbuf,d_role:u64,d_ord:u64,d_nodes:u64,d_depth:u64,d_arena:buffer,d_work:buffer)
  d_mut:mutbuf = borrow.mut(d_arena)
  d_scratch:mutbuf = borrow.mut(d_work)
  d_p48:usize = const 48
  d_p56:usize = const 56
  _ = buffer.store.u64.le(d_scratch,d_p48,d_nodes)
  _ = buffer.store.u64.le(d_scratch,d_p56,d_depth)
  d_code:u32 = call(d_source,d_mut,d_scratch) {"function":"f0"}
  _ = loan.end(d_scratch)
  _ = loan.end(d_mut)
  d_read:readbuf = borrow.read(d_arena)
  d_result:u32 = call(d_source,d_read,d_out,d_role,d_ord,d_code) {"function":"decoded_project"}
  _ = loan.end(d_read)
  _ = owner.drop(d_work)
  _ = owner.drop(d_arena)
  ret(d_result)
block bad_profile(bp_source:readbuf,bp_out:mutbuf)
  bp_code:u32 = const 4294966981
  ret(bp_code)
block bad_scope(bs_source:readbuf,bs_out:mutbuf)
  bs_code:u32 = const 4294966982
  ret(bs_code)
block bad_budget(bb_source:readbuf,bb_out:mutbuf)
  bb_code:u32 = const 4294966983
  ret(bb_code)
end
fn owned_wire_128k(source:readbuf,out:mutbuf,role:u64,ordinal:u64,budget:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  profile:u64 = const 0
  code:u32 = call(source,out,role,ordinal,budget,profile) {"function":"owned_bind"}
  ret(code)
end
fn owned_wire_1m(source:readbuf,out:mutbuf,role:u64,ordinal:u64,budget:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  profile:u64 = const 1
  code:u32 = call(source,out,role,ordinal,budget,profile) {"function":"owned_bind"}
  ret(code)
end
