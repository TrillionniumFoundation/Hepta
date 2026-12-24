from pathlib import Path
import json,hashlib,ctypes,os,sys,subprocess,random,struct,itertools
CORE,D=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
rows=json.loads((D/'CORPUS.json').read_bytes());rng=random.Random(202612241724);reports=[];live=[]
def model(r,v):
 s=r['object_subject'];f=r['export'];a,b=v[:2];mask=(1<<int(r['returns'][0][1:]))-1
 if r['returns'][0]=='i32':
  a=a if a<1<<31 else a-(1<<32);b=b if b<1<<31 else b-(1<<32)
  if b==0 or b==-(1<<31) or a==-(1<<31) and b==-1:return None
  return (a//b if s=='floor_reference' else a%abs(b))&mask
 if f=='calculate':return (a if b==0 else a//b)&mask
 if f.startswith('add_with_'):return (a+b)&mask
 if f=='branch_mix':return (a+b if a<b else a-b)&mask
 if f.startswith('affine'):return (a*int(f[6:])+b)&mask
 if f=='beta':return (a*b)&mask
 p=(a*b-a)&mask
 if f=='gamma':return p
 value=(p+b*p)&mask
 if f=='alpha':return value
 if f=='zeta':return (value+v[2])&mask
 raise ValueError(f)
for r in rows:
 subject=r['subject'];obj=D/(r['object_subject']+'.x64.o');assert hashlib.sha256(obj.read_bytes()).hexdigest()==r['pins']['x86_64-unknown-linux-gnu']['object_sha256']
 so=D/(subject+'.so');subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(so),str(obj)],check=True,timeout=15)
 raw=so.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;lib=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fn=getattr(lib,r['export']);fn.argtypes=[ctypes.c_uint64]*len(r['params']);fn.restype=ctypes.c_uint64;verify_loaded_symbols(fd,{r['export']:fn});live.append((fd,lib,fn))
 width=int(r['returns'][0][1:]);mask=(1<<width)-1
 edges=(0,1,2,(1<<(width-1))-1,1<<(width-1),mask-1,mask)
 values=list(itertools.product(edges,repeat=len(r['params'])))+[tuple(rng.getrandbits(width) for _ in r['params']) for _ in range(512)]
 observed=hashlib.sha256();native=0;fixture=[];skipped=0;upper=set()
 for a in values:
  want=model(r,a)
  if want is None:skipped+=1;continue
  for dirty in ((0,0xffffffffffffffff,0x123456789abcdef0,0x8000000000000000) if width<64 else (0,)):
   args=tuple(x|(dirty&~mask&0xffffffffffffffff) for x in a);got=fn(*args)
   expected_mask=mask if r['returns'][0]=='i32' else 0xffffffffffffffff
   assert (got&expected_mask)==want,(subject,args,got,want)
   upper.add(got>>width);observed.update(struct.pack('<'+'Q'*(len(args)+1),*args,got));native+=1;fixture.append((args,want))
 verify_loaded_symbols(fd,{r['export']:fn});assert os.pread(fd,len(raw)+1,0)==raw
 (D/(subject+'.fixture')).write_bytes(b'HIAORIG1'+struct.pack('<QQ',len(fixture),len(r['params']))+b''.join(struct.pack('<'+'Q'*(len(args)+1),*args,want) for args,want in fixture))
 reports.append({'subject':subject,'calls':native,'actual_digest':observed.hexdigest(),'object_sha256':r['pins']['x86_64-unknown-linux-gnu']['object_sha256'],'linked_sha256':hashlib.sha256(raw).hexdigest(),'fixture_sha256':hashlib.sha256((D/(subject+'.fixture')).read_bytes()).hexdigest(),'declared_return_word_equal':True,'full_raw_return_word_checked':r['returns'][0]!='i32','observed_high_word_values':sorted(upper),'loaded_identity_before_after':True,'trap_or_excluded_domain_inputs_not_executed':skipped})
(D/'X64_ACTUAL.json').write_text(json.dumps(reports,sort_keys=True,indent=2)+'\n');print('PASS actual calls',sum(r['calls'] for r in reports),'exports',len(reports))
