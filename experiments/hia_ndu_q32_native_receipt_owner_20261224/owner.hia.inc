fn receipt_hash_at(source:readbuf,out:mutbuf,offset:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  size:usize = const 32
  digest:buffer,ok:bool = buffer.try_new(size)
  branch ok scratch(source,out,offset,digest) fail_digest(source,out,digest)
block fail_digest(fd_s:readbuf,fd_o:mutbuf,fd_d:buffer)
  _ = owner.drop(fd_d)
  fd_code:u32 = const 4294966931
  ret(fd_code)
block scratch(sc_s:readbuf,sc_o:mutbuf,sc_at:u64,sc_d:buffer)
  sc_size:usize = const 1088
  sc_w:buffer,sc_ok:bool = buffer.try_new(sc_size)
  branch sc_ok hash(sc_s,sc_o,sc_at,sc_d,sc_w) fail_work(sc_s,sc_o,sc_d,sc_w)
block fail_work(fw_s:readbuf,fw_o:mutbuf,fw_d:buffer,fw_w:buffer)
  _ = owner.drop(fw_w)
  _ = owner.drop(fw_d)
  fw_code:u32 = const 4294966931
  ret(fw_code)
block hash(hs:readbuf,ho:mutbuf,ha:u64,hd:buffer,hw:buffer)
  hm:mutbuf = borrow.mut(hd)
  hwm:mutbuf = borrow.mut(hw)
  hc:u32 = call(hs,hm,hwm) {"function":"receipt_sha_f0"}
  _ = loan.end(hwm)
  _ = loan.end(hm)
  _ = owner.drop(hw)
  hn:u32 = const 32
  hok:bool = compare.eq(hc,hn)
  branch hok copy(hs,ho,ha,hd) refused(hs,ho,hd)
block copy(cs:readbuf,co:mutbuf,ca:u64,cd:buffer)
  cr:readbuf = borrow.read(cd)
  cp:usize = int.cast(ca) {"mode":"wrap"}
  cz:usize = const 0
  cn:usize = const 32
  _ = buffer.copy_range(co,cr,cp,cz,cn)
  _ = loan.end(cr)
  _ = owner.drop(cd)
  cc:u32 = const 0
  ret(cc)
block refused(rs:readbuf,ro:mutbuf,rd:buffer)
  _ = owner.drop(rd)
  rc:u32 = const 4294966932
  ret(rc)
end
fn receipt_material_hash(t:readbuf,out:mutbuf,offset:u64,kind:u64,row:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  size:u64 = call(t,kind,row) {"function":"receipt_material_size"}
  zero:u64 = const 0
  max:u64 = const 256
  small:bool = compare.eq(size,zero)
  big:bool = compare.gt(size,max)
  bad:bool = bool.or(small,big)
  branch bad invalid(t,out) allocate(t,out,offset,kind,row,size)
block allocate(at:readbuf,ao:mutbuf,aa:u64,ak:u64,ar:u64,az:u64)
  ap:usize = int.cast(az) {"mode":"wrap"}
  ab:buffer,aok:bool = buffer.try_new(ap)
  branch aok pack(at,ao,aa,ak,ar,az,ab) failed(at,ao,ab)
block pack(pt:readbuf,po:mutbuf,pa:u64,pk:u64,pr:u64,pz:u64,pb:buffer)
  pm:mutbuf = borrow.mut(pb)
  pn:u64 = call(pt,pm,pk,pr) {"function":"receipt_material"}
  _ = loan.end(pm)
  pok:bool = compare.eq(pn,pz)
  branch pok hash(pt,po,pa,pb) mismatch(pt,po,pb)
block hash(ht:readbuf,ho:mutbuf,ha:u64,hb:buffer)
  hr:readbuf = borrow.read(hb)
  hc:u32 = call(hr,ho,ha) {"function":"receipt_hash_at"}
  _ = loan.end(hr)
  _ = owner.drop(hb)
  ret(hc)
block mismatch(mt:readbuf,mo:mutbuf,mb:buffer)
  _ = owner.drop(mb)
  mc:u32 = const 4294966932
  ret(mc)
block failed(ft:readbuf,fo:mutbuf,fb:buffer)
  _ = owner.drop(fb)
  fc:u32 = const 4294966931
  ret(fc)
block invalid(it:readbuf,io:mutbuf)
  ic:u32 = const 4294966932
  ret(ic)
end
fn receipt_common(raw:readbuf,t:readbuf,out:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  z:u64 = const 0
  c:u32 = call(raw,out,z) {"function":"receipt_hash_at"}
  zz:u32 = const 0
  ok:bool = compare.eq(c,zz)
  branch ok units(raw,t,out) fail(raw,t,out,c)
block units(ur:readbuf,ut:readbuf,uo:mutbuf)
  u32v:u64 = const 32
  uz:u64 = const 0
  uc:u32 = call(ut,uo,u32v,uz,uz) {"function":"receipt_material_hash"}
  uzz:u32 = const 0
  uok:bool = compare.eq(uc,uzz)
  branch uok coeff(ur,ut,uo) fail(ur,ut,uo,uc)
block coeff(cr:readbuf,ct:readbuf,co:mutbuf)
  c64:u64 = const 64
  cone:u64 = const 1
  cz:u64 = const 0
  cc:u32 = call(ct,co,c64,cone,cz) {"function":"receipt_material_hash"}
  ret(cc)
block fail(fr:readbuf,ft:readbuf,fo:mutbuf,fc:u32)
  ret(fc)
end
fn receipt_frame_hash(c:readbuf,t:readbuf,common:readbuf,si:readbuf,digests:mutbuf,row:u64,index:u64,h:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  c96:u64 = const 96
  c204:u64 = const 204
  rel:u64 = int.mul.wrap(h,c96)
  size:u64 = int.add.wrap(rel,c204)
  p:usize = int.cast(size) {"mode":"wrap"}
  owner:buffer,ok:bool = buffer.try_new(p)
  branch ok alloc_frame(c,t,common,si,digests,row,index,h,size,owner) fail_input(c,t,common,si,digests,owner)
block fail_input(fi_c:readbuf,fi_t:readbuf,fi_m:readbuf,fi_s:readbuf,fi_d:mutbuf,fi_b:buffer)
  _ = owner.drop(fi_b)
  fi_code:u32 = const 4294966931
  ret(fi_code)
block alloc_frame(ac:readbuf,at:readbuf,am:readbuf,asi:readbuf,ad:mutbuf,ar:u64,ai:u64,ah:u64,az:u64,ab:buffer)
  a41:u64 = const 41
  af:u64 = int.add.wrap(az,a41)
  ap:usize = int.cast(af) {"mode":"wrap"}
  ao:buffer,aok:bool = buffer.try_new(ap)
  branch aok pack(ac,at,am,asi,ad,ar,ai,ah,az,ab,ao) fail_frame(ac,at,am,asi,ad,ab,ao)
block fail_frame(ff_c:readbuf,ff_t:readbuf,ff_m:readbuf,ff_s:readbuf,ff_d:mutbuf,ff_b:buffer,ff_o:buffer)
  _ = owner.drop(ff_o)
  _ = owner.drop(ff_b)
  ff_code:u32 = const 4294966931
  ret(ff_code)
block pack(pc:readbuf,pt:readbuf,pm:readbuf,ps:readbuf,pd:mutbuf,pr:u64,pi:u64,ph:u64,pz:u64,pb:buffer,po:buffer)
  pview:mutbuf = borrow.mut(pb)
  pn:u64 = call(pc,pt,pm,ps,pview,pr,ph) {"function":"receipt_build"}
  _ = loan.end(pview)
  pok:bool = compare.eq(pn,pz)
  branch pok frame(pc,pt,pm,ps,pd,pi,pb,po) mismatch(pc,pt,pm,ps,pd,pb,po)
block frame(fc:readbuf,ft:readbuf,fm:readbuf,fs:readbuf,fd:mutbuf,fi:u64,fb:buffer,fo:buffer)
  fr:readbuf = borrow.read(fb)
  fv:mutbuf = borrow.mut(fo)
  fcode:u32 = call(fr,fv) {"function":"receipt_core_q32_receipt_frame"}
  _ = loan.end(fv)
  _ = loan.end(fr)
  _ = owner.drop(fb)
  fz:u32 = const 0
  fok:bool = compare.eq(fcode,fz)
  branch fok hash(fc,ft,fm,fs,fd,fi,fo) frame_error(fc,ft,fm,fs,fd,fo,fcode)
block hash(hc:readbuf,ht:readbuf,hm:readbuf,hs:readbuf,hd:mutbuf,hi:u64,ho:buffer)
  hr:readbuf = borrow.read(ho)
  h32:u64 = const 32
  hoff:u64 = int.mul.wrap(hi,h32)
  hcode:u32 = call(hr,hd,hoff) {"function":"receipt_hash_at"}
  _ = loan.end(hr)
  _ = owner.drop(ho)
  ret(hcode)
block mismatch(mc:readbuf,mt:readbuf,mm:readbuf,ms:readbuf,md:mutbuf,mb:buffer,mo:buffer)
  _ = owner.drop(mo)
  _ = owner.drop(mb)
  mcode:u32 = const 4294966932
  ret(mcode)
block frame_error(ec:readbuf,et:readbuf,em:readbuf,es:readbuf,ed:mutbuf,eo:buffer,err:u32)
  _ = owner.drop(eo)
  eb:u32 = const 4294966910
  er:u32 = int.add.wrap(eb,err)
  ret(er)
end
fn receipt_one(c:readbuf,t:readbuf,common:readbuf,digests:mutbuf,row:u64,index:u64,extent:u32) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  ext:u64 = int.cast(extent) {"mode":"wrap"}
  ck:u64 = call(c,t,row,ext) {"function":"receipt_candidate_ok"}
  one:u64 = const 1
  ok:bool = compare.eq(ck,one)
  branch ok allocate(c,t,common,digests,row,index) invalid(c,t,common,digests)
block allocate(ac:readbuf,at:readbuf,am:readbuf,ad:mutbuf,ar:u64,ai:u64)
  a32:usize = const 32
  ab:buffer,aok:bool = buffer.try_new(a32)
  branch aok material(ac,at,am,ad,ar,ai,ab) failed(ac,at,am,ad,ab)
block material(mc:readbuf,mt:readbuf,mm:readbuf,md:mutbuf,mr:u64,mi:u64,mb:buffer)
  mmut:mutbuf = borrow.mut(mb)
  mz:u64 = const 0
  mk:u64 = const 2
  mcode:u32 = call(mt,mmut,mz,mk,mr) {"function":"receipt_material_hash"}
  _ = loan.end(mmut)
  mzz:u32 = const 0
  mok:bool = compare.eq(mcode,mzz)
  branch mok frame(mc,mt,mm,md,mr,mi,mb) material_error(mc,mt,mm,md,mb,mcode)
block frame(fc:readbuf,ft:readbuf,fm:readbuf,fd:mutbuf,fr:u64,fi:u64,fb:buffer)
  fs:readbuf = borrow.read(fb)
  fp:usize = const 240
  fh:u64 = buffer.load.u64.le(fc,fp)
  fcode:u32 = call(fc,ft,fm,fs,fd,fr,fi,fh) {"function":"receipt_frame_hash"}
  _ = loan.end(fs)
  _ = owner.drop(fb)
  ret(fcode)
block material_error(ec:readbuf,et:readbuf,em:readbuf,ed:mutbuf,eb:buffer,e:u32)
  _ = owner.drop(eb)
  ret(e)
block failed(xc:readbuf,xt:readbuf,xm:readbuf,xd:mutbuf,xb:buffer)
  _ = owner.drop(xb)
  xcode:u32 = const 4294966931
  ret(xcode)
block invalid(ic:readbuf,it:readbuf,im:readbuf,id:mutbuf)
  icode:u32 = const 4294966932
  ret(icode)
end
fn receipt_candidates_into(raw:readbuf,t:readbuf,common:readbuf,scratch:mutbuf,digests:mutbuf,budget:u64,profile:u64,n:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  i:u64 = const 0
  jump loop(raw,t,common,scratch,digests,budget,profile,n,i)
block loop(lr:readbuf,lt:readbuf,lm:readbuf,ls:mutbuf,ld:mutbuf,lb:u64,lp:u64,ln:u64,li:u64)
  more:bool = compare.lt(li,ln)
  branch more project(lr,lt,lm,ls,ld,lb,lp,ln,li) done(lr,lt,lm,ls,ld)
block project(pr:readbuf,pt:readbuf,pm:readbuf,ps:mutbuf,pd:mutbuf,pb:u64,pp:u64,pn:u64,pi:u64)
  p272:u64 = const 272
  p248:u64 = const 248
  prel:u64 = int.mul.wrap(pi,p272)
  prow:u64 = int.add.wrap(p248,prel)
  poff:u64 = int.add.wrap(prow,p248)
  pos:usize = int.cast(poff) {"mode":"wrap"}
  ordinal:u64 = buffer.load.u64.le(pt,pos)
  role:u64 = const 2
  pc:u32 = call(pr,ps,role,ordinal,pb,pp) {"function":"owned_bind"}
  pmin:u32 = const 248
  pmax:u32 = const 41208
  psmall:bool = compare.lt(pc,pmin)
  pbig:bool = compare.gt(pc,pmax)
  pbad:bool = bool.or(psmall,pbig)
  branch pbad refused(pr,pt,pm,ps,pd,pc) receipt(pr,pt,pm,ps,pd,pb,pp,pn,pi,prow,pc)
block receipt(rr:readbuf,rt:readbuf,rm:readbuf,rs:mutbuf,rd:mutbuf,rb:u64,rp:u64,rn:u64,ri:u64,rrow:u64,re:u32)
  rread:readbuf = borrow.read(rs)
  rc:u32 = call(rread,rt,rm,rd,rrow,ri,re) {"function":"receipt_one"}
  _ = loan.end(rread)
  rz:u32 = const 0
  rok:bool = compare.eq(rc,rz)
  rone:u64 = const 1
  rnext:u64 = int.add.wrap(ri,rone)
  branch rok loop(rr,rt,rm,rs,rd,rb,rp,rn,rnext) refused(rr,rt,rm,rs,rd,rc)
block refused(xr:readbuf,xt:readbuf,xm:readbuf,xs:mutbuf,xd:mutbuf,xc:u32)
  ret(xc)
block done(dr:readbuf,dt:readbuf,dm:readbuf,ds:mutbuf,dd:mutbuf)
  dc:u32 = const 0
  ret(dc)
end
fn receipt_candidates(raw:readbuf,t:readbuf,common:readbuf,digests:mutbuf,budget:u64,profile:u64,n:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  size:usize = const 41208
  scratch:buffer,ok:bool = buffer.try_new(size)
  branch ok collect(raw,t,common,digests,budget,profile,n,scratch) failed(raw,t,common,digests,scratch)
block collect(cr:readbuf,ct:readbuf,cm:readbuf,cd:mutbuf,cb:u64,cp:u64,cn:u64,cs:buffer)
  csm:mutbuf = borrow.mut(cs)
  cc:u32 = call(cr,ct,cm,csm,cd,cb,cp,cn) {"function":"receipt_candidates_into"}
  _ = loan.end(csm)
  _ = owner.drop(cs)
  ret(cc)
block failed(fr:readbuf,ft:readbuf,fm:readbuf,fd:mutbuf,fs:buffer)
  _ = owner.drop(fs)
  fc:u32 = const 4294966931
  ret(fc)
end
fn receipt_after_rank(raw:readbuf,t:readbuf,out:mutbuf,used:u32,budget:u64,profile:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  z:usize = const 0
  n:u64 = buffer.load.u64.le(t,z)
  u:u64 = int.cast(used) {"mode":"wrap"}
  one:u64 = const 1
  max:u64 = const 128
  minout:u64 = const 656
  maxout:u64 = const 108856
  small:bool = compare.lt(n,one)
  big:bool = compare.gt(n,max)
  us:bool = compare.lt(u,minout)
  ub:bool = compare.gt(u,maxout)
  b0:bool = bool.or(small,big)
  b1:bool = bool.or(us,ub)
  bad:bool = bool.or(b0,b1)
  branch bad invalid(raw,t,out) alloc_common(raw,t,out,u,budget,profile,n)
block alloc_common(ar:readbuf,at:readbuf,ao:mutbuf,au:u64,ab:u64,ap:u64,an:u64)
  a96:usize = const 96
  am:buffer,aok:bool = buffer.try_new(a96)
  branch aok common(ar,at,ao,au,ab,ap,an,am) failed(ar,at,ao,am)
block common(cr:readbuf,ct:readbuf,co:mutbuf,cu:u64,cb:u64,cp:u64,cn:u64,cm:buffer)
  cmm:mutbuf = borrow.mut(cm)
  cc:u32 = call(cr,ct,cmm) {"function":"receipt_common"}
  _ = loan.end(cmm)
  cz:u32 = const 0
  cok:bool = compare.eq(cc,cz)
  branch cok alloc_digests(cr,ct,co,cu,cb,cp,cn,cm) common_error(cr,ct,co,cm,cc)
block common_error(er:readbuf,et:readbuf,eo:mutbuf,em:buffer,ec:u32)
  _ = owner.drop(em)
  ret(ec)
block alloc_digests(dr:readbuf,dt:readbuf,do:mutbuf,du:u64,db:u64,dp:u64,dn:u64,dm:buffer)
  d32:u64 = const 32
  ds:u64 = int.mul.wrap(dn,d32)
  da:usize = int.cast(ds) {"mode":"wrap"}
  dd:buffer,dok:bool = buffer.try_new(da)
  branch dok loop(dr,dt,do,du,db,dp,dn,dm,dd) fail_digests(dr,dt,do,dm,dd)
block fail_digests(fdr:readbuf,fdt:readbuf,fdo:mutbuf,fdm:buffer,fdd:buffer)
  _ = owner.drop(fdd)
  _ = owner.drop(fdm)
  fdc:u32 = const 4294966931
  ret(fdc)
block loop(lr:readbuf,lt:readbuf,lo:mutbuf,lu:u64,lb:u64,lp:u64,ln:u64,lm:buffer,ld:buffer)
  lmr:readbuf = borrow.read(lm)
  ldm:mutbuf = borrow.mut(ld)
  lc:u32 = call(lr,lt,lmr,ldm,lb,lp,ln) {"function":"receipt_candidates"}
  _ = loan.end(ldm)
  _ = loan.end(lmr)
  lz:u32 = const 0
  lok:bool = compare.eq(lc,lz)
  branch lok commit(lr,lt,lo,lu,ln,lm,ld) candidate_error(lr,lt,lo,lm,ld,lc)
block candidate_error(xr:readbuf,xt:readbuf,xo:mutbuf,xm:buffer,xd:buffer,xc:u32)
  _ = owner.drop(xd)
  _ = owner.drop(xm)
  ret(xc)
block commit(kr:readbuf,kt:readbuf,ko:mutbuf,ku:u64,kn:u64,km:buffer,kd:buffer)
  kmr:readbuf = borrow.read(km)
  kdr:readbuf = borrow.read(kd)
  kc:u32 = call(kt,kmr,kdr,ko,ku,kn) {"function":"receipt_commit"}
  _ = loan.end(kdr)
  _ = loan.end(kmr)
  _ = owner.drop(kd)
  _ = owner.drop(km)
  ret(kc)
block failed(fr:readbuf,ft:readbuf,fo:mutbuf,fm:buffer)
  _ = owner.drop(fm)
  fc:u32 = const 4294966931
  ret(fc)
block invalid(ir:readbuf,it:readbuf,io:mutbuf)
  ic:u32 = const 4294966932
  ret(ic)
end
fn receipt_owned(raw:readbuf,out:mutbuf,decode_budget:u64,receipt_budget:u64,profile:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  b:u64 = const 300000
  ok:bool = compare.eq(receipt_budget,b)
  branch ok allocate(raw,out,decode_budget,profile) budget_error(raw,out)
block allocate(ar:readbuf,ao:mutbuf,ab:u64,ap:u64)
  size:usize = const 108856
  buffer_owner:buffer,aok:bool = buffer.try_new(size)
  branch aok rank(ar,ao,ab,ap,buffer_owner) failed(ar,ao,buffer_owner)
block rank(rr:readbuf,ro:mutbuf,rb:u64,rp:u64,rt:buffer)
  rm:mutbuf = borrow.mut(rt)
  rstage:u64 = const 163640
  rc:u32 = call(rr,rm,rb,rstage,rp) {"function":"stage_owned_rank"}
  _ = loan.end(rm)
  rmin:u32 = const 656
  rmax:u32 = const 108856
  rs:bool = compare.lt(rc,rmin)
  rbig:bool = compare.gt(rc,rmax)
  rbad:bool = bool.or(rs,rbig)
  branch rbad refused(rr,ro,rt,rc) digest(rr,ro,rb,rp,rt,rc)
block digest(dr:readbuf,do:mutbuf,db:u64,dp:u64,dt:buffer,du:u32)
  dtr:readbuf = borrow.read(dt)
  dc:u32 = call(dr,dtr,do,du,db,dp) {"function":"receipt_after_rank"}
  _ = loan.end(dtr)
  _ = owner.drop(dt)
  ret(dc)
block refused(xr:readbuf,xo:mutbuf,xt:buffer,xc:u32)
  _ = owner.drop(xt)
  ret(xc)
block failed(fr:readbuf,fo:mutbuf,ft:buffer)
  _ = owner.drop(ft)
  fc:u32 = const 4294966931
  ret(fc)
block budget_error(br:readbuf,bo:mutbuf)
  bc:u32 = const 4294966934
  ret(bc)
end
fn receipt_owner_128k(raw:readbuf,out:mutbuf,decode_budget:u64,receipt_budget:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  profile:u64 = const 0
  code:u32 = call(raw,out,decode_budget,receipt_budget,profile) {"function":"receipt_owned"}
  ret(code)
end
fn receipt_owner_1m(raw:readbuf,out:mutbuf,decode_budget:u64,receipt_budget:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  profile:u64 = const 1
  code:u32 = call(raw,out,decode_budget,receipt_budget,profile) {"function":"receipt_owned"}
  ret(code)
end
