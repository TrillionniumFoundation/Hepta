"""Source/protocol and real-file custody controls; no executable mapping."""
from __future__ import annotations
import ast, contextlib, ctypes, gzip, json, os, struct, sys, tempfile, types, unittest
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from hepta import hia_owned_scalar_wrappers as owned
from hepta import hia_owned_scalar_wrapper_selection as selection
from tools import hia_owned_scalar_wrapper_cases as cases
ROOT = Path(__file__).resolve().parents[1]
HIA = ROOT / 'examples/hia_bootstrap/owned_scalar_wrappers.hepta'
SAMPLE_SHA = 'd1e9e57970cc5606c796b742a95375fda60889c27e19b2e58cf490c05d97586e'
ORIGINAL_AST = {
 '_reference_normalize':'383deded1f5f953b1a36303d2407eb74743146cef5f25b12d894bce1d4b9fe28',
 '_reference_prologue':'a2c2bb431a87db58c27dec5057b4e7622caa294ac196a71fc7863189c0f948e7',
 '_Function':'bd963b7c9795741dbd01918536f0c64b81e41736963a8a0fa9d3168dd58e08f3',
 '_Emitter':'bfa5fea785d8d86ddb67252edbbc4f55c2511f7da56c1e21d6a22e11cf3d3584',
}

def protocol_sample():
 raw=(ROOT/'experiments/hia_owned_scalar_wrappers/source-vm-protocol-observation.v2.json.gz').read_bytes()
 assert sha256(raw).hexdigest()==SAMPLE_SHA
 row=json.loads(gzip.decompress(raw))
 wire,state=bytes.fromhex(row['input_hex']),bytes.fromhex(row['state_hex'])
 assert sha256(HIA.read_bytes()).hexdigest()==row['source_sha256']
 binding=owned.Binding.create(wire,HIA.read_bytes(),state[-152:-136],
                              base_offset=row['base_offset'])
 return row,wire,state,binding

