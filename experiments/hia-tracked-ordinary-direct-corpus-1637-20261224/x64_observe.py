from pathlib import Path
import json,hashlib,ctypes,os,sys,subprocess,random,struct
CORE,D=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
rows=json.loads((D/'CORPUS.json').read_bytes());rng=random.Random(202612241717);report=[];live=[]
for r in rows:
 subject=r['subject'];obj=D/(subject+'.x64.o');assert hashlib.sha256(obj.read_bytes()).hexdigest()==r['pins']['x86_64-unknown-linux-gnu']['object_sha256']
 so=D/(subject+'.so');subprocess.run(['cc','-shared','-Wl,-z,noexecstack','-o',str(so),str(obj)],check=True,timeout=15)
 raw=so.read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;lib=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fn=getattr(lib,r['export']);fn.argtypes=[ctypes.c_uint64]*len(r['params']);fn.restype=ctypes.c_uint64;verify_loaded_symbols(fd,{r['export']:fn})
 width=int(r['returns'][0][1:]);mask=(1<<width)-1
 if not r['params']:values=[()] * 32
 elif len(r['params'])==2:values=[(a,b) for a in (0,1,2,0x7fffffff,0x80000000,0xfffffffe,0xffffffff) for b in (0,1,2,0x7fffffff,0x80000000,0xfffffffe,0xffffffff)]+[(rng.getrandbits(32),rng.getrandbits(32)) for _ in range(1024)]
 elif width==8:values=[(x,) for x in range(256)]
 else:
  vals=[0,1,2,3,0x7fffffff,0x80000000,0xfffffffe,0xffffffff]+[rng.getrandbits(32) for _ in range(1024)]
  values=[(x,) for x in vals if subject!='counter' or x<0xffffffff]
 def expect(a):
  if subject=='counter':return a[0]+1
  if subject=='scalar_add':return (a[0]+a[1])&mask
  if 'static_calls_depth4' in subject:return 254
  if 'static_calls_repeated' in subject:return 255
  if 'calls_depth4' in subject:return (a[0]-3)&mask
  if 'calls_repeated' in subject:return (a[0]+2)&mask
  raise ValueError(subject)
 observed=hashlib.sha256();native=0;fixture=[]
 for a in values:
  want=expect(a)
  for dirty in (0,0xffffffffffffffff,0x123456789abcdef0,0x8000000000000000):
   args=tuple(x|(dirty&~mask) for x in a);got=fn(*args);assert got==want,(subject,args,got,want)
   observed.update(struct.pack('<'+'Q'*(len(args)+1),*args,got));native+=1
   fixture.append((args,want))
 verify_loaded_symbols(fd,{r['export']:fn});assert os.pread(fd,len(raw)+1,0)==raw
 # A64 independent expected bytes are not sourced from machine output.
 (D/(subject+'.fixture')).write_bytes(b'HIAORIG1'+struct.pack('<QQ',len(fixture),len(r['params']))+b''.join(struct.pack('<'+'Q'*(len(args)+1),*args,want) for args,want in fixture))
 report.append({'subject':subject,'calls':native,'actual_digest':observed.hexdigest(),'object_sha256':r['pins']['x86_64-unknown-linux-gnu']['object_sha256'],'linked_sha256':hashlib.sha256(raw).hexdigest(),'fixture_sha256':hashlib.sha256((D/(subject+'.fixture')).read_bytes()).hexdigest(),'full_return_word_equal':True,'loaded_identity_before_after':True,'checked_counter_overflow_not_executed':subject=='counter'})
 live.append((fd,lib,fn))
(D/'X64_ACTUAL.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print('PASS actual calls',sum(r['calls'] for r in report), 'subjects',len(report))
