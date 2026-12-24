"""Exact FP32 nonfused arithmetic via a fixed 2^-149 integer representation; no FP64."""
import random,math
SIGN=1<<31;INF=0x7f800000;NAN=0x7fc00000;MASK=0xffffffff;ONE=0x3f800000

def scaled(x):
 a=x&0x7fffffff;e=a>>23;fraction=a&0x7fffff
 v=fraction if e==0 else ((1<<23)|fraction)<<(e-1)
 return -v if x&SIGN else v

def rounded(n,scale,zero=0):
 if not n:return zero
 sg=SIGN if n<0 else 0;m=abs(n);top=m.bit_length()-1+scale;quant=max(-149,top-23);drop=quant-scale
 if drop>0:
  whole=m>>drop;remainder=m-(whole<<drop);half=1<<(drop-1)
  if remainder>half or (remainder==half and whole&1):whole+=1
 else:whole=m<<(-drop)
 if whole<1<<23:return sg|whole
 if whole==1<<24:whole>>=1;quant+=1
 e=quant+150
 return sg|INF if e>=255 else sg|(e<<23)|(whole&0x7fffff)

def pack_quant(q,quant,sign):
 if q<1<<23:return sign|q
 if q==1<<24:q>>=1;quant+=1
 e=quant+150;return sign|INF if e>=255 else sign|(e<<23)|(q&0x7fffff)

def exact_div(a,b):
 a&=MASK;b&=MASK;am=a&0x7fffffff;bm=b&0x7fffffff;sg=(a^b)&SIGN
 if am>INF or bm>INF or (am==bm==INF) or (am==bm==0):return NAN
 if am==INF or bm==0:return sg|INF
 if am==0 or bm==INF:return sg
 n,d=abs(scaled(a)),abs(scaled(b));top=n.bit_length()-d.bit_length()
 if (n<d<<top if top>=0 else n<<(-top)<d):top-=1
 quant=max(top-23,-149)
 if quant<0:n<<=-quant
 else:d<<=quant
 q,r=divmod(n,d);q+=int(2*r>d or (2*r==d and q&1));return pack_quant(q,quant,sg)

def exact_sqrt(a):
 a&=MASK;am=a&0x7fffffff
 if am>INF or (a&SIGN and am!=0):return NAN
 if am in (0,INF):return a
 n=scaled(a);top=(n.bit_length()-1-149)//2;quant=max(top-23,-149);shift=-149-2*quant;d=1
 if shift>=0:n<<=shift
 else:d<<=-shift
 q=math.isqrt(n//d);mid=d*(2*q+1)**2;comparison=4*n
 q+=int(comparison>mid or (comparison==mid and q&1));return pack_quant(q,quant,0)

def exact(op,a,b=None):
 if op=='sqrt':return exact_sqrt(a)
 if op=='div':return exact_div(a,b)
 a&=MASK;b&=MASK
 if op=='sub':return exact('add',a,b^SIGN)
 am=a&0x7fffffff;bm=b&0x7fffffff;sg=(a^b)&SIGN
 if am>INF or bm>INF:return NAN
 if op=='mul':
  if (am==INF or bm==INF) and (not am or not bm):return NAN
  if am==INF or bm==INF:return sg|INF
  return rounded(scaled(a)*scaled(b),-298,sg)
 if op=='add':
  if am==INF and bm==INF and sg:return NAN
  if am==INF:return a
  if bm==INF:return b
  return rounded(scaled(a)+scaled(b),-149,SIGN if a==b==SIGN else 0)
 raise ValueError(op)

def pairs():
 rng=random.Random(0x33324e4f4e465553);e=[0,1,2,3,0x7fffff,0x800000,0x800001,ONE-2,ONE-1,ONE,ONE+1,0x3f000000,0x40000000,INF-1,INF,INF+1,NAN,0x7fffffff];edges=[x|s for s in (0,SIGN) for x in e];rows=[(a,b) for a in edges for b in edges]
 for exp in range(255):
  x=exp<<23|rng.getrandbits(23);y=(254-exp)<<23|rng.getrandbits(23);rows.extend([(x,y),(x|SIGN,y),(x,y|SIGN),(x,ONE),(x|SIGN,ONE),(x,x|SIGN)])
 rows.extend((rng.getrandbits(32),rng.getrandbits(32)) for _ in range(4096))
 for ea in range(1,255):
  for delta in (-150,-149,-148,-127,-126,-125,126,127,128):
   eb=ea-delta
   if 1<=eb<=254:
    a=ea<<23|rng.getrandbits(23);b=eb<<23|rng.getrandbits(23);rows.extend([(a,b),(a|SIGN,b)])
 return rows
