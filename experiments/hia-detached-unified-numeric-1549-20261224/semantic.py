"""Independent exact rational numeric semantics and manually described mixed SSA fixtures."""
from fractions import Fraction
import math,random
from unified import PROFILE,FP,INT,PRED,RAW

def fmt(w):return (23,8,127,-149) if w==32 else (52,11,1023,-1074)
def signbit(w):return 1<<(w-1)
def decode(w,x):
 p,e,bias,_=fmt(w);sign=bool(x&signbit(w));m=x&(signbit(w)-1);ex=m>>p;f=m&((1<<p)-1)
 if ex==(1<<e)-1:return ('nan' if f else 'inf',sign,None)
 if m==0:return ('zero',sign,Fraction(0))
 n=f if ex==0 else (1<<p)|f;scale=(1-bias if ex==0 else ex-bias)-p;v=Fraction(n<<scale,1) if scale>=0 else Fraction(n,1<<(-scale));return ('finite',sign,-v if sign else v)
def nan(w):p,e,_,_=fmt(w);return (((1<<e)-1)<<p)|(1<<(p-1))
def inf(w,s):p,e,_,_=fmt(w);return (((1<<e)-1)<<p)|(signbit(w) if s else 0)
def zero(w,s):return signbit(w) if s else 0
def nearest_ratio(n,d):q,r=divmod(n,d);return q+int(2*r>d or (2*r==d and q&1))
def encode(w,v,zsign=False):
 if not v:return zero(w,zsign)
 p,e,bias,minimum=fmt(w);sg=v<0;n=abs(v.numerator);d=v.denominator;top=n.bit_length()-d.bit_length()
 if (n<d<<top if top>=0 else n<<(-top)<d):top-=1
 quant=max(top-p,minimum)
 if quant<0:n<<=-quant
 else:d<<=quant
 q=nearest_ratio(n,d)
 if q<1<<p:return zero(w,sg)|q
 if q==1<<(p+1):q>>=1;quant+=1
 ex=quant+p+bias
 return inf(w,sg) if ex>=(1<<e)-1 else zero(w,sg)|(ex<<p)|(q&((1<<p)-1))
