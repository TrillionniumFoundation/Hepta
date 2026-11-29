"""Replay every retained real-kernel frame through the native live arena leaf.

The issued frame is made by the real native mechanical probe. This component
gate does not claim final owner dispatch, Value ownership or installed heap
qualification. The original full observation ledger, complete packet bytes,
kernel and reference reader are pinned, and every native input is reread.
"""
from pathlib import Path
import argparse,ast,ctypes as C,hashlib,json,os,stat,struct,time,traceback
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_live_arena as arena
from tools.qualify_hia_heap_native_mechanics import Native,initial,put,word
from tools.qualify_hia_heap_native_index import Native as Image

MASK=(1<<64)-1
ORIGINAL_HEAP='cf0c1ebdedc96bff20d8d3c7074faec13b953ef980d5bd1bfd990b0cd8179628'
OBSERVATIONS='313388a0fb4862e5b67abc4651495d3e60d7de2baf8394011e0382a4b8a1d0a2'
KERNEL='1619e04c3773f30776c60c45559bf4e1c77fb9c6cae3e180067584e54234522c'

def digest(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def physical(path):
 path=Path(path);fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
 with os.fdopen(fd,'rb') as stream:
  a=os.fstat(stream.fileno());assert stat.S_ISREG(a.st_mode) and a.st_nlink==1,str(path)
  raw=stream.read();b=os.fstat(stream.fileno())
 key=lambda v:(v.st_dev,v.st_ino,v.st_mode,v.st_size,v.st_mtime_ns,v.st_ctime_ns)
 assert key(a)==key(b)==key(path.lstat()) and len(raw)==a.st_size,str(path)
 return raw,{**digest(raw),'mode':stat.S_IMODE(a.st_mode)}

class Refused(Exception):pass

class Parser:
 def __init__(self,image,probe):
  self.image=Image(image);self.probe=Native(probe);self.k={**common.C,**arena.C}
  self.calls=[];self.resizes=[];self.issues=[]
 def state(self,profile=1,size=65536):
  state=initial(size);k=self.k
  put(state,k['HMC_PROFILE'],profile);put(state,k['HMC_FLAGS'],profile)
  rc=self.probe.call(state,0,k['HP_LIVE'],0,0,0,0,0,0,50001)
  assert rc==k['HMC_EFFECT'] and word(state,k['HMC_PENDING'])==1
  assert word(state,k['HMC_COMPLETED'])+1==word(state,k['HMC_SEQUENCE'])
  assert state[k['HMC_EFFECT_AT']:k['HMC_EFFECT_AT']+128]==state[k['HMC_ISSUED']:k['HMC_ISSUED']+128]
  self.issues.append(dict(returncode=rc,profile=profile,sequence=word(state,k['HMC_SEQUENCE']),frame=bytes(state[k['HMC_ISSUED']:k['HMC_ISSUED']+128]).hex()))
  return state
 def call(self,state,wire,workspace=b''):
  source=C.create_string_buffer(wire);target=(C.c_ubyte*len(state)).from_buffer(state)
  work=C.create_string_buffer(workspace) if workspace else None
  rc=int(self.image.entry(source,len(wire),target,len(state),work,len(workspace)));del target
  assert source.raw[:len(wire)]==wire
  self.calls.append(dict(input=digest(wire),returncode=rc,phase=word(state,self.k['HL_PHASE']),detail=word(state,self.k['HMC_DETAIL'])))
  return rc
 def run(self,state,wire,hook=None):
  k=self.k
  issued=(word(state,k['HMC_PENDING']),word(state,k['HMC_COMPLETED']))
  for turn in range(12):
   rc=self.call(state,wire)
   if hook is not None:
    changed=hook(state,rc)
    if changed is not None:wire=changed
   if rc==k['HMC_RESIZE']:
    need=word(state,k['HMC_RESIZE_NEEDED']);assert len(state)<need<=256*1024*1024
    self.resizes.append(dict(old=len(state),needed=need,phase=word(state,k['HL_PHASE'])))
    state.extend(bytes(need-len(state)));put(state,k['HMC_RESIZE_NEEDED'],0);continue
   if rc==k['HMC_CONTINUE']:continue
   if rc!=0:
    assert word(state,k['HL_READY'])==word(state,k['HL_WIRE_N'])==0
    assert word(state,k['HMC_OBJECT_FINISHED'])==0 and word(state,k['HMC_UNKNOWN'])==1
    assert (word(state,k['HMC_PENDING']),word(state,k['HMC_COMPLETED']))==issued
    raise Refused((rc,word(state,k['HMC_DETAIL'])))
   assert word(state,k['HL_READY'])==word(state,k['HMC_SEQUENCE'])==1
   assert word(state,k['HMC_OBJECT_FINISHED'])==0 and word(state,k['HMC_PENDING'])==1
   assert word(state,k['HMC_COMPLETED'])==0 and word(state,k['HMC_UNKNOWN'])==0
   at,n=word(state,k['HL_WIRE']),word(state,k['HL_WIRE_N'])
   disposition=word(state,k['HL_DISPOSITION']);need=word(state,k['HL_ARENA_NEEDED'])
   if disposition==1:
    assert at==n==0 and need>0;return disposition,need,b''
   assert disposition==0 and need==0 and at>=k['HMC_DATA'] and at+n<=len(state)
   return disposition,0,bytes(state[at:at+n])
  raise AssertionError('native live parser did not finish within its fixed phase count')
 def close(self):self.image.close();self.probe.close()

def envelope(packet,status,output,workspace,sequence=1):
 assert len(output)==32
 return b'HIALPR01'+struct.pack('<6Q',0,status,len(packet),32,len(workspace),sequence)+bytes(72)+packet+output+workspace

def old_reader(raw):
 assert hashlib.sha256(raw).hexdigest()==ORIGINAL_HEAP
 tree=ast.parse(raw);body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='_ArenaReader' or isinstance(n,ast.FunctionDef) and n.name=='_wire']
 assert len(body)==2
 def rejected(detail):raise ValueError(detail)
 scope=dict(struct=struct,MASK=MASK,rejected=rejected)
 exec(compile(ast.Module(body=body,type_ignores=[]),'complete-pinned-original-arena-reader','exec'),scope)
 return scope['_ArenaReader'],scope['_wire']

