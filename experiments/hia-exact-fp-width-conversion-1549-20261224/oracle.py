"""Independent exact signed dyadic encoding and cross-width midpoint corpus."""
import random
from numeric import TYPES,PROFILE

def fmt(w):return (23,8,127,-149) if w==32 else (52,11,1023,-1074)
def finite(w,bits):
 p,e,bias,scale=fmt(w);sign=1<<(w-1);m=bits&(sign-1);ex=m>>p;fr=m&((1<<p)-1);v=fr if ex==0 else ((1<<p)|fr)<<(ex-1);return -v if bits&sign else v,scale

def encode(n,scale,w,zero_sign=0):
 p,e,bias,minscale=fmt(w);sign=1<<(w-1);inf=((1<<e)-1)<<p
 if n==0:return zero_sign
 sg=sign if n<0 else 0;m=abs(n);top=m.bit_length()-1+scale;quant=max(minscale,top-p);drop=quant-scale
 if drop>0:
  q,r=divmod(m,1<<drop);half=1<<(drop-1);q+=int(r>half or (r==half and q&1))
 else:q=m<<(-drop)
 if q<1<<p:return sg|q
 if q==1<<(p+1):q>>=1;quant+=1
 exp=quant+p+bias;return sg|inf if exp>=(1<<e)-1 else sg|(exp<<p)|(q&((1<<p)-1))

def cast(w,bits):
 dst=64 if w==32 else 32;p,e,_,_=fmt(w);q,g,_,_=fmt(dst);sg=1<<(w-1);ds=(1<<(dst-1)) if bits&sg else 0;mag=bits&(sg-1);inf=((1<<e)-1)<<p;di=((1<<g)-1)<<q
 if mag>inf:return di|(1<<(q-1))
 if mag==inf:return ds|di
 if mag==0:return ds
 n,scale=finite(w,bits);return encode(n,scale,dst)

def corpus(w):
 p,e,bias,_=fmt(w);s=1<<(w-1);inf=((1<<e)-1)<<p;f=(1<<p)-1;one=bias<<p;edge=[0,1,2,3,f-1,f,1<<p,(1<<p)+1,one-1,one,one+1,inf-2,inf-1,inf,inf+1,inf|(1<<(p-1)),inf+f];rows=[v|sg for v in edge for sg in (0,s)];rng=random.Random(0x57494454480000+w)
 for ex in range(1<<e):
  for frac in (0,1,f>>1,1<<(p-1),f):
   v=ex<<p|frac;rows.extend((v,v|s))
 if w==64:
  for ex in range(255):
   for frac in (0,1,2,0x3fffff,0x400000,0x7ffffe,0x7fffff):
    lo=ex<<23|frac;hi=lo+1;a,_=finite(32,lo);b=1<<277 if hi==0x7f800000 else finite(32,hi)[0];center=encode(a+b,-150,64);assert center>0
    for v in (center-1,center,center+1):rows.extend((v,v|s))
 rows.extend(rng.getrandbits(w) for _ in range(4096));return rows

def fixtures():
 for key,(src,dst,carrier,out,words,results,op) in TYPES.items():
  source=(f'{PROFILE} {key}\nfn entry(a:{carrier}) -> {out}\n  x:{src} = fp.from_bits(a)\n  y:{dst} = fp.{op}(x)\n  r:{out} = fp.to_bits(y)\n  ret(r)\nend\n').encode();yield key,source

def typed_cases(key):
 w=32 if key.startswith('f32') or key.startswith('vec2f32') else 64;v=corpus(w);rng=random.Random(0x57494454485400+w+len(key));
 for i in range(512):
  a=v[(i*37+23)%len(v)] if i<384 else rng.getrandbits(w);b=v[(i*71+19)%len(v)] if i<384 else rng.getrandbits(w);x,y=cast(w,a),cast(w,b)
  if key=='f32_to_f64' or key=='f64_to_f32':yield [a],[x]
  elif key=='vec2f32_to_vec2f64':yield [a|(b<<32)],[x,y]
  else:yield [a,b],[x|(y<<32)]
