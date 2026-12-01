"""Compile and compare retained Jobctl diagnostics with a pinned native B3.

This component proof preserves the original typed diagnostics, full Unicode
Debug table, literal bytes and key admission. Cold and whole release admission
remain separate gates.
"""
from pathlib import Path
import argparse,ast,copy,ctypes,hashlib,importlib.util,json,os,struct,subprocess,sys,time,traceback
import mmap

ROOT=Path(__file__).resolve().parents[1]
SOURCE_FILES=(
 'tools/qualify_hia_system_jobctl_diagnostic_compaction.py',
 'tests/fixtures/hia_system_jobctl_diagnostic_json_pre_compaction.py',
 'tools/generate_hia_system_jobctl_diagnostic_json.py',
 'tools/hia_system_jobctl_debug_ranges.txt',
)
OLD=ROOT/SOURCE_FILES[1]
NEW=ROOT/SOURCE_FILES[2]
EXPECTED_OLD='237b3d5abf32f9f3093c05f0a683ae364d61eb73ec46918e7d4e45eacd7a3163'

def sha(raw):return hashlib.sha256(raw).hexdigest()

class Image:
 def __init__(self,raw,capacity,workspace):
  self.mapping=mmap.mmap(-1,len(raw),prot=7);self.mapping.write(raw)
  self.entry=ctypes.CFUNCTYPE(ctypes.c_uint32,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t)(ctypes.addressof(ctypes.c_char.from_buffer(self.mapping)))
  self.capacity=capacity;self.workspace=workspace;self.guard=b'\xb3'*64
  self.out=ctypes.create_string_buffer(self.guard+b'\xa7'*capacity+self.guard)
  self.work=ctypes.create_string_buffer(self.guard+bytes(workspace)+self.guard)
  self.op=ctypes.addressof(self.out)+64;self.wp=ctypes.addressof(self.work)+64
 def invoke(self,raw,mode=None,reader=0):
  inp=ctypes.create_string_buffer(self.guard+raw+self.guard)
  ctypes.memset(self.op,0xa7,self.capacity)
  if mode is not None:ctypes.memmove(self.op,struct.pack('<2Q',mode,reader),16)
  got=self.entry(ctypes.addressof(inp)+64,len(raw),self.op,self.capacity,self.wp,self.workspace)
  assert inp.raw==self.guard+raw+self.guard+b'\0'
  for p in (ctypes.addressof(self.out),self.op+self.capacity,ctypes.addressof(self.work),self.wp+self.workspace):assert ctypes.string_at(p,64)==self.guard
  return got,ctypes.string_at(self.op,self.capacity)

