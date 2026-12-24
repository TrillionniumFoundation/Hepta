"""Independent integer-minimum-subnormal-unit ordered reference and explicit raw fields total order."""
import random
from raw import PRED,TYPES

def params(w):return (23,8) if w==32 else (52,11)
def total(w,a,b):
 p,e=params(w);m=(1<<w)-1;a&=m;b&=m
 def fields(x):return (x>>(w-1), (x>>p)&((1<<e)-1),x&((1<<p)-1))
 sa,ea,fa=fields(a);sb,eb,fb=fields(b)
 if a==b:return 1
 if sa!=sb:return 0 if sa else 2
 return 0 if (((ea,fa)>(eb,fb)) if sa else ((ea,fa)<(eb,fb))) else 2

def ordered(w,a,b):
 p,e=params(w);sign=1<<(w-1);mask=sign-1;mx=(1<<e)-1;inf=mx<<p;am=a&mask;bm=b&mask
 if am>inf or bm>inf:return PRED['unordered']
 def integer(x):
  s=-1 if x&sign else 1;m=x&mask;ex=m>>p;f=m&((1<<p)-1);v=(1<<(mx+p+2)) if m==inf else f if ex==0 else ((1<<p)|f)<<(ex-1);return s*v
 av,bv=integer(a),integer(b)
 return sum(PRED[k] for k,yes in [('eq',av==bv),('lt',av<bv),('le',av<=bv),('gt',av>bv),('ge',av>=bv)] if yes)

def pairs(w):
 p,e=params(w);sign=1<<(w-1);inf=((1<<e)-1)<<p;frac=(1<<p)-1;one=((1<<(e-1))-1)<<p
 mags=[0,1,2,frac-1,frac,1<<p,(1<<p)+1,one-1,one,one+1,inf-1,inf,inf+1,inf+(1<<(p-1))-1,inf+(1<<(p-1)),inf+(1<<(p-1))+1,inf+frac];edges=[v|s for v in mags for s in (0,sign)];r=[(a,b) for a in edges for b in edges];rng=random.Random(0x434f4d500000+w)
 for exp in range(1<<e):
  for f in (0,1,1<<(p-1),frac):
   a=exp<<p|f;b=exp<<p|min(f+1,frac);r.extend([(a,b),(a|sign,b|sign),(a,a|sign)])
 r.extend((rng.getrandbits(w),rng.getrandbits(w)) for _ in range(4096));return r

def fixtures():
 for typ,(w,n,c) in TYPES.items():
  for op in (*PRED,'raw_total_cmp'):
   ret='order' if n==1 and op=='raw_total_cmp' else 'order2' if op=='raw_total_cmp' else 'bool' if n==1 else 'mask2';source=(f'hia-numeric-compare.v1 {typ}\nfn entry(a:{c},b:{c}) -> {ret}\n  x:{typ} = fp.from_bits(a)\n  y:{typ} = fp.from_bits(b)\n  r:{ret} = fp.{op}(y,x)\n  ret(r)\nend\n').encode();yield typ+'_'+op,typ,op,source

def typed_cases(typ,op):
 w,n,_=TYPES[typ];r=pairs(w);rng=random.Random(0x545950000+w+n*8+len(op));
 for i in range(256):
  x,y=r[(i*19+37)%len(r)] if i<128 else (rng.getrandbits(w),rng.getrandbits(w));xx,yy=r[(i*31+127)%len(r)] if i<128 else (rng.getrandbits(w),rng.getrandbits(w));va=[x] if n==1 else [x,xx];vb=[y] if n==1 else [y,yy];result=0
  for lane,(a,b) in enumerate(zip(va,vb)):
   v=total(w,b,a) if op=='raw_total_cmp' else int(bool(ordered(w,b,a)&PRED[op]));result|=v<<(2*lane if op=='raw_total_cmp' else lane)
  flat=[x,y] if n==1 else [x|(xx<<32),y|(yy<<32)] if w==32 else [x,xx,y,yy];yield flat,result
