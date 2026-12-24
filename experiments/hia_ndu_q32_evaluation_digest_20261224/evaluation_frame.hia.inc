fn eval_row_offset(idx:u64) -> (u64) effects() entry(start)
block start(*)
  n:u64 = const 208
  h:u64 = const 72
  rel:u64 = int.mul.wrap(idx,n)
  out:u64 = int.add.wrap(rel,h)
  ret(out)
end
fn rank_in_offset(idx:u64) -> (u64) effects() entry(start)
block start(*)
  n:u64 = const 40
  h:u64 = const 32
  r:u64 = int.mul.wrap(idx,n)
  out:u64 = int.add.wrap(r,h)
  ret(out)
end
fn rank_out_offset(idx:u64) -> (u64) effects() entry(start)
block start(*)
  n:u64 = const 16
  h:u64 = const 32
  r:u64 = int.mul.wrap(idx,n)
  out:u64 = int.add.wrap(r,h)
  ret(out)
end
fn eval_meta_match(rows:readbuf,rin:readbuf,row:u64,idx:u64) -> (bool) effects(read,trap) entry(start)
block start(*)
  ro:u64 = call(idx) {"function":"rank_in_offset"}
  p136:u64 = const 136
  p144:u64 = const 144
  p152:u64 = const 152
  p160:u64 = const 160
  p168:u64 = const 168
  p8:u64 = const 8
  p16:u64 = const 16
  p24:u64 = const 24
  p32:u64 = const 32
  a0:u64 = int.add.wrap(row,p144)
  a1:u64 = int.add.wrap(row,p136)
  a2:u64 = int.add.wrap(row,p152)
  a3:u64 = int.add.wrap(row,p160)
  a4:u64 = int.add.wrap(row,p168)
  b1:u64 = int.add.wrap(ro,p8)
  b2:u64 = int.add.wrap(ro,p16)
  b3:u64 = int.add.wrap(ro,p24)
  b4:u64 = int.add.wrap(ro,p32)
  av0:u64 = call(rows,a0) {"function":"word"}
  av1:u64 = call(rows,a1) {"function":"word"}
  av2:u64 = call(rows,a2) {"function":"word"}
  av3:u64 = call(rows,a3) {"function":"word"}
  av4:u64 = call(rows,a4) {"function":"word"}
  bv0:u64 = call(rin,ro) {"function":"word"}
  bv1:u64 = call(rin,b1) {"function":"word"}
  bv2:u64 = call(rin,b2) {"function":"word"}
  bv3:u64 = call(rin,b3) {"function":"word"}
  bv4:u64 = call(rin,b4) {"function":"word"}
  e0:bool = compare.eq(av0,bv0)
  e1:bool = compare.eq(av1,bv1)
  e2:bool = compare.eq(av2,bv2)
  e3:bool = compare.eq(av3,bv3)
  e4:bool = compare.eq(av4,bv4)
  a:bool = bool.and(e0,e1)
  b:bool = bool.and(e2,e3)
  c:bool = bool.and(a,b)
  ok:bool = bool.and(c,e4)
  ret(ok)
end
fn abstain_id(rows:readbuf,row:u64) -> (bool) effects(read,trap) entry(start)
block start(*)
  len:u64 = call(rows,row) {"function":"word"}
  eight:u64 = const 8
  off:u64 = int.add.wrap(row,eight)
  bits:u64 = call(rows,off) {"function":"word"}
  seven:u64 = const 7
  literal:u64 = const 31078114724635233
  a:bool = compare.eq(len,seven)
  b:bool = compare.eq(bits,literal)
  ok:bool = bool.and(a,b)
  ret(ok)
