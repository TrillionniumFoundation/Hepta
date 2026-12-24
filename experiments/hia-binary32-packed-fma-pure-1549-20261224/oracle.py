"""Independent exact signed dyadic binary32 single-round fused oracle, lane pack."""
import random,math
S=1<<31;F=(1<<23)-1;INF=0x7f800000;NAN=0x7fc00000;MASK=(1<<32)-1
def finite(bits):
 m=bits&(S-1);e=m>>23;f=m&F
 return (-(f if not e else (1<<23)|f) if bits&S else (f if not e else (1<<23)|f),-149 if not e else e-150)
def pack(v,power,zsign=0):
 if not v:return zsign
 sign=S if v<0 else 0;n=abs(v);quantum=max(-149,n.bit_length()-1+power-23);delta=quantum-power
 if delta>0:
  q,r=divmod(n,1<<delta);half=1<<(delta-1);q+=int(r>half or (r==half and q&1))
 else:q=n<<(-delta)
 if q<(1<<23):return sign|q
 if q==1<<24:q>>=1;quantum+=1
 e=quantum+150;return sign|INF if e>=255 else sign|(e<<23)|(q&F)
def oracle(a,b,c):
 am=a&(S-1);bm=b&(S-1);cm=c&(S-1);ps=(a^b)&S;cs=c&S
 if any(m>INF for m in (am,bm,cm)) or ((am==INF or bm==INF) and (am==0 or bm==0)) or ((am==INF or bm==INF) and cm==INF and ps!=cs):return NAN
 if am==INF or bm==INF:return ps|INF
 if cm==INF:return c
 u,ue=finite(a);v,ve=finite(b);w,we=finite(c);prod=u*v;pe=ue+ve;common=min(pe,we);total=(prod<<(pe-common))+(w<<(we-common));return pack(total,common,ps if prod==0 and w==0 and ps==cs else 0)
def separate(a,b,c):
 p=oracle(a,b,0)
 if p&(S-1)==0:p=(a^b)&S
 return oracle(p,0x3f800000,c)
def datasets():
 rng=random.Random(0x463332464d41)
 mags=[0,1,2,3,F-1,F,1<<23,(1<<23)+1,0x3effffff,0x3f000000,0x3f7fffff,0x3f800000,0x3f800001,0x3fc00000,0x40000000,INF-2,INF-1,INF,INF+1,INF|(1<<22),(1<<31)-1]
 edges=[m|s for s in (0,S) for m in mags]
 literal=[(INF-1,0x40000000,(INF-1)|S),(0x3f800001,0x3f7ffffe,S|0x3f800000),(1,0x3f000000,1),(1,0x3f000000,S|1),(0x3f800003,0x3fc00000,1),(0x3f800001,0x3fc00000,S|1)]
 cart=[(a,b,c) for a in edges for b in edges for c in edges];strat=[]
 for e in range(255):
  for delta in (-2,-1,0,1,2):
   x=(e<<23)|rng.getrandbits(23);y=(127<<23)|rng.getrandbits(23);ce=max(0,min(254,e+delta));w=(ce<<23)|rng.getrandbits(23);strat.extend([(x,y,w),(x,y,w|S),(x|S,y,w)])
 cancellation=[]
 for e in range(255):
  for target in (127,149,254,381):
   eb=target-e
   if 0<=eb<=254:
    a=(e<<23)|rng.getrandbits(23);b=(eb<<23)|rng.getrandbits(23);p=oracle(a,b,0)
    if 0<p<INF:
     for off in (-1,0,1):
      c=p+off
      if 0<=c<INF:cancellation.extend([(a,b,c|S),(a|S,b,c)])
 rnd=[(rng.getrandbits(32),rng.getrandbits(32),rng.getrandbits(32)) for _ in range(65536)]
 return [('explicit_fused_cases',literal),('signed_edge_cartesian',cart),('every_exponent_and_alignment',strat),('exact_product_residual_cancellation',cancellation),('seeded_random',rnd)]
def packed(a,b,c):
 return oracle(a&MASK,b&MASK,c&MASK)|(oracle(a>>32,b>>32,c>>32)<<32)
def pair_rows():
 groups=datasets();scalar=[x for _,g in groups for x in g];n=len(scalar);step=next(s for s in (5,7,11,13,17,19) if math.gcd(s,n)==1)
 rows=[]
 def combine(a,b):return tuple(a[i]|(b[i]<<32) for i in range(3))
 for i,a in enumerate(scalar):rows.append(combine(a,scalar[(step*i+73)%n]))
 fixed=scalar[0];nan=next(v for v in scalar if oracle(*v)==NAN)
 for i in range(0,n,max(1,n//1024)):
  for f in (fixed,nan):rows.extend((combine(f,scalar[i]),combine(scalar[i],f)))
 return groups,step,rows
