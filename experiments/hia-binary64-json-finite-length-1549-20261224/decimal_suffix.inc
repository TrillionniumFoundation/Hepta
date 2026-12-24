fn to_decimal(bin_sig:u64,raw_exp:i64,regular:bool) -> (u64,i64,u64,bool) effects(trap) entry(start)
block start(bin_sig:u64,raw_exp:i64,regular:bool)
  izero:i64 = const() {"value":0}
  ione:i64 = const() {"value":1}
  raw_bias:i64 = const() {"value":1075}
  log10_2:i64 = const() {"value":315653}
  log10_adjust:i64 = const() {"value":131072}
  log10_shift:i64 = const() {"value":20}
  log2_10:i64 = const() {"value":217707}
  log2_shift:i64 = const() {"value":16}
  base_shift:i64 = const() {"value":7}
  bin_exp:i64 = int.sub.wrap(raw_exp,raw_bias)
  pexp:i64 = int.mul.wrap(bin_exp,log10_2)
  adjust:i64 = select(regular,izero,log10_adjust)
  shifted_exp:i64 = int.sub.wrap(pexp,adjust)
  dec_exp:i64 = int.shr.checked(shifted_exp,log10_shift)
  negexp:i64 = int.sub.wrap(izero,dec_exp)
  k:i64 = int.sub.wrap(negexp,ione)
  powbin_raw:i64 = int.mul.wrap(k,log2_10)
  powbin:i64 = int.shr.checked(powbin_raw,log2_shift)
  shift0:i64 = int.add.wrap(bin_exp,powbin)
  shift_signed:i64 = int.add.wrap(shift0,base_shift)
  shift:u64 = int.cast(shift_signed) {"mode":"wrap"}
  ph:u64,pl:u64 = call(k) {"function":"pow10_pair"}
  scaled:u64 = int.shl.checked(bin_sig,shift)
  product_hi:u64,product_lo:u64 = call(ph,pl,scaled) {"function":"mul192"}
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  six:u64 = const() {"value":6}
  seven:u64 = const() {"value":7}
  ten:u64 = const() {"value":10}
  left58:u64 = const() {"value":58}
  max:u64 = const() {"value":18446744073709551615}
  half_bias_regular:u64 = const() {"value":9223372036854775814}
  half_bias_nonreg:u64 = const() {"value":9223372036854775807}
  quarter:u64 = const() {"value":4611686018427387904}
  two:u64 = const() {"value":2}
  integral0:u64 = int.shr.checked(product_hi,six)
  flo:u64 = int.shr.checked(product_lo,six)
  fhi:u64 = int.shl.checked(product_hi,left58)
  fractional:u64 = bit.or(fhi,flo)
  half_shift:u64 = int.sub.wrap(seven,shift)
  halfbase:u64 = int.shr.checked(ph,half_shift)
  lowbit:u64 = bit.and(bin_sig,one)
  even:u64 = int.sub.wrap(one,lowbit)
  extra_even:u64 = select(regular,even,zero)
  half_ulp:u64 = int.add.wrap(halfbase,extra_even)
  sum:u64 = int.add.wrap(fractional,half_ulp)
  round_up:bool = compare.lt(sum,fractional)
  half_down_nonreg:u64 = int.shr.checked(half_ulp,one)
  half_down:u64 = select(regular,half_ulp,half_down_nonreg)
  round_down:bool = compare.gt(half_down,fractional)
  inc:u64 = select(round_up,one,zero)
  integral:u64 = int.add.wrap(integral0,inc)
  digit_reg0:u64 = call(fractional,ten,half_bias_regular) {"function":"muladd128"}
  quarter_case:bool = compare.eq(fractional,quarter)
  digit_reg:u64 = select(quarter_case,two,digit_reg0)
  digit_nr0:u64 = call(fractional,ten,half_bias_nonreg) {"function":"muladd128"}
  nr_delta:u64 = int.sub.wrap(fractional,half_down_nonreg)
  digit_nr_low:u64 = call(nr_delta,ten,max) {"function":"muladd128"}
  nr_low_greater:bool = compare.gt(digit_nr_low,digit_nr0)
  digit_nr:u64 = select(nr_low_greater,digit_nr_low,digit_nr0)
  digit:u64 = select(regular,digit_reg,digit_nr)
  short:bool = bool.or(round_up,round_down)
  has_last:bool = bool.not(short)
  ret(integral,dec_exp,digit,has_last)
