#!/usr/bin/env python3
"""Pure HIA limbs plus exact compressed zmij 1.0.23 powers of ten.

Adapted from David Tolnay's MIT-licensed Rust zmij, itself a port of Victor
Zverovich's C++ implementation; preserve original MIT notice alongside source.
Compressed normalized pow10 algorithm credits Dougall Johnson as upstream.
Only exact immutable input source is accepted; no external source fetching.
"""
import argparse,hashlib,json,re
from pathlib import Path
PIN='0bdb8cd6a8835af08b5ca60956df283732f1b5aa940c750b1ec5dc78bf245b61'
MASK=(1<<64)-1
PRELUDE='''hia-asm.v1 hepta.hia.program.v8 binary64_decimal_limbs
exports(mul128_hi,mul128_lo,muladd128_hi,mul192_hi,mul192_lo,pow10_hi,pow10_lo)
fn mul128(x:u64,y:u64) -> (u64,u64) effects(trap) entry(start)
block start(x:u64,y:u64)
  mask:u64 = const() {"value":4294967295}
  shift:u64 = const() {"value":32}
  x0:u64 = bit.and(x,mask)
  x1:u64 = int.shr.checked(x,shift)
  y0:u64 = bit.and(y,mask)
  y1:u64 = int.shr.checked(y,shift)
  p00:u64 = int.mul.wrap(x0,y0)
  p01:u64 = int.mul.wrap(x0,y1)
  p10:u64 = int.mul.wrap(x1,y0)
  p11:u64 = int.mul.wrap(x1,y1)
  p00hi:u64 = int.shr.checked(p00,shift)
  p01lo:u64 = bit.and(p01,mask)
  p10lo:u64 = bit.and(p10,mask)
  mid0:u64 = int.add.wrap(p00hi,p01lo)
  mid:u64 = int.add.wrap(mid0,p10lo)
  carry:u64 = int.shr.checked(mid,shift)
  p01hi:u64 = int.shr.checked(p01,shift)
  p10hi:u64 = int.shr.checked(p10,shift)
  hi0:u64 = int.add.wrap(p11,p01hi)
  hi1:u64 = int.add.wrap(hi0,p10hi)
  hi:u64 = int.add.wrap(hi1,carry)
  lomid:u64 = int.shl.checked(mid,shift)
  lo0:u64 = bit.and(p00,mask)
  lo:u64 = bit.or(lomid,lo0)
  ret(hi,lo)
end
fn muladd128(x:u64,y:u64,c:u64) -> (u64) effects(trap) entry(start)
block start(x:u64,y:u64,c:u64)
  ph:u64,pl:u64 = call(x,y) {"function":"mul128"}
  sum:u64 = int.add.wrap(pl,c)
  carryb:bool = compare.lt(sum,pl)
  c_one:u64 = const() {"value":1}
  c_zero:u64 = const() {"value":0}
  carry:u64 = select(carryb,c_one,c_zero)
  result:u64 = int.add.wrap(ph,carry)
  ret(result)
end
fn mul192(xhi:u64,xlo:u64,y:u64) -> (u64,u64) effects(trap) entry(start)
block start(xhi:u64,xlo:u64,y:u64)
  ph:u64,pl:u64 = call(xhi,y) {"function":"mul128"}
  lh:u64,ll:u64 = call(xlo,y) {"function":"mul128"}
  lo:u64 = int.add.wrap(pl,lh)
  carryb:bool = compare.lt(lo,pl)
  c_one:u64 = const() {"value":1}
  c_zero:u64 = const() {"value":0}
  carry:u64 = select(carryb,c_one,c_zero)
  hi:u64 = int.add.wrap(ph,carry)
  ret(hi,lo)
end
fn mul128_hi(x:u64,y:u64) -> (u64) effects(trap) entry(start)
block start(x:u64,y:u64)
  hi:u64,lo:u64 = call(x,y) {"function":"mul128"}
  ret(hi)
end
fn mul128_lo(x:u64,y:u64) -> (u64) effects(trap) entry(start)
block start(x:u64,y:u64)
  hi:u64,lo:u64 = call(x,y) {"function":"mul128"}
  ret(lo)
end
fn muladd128_hi(x:u64,y:u64,c:u64) -> (u64) effects(trap) entry(start)
block start(x:u64,y:u64,c:u64)
  hi:u64 = call(x,y,c) {"function":"muladd128"}
  ret(hi)
end
fn mul192_hi(xhi:u64,xlo:u64,y:u64) -> (u64) effects(trap) entry(start)
block start(xhi:u64,xlo:u64,y:u64)
  hi:u64,lo:u64 = call(xhi,xlo,y) {"function":"mul192"}
  ret(hi)
end
fn mul192_lo(xhi:u64,xlo:u64,y:u64) -> (u64) effects(trap) entry(start)
block start(xhi:u64,xlo:u64,y:u64)
  hi:u64,lo:u64 = call(xhi,xlo,y) {"function":"mul192"}
  ret(lo)
end
'''
POSTLUDE='''fn pow10_compute(i:u64) -> (u64,u64) effects(trap) entry(start)
block start(i:u64)
  ten:u64 = const() {"value":10}
  stride:u64 = const() {"value":28}
  shift31:u64 = const() {"value":31}
  shift32idx:u64 = const() {"value":5}
  shift63:u64 = const() {"value":63}
  one:u64 = const() {"value":1}
  zero:u64 = const() {"value":0}
  j:u64 = int.add.wrap(i,ten)
  minor_index:u64 = int.rem.checked(j,stride)
  major_index:u64 = int.div.checked(j,stride)
  m:u64 = call(minor_index) {"function":"minor"}
  mh:u64,ml:u64 = call(major_index) {"function":"major"}
  p0hi:u64,p0lo:u64 = call(ml,m) {"function":"mul128"}
  p1hi:u64,p1lo:u64 = call(mh,m) {"function":"mul128"}
  c1:u64 = int.add.wrap(p0hi,p1lo)
  carryb:bool = compare.lt(c1,p0hi)
  carry:u64 = select(carryb,one,zero)
  c2:u64 = int.add.wrap(p1hi,carry)
  top:u64 = int.shr.checked(c2,shift63)
  unshifted:bool = compare.ne(top,zero)
  c2shift:u64 = int.shl.checked(c2,one)
  c1top:u64 = int.shr.checked(c1,shift63)
  normhi:u64 = bit.or(c2shift,c1top)
  c1shift:u64 = int.shl.checked(c1,one)
  c0top:u64 = int.shr.checked(p0lo,shift63)
  normlo:u64 = bit.or(c1shift,c0top)
  hi:u64 = select(unshifted,c2,normhi)
  prelo:u64 = select(unshifted,c1,normlo)
  fix_index:u64 = int.shr.checked(i,shift32idx)
  fix_shift:u64 = bit.and(i,shift31)
  fix_word:u64 = call(fix_index) {"function":"fixup"}
  fix_read:u64 = int.shr.checked(fix_word,fix_shift)
  fix_bit:u64 = bit.and(fix_read,one)
  lo:u64 = int.sub.wrap(prelo,fix_bit)
  ret(hi,lo)
end
fn pow10_pair(k:i64) -> (u64,u64) effects(trap) entry(start)
block start(k:i64)
  lo_bound:i64 = const() {"value":-293}
  hi_bound:i64 = const() {"value":324}
  ge_lo:bool = compare.ge(k,lo_bound)
  le_hi:bool = compare.le(k,hi_bound)
  valid:bool = bool.and(ge_lo,le_hi)
  branch valid admitted(k) refused()
block refused()
  zero:u64 = const() {"value":0}
  ret(zero,zero)
block admitted(kk:i64)
  offset:i64 = const() {"value":293}
  index_signed:i64 = int.add.wrap(kk,offset)
  index:u64 = int.cast(index_signed) {"mode":"wrap"}
  hi:u64,lo:u64 = call(index) {"function":"pow10_compute"}
  ret(hi,lo)
end
fn pow10_hi(k:i64) -> (u64) effects(trap) entry(start)
block start(k:i64)
  hi:u64,lo:u64 = call(k) {"function":"pow10_pair"}
  ret(hi)
end
fn pow10_lo(k:i64) -> (u64) effects(trap) entry(start)
block start(k:i64)
  hi:u64,lo:u64 = call(k) {"function":"pow10_pair"}
  ret(lo)
end
'''
def require(ok,reason):
    if not ok:raise ValueError(reason)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def exact_tables(path):
    raw=path.read_bytes();require(pin(raw)['sha256']==PIN,'exact zmij source required');source=raw.decode()
    def get(name):
        text=re.search(r'const '+name+r':[^=]+?= \[(.*?)\];',source,re.S).group(1);return [int(x,16) for x in re.findall(r'0x[0-9a-f]+',text)]
    minor=get('POW10_MINOR');m=get('POW10_MAJOR');major=list(zip(m[::2],m[1::2]));fix=get('POW10_FIXUPS');require((len(minor),len(major),len(fix))==(28,23,20),'exact table shapes differ');return raw,minor,major,fix
