from pathlib import Path
from hashlib import sha256
import ctypes,struct,sys,json,ast,random,time,mmap,os,resource,signal
import argparse
p=argparse.ArgumentParser(description="Retained complete-buffer Worker bootstrap controls and the explicit root-creation domain.")
p.add_argument("--source",type=Path,default=Path(__file__).resolve().parents[1])
p.add_argument("--construction",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
args=p.parse_args();R=args.source.resolve();C=args.construction;O=args.output;O.mkdir(mode=0o700)

sys.path.insert(0,str(R));sys.dont_write_bytecode=True
from hepta.hia_json_preflight_native import NativeHiaJsonImage
def pin(v):return {'bytes':len(v),'sha256':sha256(v).hexdigest()}
def word(w,at,v):struct.pack_into('<Q',w,at,v)
from tools import generate_hia_worker_bootstrap_root_v1 as current
from tools import generate_hia_worker_bootstrap_flow as previous
construction=json.loads((C/'report.json').read_text())
for label,path,program in (('original',previous.SOURCE,previous.program()),('current',current.SOURCE,current.program())):
 assert (C/(label+'.hepta')).read_bytes()==(R/path).read_bytes()
 assert (C/(label+'.pseudo.py')).read_text()==program
 assert pin((C/(label+'.flat')).read_bytes())==construction['records'][label]['flat']
ns={};images={};sources={}
for label in ('original','current'):
 source=(C/(label+'.pseudo.py')).read_text();sources[label]=source
 d={'readbuf':object,'mutbuf':object,'u64':int,'u32':int,'bool':bool,'length':len,'byte':lambda b,i:b[i],'store':lambda b,i,v:b.__setitem__(i,v),'choose':lambda c,a,b:a if c else b}
 exec(compile(source,label+'.pseudo','exec'),d);ns[label]=d
 raw=(C/(label+'.flat')).read_bytes();images[label]=NativeHiaJsonImage(raw,sha256(raw).hexdigest())
fn={k:{n.name:ast.get_source_segment(v,n)for n in ast.parse(v).body}for k,v in sources.items()}
added=set(fn['current'])-set(fn['original']);changed={n for n in fn['original']if fn['original'][n]!=fn['current'][n]}
assert added=={'root_issue','prepare_root','root_effective_end'} and changed=={'bootstrap','bind_storage','issue','remember_document'},(added,changed)
guard=bytes(range(32));rows=[]
def call(label,name,frame,w,expected=None):
 initial=bytes(w);out=b'\xa5'*2048;wantw=bytearray(initial);wanto=bytearray(out)
 trapped=False
 try:code=ns[label]['bootstrap'](frame,wanto,wantw)&0xffffffff
 except IndexError:code='SIGILL';trapped=True
 if expected is not None:assert code==expected,(label,name,code,expected)
 ib=ctypes.create_string_buffer(guard+frame+guard,len(frame)+64);ob=ctypes.create_string_buffer(guard+out+guard,len(out)+64);wb=ctypes.create_string_buffer(guard+initial+guard,len(initial)+64)
 if trapped:
  segments=[]
  try:
   for raw in (guard+frame+guard,guard+out+guard,guard+initial+guard):
    m=mmap.mmap(-1,len(raw),flags=mmap.MAP_SHARED|mmap.MAP_ANONYMOUS,prot=mmap.PROT_READ|mmap.PROT_WRITE);m[:]=raw;segments.append(m)
   child=os.fork()
   if child==0:
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    ptr=[ctypes.addressof(ctypes.c_char.from_buffer(m))+32 for m in segments]
    images[label]._entry(ptr[0],len(frame),ptr[1],len(out),ptr[2],len(initial))
    os._exit(111)
   _,status=os.waitpid(child,0)
   assert os.WIFSIGNALED(status)and os.WTERMSIG(status)==signal.SIGILL,(label,name,status,'expected actual native trap')
   assert segments[0][:]==guard+frame+guard and segments[1][:]==guard+wanto+guard and segments[2][:]==guard+wantw+guard,(label,name,'complete mutable bytes before trap differ')
  finally:
   for m in segments:m.close()
 else:
  actual=int(images[label]._entry(ctypes.byref(ib,32),len(frame),ctypes.byref(ob,32),len(out),ctypes.byref(wb,32),len(initial)))
  assert actual==code and ib.raw==guard+frame+guard and ob.raw==guard+wanto+guard and wb.raw==guard+wantw+guard,(label,name,'whole guarded buffers or return differ')
 row={'label':label,'case':name,'code':code,'input':pin(frame),'output':pin(bytes(wanto)),'workspace':pin(bytes(wantw)),'all_bytes_and_guards_equal':True}
 rows.append(row)
 with(O/'observations.jsonl').open('a')as f:f.write(json.dumps(row,sort_keys=True)+'\n')
 return code,bytes(wanto),bytes(wantw)
MAG=int.from_bytes(b'HIADFO01','little');ENTRY=int.from_bytes(b'HIADRI01','little')
def obs(seq,op,status=0,fd=0,payload=b'',extent=None,offset=0):
 return struct.pack('<8Q',MAG,seq,op,status,fd,len(payload)if extent is None else extent,offset,len(payload))+payload
def state(k,op,seq=37):
 w=bytearray(4096)
 for at,value in [(0,k),(8,seq),(16,op),(192,3),(200,101),(208,102),(232,3)]:
  word(w,at,value)
 for i in range(11):word(w,352+i*8,10+i)
 return w
pairs=[]
entry=struct.pack('<8Q',ENTRY,179,80,3,16,15,0,0)+b''.join(struct.pack('<5Q',10+i,15,32768,64,0x464c457f)for i in range(11))
pairs.append(('original-entry',entry,bytearray(4096)))
for at in range(0,len(entry),8):
 for value in (0,1,(1<<64)-1):
  m=bytearray(entry);word(m,at,value);pairs.append(('entry-field-%d-%d'%(at,value),bytes(m),bytearray(4096)))
owned=struct.pack('<5Q',1000,101,102,0o40700,1000)
for st,op in [(8,14),(10,15),(13,15),(16,15),(24,17)]:
 pairs.append(('owned-%d'%st,obs(37,op,fd=3,payload=owned),state(st,op)))
 for field in range(5):
  for value in (0,1,(1<<64)-1):
   p=bytearray(owned);word(p,field*8,value);pairs.append(('stat-%d-%d-%d'%(st,field,value),obs(37,op,fd=3,payload=p),state(st,op)))
for st,op,status,fd in [(9,15,2,0),(10,15,2,0),(11,16,0,3),(12,15,0,0),(12,15,17,0),(14,16,0,3),(25,3,0,0)]:
 pairs.append(('transition-%d-%d'%(st,status),obs(37,op,status,fd),state(st,op)))
for seq in (0,1534,1535,1536,1537):
 pairs.append(('normal-budget-%d'%seq,obs(seq,15,2),state(9,15,seq)))
rng=random.Random(0x484941)
for st in range(1,26):
 for j in range(5):
  op=rng.randrange(1,18);frame=obs(37,op,rng.choice([0,2,5,17]),rng.randrange(0,8),rng.randbytes(rng.randrange(0,90)))
  pairs.append(('original-state-mutation-%d-%d'%(st,j),frame,state(st,op)))
old_equal=0
for name,frame,w in pairs:
 a=call('original',name,frame,w);b=call('current',name,frame,w)
 # The old domain's only intentional transition additions are missing root
 # and replacing its first root bind by the explicit name capture. These
 # prepared cases stay within existing-root/input-admission observations.
 assert a==b,(name,'retained original domain differs')
 old_equal+=1
print('ROOT_RETAINED_WHOLE_BUFFER_PASS',old_equal,flush=True)
# Complete root creation action sequences driven by deterministic observations.
def root_path_case(name,path,missing_parents):
 w=bytearray(4096);frame=entry
 # Enter at the original completed-render transition: the successor captures
 # a name before binding it. Probe tests independently execute the filesystem.
 word(w,0,26);word(w,8,1);word(w,16,28);word(w,296,1)
 frame=obs(1,28,payload=path)
 seen=[];failed_bind=False;full_failed=False
 for step in range(9000):
  code,o,wout=call('current',name+'/'+str(step),frame,w)
  assert code>=512 and code<=2048,(name,step,code)
  q=struct.unpack_from('<8Q',o);seq,op=q[1:3];w=bytearray(wout);seen.append(op)
  if op==30:frame=obs(seq,op)
  elif op==14:
   if not failed_bind:frame=obs(seq,op,2);failed_bind=True
   else:
    frame=obs(seq,op,fd=3,payload=owned)
  elif op==28:frame=obs(seq,op,payload=path)
  elif op==29:
   n,mode=struct.unpack_from('<2Q',o,72)
   assert 1<=n<=len(path) and mode in (0o700,0o777)
   if not full_failed and missing_parents:frame=obs(seq,op,2);full_failed=True
   else:frame=obs(seq,op,0)
  elif op==15:
   assert failed_bind and seen.count(14)==2
   return seen
  else:raise AssertionError((name,op))
 raise AssertionError('root bounded action count exhausted')
sequences={}
for path in (b'/',b'/a',b'/a/b',b'//a///b/./',b'/a/../b',b'/a/'+b'b'*255,b'/'+b'a'*4081):
 for parents in (False,True):
  name='root-%s-%s'%(sha256(path).hexdigest()[:8],parents);sequences[name]=root_path_case(name,path,parents)
# Correlated refusal boundaries, root budget and original normal budget.
negative=[]
w=state(26,28,1);word(w,296,1)
for raw in (b'',b'a',b'a/b',b'/a\0b',b'/'+b'a'*4082):
 negative.append(('path-invalid-'+str(len(negative)),obs(1,28,payload=raw),w))
for index,value in [(0,0),(8,2),(16,29),(24,1),(32,3),(40,9999999),(48,1),(56,999)]:
 raw=bytearray(obs(1,28,payload=b'/owned/root'));word(raw,index,value)
 negative.append(('capture-field-'+str(index),bytes(raw),w))
for index,value in [(296,8192),(296,8193),(288,900),(320,99)]:
 a=bytearray(w);word(a,index,value);negative.append(('state-field-'+str(index)+'-'+str(value),obs(1,28,payload=b'/owned/root'),a))
for error in (1,5,13,20,40):
 a=state(27,29,1);word(a,296,1);negative.append(('mkdir-errno-'+str(error),obs(1,29,error),a))
for name,frame,w in negative:call('current',name,frame,w,0xfffffffd)
report={'schema':'hepta.hia.worker-root-complete-buffer-native-controls.v1','passed':True,
 'original_domain_cases':old_equal,'original_and_current_native_calls':old_equal*2,
 'new_root_sequences':sequences,'new_refusal_cases':len(negative),'total_native_calls':len(rows),'actual_native_traps':sum(r['code']=='SIGILL'for r in rows),
 'complete_input_output_workspace_and_guards_equal':True,'retained_changed_functions':sorted(changed),
 'added_functions':sorted(added),'original_sources':pin(sources['original'].encode()),
 'current_sources':pin(sources['current'].encode()),'ordinary_worker_business_qualified':False,
 'observations':pin((O/'observations.jsonl').read_bytes())}
(O/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print('ROOT_NATIVE_COMPLETE_PASS',json.dumps({k:v for k,v in report.items()if k!='new_root_sequences'}),flush=True)