end
fn normalize_subnormal(sig:u64,exp:i64,last:u64,has_last:bool) -> (u64,i64,u64,bool) effects(trap) entry(start)
block start(sig:u64,exp:i64,last:u64,has_last:bool)
  zero:u64 = const() {"value":0}
  ten:u64 = const() {"value":10}
  sig10:u64 = int.mul.wrap(sig,ten)
  last_part:u64 = select(has_last,last,zero)
  dec_sig:u64 = int.add.wrap(sig10,last_part)
  nonzero:bool = compare.ne(dec_sig,zero)
  branch nonzero grow(dec_sig,exp,zero) invalid()
block invalid()
  z0:u64 = const() {"value":0}
  z1:i64 = const() {"value":0}
  zb:bool = const() {"value":false}
  ret(z0,z1,z0,zb)
block grow(v:u64,e:i64,count:u64)
  threshold:u64 = const() {"value":1000000000000000}
  below:bool = compare.lt(v,threshold)
  bound:u64 = const() {"value":16}
  fits:bool = compare.lt(count,bound)
  need:bool = bool.and(below,fits)
  branch need step(v,e,count) finish_check(v,e,below)
block step(sv:u64,se:i64,sc:u64)
  t10:u64 = const() {"value":10}
  i1:i64 = const() {"value":1}
  u1:u64 = const() {"value":1}
  grown:u64 = int.mul.wrap(sv,t10)
  en:i64 = int.sub.wrap(se,i1)
  cn:u64 = int.add.wrap(sc,u1)
  jump grow(grown,en,cn)
block finish_check(fv:u64,fe:i64,fb:bool)
  branch fb invalid() done(fv,fe)
block done(dv:u64,de:i64)
  d10:u64 = const() {"value":10}
  dzero:u64 = const() {"value":0}
  dsig:u64 = int.div.checked(dv,d10)
  dlast:u64 = int.rem.checked(dv,d10)
  dhas:bool = compare.ne(dlast,dzero)
  ret(dsig,de,dlast,dhas)
end
fn binary64_decimal(bits:u64) -> (u64,i64,u64,bool) effects(trap) entry(start)
block start(bits:u64)
  shift:u64 = const() {"value":52}
  frac_mask:u64 = const() {"value":4503599627370495}
  exp_mask:u64 = const() {"value":2047}
  zero:u64 = const() {"value":0}
  exp0:u64 = int.shr.checked(bits,shift)
  exp:u64 = bit.and(exp0,exp_mask)
  frac:u64 = bit.and(bits,frac_mask)
  exp_zero:bool = compare.eq(exp,zero)
  frac_zero:bool = compare.eq(frac,zero)
  special:bool = compare.eq(exp,exp_mask)
  is_zero:bool = bool.and(exp_zero,frac_zero)
  empty:bool = bool.or(is_zero,special)
  branch empty empty_result() select_path(exp,frac,exp_zero)
block empty_result()
  ez:u64 = const() {"value":0}
  ei:i64 = const() {"value":0}
  eb:bool = const() {"value":false}
  ret(ez,ei,ez,eb)
block select_path(pe:u64,pf:u64,pz:bool)
  branch pz subnormal(pf) normal(pe,pf)