def reference(reader,workspace,output,status,record):
 size=len(workspace);needed,abi,semantic=struct.unpack_from('<3Q',workspace,72)
 if status==1:
  assert abi==semantic==0 and needed>size
  return 1,(max(needed,size*2)+4095)&~4095,None
 r=reader(workspace,word(workspace,64))
 if status==3:
  assert abi==0
  result=[1,semantic,*(r.text(r.word(at)) for at in (96,104,112))]
  if record is not None:
   e=record['error'];assert result==[1,e['native_code'],e['function'],e['block'],e['extra']]
  return 0,0,result
 if status!=0 or needed or abi or semantic:raise ValueError('original live dependency refused its ABI')
 analysis,graph,selected,mode=struct.unpack('<4Q',output)
 assert r.word(analysis)==graph and r.word(analysis+8)==mode and r.word(analysis+16)==r.word(analysis+40)==0
 count,nodes=r.word(graph),r.word(graph+8)
 assert nodes<=r.used and count<=(r.used-nodes)//48
 if mode<2:
  assert selected==MASK and not any(r.word(analysis+at) for at in (24,32,40,48,56))
  rows=[[r.text(r.word(nodes+i*48)),r.bigint(r.word(nodes+i*48+32))] for i in range(count)]
  result=[0,rows,None,0,0,0]
  if record is not None:assert rows==[list(row) for row in record['result']['summaries']]
 else:
  assert selected<count
  result=[0,[],r.bigint(r.word(r.word(analysis+64))),r.word(analysis+24),r.word(analysis+32),r.word(analysis+48)]
  if record is not None:
   expected=record['result'];assert result==[0,[],expected['peak'],expected['contexts'],expected['steps'],expected['peak_depth']]
 return 0,0,result