end
fn check_eval_row(rows:readbuf,rin:readbuf,rout:readbuf,idx:u64,cap:u64,budget:u64,abstain:u64) -> (i64,u64,bool) effects(read,trap) entry(start)
block start(*)
  row:u64 = call(idx) {"function":"eval_row_offset"}
  valid:bool = call(rows,row) {"function":"valid_row"}
  same:bool = call(rows,rin,row,idx) {"function":"eval_meta_match"}
  val:i64,mask:u64,status:u32 = call(rin,idx,cap,budget,abstain) {"function":"rank_row"}
  zero:u32 = const 0
  statok:bool = compare.eq(status,zero)
  ro:u64 = call(idx) {"function":"rank_out_offset"}
  observed:u64 = call(rout,ro) {"function":"word"}
  maskok:bool = compare.eq(mask,observed)
  named:bool = call(rows,row) {"function":"abstain_id"}
  selected:bool = compare.eq(idx,abstain)
  namedok:bool = compare.eq(named,selected)
  a:bool = bool.and(valid,same)
  b:bool = bool.and(statok,maskok)
  c:bool = bool.and(a,b)
  d:bool = bool.and(c,namedok)
  uzero:u64 = const 0
  first:bool = compare.eq(idx,uzero)
  branch first done(val,mask,d) order(rows,idx,row,val,mask,d)
block order(o_rows:readbuf,o_idx:u64,o_row:u64,o_val:i64,o_mask:u64,o_ok:bool)
  o_one:u64 = const 1
  o_prev:u64 = int.sub.wrap(o_idx,o_one)
  o_off:u64 = call(o_prev) {"function":"eval_row_offset"}
  o_order:bool = call(o_rows,o_off,o_row) {"function":"id_less"}
  o_all:bool = bool.and(o_ok,o_order)
  jump done(o_val,o_mask,o_all)
block done(d_val:i64,d_mask:u64,d_ok:bool)
  ret(d_val,d_mask,d_ok)