block subnormal(sf:u64)
  se:i64 = const() {"value":1}
  sr:bool = const() {"value":true}
  ssig:u64,sexp:i64,sdig:u64,shas:bool = call(sf,se,sr) {"function":"to_decimal"}
  nsig:u64,nexp:i64,ndig:u64,nhas:bool = call(ssig,sexp,sdig,shas) {"function":"normalize_subnormal"}
  ret(nsig,nexp,ndig,nhas)
block normal(ne:u64,nf:u64)
  hidden:u64 = const() {"value":4503599627370496}
  nzero:u64 = const() {"value":0}
  ns:u64 = bit.or(nf,hidden)
  reg:bool = compare.ne(nf,nzero)
  ne_signed:i64 = int.cast(ne) {"mode":"wrap"}
  rsig:u64,rexp:i64,rdig:u64,rhas:bool = call(ns,ne_signed,reg) {"function":"to_decimal"}
  ret(rsig,rexp,rdig,rhas)
end
fn decimal_sig(bits:u64) -> (u64) effects(trap) entry(start)
block start(bits:u64)
  sig:u64,exp:i64,last:u64,has:bool = call(bits) {"function":"binary64_decimal"}
  ret(sig)
end
fn decimal_exp(bits:u64) -> (i64) effects(trap) entry(start)
block start(bits:u64)
  sig:u64,exp:i64,last:u64,has:bool = call(bits) {"function":"binary64_decimal"}
  ret(exp)
end
fn decimal_last(bits:u64) -> (u64) effects(trap) entry(start)
block start(bits:u64)
  sig:u64,exp:i64,last:u64,has:bool = call(bits) {"function":"binary64_decimal"}
  ret(last)
end
fn decimal_has_last(bits:u64) -> (bool) effects(trap) entry(start)
block start(bits:u64)
  sig:u64,exp:i64,last:u64,has:bool = call(bits) {"function":"binary64_decimal"}
  ret(has)
end
fn trailing_decimal_zeros(input:u64) -> (u64) effects(trap) entry(start)
block start(input:u64)
  zero:u64 = const() {"value":0}
  nonzero:bool = compare.ne(input,zero)
  branch nonzero loop(input,zero) done(zero)
block loop(v:u64,count:u64)
  ten:u64 = const() {"value":10}
  z:u64 = const() {"value":0}
  rem:u64 = int.rem.checked(v,ten)
  ends_zero:bool = compare.eq(rem,z)
  branch ends_zero next(v,count) done(count)
block next(nv:u64,ncount:u64)
  nten:u64 = const() {"value":10}
  one:u64 = const() {"value":1}
  div:u64 = int.div.checked(nv,nten)
  inc:u64 = int.add.wrap(ncount,one)
  jump loop(div,inc)
block done(result:u64)
  ret(result)
end
fn json_finite_length(bits:u64) -> (u32) effects(trap) entry(start)
block start(bits:u64)
  shift:u64 = const() {"value":52}
  exp_mask:u64 = const() {"value":2047}
  mag_mask:u64 = const() {"value":9223372036854775807}
  sign_mask:u64 = const() {"value":9223372036854775808}
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  exp0:u64 = int.shr.checked(bits,shift)
  exp:u64 = bit.and(exp0,exp_mask)
  mag:u64 = bit.and(bits,mag_mask)
  sign:u64 = bit.and(bits,sign_mask)
  negative:bool = compare.ne(sign,zero)
  signlen:u64 = select(negative,one,zero)
  special:bool = compare.eq(exp,exp_mask)
  branch special refused() finite(bits,mag,signlen)
block refused()
  fail:u32 = const() {"value":4294967295}
  ret(fail)
block finite(fb:u64,fmag:u64,fsign:u64)
  fzero:u64 = const() {"value":0}
  is_zero:bool = compare.eq(fmag,fzero)
  branch is_zero zero_value(fsign) nonzero(fb,fsign)
block zero_value(zsign:u64)
  zero_three:u64 = const() {"value":3}
  llen:u64 = int.add.wrap(zsign,zero_three)
  result:u32 = int.cast(llen) {"mode":"wrap"}
  ret(result)