class OwnedScalarWrapperSourceTests(unittest.TestCase):
 def test_original_ast_and_disabled_default(self):
  from tools import hia_owned_scalar_wrapper_native_cases as native_cases
  from hepta import hia_program_native  # Load ordinary modules before patching ast.
  from hepta.hia_program import verify_program
  raw=(ROOT/'hepta/hia_program_native.py').read_bytes()
  original_parse=ast.parse
  nodes={n.name:n for n in original_parse(raw).body
         if isinstance(n,(ast.ClassDef,ast.FunctionDef))}
  dump_options={'show_empty':True} if sys.version_info >= (3,13) else {}
  self.assertEqual({n:sha256(ast.dump(nodes[n],include_attributes=False,
                                    **dump_options).encode()).hexdigest()
                    for n in ORIGINAL_AST},ORIGINAL_AST)
  self.assertEqual(native_cases.ORIGINAL_AST,ORIGINAL_AST)
  self.assertIsNone(selection.implementation_identity());self.assertIsNone(selection._ACTIVE.get())
  original_dump=ast.dump;observed=[]
  def capture_dump(node,*args,**kwargs):
   text=original_dump(node,*args,**kwargs);observed.append((node.name,kwargs,text));return text
  stop=RuntimeError('source control stops after the original AST guard')
  with patch.object(native_cases.ast,'dump',side_effect=capture_dump),\
       patch.object(native_cases.retained,'load_frozen',side_effect=stop) as oracle:
   with self.assertRaises(RuntimeError) as raised:native_cases.freeze({'base':ROOT})
  self.assertIs(raised.exception,stop);oracle.assert_called_once_with()
  self.assertEqual([name for name,_,_ in observed],list(ORIGINAL_AST))
  for name,options,text in observed:
   self.assertEqual(sha256(text.encode()).hexdigest(),ORIGINAL_AST[name])
   self.assertIn('keywords=[]',text);self.assertIn('decorator_list=[]',text)
   if sys.version_info >= (3,13):self.assertIs(options.get('show_empty'),True)
   else:self.assertNotIn('show_empty',options)
  for name in ORIGINAL_AST:
   with self.subTest(mutated_original=name):
    tree=original_parse(raw)
    current={n.name:n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))}
    node=current[name]
    if name=='_reference_normalize':
     targets=[n for n in ast.walk(node) if isinstance(n,ast.Call)
              and isinstance(n.func,ast.Attribute) and n.func.attr=='alu_imm'
              and n.args and isinstance(n.args[0],ast.Constant) and n.args[0].value=='and']
     self.assertEqual(len(targets),1);targets[0].args[2].value=0
    elif name=='_reference_prologue':
     targets=[n for n in ast.walk(node) if isinstance(n,ast.Call)
              and isinstance(n.func,ast.Name) and n.func.id=='min']
     self.assertEqual(len(targets),1);targets[0].args[0].value=4095
    else:
     init=next(n for n in node.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
     attribute='cursor' if name=='_Function' else 'function_alignment'
     targets=[n for n in init.body if isinstance(n,ast.Assign)
              and len(n.targets)==1 and isinstance(n.targets[0],ast.Attribute)
              and n.targets[0].attr==attribute]
     self.assertEqual(len(targets),1)
     if name=='_Function':targets[0].value.value=16
     else:targets[0].value.body.value=2
    with patch.object(native_cases.ast,'parse',return_value=tree) as parsed,\
         patch.object(native_cases.retained,'load_frozen',
                      side_effect=AssertionError('unadmitted original reached fixture processing')) as oracle:
     with self.assertRaises(AssertionError):native_cases.freeze({'base':ROOT})
    parsed.assert_called_once_with(raw);oracle.assert_not_called()

 def test_generated_roundtrip_capacity_and_reused_encoder_decoder(self):
  from tools import generate_hia_owned_scalar_wrappers as gen
  from tools.generate_hia_machine_encoding import source_program as encoder
  from tools.generate_hia_agent_data_json import source_program as data_source
  from hepta.hia_agent_assembly import assemble_program,render_assembly
  doc=gen.document();self.assertEqual(render_assembly(doc).encode(),HIA.read_bytes())
  self.assertEqual(render_assembly(assemble_program(HIA.read_bytes()).as_dict()).encode(),HIA.read_bytes())
  blocks=[b for f in doc['functions'] for b in f['blocks']]
  for value,cap in ((len(doc['functions']),128),(len(blocks),1536),
      (sum(len(b['ops'])+1 for b in blocks),8192),
      (max(len(f['blocks']) for f in doc['functions']),256),
      (max(len(f['params']) for f in doc['functions']),16),
      (max(len(b['params']) for b in blocks),16)):
   self.assertLessEqual(value,cap)
  wanted=('encode_data','encode_arithmetic','encode_control','rr','memory','emit','little','put','get')
  original={n.name:n for n in ast.parse(encoder()).body}
  class Undo(ast.NodeTransformer):
   def visit_Name(self,node):
    if node.id.startswith('enc_') and node.id[4:] in wanted:node.id=node.id[4:]
    return node
   def visit_FunctionDef(self,node):
    node=self.generic_visit(node);node.name=node.name[4:];return node
  restored=Undo().visit(ast.parse(gen._encoding_helpers()))
  self.assertEqual(tuple(n.name for n in restored.body),wanted)
  for node in restored.body:self.assertEqual(ast.dump(node),ast.dump(original[node.name]))
  current={n.name:n for n in ast.parse(gen.source_program()).body}
  data=ast.parse(data_source()).body;self.assertEqual(len(data),15)
  for node in data:self.assertEqual(ast.dump(current[node.name]),ast.dump(node))

 def test_frozen_catalog_and_original_observations(self):
  doc=cases.load_frozen()
  self.assertEqual((len(doc['cases']),sum(r['vm'] for r in doc['cases'])),(122,109))
  self.assertEqual(sum(r['group']=='large-frame' for r in doc['cases']),6)
  for row in doc['cases']:
   with self.subTest(label=row['label']):
    actual=cases.reference(bytes.fromhex(row['input_hex']),row['base_offset'])
    self.assertEqual(actual,row['reference'])
    self.assertEqual(sha256(cases.wire(actual)).hexdigest(),row['reference_sha256'])

 def test_whole_program_callers_use_original_admission(self):
  from hepta.hia_program import verify_program
  self.assertEqual(len(cases.whole_programs()),7)
  for label,doc in cases.whole_programs():
   with self.subTest(label=label):
    self.assertEqual(verify_program(doc).as_dict()['module'],'owned_wrapper_unit')

 def test_actual_vm_record_and_protocol_corruptions(self):
  observed,raw,state,binding=protocol_sample()
  result=owned.decode_batch(state,observed['returned'],binding)
  self.assertEqual(result.text.hex(),observed['reference']['text_hex'])
  words=owned.HEADER.unpack_from(state,len(state)-owned.RESULT_BYTES)
  changes={0:0,1:2,2:1,3:len(raw)+1,4:1,5:words[5]-1,6:words[6]+1,
           7:words[7]+1,8:0,9:0,10:words[10]-1,11:words[11]+1,12:2,
           13:words[13]^1,14:words[14]^1,15:0,16:0,17:0,18:1,
           **{i:1 for i in range(19,32)}}
  for index,value in changes.items():
   modified=bytearray(state);struct.pack_into('<Q',modified,len(state)-256+index*8,value)
   with self.subTest(header=index),self.assertRaises(owned.WrapperProtocolError):
    owned.decode_batch(bytes(modified),0,binding)
  row=owned.ROW.unpack_from(state)
  changes={0:1,1:7,2:1,3:1,4:row[4]+1,5:0,6:row[6]+1,7:row[7]+1,
           8:row[8]+1,9:0,10:8,11:row[11]+1,12:0,13:1,14:1,15:1}
  for index,value in changes.items():
   modified=bytearray(state);struct.pack_into('<Q',modified,index*8,value)
   with self.subTest(row=index),self.assertRaises(owned.WrapperProtocolError):
    owned.decode_batch(bytes(modified),0,binding)
  for at in (owned.TEXT_START+row[5]-binding.base_offset-1,owned.TEXT_START+row[5]-binding.base_offset,row[6],row[8]):
   modified=bytearray(state);modified[at]=255
   with self.subTest(byte=at),self.assertRaises(owned.WrapperProtocolError):
    owned.decode_batch(bytes(modified),0,binding)
  for bad in (b'',state[:-1],state+b'\0',bytearray(state)):
   with self.assertRaises(ValueError):owned.decode_batch(bad,0,binding)
  for bad in (True,1,owned.ABI,-1,1<<32):
   with self.assertRaises(ValueError):owned.decode_batch(state,bad,binding)
  for bad in (replace(binding,input_size=len(raw)+1),replace(binding,input_sha256='invalid'),
      replace(binding,source_sha256='invalid'),replace(binding,challenge=b'0'*16),
      replace(binding,state_bytes=binding.state_bytes+1),replace(binding,arena_bytes=binding.arena_bytes+1),
      replace(binding,image_sha256='0'*64),replace(binding,observation='other')):
   with self.assertRaises(ValueError):owned.decode_batch(state,0,bad)
  # Valid-looking hashes are caller custody, not claims made by the binary frame.
  binding.check_bytes(raw,HIA.read_bytes())
  for data,source in ((raw+b' ',HIA.read_bytes()),(raw,HIA.read_bytes()+b' ')):
   with self.assertRaises(ValueError):binding.check_bytes(data,source)

 @contextlib.contextmanager
 def installation(self):
  with tempfile.TemporaryDirectory() as temporary:
   root=Path(temporary)
   paths={n:root/p for n,p in (('source','source.hepta'),('image','image.bin'),('manifest','manifest.json'))}
   paths['source'].write_bytes(HIA.read_bytes())
   paths['image'].write_bytes(b'not executable: mocked owned-wrapper image')
   value={'schema':owned.IMAGE_SCHEMA,'source_sha256':sha256(paths['source'].read_bytes()).hexdigest(),
          'image_path':'image.bin','image_sha256':sha256(paths['image'].read_bytes()).hexdigest(),
          'compiler_sha256':'a'*64}
   paths['manifest'].write_bytes(cases.wire(value));pin=sha256(paths['manifest'].read_bytes()).hexdigest()
   image=object.__new__(owned.NativeOwnedScalarWrappers)
   image.admitted_source_sha256=value['source_sha256'];image.admitted_manifest_sha256=pin
   image.image_sha256=value['image_sha256'];image._mapping=types.SimpleNamespace(closed=False)
   image._image_address,image._image_size=4096,len(paths['image'].read_bytes())
   entry_type=ctypes.CFUNCTYPE(ctypes.c_uint64,*([ctypes.c_void_p,ctypes.c_uint64]*3))
   image._entry=entry_type(4096)
   observed={'loaded_bytes':image._image_size,'loaded_sha256':image.image_sha256,
             'mapping_permissions':'r-xp','identity':image._observation_identity()}
   with (patch.object(owned,'source_path',return_value=paths['source']),
         patch('hepta.hia_json_preflight_native._installed_json_image',return_value=image) as loader,
         patch.object(owned,'_loaded_image_observation',return_value=observed)):
    yield paths,pin,image,loader

 def test_source_path_and_pre_mapping_binding(self):
  with patch('hepta.hia_native_admission_io.source_resource_path',return_value=HIA) as resolve:
   self.assertEqual(owned.source_path(),HIA)
  resolve.assert_called_once_with(owned.__file__,'examples/hia_bootstrap/owned_scalar_wrappers.hepta')
  with self.installation() as (paths,pin,image,loader):
   with self.assertRaises(ValueError):owned.OwnedScalarWrapperSelection(str(paths['manifest']),'0'*64)
   loader.assert_not_called()
   paths['source'].write_bytes(paths['source'].read_bytes()+b' ')
   with self.assertRaises(ValueError):owned.OwnedScalarWrapperSelection(str(paths['manifest']),pin)
   loader.assert_not_called()

 def test_real_file_replacement_bytes_metadata_and_symlink(self):
  for name in ('source','image','manifest'):
   for change in ('bytes','replacement','mode','symlink'):
    with self.subTest(file=name,change=change),self.installation() as (paths,pin,image,loader):
     chosen=owned.OwnedScalarWrapperSelection(str(paths['manifest']),pin)
     path,raw=paths[name],paths[name].read_bytes()
     if change=='bytes':path.write_bytes(raw+b' ')
     elif change=='replacement':
      other=path.with_suffix('.replacement');other.write_bytes(raw);os.replace(other,path)
     elif change=='mode':path.chmod(path.stat().st_mode^0o100)
     else:
      other=path.with_suffix('.target');other.write_bytes(raw);path.unlink();path.symlink_to(other)
     with self.assertRaises((ValueError,OSError)):chosen.check()
     self.assertEqual(loader.call_count,1)

 def test_exception_finally_and_loaded_owner_drift(self):
  for name in ('source','image','manifest'):
   with self.subTest(file=name),self.installation() as (paths,pin,image,loader):
    chosen=owned.OwnedScalarWrapperSelection(str(paths['manifest']),pin)
    def drift(*args,**kwargs):
     paths[name].write_bytes(paths[name].read_bytes()+b' ');raise RuntimeError('original invocation failure')
    with patch.object(owned.NativeOwnedScalarWrappers,'batch',side_effect=drift):
     with self.assertRaisesRegex(ValueError,'file changed'):chosen.batch(b'{}',base_offset=0)
  with self.installation() as (paths,pin,image,loader):
   chosen=owned.OwnedScalarWrapperSelection(str(paths['manifest']),pin);error=RuntimeError('original')
   with patch.object(owned.NativeOwnedScalarWrappers,'batch',side_effect=error):
    with self.assertRaises(RuntimeError) as caught:chosen.batch(b'{}',base_offset=0)
    self.assertIs(caught.exception,error)
  for change in ('owner','mapping','address','size','entry','identity','closed'):
   with self.subTest(change=change),self.installation() as (paths,pin,image,loader):
    chosen=owned.OwnedScalarWrapperSelection(str(paths['manifest']),pin)
    if change=='owner':chosen._image=object()
    elif change=='mapping':image._mapping=types.SimpleNamespace(closed=False)
    elif change=='address':image._image_address+=1
    elif change=='size':image._image_size+=1
    elif change=='entry':image._entry=lambda *args:0
    elif change=='identity':image.image_sha256='0'*64
    elif change=='closed':image._mapping.closed=True
    with self.assertRaises(ValueError):chosen.check()

 def test_ffi_pointer_mapping_permissions_and_loaded_bytes(self):
  image=object.__new__(owned.NativeOwnedScalarWrappers)
  image._mapping=types.SimpleNamespace(closed=False);image._image_address,image._image_size=4096,4
  entry_type=ctypes.CFUNCTYPE(ctypes.c_uint64,*([ctypes.c_void_p,ctypes.c_uint64]*3))
  image._entry=entry_type(4096);image.image_sha256=sha256(b'CODE').hexdigest()
  image.admitted_source_sha256,image.admitted_manifest_sha256='a'*64,'b'*64
  for maps,raw,allowed in (
      ('1000-2000 r-xp 0 00:00 0\n',b'CODE',True),
      ('1000-2000 rwxp 0 00:00 0\n',b'CODE',False),
      ('1000-2000 r--p 0 00:00 0\n',b'CODE',False),
      ('1001-2000 r-xp 0 00:00 0\n',b'CODE',False),
      ('1000-2000 r-xp 0 00:00 0\n'*2,b'CODE',False),
      ('1000-2000 r-xp 0 00:00 0\n',b'EVIL',False)):
   with patch('pathlib.Path.read_text',return_value=maps),patch('ctypes.string_at',return_value=raw):
    if allowed:self.assertEqual(owned._loaded_image_observation(image)['loaded_sha256'],image.image_sha256)
    else:
     with self.assertRaises(ValueError):owned._loaded_image_observation(image)
  for entry in (entry_type(4097),lambda *args:0):
   image._entry=entry
   with self.assertRaises(ValueError):owned._loaded_image_observation(image)

 def test_explicit_scope_options_no_fallback(self):
  fake=object.__new__(owned.OwnedScalarWrapperSelection);fake._identity=(('test-only','non-executable'),)
  with patch.object(owned.OwnedScalarWrapperSelection,'check'):
   with selection.owned_scalar_wrapper_scope(fake):
    self.assertIs(selection._ACTIVE.get(),fake);self.assertIsNotNone(selection.implementation_identity())
    with self.assertRaises(ValueError):
     with selection.owned_scalar_wrapper_scope(fake):pass
    good=dict(machine_plan=None,foreign_buffer_exports=(),scan_simd=None,binary64_sse2=None)
    selection.require_selected_profile(**good)
    for key,value in (('machine_plan',{}),('foreign_buffer_exports',[]),('scan_simd',{}),('binary64_sse2',{})):
     with self.subTest(option=key),self.assertRaises(ValueError):
      selection.require_selected_profile(**{**good,key:value})
   self.assertIsNone(selection._ACTIVE.get())
  with self.assertRaises(ValueError):
   with selection.owned_scalar_wrapper_scope(object()):pass
