"""Independent arbitrary-precision powers-of-two RNE and deterministic corpora."""
import random
S=1<<63;H=1<<52;F=H-1;INF=0x7ff<<52;MASK=(1<<64)-1
FORWARD=('u64_to_binary64_bits','i64_bits_to_binary64_bits','u64_q32_to_binary64_bits','i64_q32_to_binary64_bits')
REVERSE=('binary64_rne_u64_status','binary64_rne_u64_value','binary64_rne_u64_q32_status','binary64_rne_u64_q32_value','binary64_rne_i64_q32_status','binary64_rne_i64_q32_bits')
EXPORTS=FORWARD+REVERSE
def rne_power(n,d):
 if d<=0:return n<<(-d)
 q,r=divmod(n,1<<d);half=1<<(d-1);return q+int(r>half or (r==half and q&1))
def integer_to_bits(n,scale=0):
 if n==0:return 0
 sign=S if n<0 else 0;m=abs(n);top=m.bit_length()-1;shift=top-52;q=rne_power(m,shift)
 if q==1<<53:q>>=1;top+=1
 field=top+1023-scale
 assert 1<=field<=2046 and H<=q<2*H
 return sign|(field<<52)|(q&F)
def forward(bits):
 signed=bits-(1<<64) if bits&S else bits
 return (integer_to_bits(bits),integer_to_bits(signed),integer_to_bits(bits,32),integer_to_bits(signed,32))
def reverse_one(bits,scale,signed):
 mag=bits&(S-1);e=mag>>52;f=mag&F
 if e==2047:return (1 if f else 2,0)
 n=f if e==0 else H|f;power=(-1074 if e==0 else e-1075)+scale
 q=rne_power(n,-power);value=-q if bits&S else q
 lo=-(1<<63) if signed else 0;hi=(1<<63)-1 if signed else MASK
 return (0,value&MASK) if lo<=value<=hi else (3,0)
def reverse(bits):return (*reverse_one(bits,0,False),*reverse_one(bits,32,False),*reverse_one(bits,32,True))
def datasets():
 rng=random.Random(59244)
 forward_edges=[0,1,2,3,7,H-1,H,H+1,2*H-1,2*H,2*H+1,S-2,S-1,S,S+1,MASK-1,MASK]
 forward_edges=list(dict.fromkeys(forward_edges+[(-v)&MASK for v in forward_edges]))
 leading=[]
 for p in range(64):
  for v in ((1<<p)-2,(1<<p)-1,1<<p,(1<<p)+1,(1<<p)+2,(1<<p)|rng.getrandbits(p)):
   if 0<=v<=MASK:leading.extend((v,(-v)&MASK))
 ties=[]
 for p in range(53,64):
  d=p-52
  for q in (H,H+1,H+2,H+3,2*H-3,2*H-2,2*H-1,H|rng.getrandbits(52)):
   for r in (0,(1<<(d-1))-1,1<<(d-1),(1<<(d-1))+1,(1<<d)-1):
    v=(q<<d)+r
    if v<=MASK:ties.extend((v,(-v)&MASK))
 rnd=[rng.getrandbits(64) for _ in range(65536)]
 rev_edges=[0,1,2,3,F,H,H+1,0x3fdfffffffffffff,0x3fe0000000000000,0x3fe0000000000001,0x3ff0000000000000,0x3ff8000000000000,0x43dfffffffffffff,0x43e0000000000000,0x43e0000000000001,0x43efffffffffffff,0x43f0000000000000,0x41dfffffffffffff,0x41e0000000000000,0x41e0000000000001,0x41efffffffffffff,0x41f0000000000000,INF-1,INF,INF|1,INF|(1<<51),(1<<63)-1]
 rev_edges=[v|s for s in (0,S) for v in rev_edges]
 strata=[]
 for e in range(2048):
  for f in (0,1,2,3,F-3,F-2,F-1,F,H//2-1,H//2,H//2+1,rng.getrandbits(52),rng.getrandbits(52),rng.getrandbits(52)):
   strata.extend((e<<52|f|s) for s in (0,S))
 mid=[]
 for scale in (0,32):
  for p in range(52):
   for q in (max(0,(1<<p)-1),1<<p,(1<<p)+1,H-1,rng.randrange(0,H)):
    encoded=integer_to_bits(2*q+1,scale+1) # exact half-integer at scale
    for d in (-1,0,1):
     if encoded+d>=0:mid.extend((encoded+d|s) for s in (0,S))
 rrandom=[rng.getrandbits(64) for _ in range(65536)]
 return [('signed_and_unsigned_edges',forward_edges),('all_integer_leading_bit_strata',leading),('all_integer_RNE_exact_tie_and_neighbors',ties),('seeded_random_integer_bits',rnd)],[('signed_binary64_important_boundaries',rev_edges),('all_binary64_exponents_fraction_and_sign_strata',strata),('unscaled_and_Q32_exact_half_integer_neighbors',mid),('seeded_random_binary64_bits',rrandom)]