block nonzero(nb:u64,nsign:u64)
  sig:u64,dexp:i64,dlast:u64,dhas:bool = call(nb) {"function":"binary64_decimal"}
  nzero:u64 = const() {"value":0}
  nz:bool = compare.ne(sig,nzero)
  branch nz length_calc(sig,dexp,dhas,nsign) refused()
block length_calc(lsig:u64,lexp:i64,lhas:bool,lsign:u64)
  threshold:u64 = const() {"value":1000000000000000}
  lone:u64 = const() {"value":1}
  lzero:u64 = const() {"value":0}
  sixteen:u64 = const() {"value":16}
  seventeen:u64 = const() {"value":17}
  iextra_base:i64 = const() {"value":15}
  iminus5:i64 = const() {"value":-5}
  imax15:i64 = const() {"value":15}
  izero:i64 = const() {"value":0}
  ione:i64 = const() {"value":1}
  ithree:i64 = const() {"value":3}
  extra:bool = compare.ge(lsig,threshold)
  extra_num:u64 = select(extra,lone,lzero)
  extra_i:i64 = int.cast(extra_num) {"mode":"wrap"}
  normalized0:i64 = int.add.wrap(lexp,iextra_base)
  normalized:i64 = int.add.wrap(normalized0,extra_i)
  trailing:u64 = call(lsig) {"function":"trailing_decimal_zeros"}
  numdigits:u64 = int.sub.wrap(sixteen,trailing)
  diglen:u64 = select(lhas,seventeen,numdigits)
  len0:u64 = int.add.wrap(extra_num,diglen)
  digits:u64 = int.sub.wrap(len0,lone)
  digits_i:i64 = int.cast(digits) {"mode":"wrap"}
  minus1:i64 = int.sub.wrap(digits_i,ione)
  in_fixed_low:bool = compare.ge(normalized,iminus5)
  in_fixed_high:bool = compare.le(normalized,imax15)
  fixed:bool = bool.and(in_fixed_low,in_fixed_high)
  pad_integer:bool = compare.le(minus1,normalized)
  integer_len_i:i64 = int.add.wrap(normalized,ithree)
  integral_len:u64 = int.cast(integer_len_i) {"mode":"wrap"}
  internal_decimal_len:u64 = int.add.wrap(digits,lone)
  nonnegative:bool = compare.ge(normalized,izero)
  before_digits:i64 = int.sub.wrap(ione,normalized)
  before_digits_u:u64 = int.cast(before_digits) {"mode":"wrap"}
  leading_zero_len:u64 = int.add.wrap(before_digits_u,digits)
  nonpad_fixed:u64 = select(nonnegative,internal_decimal_len,leading_zero_len)
  fixed_len:u64 = select(pad_integer,integral_len,nonpad_fixed)
  absneg:i64 = int.sub.wrap(izero,normalized)
  abs_exp:i64 = select(nonnegative,normalized,absneg)
  i10:i64 = const() {"value":10}
  i100:i64 = const() {"value":100}
  exp_two:bool = compare.ge(abs_exp,i10)
  exp_three:bool = compare.ge(abs_exp,i100)
  exp_inc1:u64 = select(exp_two,lone,lzero)
  exp_inc2:u64 = select(exp_three,lone,lzero)
  three:u64 = const() {"value":3}
  exp_len0:u64 = int.add.wrap(three,exp_inc1)
  exp_len:u64 = int.add.wrap(exp_len0,exp_inc2)
  has_point:bool = compare.gt(digits,lone)
  point_len:u64 = select(has_point,lone,lzero)
  sci0:u64 = int.add.wrap(digits,point_len)
  scientific_len:u64 = int.add.wrap(sci0,exp_len)
  body_len:u64 = select(fixed,fixed_len,scientific_len)
  total:u64 = int.add.wrap(body_len,lsign)
  result_len:u32 = int.cast(total) {"mode":"wrap"}
  ret(result_len)
end
