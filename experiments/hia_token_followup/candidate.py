"""Derive a pure HIA word loop by changing the existing loop's slow paths."""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def between(text, first, following):
    return text[text.index(first):text.index(following, text.index(first)+1)]


def replace(text, source, target):
    if text.count(source) != 1:
        raise ValueError("expected a unique source fragment")
    return text.replace(source, target)


def const(name, value):
    return '  %s:u64 = const() {"value":%d}\n' % (name, value)


def repeat(name, byte):
    return const(name, byte * 0x0101010101010101)


def source():
    text = (HERE.parent / "hia_token_optimized/swar.hepta").read_text()
    text = replace(text, "fn swar_tokens(", "fn extended_tokens(")
    # A forced stop after seven lanes may split a long name. On a slow exit
    # scan full identifier-continuation bytes, including dots and underscores.
    text = replace(text, "block name(ns:", """block name(nsrc:readbuf,npos:usize,num:u64)
  nlimit:usize = buffer.len(nsrc)
  nleft:usize = int.sub.wrap(nlimit,npos)
  width8:usize = const() {"value":8}
  can_extend:bool = compare.ge(nleft,width8)
  branch can_extend extend(nsrc,npos,num) name_byte(nsrc,npos,num)
block extend(buf:readbuf,idx:usize,total:u64)
  word64:u64 = buffer.load.u64.le(buf,idx)
""" + repeat("low_seven", 127) + """  ascii_bytes:u64 = bit.and(word64,low_seven)
""" + repeat("case_mask", 95) + """  folded:u64 = bit.and(word64,case_mask)
""" + repeat("left_a", 63) + """  add_left:u64 = int.add.wrap(folded,left_a)
""" + repeat("right_z", 37) + """  add_right:u64 = int.add.wrap(folded,right_z)
  letters_mask:u64 = bit.xor(add_left,add_right)
""" + repeat("left_zero", 80) + """  add_zero:u64 = int.add.wrap(ascii_bytes,left_zero)
""" + repeat("right_nine", 70) + """  add_nine:u64 = int.add.wrap(ascii_bytes,right_nine)
  digits_mask:u64 = bit.xor(add_zero,add_nine)
  alnum_mask:u64 = bit.or(letters_mask,digits_mask)
  other_mask:u64 = bit.not(alnum_mask)
""" + repeat("dot_mask", 46) + """  diff_dot:u64 = bit.xor(ascii_bytes,dot_mask)
  no_dot:u64 = int.add.wrap(diff_dot,low_seven)
  diff_bar:u64 = bit.xor(ascii_bytes,case_mask)
  no_bar:u64 = int.add.wrap(diff_bar,low_seven)
  ordinary_mask:u64 = bit.and(no_bar,no_dot)
  rejected:u64 = bit.and(ordinary_mask,other_mask)
  name_stops:u64 = bit.or(rejected,word64)
""" + stop("ext", "name_stops") + """  stop_pos:usize = int.add.wrap(idx,ext_length)
  last_lane:bool = compare.eq(ext_amount,ext_seven)
  branch last_lane name(buf,stop_pos,total) step(buf,stop_pos,total)
block name_byte(ns:""")
    # Length >=8 is checked before each word. At a forced stop, process
    # byte seven again even when it is a quote, backslash or digit.
    text = replace(text, "  branch qresume step(qbuf,qtail,qnew) string_read(qbuf,qadvance,qtotal)",
                   """  branch qresume step(qbuf,qtail,qnew) quote_retry(qbuf,qpos,qtotal,qamount)
block quote_retry(fbuf:readbuf,fpos:usize,fnum:u64,fconsumed:u64)
  flength:usize = int.cast(fconsumed) {"mode":"wrap"}
  fnext:usize = int.add.wrap(fpos,flength)
  fseven:u64 = const() {"value":7}
  fforced:bool = compare.eq(fconsumed,fseven)
  branch fforced string(fbuf,fnext,fnum) string_read(fbuf,fnext,fnum)""")
    text = replace(text, between(text, "  dmore:bool", "block number_look"), """  dleft:usize = int.sub.wrap(dn,dp)
  dwidth:usize = const() {"value":8}
  dwide:bool = compare.ge(dleft,dwidth)
  branch dwide digit_span(ds,dp,dc) short_number(ds,dp,dc)
block short_number(dsource:readbuf,dpos:usize,dcount:u64)
  dlen:usize = buffer.len(dsource)
  dmore:bool = compare.lt(dpos,dlen)
  branch dmore number_look(dsource,dpos,dcount) done(dcount)
block digit_span(dbuf:readbuf,didx:usize,dtotal:u64)
  dword:u64 = buffer.load.u64.le(dbuf,didx)
""" + repeat("dmask", 127) + """  dascii:u64 = bit.and(dword,dmask)
""" + repeat("dlower", 80) + """  dstart:u64 = int.add.wrap(dascii,dlower)
""" + repeat("dupper", 70) + """  dend:u64 = int.add.wrap(dascii,dupper)
  dnumbers:u64 = bit.xor(dstart,dend)
  dboundary:u64 = bit.not(dnumbers)
  dnonname:u64 = bit.or(dboundary,dword)
""" + stop("dec", "dnonname") + """  dadvance:usize = int.add.wrap(didx,dec_length)
  dstop:bool = compare.lt(dec_amount,dec_seven)
  branch dstop step(dbuf,dadvance,dtotal) number_next(dbuf,dadvance,dtotal)
""")
    # If a symbol or whitespace was just consumed, take one optional
    # ASCII space from the remaining input without entering the full lexer.
    text = replace(text, "  branch forward step(ps,pp,combined) rare(ps,pp,pc,pb,common,combined)", """  branch forward skip(ps,pp,combined) rare(ps,pp,pc,pb,common,combined)
block skip(msrc:readbuf,mpos:usize,mcount:u64)
  mchar:u8 = buffer.load(msrc,mpos)
  mspace:u8 = const() {"value":32}
  mblank:bool = compare.eq(mchar,mspace)
  mstep:usize = const() {"value":1}
  mnext:usize = int.add.wrap(mpos,mstep)
  mreal:usize = select(mblank,mnext,mpos)
  mlen:usize = buffer.len(msrc)
  mmore:bool = compare.lt(mreal,mlen)
  branch mmore step(msrc,mreal,mcount) done(mcount)""")
    return text


def stop(prefix, mask):
    return (const("v_seven", 7) + """  v_classes:u64 = int.shr.checked(MASK,v_seven)
""" + repeat("v_one", 1) + """  v_stops:u64 = bit.and(v_classes,v_one)
""" + const("v_last", 1 << 56) + """  v_forced:u64 = bit.or(v_stops,v_last)
""" + const("v_nil", 0) + """  v_minus:u64 = int.sub.wrap(v_nil,v_forced)
  v_chosen:u64 = bit.and(v_minus,v_forced)
""" + const("v_coeff", 0x0001020304050607) + """  v_lookup:u64 = int.mul.wrap(v_chosen,v_coeff)
""" + const("v_shift", 56) + """  v_amount:u64 = int.shr.checked(v_lookup,v_shift)
  v_length:usize = int.cast(v_amount) {"mode":"wrap"}
""").replace("MASK", mask).replace("v_", prefix+"_")

if __name__ == "__main__":
    print(source(), end="")
