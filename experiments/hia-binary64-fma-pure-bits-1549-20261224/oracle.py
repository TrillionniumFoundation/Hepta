"""Independent exact arbitrary integer dyadic FMA; one RNE after exact sum."""
import random
S=1<<63;F=(1<<52)-1;INF=0x7ff<<52;NAN=INF|(1<<51)
def finite(bits):
 m=bits&(S-1);e=m>>52;f=m&F
 return (-(f if e==0 else (1<<52)|f) if bits&S else (f if e==0 else (1<<52)|f),-1074 if e==0 else e-1075)
def pack(n,power,zero_sign=0):
 if not n:return zero_sign
 sign=S if n<0 else 0;n=abs(n);top=n.bit_length()-1+power;quantum=max(-1074,top-52);delta=quantum-power
 if delta>0:
  q,r=divmod(n,1<<delta);half=1<<(delta-1);q+=int(r>half or (r==half and q&1))
 else:q=n<<(-delta)
 if q<(1<<52):return sign|q
 if q==1<<53:q>>=1;quantum+=1
 e=quantum+1075
 return sign|INF if e>=2047 else sign|(e<<52)|(q&F)
def oracle(a,b,c):
 am=a&(S-1);bm=b&(S-1);cm=c&(S-1);ps=(a^b)&S;cs=c&S
 if any(m>INF for m in (am,bm,cm)) or ((am==INF or bm==INF) and (am==0 or bm==0)) or ((am==INF or bm==INF) and cm==INF and ps!=cs):return NAN
 if am==INF or bm==INF:return ps|INF
 if cm==INF:return c
 av,ae=finite(a);bv,be=finite(b);cv,ce=finite(c);p=av*bv;pe=ae+be;common=min(pe,ce)
 n=(p<<(pe-common))+(cv<<(ce-common));zs=ps if p==0 and cv==0 and ps==cs else 0
 return pack(n,common,zs)
def separate(a,b,c):
 p=oracle(a,b,0)
 # Multiply's negative zero preserved separately (FMA with +0 loses sign).
 if (p&(S-1))==0:p=(a^b)&S
 return oracle(p,0x3ff0000000000000,c)
def datasets():
 rng=random.Random(0x464d41313337)
 mags=[0,1,2,3,F-1,F,1<<52,(1<<52)+1,0x3fdfffffffffffff,0x3fe0000000000000,0x3fefffffffffffff,0x3ff0000000000000,0x3ff0000000000001,0x3ff8000000000000,0x4000000000000000,INF-2,INF-1,INF,INF+1,INF|(1<<51),(1<<63)-1]
 edges=[x|s for s in (0,S) for x in mags]
 triples=[(a,b,c) for a in edges for b in edges for c in edges]
 strat=[]
 for e in range(2047):
  for delta in (-2,-1,0,1,2):
   ea=e;eb=1023;ec=max(0,min(2046,e+delta));x=(ea<<52)|rng.getrandbits(52);y=(eb<<52)|rng.getrandbits(52);w=(ec<<52)|rng.getrandbits(52)
   strat.extend([(x,y,w),(x,y,w|S),(x|S,y,w)])
 cancellation=[]
 for e in range(2047):
  for target in (1023,1074,2046,3069):
   eb=target-e
   if 0<=eb<=2046:
    a=(e<<52)|rng.getrandbits(52);b=(eb<<52)|rng.getrandbits(52);p=oracle(a,b,0)
    if 0<p<INF:
     for off in (-1,0,1):
      c=p+off
      if 0<=c<INF:cancellation.append((a,b,c|S));cancellation.append((a|S,b,c))
 extreme=[(INF-1,0x4000000000000000,(INF-1)|S),(0x3ff0000000000001,0x3feffffffffffffe,S|0x3ff0000000000000),(1,0x3fe0000000000000,1),(1,0x3fe0000000000000,S|1),(0x3ff0000000000001,0x3ff0000000000001,S|0x3ff0000000000002)]
 rnd=[(rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64)) for _ in range(65536)]
 return [('explicit_fused_not_separate',extreme),('all_signed_special_boundary_cartesian',triples),('every_exponent_and_alignment_neighbors',strat),('exact_product_rounding_residual_cancellation',cancellation),('seeded_random_triples',rnd)]