def call_kernel(native,packet,size):
 guard=bytes([0xb7])*16
 source=C.create_string_buffer(guard+packet+guard,len(packet)+32)
 output=C.create_string_buffer(guard+bytes([0xc3])*32+guard,64)
 workspace=C.create_string_buffer(guard+bytes([0xa5])*size+guard,size+32)
 rc=int(native.entry(C.byref(source,16),len(packet),C.byref(output,16),32,C.byref(workspace,16),size))
 for value in (source,output,workspace):assert value.raw[:16]==value.raw[-16:]==guard
 assert source.raw[16:-16]==packet
 return rc,output.raw[16:-16],workspace.raw[16:-16]

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for key in ('image','probe','kernel','original','reference','output'):ap.add_argument('--'+key,type=Path,required=True)
 args=ap.parse_args();args.output.mkdir(mode=0o700)
 inputs={}
 def hold(path):
  raw,pin=physical(path);name=str(path)
  if name in inputs:assert inputs[name]==pin
  else:inputs[name]=pin
  return raw
 image,probe,kernel,original=map(hold,(args.image,args.probe,args.kernel,args.original/'observations.json'))
 assert digest(kernel)==dict(bytes=546359,sha256=KERNEL)
 assert digest(original)==dict(bytes=764125,sha256=OBSERVATIONS)
 historical=json.loads(original);records=historical['cases']
 assert len(records)==327 and historical['source_unchanged'] is True and historical['build_inputs_unchanged'] is True
 assert len({r['test'] for r in records})==17 and historical['native_entries']>=len(records)
 reader,encode=old_reader(hold(args.reference))
 report=dict(schema='hia.heap-native-live-arena.component.v1',passed=False,scope='REAL_ORIGINAL_KERNEL_FRAMES_AND_PRIVATE_NATIVE_MECHANICAL_ISSUE_ONLY',whole_heap_qualified=False,installed_native_product_qualified=False,complete_owner_dispatch_qualified=False,actual_native_value_ownership_qualified=False,inputs=inputs,cases=[],kernel_calls=[])
 parser=Parser(image,probe);native=Image(kernel)
 report.update(parser_calls=parser.calls,native_private_issues=parser.issues,parser_resizes=parser.resizes)
 start=time.monotonic();candidates={}
 def save():
  tmp=args.output/'report.pending'
  with tmp.open('w') as f:json.dump(report,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  os.replace(tmp,args.output/'report.json')
 def record(name,**facts):report['cases'].append(dict(case=name,passed=True,**facts))
 def rejects(name,wire,alter=None,hook=None):
  state=parser.state()
  if alter is not None:alter(state)
  try:parser.run(state,wire,hook)
  except Refused:record(name)
  else:raise AssertionError(('native live parser admitted invalid state',name))
 try:
  for index,row in enumerate(records):
   name=row['packet_sha256'];assert len(name)==64 and all(x in '0123456789abcdef' for x in name)
   packet=hold(args.original/'packets'/(name+'.bin'));assert hashlib.sha256(packet).hexdigest()==name
   status,output,workspace=call_kernel(native,packet,row['workspace_bytes'])
   assert status==row['status'],(index,status,row['status'])
   if status==1:assert word(workspace,72)==row['needed']
   if 'full_raw_prefix' in row:
    prefix=row['full_raw_prefix'];assert prefix.startswith('entry-') and prefix[6:].isdigit()
    assert hold(args.original/'raw-cases'/(prefix+'.workspace.bin'))==workspace
    assert hold(args.original/'raw-cases'/(prefix+'.output.bin'))==output
   report['kernel_calls'].append(dict(index=index,original_test=row['test'],packet=digest(packet),workspace_bytes=len(workspace),actual_status=status,output=digest(output),complete_arena=digest(workspace)))
   wire=envelope(packet,status,output,workspace)
   if status not in (0,1,3):
    try:reference(reader,workspace,output,status,row)
    except ValueError:pass
    else:raise AssertionError('old reference unexpectedly accepted ABI refusal')
    rejects('original-frame-'+str(index),wire)
   else:
    disposition,needed,value=reference(reader,workspace,output,status,row)
    actual=parser.run(parser.state(profile=index%4+1),wire)
    expected=(disposition,needed,b'' if value is None else encode(value))
    assert actual==expected,(index,actual[:2],expected[:2],digest(actual[2]),digest(expected[2]))
    record('original-frame-'+str(index),original_test=row['test'],status=status,wire=digest(actual[2]),arena_bytes=len(workspace))
    kind='growth' if status==1 else 'semantic' if status==3 else 'legacy' if row['mode']<2 else 'finite'
    if kind not in candidates:candidates[kind]=(packet,status,output,workspace,wire,row)
   if index%40==0:save()
  assert set(candidates)=={'growth','semantic','legacy','finite'}
  packet,status,output,workspace,wire,row=candidates['finite'];k=parser.k
  for name,offset,value in [('magic',0,0),('operation',8,1),('return-width',16,1<<32),('packet-size',24,MASK),('output-size',32,31),('arena-size',40,len(workspace)+1),('sequence',48,2),*((f'reserved-{offset}',offset,1) for offset in range(56,128,8))]:
   bad=bytearray(wire);put(bad,offset,value);rejects('envelope-'+name,bytes(bad))
  for name,bad in [('short',wire[:127]),('truncated',wire[:-1]),('trailing',wire+b'\0')]:rejects('envelope-'+name,bad)
  for name,value in [('HMC_MAGIC_AT',0),('HMC_STATE',0),('HMC_PENDING',0),('HMC_CLEANUP_KNOWN',0),('HMC_UNKNOWN',1),('HMC_COMPLETED',1),('HMC_PRIMITIVE',k['HP_HASH']),('HMC_FLAGS',2)]:
   rejects('outer-'+name,wire,alter=lambda state,n=name,v=value:put(state,k[n],v))
  for fault in ('input','source-copy','frame','captured-frame','owner','captured-owner','source-address','source-size','packet-address','arena-address','allocation-end','ready'):
   changed=[]
   def drift(state,rc,fault=fault):
    if changed or rc!=k['HMC_CONTINUE']:return None
    changed.append(True)
    fields={'source-copy':word(state,k['HL_SOURCE'])+len(wire)-1,'frame':k['HMC_ISSUED']+127,'captured-frame':k['HL_FRAME_COPY']+127,'owner':k['HMC_PID'],'captured-owner':k['HL_OWNER_COPY']+24,'source-address':k['HL_SOURCE'],'source-size':k['HL_SOURCE_N'],'packet-address':k['HL_PACKET'],'arena-address':k['HL_ARENA'],'allocation-end':k['HL_ALLOCATION_END'],'ready':k['HL_READY']}
    if fault=='input':return wire[:-1]+bytes([wire[-1]^1])
    state[fields[fault]]^=1
    return None
   rejects('late-custody-'+fault,wire,hook=drift);assert changed
  for fault in ('wire-byte','wire-size','wire-address','wire-capacity','disposition','needed','measured'):
   changed=[]
   def drift(state,rc,fault=fault):
    if changed or rc!=k['HMC_CONTINUE'] or word(state,k['HL_PHASE'])!=2:return None
    changed.append(True)
    at=word(state,k['HL_WIRE']) if fault=='wire-byte' else k[{'wire-size':'HL_WIRE_N','wire-address':'HL_WIRE','wire-capacity':'HL_CAPACITY','disposition':'HL_DISPOSITION','needed':'HL_ARENA_NEEDED','measured':'HL_MEASURED'}[fault]]
    state[at]^=1
    return None
   rejects('terminal-output-'+fault,wire,hook=drift);assert changed
  state=parser.state();expected=parser.run(state,wire)
  try:parser.run(state,wire)
  except Refused:record('same-sequence-replay-refused')
  else:raise AssertionError('finished leaf replay accepted')
  state=parser.state();rc=parser.call(state,wire,b'x')
  assert rc==k['HMC_BAD'] and word(state,k['HL_READY'])==0;record('unexpected-workspace-refused')
  state=parser.state(size=k['HMC_DATA']);before=len(parser.resizes)
  assert parser.run(state,wire)==expected and len(parser.resizes)>before
  record('real-owner-buffer-growth-retry',resizes=len(parser.resizes)-before)
  for group in ('legacy','finite','semantic','growth'):
   packet,status,output,workspace,wire,row=candidates[group]
   def mutate(offset,value):
    altered=bytearray(workspace);put(altered,offset,value)
    return envelope(packet,status,output,bytes(altered))
   if group=='growth':
    for at,value in ((72,len(workspace)),(80,1),(88,1)):rejects('growth-header-'+str(at),mutate(at,value))
   else:
    rejects(group+'-used-outside-arena',mutate(64,len(workspace)+1))
    rejects(group+'-abi-outcome',mutate(80,1))
   if group in ('legacy','finite'):
    rejects(group+'-unexpected-growth',mutate(72,1));rejects(group+'-unexpected-semantic',mutate(88,1))
    analysis,graph,selected,mode=struct.unpack('<4Q',output)
    for at,value in ((analysis,graph+1),(analysis+8,mode+1),(analysis+16,1),(analysis+40,1),(graph,MASK),(graph+8,MASK)):
     rejects(group+'-result-header-'+str(at),mutate(at,value))
    nodes=word(workspace,graph+8)
    bigint=word(workspace,nodes+32) if group=='legacy' else word(workspace,word(workspace,analysis+64))
    for at,value in ((bigint,1),(bigint+8,MASK),(bigint+16,MASK)):
     rejects(group+'-bigint-header-'+str(at),mutate(at,value))
    count=word(workspace,bigint+8)
    if count:
     rejects(group+'-bigint-noncanonical-high-zero',mutate(bigint+24+(count-1)*8,0))
     rejects(group+'-bigint-limb-width',mutate(bigint+24,1<<32))
  report.update(passed=True,elapsed_seconds=time.monotonic()-start,original_kernel_replay_count=len(records),original_test_id_count=len({r['test'] for r in records}),original_packet_count=len({r['packet_sha256'] for r in records}))
 except BaseException as error:
  report.update(error=repr(error),traceback=traceback.format_exc(),elapsed_seconds=time.monotonic()-start)
 finally:
  parser.close();native.close()
  report['inputs_unchanged']=all(physical(Path(name))[1]==held for name,held in inputs.items())
  report['passed']=report['passed'] and report['inputs_unchanged']
  save()
 print(json.dumps({k:report.get(k) for k in ('passed','elapsed_seconds','original_kernel_replay_count','original_test_id_count','inputs_unchanged','error')},sort_keys=True),flush=True)
 raise SystemExit(0 if report['passed'] else 1)

if __name__=='__main__':main()