def load(path,label):
 spec=importlib.util.spec_from_file_location(label,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.ROOT=ROOT;return m


def compile_child(compiler,pin,source,output):
 compiler=Path(compiler);source=Path(source);output=Path(output)
 image=compiler.read_bytes();assert sha(image)==pin
 code=mmap.mmap(-1,len(image),prot=7);code.write(image)
 entry=ctypes.CFUNCTYPE(ctypes.c_uint32,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t)(ctypes.addressof(ctypes.c_char.from_buffer(code)))
 raw=source.read_bytes();guard=b'\xb3'*64;capacity=1<<20
 inp=ctypes.create_string_buffer(guard+raw+guard)
 out=ctypes.create_string_buffer(guard+b'\xa7'*capacity+guard)
 work=ctypes.create_string_buffer(guard+bytes(capacity)+guard)
 started=time.monotonic()
 got=entry(ctypes.addressof(inp)+64,len(raw),ctypes.addressof(out)+64,capacity,ctypes.addressof(work)+64,capacity)
 elapsed=time.monotonic()-started
 assert 0<got<=capacity,got
 assert inp.raw==guard+raw+guard+b'\0'
 for buffer in (out,work):assert buffer.raw[:64]==buffer.raw[-65:-1]==guard
 binary=out.raw[64:64+got]
 assert source.read_bytes()==raw and compiler.read_bytes()==image
 with output.open('xb') as f:f.write(binary)
 print(json.dumps({'source_sha256':sha(raw),'source_bytes':len(raw),'compiler_sha256':pin,'image_sha256':sha(binary),'image_bytes':got,'elapsed_seconds':elapsed,'guards_and_inputs_unchanged':True}),flush=True)

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--compiler',type=Path,required=True);p.add_argument('--compiler-sha256',required=True);p.add_argument('--output',type=Path,required=True)
 a=p.parse_args();compiler=a.compiler.resolve(strict=True);compiler_raw=compiler.read_bytes();assert sha(compiler_raw)==a.compiler_sha256
 D=a.output.absolute();D.mkdir(mode=0o700,exist_ok=False);sys.path.insert(0,str(ROOT))
 inputs={name:(ROOT/name).read_bytes() for name in SOURCE_FILES}
 from hepta.hia_agent_assembly import render_assembly
 assert sha(OLD.read_bytes())==EXPECTED_OLD
 old,new=load(OLD,'jobctl_before'),load(NEW,'jobctl_after')
 before,after=ast.parse(old.source_program()),ast.parse(new.source_program())
 original={f.name:f for f in before.body};current={f.name:f for f in after.body}
 # All parser, number, Unicode and formatting algorithms are byte-for-byte AST
 # equal after removing only the explicit scratch argument on two helpers.
 changed={'metadata','key_id','literal'}
 for name,function in original.items():
  if name in changed:continue
  f=copy.deepcopy(current[name])
  if name=='expected':assert f.args.args.pop(1).arg=='w'
  for node in ast.walk(f):
   if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in ('literal','expected'):
    assert len(node.args)==4 and isinstance(node.args[1],ast.Name) and node.args[1].id=='w';node.args.pop(1)
  assert ast.dump(f,include_attributes=False)==ast.dump(function,include_attributes=False),name
 assert set(current)-set(original)=={'literal_data'}
 values={}
 real=old.literal_function
 def capture(mapping):values.update(mapping);return real(mapping)
 old.literal_function=capture;old.source_program();old.literal_function=real
 report={'schema':'hia.jobctl.compaction-native-differential.v1','scope':'actual pinned B3 component differential; not matching cold or whole release','compiler_path':str(compiler),'compiler_sha256':a.compiler_sha256,'source_sha256':{name:sha(raw) for name,raw in inputs.items()},'phase':'started','before_author_sha256':sha(OLD.read_bytes()),'candidate_author_sha256':sha(NEW.read_bytes()),'unchanged_algorithm_functions':sorted(set(original)-changed),'literal_count':len(values),'key_count':len(old.KEYS),'compile':{},'controls':{}}
 def save():(D/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 save();images={}
 try:
  for label,module in [('before',old),('candidate',new)]:
   public=ast.parse(module.source_program())
   wrapper=f'''def diagnostic_json(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 24:
        return 4294967295
    mode = word_load(s, 0)
    at = word_load(s, 8)
    identity = word_load(s, 16)
    if mode == 2:
        metadata(w)
        return 0
    if mode == 0:
        return literal(o, {'w, ' if label=='candidate' else ''}at, identity)
    size = length(s) - 24
    index = 0
    while index < size:
        store(w, {old.STRING} + index, byte(s, 24 + index))
        index = index + 1
    put(w, 16448, size)
    put(o, 0, key_id(w))
    return 8
'''
   harness=copy.deepcopy(public);harness.body[0]=ast.parse(wrapper).body[0]
   for kind,tree in [('public',public),('harness',harness)]:
    doc=module.document(ast.unparse(tree)+'\n','system_jobctl_diagnostic_json');raw=render_assembly(doc).encode();path=D/(label+'-'+kind+'.hepta');path.write_bytes(raw)
    flat=D/(label+'-'+kind+'.flat');r=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--compile-child',str(compiler),a.compiler_sha256,str(path),str(flat)],capture_output=True,timeout=20,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    (D/(label+'-'+kind+'.stdout')).write_bytes(r.stdout);(D/(label+'-'+kind+'.stderr')).write_bytes(r.stderr)
    assert r.returncode==0,r.stderr;report['compile'][label+'-'+kind]=json.loads(r.stdout);images[label+'-'+kind]=Image(flat.read_bytes(),8<<20 if kind=='public' else 512,44<<20 if kind=='public' else 2<<20);save()
  left,right=images['before-harness'],images['candidate-harness']
  for image in (left,right):assert image.invoke(struct.pack('<3Q',2,0,0))[0]==0
  count=0;transcript=hashlib.sha256()
  for identity in [*range(max(values)+2),(1<<64)-1]:
   expected=values.get(identity,'').encode()
   for at in (0,1,511-len(expected)):
    raw=struct.pack('<3Q',0,at,identity);a=left.invoke(raw);b=right.invoke(raw)
    want=bytearray(b'\xa7'*512);want[at:at+len(expected)]=expected
    assert a==b==(at+len(expected),bytes(want)),('literal',identity,at)
    transcript.update(raw);transcript.update(struct.pack('<Q',a[0]));transcript.update(a[1]);count+=1
  report['controls']['all_literal_ids_offsets_and_unknowns']={'cases':count,'sha256':transcript.hexdigest()};save();print('literal',count,flush=True)
  count=0;transcript=hashlib.sha256();keymap={k.encode():v for k,v in old.KEY_ID.items()}
  def key(raw):
   nonlocal count
   frame=struct.pack('<3Q',1,0,0)+raw;a=left.invoke(frame);b=right.invoke(frame)
   assert a==b and a[0]==8 and struct.unpack_from('<Q',a[1])[0]==keymap.get(raw,0),('key',raw,a[0],b[0])
   transcript.update(struct.pack('<Q',len(raw)));transcript.update(raw);transcript.update(a[1][:8]);count+=1
  for raw in keymap:
   key(raw)
   for at in range(len(raw)):
    for value in range(256):key(raw[:at]+bytes([value])+raw[at+1:])
   for at in range(len(raw)+1):key(raw[:at]);key(raw[:at]+b'x'+raw[at:])
  for size in range(80):key(bytes(size));key(b'\xff'*size)
  report['controls']['key_byte_mutations_and_boundaries']={'cases':count,'sha256':transcript.hexdigest()};save();print('keys',count,flush=True)
  left,right=images['before-public'],images['candidate-public'];count=0;transcript=hashlib.sha256()
  def public(raw,mode,reader=0):
   nonlocal count
   a=left.invoke(raw,mode,reader);b=right.invoke(raw,mode,reader)
   assert a==b,('public',mode,reader,raw[:120],a[0],b[0])
   transcript.update(struct.pack('<3Q',mode,reader,len(raw)));transcript.update(raw);transcript.update(struct.pack('<Q',a[0]));transcript.update(hashlib.sha256(a[1]).digest());count+=1
  def encode(v):return json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()
  primitives=[None,True,False,0,-1,1.5,'',[],{},'x',18446744073709551615,340282366920938463463374607431768211455]
  for mode in range(10):
   for reader in (0,1):
    for value in primitives:public(encode(value),mode,reader)
    for raw in [b'',b' ',b'{',b'[',b'"',b'null true',b'1e',b'1e9999',b'"\\ud800"',b'{"x":}',b'{"x":0,"x":1}',b'[1,]',b'\xef\xbb\xbf{}',b'"\xff"',b'['*130+b']'*130]:public(raw,mode,reader)
  for mode,(_name,_minimum,_deny,fields) in enumerate(old.SCHEMAS):
   for name,_kind,_required in fields:
    for value in primitives:public(encode({name:value}),mode)
   for keyname in old.KEYS:public(encode({keyname:None}),mode)
   public(encode({'unknown-field':{'deep':[None,{'value':'x'}]}}),mode)
  for raw in [bytes(range(256)),b'\0'*1024,b'\xff'*1024,b'\\"\n\r\t'*100,b'x'*1048577]:public(raw,10)
  report['controls']['public_typed_error_and_raw_json']={'cases':count,'sha256':transcript.hexdigest()};save();print('public',count,flush=True)
  scalar_count=0;batch=bytearray();batches=0
  for point in range(0x110000):
   if 0xd800<=point<=0xdfff:continue
   raw=chr(point).encode('utf8')
   if len(batch)+len(raw)>1048576:
    public(bytes(batch),10);batch.clear();batches+=1
   batch.extend(raw);scalar_count+=1
  if batch:public(bytes(batch),10);batches+=1
  assert scalar_count==1112064
  report['controls']['complete_unicode_debug']={'unicode_scalar_values':scalar_count,'batches':batches,'cumulative_public_transcript_sha256':transcript.hexdigest()}
  assert sha(OLD.read_bytes())==EXPECTED_OLD and sha(NEW.read_bytes())==report['candidate_author_sha256']
  assert compiler.read_bytes()==compiler_raw and all((ROOT/name).read_bytes()==raw for name,raw in inputs.items())
  report['phase']='passed';save();print(json.dumps({'phase':'passed','controls':report['controls']}),flush=True)
 except BaseException:
  report['phase']='failed';report['failure']=traceback.format_exc();save();raise

if __name__=='__main__':
 if len(sys.argv)==6 and sys.argv[1]=='--compile-child':compile_child(*sys.argv[2:])
 else:main()
