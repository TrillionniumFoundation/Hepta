"""Independent exact integer/FP32 fixed-scale RNE and status oracle."""
import random
from raw import MODES
from numeric import PROFILE,spec
MASK=(1<<64)-1;SIGN=1<<63;S32=1<<31;INF=0x7f800000

def rne_shift(n,d):
 if d<=0:return n<<(-d)
 q,r=divmod(n,1<<d);half=1<<(d-1);return q+int(r>half or (r==half and q&1))
def forward(mode,bits):
 signed,scale=MODES[mode];v=bits if not signed or bits<SIGN else bits-(1<<64)
 if not v:return 0
 sign=S32 if v<0 else 0;m=abs(v);top=m.bit_length()-1;sig=rne_shift(m,top-23);e=top+127-scale
 if sig==1<<24:sig>>=1;e+=1
 return sign|(e<<23)|(sig&0x7fffff)
def reverse(mode,bits):
 signed,scale=MODES[mode];x=bits&0xffffffff;mag=x&0x7fffffff;neg=bool(x&S32);e=mag>>23;f=mag&0x7fffff
 if e==255:return (1 if f else 2,0)
 sig=f if e==0 else (1<<23)|f;power=(-149 if e==0 else e-150)+scale;r=rne_shift(sig,-power);limit=(SIGN if neg else SIGN-1) if signed else MASK
 if r>limit or (neg and not signed and r):return (3,0)
 return 0,((-r if neg and signed else r)&MASK)
def forward_rows():
 rng=random.Random(0x46503332494e54);edge=[0,1,2,3,0x7fffff,0x800000,0xffffff,0x1000000,0x1000001,0x1000003,SIGN-1,SIGN,SIGN+1,MASK-1,MASK];r=list(edge)
 for p in range(64):
  hi=1<<p
  for x in (hi-1,hi,hi+1,hi+(1<<(p-1)) if p else hi):
   if 0<=x<=MASK:r.extend([x,(-x)&MASK])
  if p>=24:
   shift=p-23;step=1<<shift
   for i in (0,1,2,3):
    midpoint=hi+i*step+(step>>1)
    for x in (midpoint-1,midpoint,midpoint+1):
     if x<=MASK:r.extend([x,(-x)&MASK])
 r.extend(rng.getrandbits(64) for _ in range(8192));return r

def reverse_rows():
 rng=random.Random(0x46503332524556);e=[0,1,2,0x7fffff,0x800000,0x3f000000,0x3f000001,0x3effffff,0x3f800000,0x3fc00000,0x5f000000,0x5f800000,INF-1,INF,INF+1,INF|(1<<22),0x7fffffff];r=[v|s for v in e for s in (0,S32)]
 for exp in range(256):
  for f in (0,1,2,0x3fffff,0x400000,0x400001,0x7fffff):
   x=exp<<23|f;r.extend((x,x|S32))
 for scale in (0,32):
  for e in (126-scale,127-scale,149-scale,150-scale,189-scale,190-scale,191-scale):
   for v in ((e<<23)-1,e<<23,(e<<23)+1):r.extend((v,v|S32))
 r.extend(rng.getrandbits(32) for _ in range(8192));return r

def fixtures():
 for m in MODES:
  for direction in (m+'_to_f32','f32_to_'+m):
   mode,fwd,src,carrier,dst,out,op0,op1,op2=spec(direction);s=(f'{PROFILE} {direction}\nfn entry(a:{carrier}) -> {out}\n  x:{src} = {op0}(a)\n  y:{dst} = {op1}(x)\n  r:{out} = {op2}(y)\n  ret(r)\nend\n').encode();yield direction,s

def typed_cases(direction):
 m,fwd,*_=spec(direction);r=forward_rows() if fwd else reverse_rows();rng=random.Random(0x51333254595045+len(direction));
 for i in range(384):
  x=r[(i*37+13)%len(r)] if i<256 else rng.getrandbits(64 if fwd else 32);yield [x],[forward(m,x)] if fwd else list(reverse(m,x))
