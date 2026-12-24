"""Exact FP32 nonfused arithmetic via a fixed 2^-149 integer representation; no FP64."""
import random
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

def exact(op,a,b):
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
 rows.extend((rng.getrandbits(32),rng.getrandbits(32)) for _ in range(4096));return rows
