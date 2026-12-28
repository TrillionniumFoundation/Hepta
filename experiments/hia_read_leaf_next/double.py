"""Two independent word loads and a combined prefix count."""
import re
from source import rewrite,replace

def pair():
    t=rewrite(True,True,True)
    for name,old,new in (("pwidth",8,16),("qmin",8,16),("pbwidth",24,32)):
        t=replace(t,f'{name}:usize = const() {{"value":{old}}}',f'{name}:usize = const() {{"value":{new}}}')
    first=t[t.index("  v_word:u64"):t.index("  v_shift7:u64")]
    second=''.join(l for l in first.splitlines(True) if "const()" not in l)
    vals={l.strip().split(':')[0] for l in second.splitlines()}
    second=re.sub(r'\b(v_\w+)',lambda m:'z'+m[0] if m[0] in vals else m[0],second)
    second=second.replace('psrc,pidx','psrc,zwidx').replace('v_advance_mask,prior','v_advance_mask,v_next_prior')
    middle='''  v_width:usize = const() {"value":8}
  zwidx:usize = int.add.wrap(pidx,v_width)
'''
    end='''  zfirstok:bool = compare.eq(v_stops,v_nil)
  zkept:u64 = select(zfirstok,zv_starts,v_nil)
  zcuts:u64 = bit.and(v_starts,v_highmask)
  zsecond:u64 = bit.and(zkept,v_highmask)
  v_shift7:u64 = const() {"value":7}
  zshift:u64 = int.shr.checked(zsecond,v_shift7)
  zfirst:u64 = int.shr.checked(zcuts,v_shift7)
  zcombined:u64 = int.add.wrap(zfirst,zshift)
  ztotals:u64 = int.mul.wrap(zcombined,v_ones)
  zsum:u64 = int.shr.checked(ztotals,v_shift56)
  zcount:u64 = int.add.wrap(ptotal,zsum)
  znext:usize = int.add.wrap(zwidx,v_width)
  zlen:usize = buffer.len(psrc)
  zrem:usize = int.sub.wrap(zlen,znext)
  zwidth:usize = const() {"value":16}
  zstart:usize = select(zfirstok,zwidx,pidx)
  zdanger:u64 = select(zfirstok,zv_stops,v_stops)
  zscan:bool = compare.ge(zrem,zwidth)
  zclean:bool = compare.eq(zdanger,v_nil)
  zagain:bool = bool.and(zscan,zclean)
  branch zagain bulk(psrc,znext,zcount,zv_next_prior) partial(psrc,zstart,zcount,zv_next_prior,zdanger)
'''
    return t[:t.index("  v_word:u64")]+first+middle+second+end+t[t.index("block partial("):]