def normalized(k):
    # Independent exact rational floor of 10^k * 2^(127-floor(log2(10^k))).
    num=10**max(k,0);den=10**max(-k,0);e=num.bit_length()-den.bit_length()
    if (num<den<<e if e>=0 else (num<<(-e))<den):e-=1
    shift=127-e
    result=(num<<shift)//den if shift>=0 else num//(den<<(-shift))
    require(1<<127<=result<1<<128,'non-normalized rational result');return result
def table_reference(minor,major,fix):
    rows=[]
    for i in range(618):
        k=i-293;hi,lo=major[(i+10)//28];m=minor[(i+10)%28];product=((hi<<64)|lo)*m;top=product>>64
        if top>>127==0:top=(product<<1)>>64
        bit=(fix[i>>5]>>(i&31))&1;require(top&MASK>=bit,'original low-limb subtraction underflows');observed=top-bit;ref=normalized(k);require(observed==ref,'exact compressed/rational table mismatch '+str(k));rows.append({'k':k,'hi':ref>>64,'lo':ref&MASK,'fixup':bit})
    return rows
def selector(name,values,arity):
    ret_ty=','.join(['u64']*arity);lines=[f'fn {name}(key:u64) -> ({ret_ty}) effects() entry(b0)'];ids=[0]
    def emit(lo,hi,index,parameter):
        lines.append(f'block b{index}({parameter}:u64)')
        if lo==hi:
            v=values[lo];v=(v,) if arity==1 else v;outs=[]
            for i,n in enumerate(v):
                dest=f'v{index}_{i}';outs.append(dest);lines.append(f'  {dest}:u64 = const() {{"value":{n}}}')
            lines.append('  ret('+','.join(outs)+')');return
        mid=(lo+hi)//2;ids[0]+=1;left=ids[0];ids[0]+=1;right=ids[0];lines.append(f'  pivot{index}:u64 = const() {{"value":{mid}}}');lines.append(f'  test{index}:bool = compare.le({parameter},pivot{index})');lines.append(f'  branch test{index} b{left}({parameter}) b{right}({parameter})');emit(lo,mid,left,f'key{left}');emit(mid+1,hi,right,f'key{right}')
    emit(0,len(values)-1,0,'key');lines.append('end');return '\n'.join(lines)+'\n'
def build(path):
    raw,m,ma,fix=exact_tables(path);rows=table_reference(m,ma,fix);source=PRELUDE+selector('minor',m,1)+selector('major',ma,2)+selector('fixup',fix,1)+POSTLUDE;return source.encode(),{'schema':'hepta.audit.zmij-1.0.23-compressed-pow10-exact.v1','upstream_source':pin(raw),'original_license':'MIT','compressed_table_entries':{'minor':len(m),'major':len(ma),'fixup':len(fix)},'independent_rational_rows':rows,'exact_original_compressed_matches_all_normalized_rational_rows':True}
def main():
    p=argparse.ArgumentParser();p.add_argument('--zmij-source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();require(not a.output.exists(),'fresh output required');src,rows=build(a.zmij_source);a.output.mkdir(mode=0o700);(a.output/'binary64_decimal_limbs.hepta').write_bytes(src);(a.output/'POW10_EXACT_RATIONAL.json').write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n');print(pin(src),len(rows['independent_rational_rows']))
if __name__=='__main__':main()