end
fn eval_frame(rows:readbuf,rin:readbuf,rout:readbuf,dst:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  il:usize = buffer.len(rin)
  ol:usize = buffer.len(rout)
  rl:usize = buffer.len(rows)
  min:usize = const 32
  rmin:usize = const 72
  a:bool = compare.ge(il,min)
  b:bool = compare.ge(ol,min)
  c:bool = compare.ge(rl,rmin)
  ab:bool = bool.and(a,b)
  ok:bool = bool.and(ab,c)
  branch ok header(rows,rin,rout,dst) bad(rows,rin,rout,dst)
block header(h_rows:readbuf,h_in:readbuf,h_out:readbuf,h_dst:mutbuf)
  z:u64 = const 0
  p8:u64 = const 8
  p16:u64 = const 16
  p24:u64 = const 24
  n:u64 = call(h_in,z) {"function":"word"}
  abstain:u64 = call(h_in,p8) {"function":"word"}
  cap:u64 = call(h_in,p16) {"function":"word"}
  budget:u64 = call(h_in,p24) {"function":"word"}
  one:u64 = const 1
  max:u64 = const 128
  Q:u64 = const 4294967296
  S:u64 = const 9223372036854775807
  a:bool = compare.ge(n,one)
  b:bool = compare.le(n,max)
  c:bool = compare.lt(abstain,n)
  d:bool = compare.le(cap,Q)
  e:bool = compare.le(budget,S)
  ab:bool = bool.and(a,b)
  cd:bool = bool.and(c,d)
  x:bool = bool.and(ab,cd)
  ok:bool = bool.and(x,e)
  branch ok extents(h_rows,h_in,h_out,h_dst,n,abstain,cap,budget) bad(h_rows,h_in,h_out,h_dst)
block extents(e_rows:readbuf,e_in:readbuf,e_out:readbuf,e_dst:mutbuf,e_n:u64,e_abstain:u64,e_cap:u64,e_budget:u64)
  e_40:u64 = const 40
  e_16:u64 = const 16
  e_208:u64 = const 208
  e_32:u64 = const 32
  e_72:u64 = const 72
  e_ir:u64 = int.mul.wrap(e_n,e_40)
  e_or:u64 = int.mul.wrap(e_n,e_16)
  e_rr:u64 = int.mul.wrap(e_n,e_208)
  e_ii:u64 = int.add.wrap(e_ir,e_32)
  e_oo:u64 = int.add.wrap(e_or,e_32)
  e_ro:u64 = int.add.wrap(e_rr,e_72)
  e_ip:usize = int.cast(e_ii) {"mode":"wrap"}
  e_op:usize = int.cast(e_oo) {"mode":"wrap"}
  e_rp:usize = int.cast(e_ro) {"mode":"wrap"}
  e_il:usize = buffer.len(e_in)
  e_ol:usize = buffer.len(e_out)
  e_rl:usize = buffer.len(e_rows)
  e_a:bool = compare.eq(e_il,e_ip)
  e_b:bool = compare.eq(e_ol,e_op)
  e_c:bool = compare.eq(e_rl,e_rp)
  e_x:bool = bool.and(e_a,e_b)
  e_ok:bool = bool.and(e_x,e_c)
  branch e_ok context(e_rows,e_in,e_out,e_dst,e_n,e_abstain,e_cap,e_budget) bad(e_rows,e_in,e_out,e_dst)
block context(c_rows:readbuf,c_in:readbuf,c_out:readbuf,c_dst:mutbuf,c_n:u64,c_abstain:u64,c_cap:u64,c_budget:u64)
  c_zero:u64 = const 0
  c_32:u64 = const 32
  c_64:u64 = const 64
  c_gen:u64 = call(c_rows,c_64) {"function":"word"}
  c_a:bool = call(c_rows,c_zero) {"function":"digest_nonzero"}
  c_b:bool = call(c_rows,c_32) {"function":"digest_nonzero"}
  c_c:bool = compare.ne(c_gen,c_zero)
  c_ab:bool = bool.and(c_a,c_b)
  c_ok:bool = bool.and(c_ab,c_c)
  c_v:i64 = const 0
  branch c_ok preflight(c_rows,c_in,c_out,c_dst,c_n,c_abstain,c_cap,c_budget,c_zero,c_zero,c_v) bad(c_rows,c_in,c_out,c_dst)
block preflight(p_rows:readbuf,p_in:readbuf,p_out:readbuf,p_dst:mutbuf,p_n:u64,p_abstain:u64,p_cap:u64,p_budget:u64,p_idx:u64,p_count:u64,p_max:i64)
  p_done:bool = compare.eq(p_idx,p_n)
  p_zero:u64 = const 0
  p_none:u64 = const 18446744073709551615
  p_len:u64 = const @EVAL_FIXED@
  branch p_done frontier(p_rows,p_in,p_out,p_dst,p_n,p_abstain,p_max,p_count,p_zero,p_zero,p_none,p_len) check_one(p_rows,p_in,p_out,p_dst,p_n,p_abstain,p_cap,p_budget,p_idx,p_count,p_max)
block check_one(o_rows:readbuf,o_in:readbuf,o_out:readbuf,o_dst:mutbuf,o_n:u64,o_abstain:u64,o_cap:u64,o_budget:u64,o_idx:u64,o_count:u64,o_max:i64)
  o_val:i64,o_mask:u64,o_ok:bool = call(o_rows,o_in,o_out,o_idx,o_cap,o_budget,o_abstain) {"function":"check_eval_row"}
  o_zero:u64 = const 0
  o_one:u64 = const 1
  o_feasible:bool = compare.eq(o_mask,o_zero)
  o_gt:bool = compare.gt(o_val,o_max)
  o_pick:bool = bool.and(o_feasible,o_gt)
  o_best:i64 = select(o_pick,o_val,o_max)
  o_inc:u64 = select(o_feasible,o_one,o_zero)
  o_eval:u64 = int.add.wrap(o_count,o_inc)
  o_next:u64 = int.add.wrap(o_idx,o_one)
  branch o_ok preflight(o_rows,o_in,o_out,o_dst,o_n,o_abstain,o_cap,o_budget,o_next,o_eval,o_best) bad(o_rows,o_in,o_out,o_dst)
block frontier(f_rows:readbuf,f_in:readbuf,f_out:readbuf,f_dst:mutbuf,f_n:u64,f_abstain:u64,f_max:i64,f_count:u64,f_idx:u64,f_front:u64,f_selected:u64,f_len:u64)
  f_done:bool = compare.eq(f_idx,f_n)
  branch f_done finish_check(f_rows,f_in,f_out,f_dst,f_n,f_abstain,f_count,f_front,f_selected,f_len) frontier_one(f_rows,f_in,f_out,f_dst,f_n,f_abstain,f_max,f_count,f_idx,f_front,f_selected,f_len)
block frontier_one(g_rows:readbuf,g_in:readbuf,g_out:readbuf,g_dst:mutbuf,g_n:u64,g_abstain:u64,g_max:i64,g_count:u64,g_idx:u64,g_front:u64,g_selected:u64,g_len:u64)
  g_ro:u64 = call(g_idx) {"function":"eval_row_offset"}
  g_lenid:u64 = call(g_rows,g_ro) {"function":"word"}
  g_144:u64 = const 144
  g_vp:u64 = int.add.wrap(g_ro,g_144)
  g_bits:u64 = call(g_rows,g_vp) {"function":"word"}
  g_val:i64 = int.cast(g_bits) {"mode":"wrap"}
  g_o:u64 = call(g_idx) {"function":"rank_out_offset"}
  g_mask:u64 = call(g_out,g_o) {"function":"word"}
  g_8:u64 = const 8
  g_fo:u64 = int.add.wrap(g_o,g_8)
  g_flag:u64 = call(g_out,g_fo) {"function":"word"}
  g_zero:u64 = const 0
  g_one:u64 = const 1
  g_feas:bool = compare.eq(g_mask,g_zero)
  g_best:bool = compare.eq(g_val,g_max)
  g_win:bool = bool.and(g_feas,g_best)
  g_expected:u64 = select(g_win,g_one,g_zero)
  g_ok:bool = compare.eq(g_flag,g_expected)
  g_nfront:u64 = int.add.wrap(g_front,g_expected)
  g_sel:u64 = select(g_win,g_idx,g_selected)
  g_cf:u64 = const @CAND_FIXED@
  g_csize:u64 = int.add.wrap(g_cf,g_lenid)
  g_reasons:u64 = call(g_mask) {"function":"reason_count"}
  g_r0:u64 = int.add.wrap(g_lenid,g_8)
  g_rsize:u64 = int.add.wrap(g_r0,g_reasons)
  g_primary:u64 = select(g_feas,g_csize,g_rsize)
  g_extra:u64 = select(g_win,g_csize,g_zero)
  g_part:u64 = int.add.wrap(g_primary,g_extra)
  g_total:u64 = int.add.wrap(g_len,g_part)
  g_next:u64 = int.add.wrap(g_idx,g_one)
  branch g_ok frontier(g_rows,g_in,g_out,g_dst,g_n,g_abstain,g_max,g_count,g_next,g_nfront,g_sel,g_total) bad(g_rows,g_in,g_out,g_dst)
block finish_check(k_rows:readbuf,k_in:readbuf,k_out:readbuf,k_dst:mutbuf,k_n:u64,k_abstain:u64,k_count:u64,k_front:u64,k_selected:u64,k_len:u64)
  k_zero:u64 = const 0
  k_one:u64 = const 1
  k_two:u64 = const 2
  k_none:u64 = const 18446744073709551615
  k_only:bool = compare.eq(k_count,k_one)
  k_unique:bool = compare.eq(k_front,k_one)
  k_normal:u64 = select(k_unique,k_one,k_two)
  k_disp:u64 = select(k_only,k_zero,k_normal)
  k_maybe:u64 = select(k_unique,k_selected,k_none)
  k_sel:u64 = select(k_only,k_abstain,k_maybe)
  k_p8:u64 = const 8
  k_p16:u64 = const 16
  k_p24:u64 = const 24
  k_d:u64 = call(k_out,k_zero) {"function":"word"}
  k_s:u64 = call(k_out,k_p8) {"function":"word"}
  k_c:u64 = call(k_out,k_p16) {"function":"word"}
  k_f:u64 = call(k_out,k_p24) {"function":"word"}
  k_a:bool = compare.eq(k_d,k_disp)
  k_b:bool = compare.eq(k_s,k_sel)
  k_cc:bool = compare.eq(k_c,k_count)
  k_dd:bool = compare.eq(k_f,k_front)
  k_ab:bool = bool.and(k_a,k_b)
  k_cd:bool = bool.and(k_cc,k_dd)
  k_ok:bool = bool.and(k_ab,k_cd)
  k_hassel:bool = compare.ne(k_sel,k_none)
  branch k_ok selected_size(k_rows,k_in,k_out,k_dst,k_n,k_len,k_sel,k_hassel) bad(k_rows,k_in,k_out,k_dst)
block selected_size(s_rows:readbuf,s_in:readbuf,s_out:readbuf,s_dst:mutbuf,s_n:u64,s_len:u64,s_sel:u64,s_has:bool)
  branch s_has selected_yes(s_rows,s_in,s_out,s_dst,s_n,s_len,s_sel) final_extent(s_rows,s_in,s_out,s_dst,s_n,s_len,s_sel)
block selected_yes(y_rows:readbuf,y_in:readbuf,y_out:readbuf,y_dst:mutbuf,y_n:u64,y_len:u64,y_sel:u64)
  y_row:u64 = call(y_sel) {"function":"eval_row_offset"}
  y_id:u64 = call(y_rows,y_row) {"function":"word"}
  y_four:u64 = const 4
  y_isize:u64 = int.add.wrap(y_id,y_four)
  y_total:u64 = int.add.wrap(y_len,y_isize)
  jump final_extent(y_rows,y_in,y_out,y_dst,y_n,y_total,y_sel)
block final_extent(x_rows:readbuf,x_in:readbuf,x_out:readbuf,x_dst:mutbuf,x_n:u64,x_len:u64,x_sel:u64)
  x_actual:usize = buffer.len(x_dst)
  x_expected:usize = int.cast(x_len) {"mode":"wrap"}
  x_ok:bool = compare.eq(x_actual,x_expected)
  branch x_ok write_header(x_rows,x_in,x_out,x_dst,x_n,x_sel) bad(x_rows,x_in,x_out,x_dst)
block write_header(w_rows:readbuf,w_in:readbuf,w_out:readbuf,w_dst:mutbuf,w_n:u64,w_sel:u64)
  w_zero:u64 = const 0
  w_64:u64 = const 64
  w_16:u64 = const 16
  w_gen:u64 = call(w_rows,w_64) {"function":"word"}
  w_disp:u64 = call(w_out,w_zero) {"function":"word"}
  w_count:u64 = call(w_out,w_16) {"function":"word"}
  w_a:u64 = call(w_dst,w_zero) {"function":"lit_eval"}
  w_b:u64 = call(w_rows,w_dst,w_zero,w_a,w_64) {"function":"copy_bytes"}
  w_c:u64 = call(w_dst,w_b,w_zero) {"function":"put_u8"}
  w_d:u64 = call(w_dst,w_c,w_gen) {"function":"put_u64"}
  w_e:u64 = call(w_dst,w_d,w_disp) {"function":"put_u8"}
  w_f:u64 = call(w_dst,w_e,w_count) {"function":"put_u32"}
  jump write_eval(w_rows,w_in,w_out,w_dst,w_n,w_sel,w_zero,w_f)
block write_eval(a_rows:readbuf,a_in:readbuf,a_out:readbuf,a_dst:mutbuf,a_n:u64,a_sel:u64,a_idx:u64,a_off:u64)
  a_done:bool = compare.eq(a_idx,a_n)
  branch a_done rejected_header(a_rows,a_in,a_out,a_dst,a_n,a_sel,a_off) write_eval_one(a_rows,a_in,a_out,a_dst,a_n,a_sel,a_idx,a_off)
block write_eval_one(b_rows:readbuf,b_in:readbuf,b_out:readbuf,b_dst:mutbuf,b_n:u64,b_sel:u64,b_idx:u64,b_off:u64)
  b_ro:u64 = call(b_idx) {"function":"rank_out_offset"}
  b_mask:u64 = call(b_out,b_ro) {"function":"word"}
  b_zero:u64 = const 0
  b_one:u64 = const 1
  b_feasible:bool = compare.eq(b_mask,b_zero)
  b_next:u64 = int.add.wrap(b_idx,b_one)
  branch b_feasible write_eval_record(b_rows,b_in,b_out,b_dst,b_n,b_sel,b_idx,b_next,b_off) write_eval(b_rows,b_in,b_out,b_dst,b_n,b_sel,b_next,b_off)
block write_eval_record(c_rows2:readbuf,c_in2:readbuf,c_out2:readbuf,c_dst2:mutbuf,c_n2:u64,c_sel2:u64,c_idx2:u64,c_next2:u64,c_off2:u64)
  c_row2:u64 = call(c_idx2) {"function":"eval_row_offset"}
  c_p2:u64 = call(c_rows2,c_dst2,c_row2,c_off2) {"function":"candidate_record"}
  jump write_eval(c_rows2,c_in2,c_out2,c_dst2,c_n2,c_sel2,c_next2,c_p2)
block rejected_header(r_rows:readbuf,r_in:readbuf,r_out:readbuf,r_dst:mutbuf,r_n:u64,r_sel:u64,r_off:u64)
  r_16:u64 = const 16
  r_count:u64 = call(r_out,r_16) {"function":"word"}
  r_rejected:u64 = int.sub.wrap(r_n,r_count)
  r_p:u64 = call(r_dst,r_off,r_rejected) {"function":"put_u32"}
  r_zero:u64 = const 0
  jump write_rejected(r_rows,r_in,r_out,r_dst,r_n,r_sel,r_zero,r_p)
block write_rejected(z_rows:readbuf,z_in:readbuf,z_out:readbuf,z_dst:mutbuf,z_n:u64,z_sel:u64,z_idx:u64,z_off:u64)
  z_done:bool = compare.eq(z_idx,z_n)
  branch z_done frontier_header(z_rows,z_in,z_out,z_dst,z_n,z_sel,z_off) write_rejected_one(z_rows,z_in,z_out,z_dst,z_n,z_sel,z_idx,z_off)
block write_rejected_one(j_rows:readbuf,j_in:readbuf,j_out:readbuf,j_dst:mutbuf,j_n:u64,j_sel:u64,j_idx:u64,j_off:u64)
  j_ro:u64 = call(j_idx) {"function":"rank_out_offset"}
  j_mask:u64 = call(j_out,j_ro) {"function":"word"}
  j_zero:u64 = const 0
  j_one:u64 = const 1
  j_feasible:bool = compare.eq(j_mask,j_zero)
  j_next:u64 = int.add.wrap(j_idx,j_one)
  branch j_feasible write_rejected(j_rows,j_in,j_out,j_dst,j_n,j_sel,j_next,j_off) write_rejected_record(j_rows,j_in,j_out,j_dst,j_n,j_sel,j_idx,j_next,j_off,j_mask)
block write_rejected_record(d_rows:readbuf,d_in:readbuf,d_out:readbuf,d_dst:mutbuf,d_n:u64,d_sel:u64,d_idx:u64,d_next:u64,d_off:u64,d_mask:u64)
  d_row:u64 = call(d_idx) {"function":"eval_row_offset"}
  d_pos:u64 = call(d_rows,d_dst,d_row,d_off,d_mask) {"function":"reject_record"}
  jump write_rejected(d_rows,d_in,d_out,d_dst,d_n,d_sel,d_next,d_pos)
block frontier_header(t_rows:readbuf,t_in:readbuf,t_out:readbuf,t_dst:mutbuf,t_n:u64,t_sel:u64,t_off:u64)
  t_24:u64 = const 24
  t_count:u64 = call(t_out,t_24) {"function":"word"}
  t_pos:u64 = call(t_dst,t_off,t_count) {"function":"put_u32"}
  t_zero:u64 = const 0
  jump write_frontier(t_rows,t_in,t_out,t_dst,t_n,t_sel,t_zero,t_pos)
block write_frontier(u_rows:readbuf,u_in:readbuf,u_out:readbuf,u_dst:mutbuf,u_n:u64,u_sel:u64,u_idx:u64,u_off:u64)
  u_done:bool = compare.eq(u_idx,u_n)
  branch u_done advisory(u_rows,u_in,u_out,u_dst,u_sel,u_off) write_frontier_one(u_rows,u_in,u_out,u_dst,u_n,u_sel,u_idx,u_off)
block write_frontier_one(v_rows:readbuf,v_in:readbuf,v_out:readbuf,v_dst:mutbuf,v_n:u64,v_sel:u64,v_idx:u64,v_off:u64)
  v_ro:u64 = call(v_idx) {"function":"rank_out_offset"}
  v_8:u64 = const 8
  v_flagpos:u64 = int.add.wrap(v_ro,v_8)
  v_flag:u64 = call(v_out,v_flagpos) {"function":"word"}
  v_one:u64 = const 1
  v_win:bool = compare.eq(v_flag,v_one)
  v_next:u64 = int.add.wrap(v_idx,v_one)
  branch v_win write_frontier_record(v_rows,v_in,v_out,v_dst,v_n,v_sel,v_idx,v_next,v_off) write_frontier(v_rows,v_in,v_out,v_dst,v_n,v_sel,v_next,v_off)
block write_frontier_record(i_rows:readbuf,i_in:readbuf,i_out:readbuf,i_dst:mutbuf,i_n:u64,i_sel:u64,i_idx:u64,i_next:u64,i_off:u64)
  i_row:u64 = call(i_idx) {"function":"eval_row_offset"}
  i_pos:u64 = call(i_rows,i_dst,i_row,i_off) {"function":"candidate_record"}
  jump write_frontier(i_rows,i_in,i_out,i_dst,i_n,i_sel,i_next,i_pos)
block advisory(m_rows:readbuf,m_in:readbuf,m_out:readbuf,m_dst:mutbuf,m_sel:u64,m_off:u64)
  m_none:u64 = const 18446744073709551615
  m_has:bool = compare.ne(m_sel,m_none)
  branch m_has advisory_yes(m_rows,m_in,m_out,m_dst,m_sel,m_off) advisory_no(m_rows,m_in,m_out,m_dst,m_off)
block advisory_yes(l_rows:readbuf,l_in:readbuf,l_out:readbuf,l_dst:mutbuf,l_sel:u64,l_off:u64)
  l_one:u64 = const 1
  l_pos:u64 = call(l_dst,l_off,l_one) {"function":"put_u8"}
  l_row:u64 = call(l_sel) {"function":"eval_row_offset"}
  l_final:u64 = call(l_rows,l_dst,l_row,l_pos) {"function":"write_id"}
  l_ok:u32 = const 0
  ret(l_ok)
block advisory_no(no_rows:readbuf,no_in:readbuf,no_out:readbuf,no_dst:mutbuf,no_off:u64)
  no_z:u64 = const 0
  no_end:u64 = call(no_dst,no_off,no_z) {"function":"put_u8"}
  no_ok:u32 = const 0
  ret(no_ok)
block bad(bad_rows:readbuf,bad_in:readbuf,bad_out:readbuf,bad_dst:mutbuf)
  bad_code:u32 = const 1
  ret(bad_code)
end
