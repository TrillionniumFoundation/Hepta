"""Exact author source model. JSON arena and byte primitives are host oracles.
No HIA VM/native component is invoked. Full semantic admission is not inferred.
"""
from pathlib import Path
import ast,copy,hashlib,json,signal,stat,struct,time,traceback
D=Path(__file__).resolve().parent;S=D/'source';OUT=D/'policy-model-attempt001';MASK=(1<<64)-1;WORK=75874440;PROGRAM=D/'source-attempt003/AUTHOR_PROGRAM.py'
CASES=[('inline8724',S/'examples/hia_bootstrap/selfhost_private_header_inline.core.json',S/'examples/hia_bootstrap/selfhost_private_header_inline.partition.json',Path('/tmp/hia-private-header-inline-core-002/source-data-attempt001/core-requests/requests.json')),('capacity8262',S/'examples/hia_capacity/generic_budgeted_8262.core.json',S/'examples/hia_capacity/generic_budgeted_8262.partition.json',Path('/tmp/hia-generic-budgeted-core-001/source-data-attempt001/core-requests/requests.json'))]
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def wire(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def capture(p):
 a=p.lstat();b=p.read_bytes();z=p.lstat();ks=('st_dev','st_ino','st_mode','st_nlink','st_size','st_mtime_ns','st_ctime_ns');assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and all(getattr(a,k)==getattr(z,k) for k in ks);return {'pin':pin(b),'physical':{k:getattr(a,k) for k in ks}}
def get(b,p):
 assert 0<=p and p+8<=len(b);return struct.unpack_from('<Q',b,p)[0]
def put(b,p,n):
 assert 0<=p and p+8<=len(b);struct.pack_into('<Q',b,p,n&MASK);return 0
def byte(b,p):assert 0<=p<len(b);return b[p]
def store(b,p,n):assert 0<=p<len(b);b[p]=n&255;return 0

def build_arena(value):
 records=[];source=bytearray();strings=bytearray();fix=[]
 def add(v,parent=MASK,key=None):
  n=len(records);rec=[0,parent,MASK,0,0,0,0];records.append(rec)
  if key is not None:rec[5]=len(strings);raw=key.encode();rec[6]=len(raw);strings.extend(raw);fix.append((n,5))
  if type(v) in (dict,list):
   rec[0]=6 if type(v) is dict else 5;rec[3]=MASK;rec[4]=len(v);source.extend(b'{' if type(v) is dict else b'[');last=None;items=sorted(v.items()) if type(v) is dict else list(enumerate(v))
   for i,(k,x) in enumerate(items):
    if i:source.extend(b',')
    if type(v) is dict:source.extend(wire(k)+b':')
    child=add(x,n,k if type(v) is dict else None)
    if last is None:rec[3]=child
    else:records[last][2]=child
    last=child
   source.extend(b'}' if type(v) is dict else b']')
  elif type(v) is str:
   rec[0]=4;rec[3]=len(strings);raw=v.encode();rec[4]=len(raw);strings.extend(raw);fix.append((n,3));source.extend(wire(v))
  else:
   raw=wire(v);rec[0]=0 if v is None else (2 if v is True else 1 if v is False else 3);rec[3]=len(source);rec[4]=len(raw);source.extend(raw)
  return n
 assert add(value)==0;base=64+len(records)*56
 for n,i in fix:records[n][i]+=base
 arena=bytearray(base+len(strings))
 for n,record in enumerate(records):struct.pack_into('<7Q',arena,64+n*56,*record)
 arena[base:]=strings
 for pos,v in ((0,5208772604367785521),(8,len(records)),(16,base),(24,len(arena)),(32,len(arena)),(40,len(source)),(48,1),(56,0)):put(arena,pos,v)
 assert bytes(source)==wire(value) and len(records)<=1048576
 return bytes(source),bytes(arena),len(records)

def run(program,value,out_size=8<<20):
 raw,arena,nodes=build_arena(value);w=bytearray(WORK);o=bytearray(b'\xa5')*out_size
 env={'readbuf':bytes,'mutbuf':bytearray,'u64':int,'u32':int,'u8':int,'usize':int,'length':len,'choose':lambda c,a,b:a if c else b,'byte':byte,'store':store}
 exec(compile(program,'<native-projector-source-model>','exec'),env);env['get']=get;env['put']=put
 def decode(s,dest,scratch):
  assert s==raw and len(arena)<=len(dest);dest[:len(arena)]=arena;return len(arena)
 env['decode_json']=decode;start=time.monotonic_ns();status=env['nb_project'](raw,o,w);elapsed=time.monotonic_ns()-start;out=bytes(o[:status]) if status<0xffff0000 else b''
 if status<0xffff0000:assert o[status:]==b'\xa5'*(len(o)-status)
 return status,out,{'elapsed_ns':elapsed,'input':pin(raw),'arena_bytes':len(arena),'nodes':nodes,'output':pin(out),'output_error':get(w,48),'output_cursor':get(w,56),'source_model_only':True}

def packet(raw):
 assert len(raw)>=32;magic,version,count,public=struct.unpack_from('<4Q',raw);assert magic==int.from_bytes(b'HIANBP01','little') and version==1 and 0<count<=64 and public<count;offset=32;parts=[]
 for _ in range(count):
  assert offset+8<=len(raw);size=struct.unpack_from('<Q',raw,offset)[0];offset+=8;assert 0<size<=8<<20 and offset+size<=len(raw);parts.append(raw[offset:offset+size]);offset+=size
 assert offset==len(raw);return parts,public

def main():
 OUT.mkdir(mode=0o700);paths=list(dict.fromkeys([Path(__file__).resolve(),PROGRAM,S/'tools/generate_hia_native_budgeted_core_projector.py',S/'tools/hia_native_budgeted_module_json.py',*(p for _,*ps in CASES for p in ps)]));before={str(p):capture(p) for p in paths};program=PROGRAM.read_bytes();assert all(isinstance(n,ast.FunctionDef) for n in ast.parse(program).body);started=time.monotonic_ns();result={'schema':'hepta.native-budgeted-projector.policy-source-model.v1','passed':False,'native_calls':0,'HIA_VM_calls':0,'decoder_is_host_arena_oracle':True,'policy_and_serializer_full_generated_source':True,'primitive_get_put_host_model':True,'positive':[],'controls':[]};primary=None
 def alarm(s,f):raise TimeoutError('source model exceeded 180 seconds')
 old=signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,180)
 try:
  inputs=[]
  for name,cp,pp,rp in CASES:
   core=json.loads(cp.read_bytes());partition=json.loads(pp.read_bytes());requests=json.loads(rp.read_bytes());value={'schema':'hepta.hia.native-budgeted-core-projection.v1','core':core,'partition':partition,'public_entry':'f0'}
   status,raw,obs=run(program,value);assert status==len(raw) and status<0xffff0000,(name,status);parts,public=packet(raw);expected=[wire(r['json_input']) for r in requests['module_requests']];assert parts==expected;assert public==next(i for i,r in enumerate(requests['module_requests']) if r['public_roots'])
   for i,b in enumerate(parts):(OUT/(name+'.module%02d.json'%i)).write_bytes(b)
   (OUT/(name+'.packet')).write_bytes(raw);(OUT/(name+'.input.json')).write_bytes(wire(value));result['positive'].append({'name':name,'status':status,**obs,'module_inputs':[pin(b) for b in parts],'public_module':public,'full_expected_packets_equal':True,'all_function_bodies_and_actual_import_signatures_preserved':True});inputs.append(value)
  base=inputs[0]
  def reject(label,mutate):
   v=copy.deepcopy(base);mutate(v);code,raw,obs=run(program,v);assert code>=0xffff0000 and raw==b'',(label,code);result['controls'].append({'name':label,'status':code,**obs,'no_valid_request_packet':True})
  reject('v8-outside-v9-profile',lambda v:v['core'].__setitem__('schema','hepta.hia.program.v8'))
  reject('missing-definition',lambda v:v['partition']['modules'][0]['functions'].pop())
  reject('duplicate-definition',lambda v:v['partition']['modules'][1]['functions'].__setitem__(0,v['partition']['modules'][0]['functions'][0]))
  reject('unknown-definition',lambda v:v['partition']['modules'][0]['functions'].__setitem__(0,'absent_function'))
  reject('duplicate-module-name',lambda v:v['partition']['modules'][1].__setitem__('name',v['partition']['modules'][0]['name']))
  reject('8724-exceeds-one-module8192',lambda v:v['partition'].__setitem__('modules',[{'name':'too_large','functions':[f['name'] for f in v['core']['functions']]}]))
  reject('wrong-public-root-signature',lambda v:v.__setitem__('public_entry','f1'))
  reject('non-whole-program-partition',lambda v:v['partition'].__setitem__('scope','dependency-closure'))
  reject('non-null-whole-program-root',lambda v:v['partition'].__setitem__('root','f0'))
  reject('mutually-dependent-module-split',lambda v:v['partition'].__setitem__('modules',[{'name':'first','functions':[f['name'] for f in v['core']['functions'][:64]]},{'name':'second','functions':[f['name'] for f in v['core']['functions'][64:]]}]))
  result['passed']=True
 except BaseException as e:primary=e;result['error']=type(e).__name__+': '+str(e);(OUT/'error.traceback').write_text(traceback.format_exc())
 finally:
  signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,old);after={str(p):capture(p) for p in paths};result.update(before=before,after=after,all_inputs_physical_and_bytes_equal=before==after,elapsed_ns=time.monotonic_ns()-started)
  if before!=after:result['passed']=False
  (OUT/'RESULT.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('before','after')},sort_keys=True))
 if primary is not None:raise primary
 assert result['passed']
if __name__=='__main__':main()