def operation(w,op,values):
 if op=='sub':return operation(w,'add',[values[0],values[1]^signbit(w)])
 a=[decode(w,x) for x in values];k=[x[0] for x in a];s=[x[1] for x in a];v=[x[2] for x in a]
 if 'nan' in k:return nan(w)
 if op=='sqrt':
  if s[0] and k[0]!='zero':return nan(w)
  if k[0]=='zero':return zero(w,s[0])
  if k[0]=='inf':return inf(w,False)
  p,e,bias,minimum=fmt(w);n=v[0].numerator;d=v[0].denominator;top=n.bit_length()-d.bit_length()
  if (n<d<<top if top>=0 else n<<(-top)<d):top-=1
  quant=max(top//2-p,minimum)
  if quant<0:n<<=-2*quant
  else:d<<=2*quant
  q=math.isqrt(n//d);mid=d*(2*q+1)**2;q+=int(4*n>mid or (4*n==mid and q&1));return encode(w,Fraction(q<<quant,1) if quant>=0 else Fraction(q,1<<(-quant)))
 if op=='add':
  if k[0]==k[1]=='inf' and s[0]!=s[1]:return nan(w)
  if k[0]=='inf':return inf(w,s[0])
  if k[1]=='inf':return inf(w,s[1])
  return encode(w,v[0]+v[1],k[0]==k[1]=='zero' and s[0] and s[1])
 sg=s[0]^s[1]
 if op in ('mul','fma'):
  pi='inf' in k[:2];pz='zero' in k[:2]
  if pi and pz:return nan(w)
  if op=='mul':return inf(w,sg) if pi else encode(w,v[0]*v[1],sg)
  if pi:return nan(w) if k[2]=='inf' and sg!=s[2] else inf(w,sg)
  if k[2]=='inf':return inf(w,s[2])
  prod=v[0]*v[1];return encode(w,prod+v[2],prod==0 and v[2]==0 and sg and s[2])
 if op=='div':
  if k[0]==k[1] and k[0] in ('zero','inf'):return nan(w)
  if k[0]=='inf' or k[1]=='zero':return inf(w,sg)
  if k[0]=='zero' or k[1]=='inf':return zero(w,sg)
  return encode(w,v[0]/v[1])
 raise ValueError(op)
def compare(w,op,a,b):
 if op=='raw_total_cmp':
  sa=bool(a&signbit(w));sb=bool(b&signbit(w));return 1 if a==b else 0 if (sa if sa!=sb else a>b if sa else a<b) else 2
 ka,sa,va=decode(w,a);kb,sb,vb=decode(w,b);un='nan' in (ka,kb)
 if op=='unordered':return int(un)
 if un:return 0
 def key(k,s,v):return (0,0) if k=='inf' and s else (2,0) if k=='inf' else (1,v)
 x,y=key(ka,sa,va),key(kb,sb,vb);return int({'eq':x==y,'lt':x<y,'le':x<=y,'gt':x>y,'ge':x>=y}[op])
def width(src,dst,x):
 k,s,v=decode(src,x);return nan(dst) if k=='nan' else inf(dst,s) if k=='inf' else encode(dst,v,s)
def int_fwd(t,w,x):
 _,_,signed,scale=INT[t];v=x-(1<<64) if signed and x>>63 else x;return encode(w,Fraction(v,1<<scale))
def int_rev(t,w,x):
 _,_,signed,scale=INT[t];k,s,v=decode(w,x)
 if k=='nan':return [1,0]
 if k=='inf':return [2,0]
 n=abs(v.numerator)<<scale;d=v.denominator;r=nearest_ratio(n,d);limit=(1<<63) if signed and s else (1<<63)-1 if signed else (1<<64)-1
 if r>limit or (not signed and s and r):return [3,0]
 return [0,(-r if signed and s else r)&((1<<64)-1)]
def unpack(t,raw):
 from unified import FROM_FP
 if t in FROM_FP:
  typ=FROM_FP[t];w,n,_=FP[typ]
  if w==32 and n==2:return [raw[0]&0xffffffff,raw[0]>>32]
 return list(raw)
def pack(t,vals):
 from unified import FROM_FP
 if t in FROM_FP:
  w,n,_=FP[FROM_FP[t]]
  if w==32 and n==2:return [vals[0]|(vals[1]<<32)]
 return list(vals)
def evaluate(spec,flat):
 from unified import INPUT
 env={};types=dict(spec['params']);i=0
 for p,t in spec['params']:n=INPUT[t];env[p]=unpack(t,flat[i:i+n]);i+=n
 for d,t,op,args in spec['rows']:
  # Descriptor uses integer values for constants, names otherwise.
  k=op.split('.');a=[env[x] for x in args] if op not in ('fp.const_bits','int.const_bits') else []
  if op in ('fp.const_bits','int.const_bits'):r=list(args)
  elif op in ('fp.from_bits','fp.to_bits','int.from_bits','int.to_bits','int.status_bits'):r=a[0]
  elif op=='int.status':r=[a[0][0]]
  elif op=='int.value_or_zero_bits':r=[a[0][1]]
  elif len(k)==3 and k[1] in ('add','sub','mul','div','sqrt','fma'):
   w,n,_=FP[t];r=[operation(w,k[1],[x[i] for x in a]) for i in range(n)]
  elif len(k)==2 and k[1] in (*PRED,'raw_total_cmp'):
   w,n,_=FP[types[args[0]]];r=[sum(compare(w,k[1],a[0][i],a[1][i])<<(i*2 if k[1]=='raw_total_cmp' else i) for i in range(n))]
  elif op in ('fp.widen.exact','fp.narrow.rne'):r=[width(FP[types[args[0]]][0],FP[t][0],x) for x in a[0]]
  elif op in ('fp.from_integer.rne','fp.from_q32.rne'):r=[int_fwd(types[args[0]],FP[t][0],a[0][0])]
  else:r=int_rev(t[:-7],FP[types[args[0]]][0],a[0][0])
  env[d]=r;types[d]=t
 return [x for d,t in zip(spec['ret'],spec['returns']) for x in pack(t,env[d])]

def make(label,params,rows,ret,returns):return {'label':label,'params':params,'rows':rows,'ret':ret,'returns':returns}
def fixtures():
 for typ,(w,n,c) in FP.items():
  params=[('a',c),('b',c),('c',c)];rows=[('x',typ,'fp.from_bits',['a']),('y',typ,'fp.from_bits',['b']),('z',typ,'fp.from_bits',['c'])]+[(d,typ,'fp.'+op+'.rne',args) for d,op,args in [('p','mul',['x','y']),('s','add',['p','z']),('d','sub',['s','x']),('q','div',['d','y']),('r','sqrt',['q']),('f','fma',['r','y','z'])]]+[('bits',c,'fp.to_bits',['f'])]
  if typ=='vec2f64':yield make(typ+'_full_arithmetic',params,rows,['bits'],[c])
  else:
   ret='bool' if n==1 else 'mask2';yield make(typ+'_full_arithmetic',params,rows+[('cmp',ret,'fp.eq',['f','x'])],['bits','cmp'],[c,ret])
  for op1,op2 in [('eq','unordered'),('lt','le'),('gt','ge'),('raw_total_cmp','eq')]:
   aa='order' if n==1 and op1=='raw_total_cmp' else 'order2' if op1=='raw_total_cmp' else 'bool' if n==1 else 'mask2';bb='bool' if n==1 else 'mask2';yield make(typ+'_'+op1+'_'+op2,[('a',c),('b',c)],[('x',typ,'fp.from_bits',['a']),('y',typ,'fp.from_bits',['b']),('r',aa,'fp.'+op1,['y','x']),('s',bb,'fp.'+op2,['x','y'])],['r','s'],[aa,bb])
 for typ in ('f32','f64'):
  _,_,c=FP[typ];yield make(typ+'_fma_vs_explicit_separate',[('a',c),('b',c),('c',c)],[('x',typ,'fp.from_bits',['a']),('y',typ,'fp.from_bits',['b']),('z',typ,'fp.from_bits',['c']),('p',typ,'fp.mul.rne',['x','y']),('s',typ,'fp.add.rne',['p','z']),('f',typ,'fp.fma.rne',['x','y','z']),('separate',c,'fp.to_bits',['s']),('fused',c,'fp.to_bits',['f'])],['separate','fused'],[c,c])
 yield make('scalar_mixed_width',[('a','bits32'),('b','bits64')],[('x','f32','fp.from_bits',['a']),('y','f64','fp.from_bits',['b']),('w','f64','fp.widen.exact',['x']),('one','f64','fp.const_bits',[0x3ff0000000000000]),('p','f64','fp.fma.rne',['w','y','one']),('n','f32','fp.narrow.rne',['p']),('bits','bits32','fp.to_bits',['n']),('cmp','order','fp.raw_total_cmp',['x','n'])],['bits','cmp'],['bits32','order'])
 yield make('pair_mixed_width',[('a','bits2x32'),('b','bits2x64')],[('x','vec2f32','fp.from_bits',['a']),('y','vec2f64','fp.from_bits',['b']),('w','vec2f64','fp.widen.exact',['x']),('one','vec2f64','fp.const_bits',[0x3ff0000000000000,0xbff0000000000000]),('p','vec2f64','fp.fma.rne',['w','y','one']),('n','vec2f32','fp.narrow.rne',['p']),('bits','bits2x32','fp.to_bits',['n']),('cmp','order2','fp.raw_total_cmp',['x','n'])],['bits','cmp'],['bits2x32','order2'])
 for fp in ('f32','f64'):
  for t,(c,mode,signed,scale) in INT.items():
   q='q32' if scale else 'integer';out=c+'_status_value';yield make(fp+'_'+t+'_roundtrip',[('a',c)],[('x',t,'int.from_bits',['a']),('y',fp,'fp.from_'+q+'.rne',['x']),('s',t+'_status','fp.to_'+q+'.rne.status',['y']),('r',out,'int.status_bits',['s'])],['r'],[out])
 yield make('scalar_status_chain',[('a','u64bits'),('b','bits64')],[('i','u64','int.from_bits',['a']),('x','f32','fp.from_integer.rne',['i']),('w','f64','fp.widen.exact',['x']),('y','f64','fp.from_bits',['b']),('z','f64','fp.add.rne',['w','y']),('st','i64_status','fp.to_integer.rne.status',['z']),('code','status','int.status',['st']),('raw','i64bits','int.value_or_zero_bits',['st']),('j','i64','int.from_bits',['raw']),('out','f32','fp.from_integer.rne',['j']),('bits','bits32','fp.to_bits',['out'])],['bits','code'],['bits32','status'])
 yield make('q32_status_chain',[('a','bits32')],[('x','f32','fp.from_bits',['a']),('s','uq32_status','fp.to_q32.rne.status',['x']),('status','status','int.status',['s']),('raw','u64q32bits','int.value_or_zero_bits',['s']),('j','uq32','int.from_bits',['raw']),('y','f64','fp.from_q32.rne',['j']),('bits','bits64','fp.to_bits',['y'])],['bits','status'],['bits64','status'])

def source(spec):
 out=[PROFILE,'fn entry('+','.join(p+':'+t for p,t in spec['params'])+') -> ('+','.join(spec['returns'])+')']
 for name,t,op,args in spec['rows']:
  if op.endswith('const_bits'):w=FP[t][0] if t in FP else 64;arg=','.join(f'0x{x:0{w//4}x}' for x in args)
  else:arg=','.join(args)
  out.append(f'  {name}:{t} = {op}({arg})')
 out+=['  ret('+','.join(spec['ret'])+')','end'];return ('\n'.join(out)+'\n').encode()
def cases(spec):
 from unified import FROM_FP,INPUT
 rng=random.Random(0x554e4946590000+sum(map(ord,spec['label'])));r=[]
 for i in range(192):
  flat=[]
  for j,(_,t) in enumerate(spec['params']):
   if t in FROM_FP:
    typ=FROM_FP[t];w,n,_=FP[typ];p,e,bias,_=fmt(w);sg=signbit(w);inf=((1<<e)-1)<<p;one=bias<<p;edge=[0,sg,1,sg|1,(1<<p)-1,1<<p,one-1,one,one+1,sg|one,inf-1,inf,sg|inf,inf+1,inf|(1<<(p-1))];vals=[edge[(i*(j+1)+l*7+j*11)%len(edge)] if i<60 else rng.getrandbits(w) for l in range(n)];flat+=pack(t,vals)
   else:
    edge=[0,1,2,3,1<<23,(1<<24)+1,1<<32,(1<<63)-1,1<<63,(1<<64)-1];flat.append(edge[(i+j)%len(edge)] if i<60 else rng.getrandbits(64))
  yield flat,evaluate(spec,flat)
 if spec['label'].endswith('_fma_vs_explicit_separate'):
  w=32 if spec['label'].startswith('f32') else 64;p,e,bias,_=fmt(w);one=bias<<p;flat=[one+1,one-2,one|signbit(w)];yield flat,evaluate(spec,flat)
