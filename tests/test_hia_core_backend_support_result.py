"""Source/VM differentials; no native invocation or whole-Emitter claim."""
from __future__ import annotations
import ast
import copy
import contextlib
from dataclasses import asdict, replace
from hashlib import sha256
import json
import io
from pathlib import Path
import struct
import sys
import time
import traceback
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
from tools import hia_core_backend_support_cases as cases
from hepta import hia_core_backend_support_result as protocol

CHALLENGE=bytes.fromhex('61a2748395b6c7d8e9f0011223344556')
SOURCE=ROOT/'examples/hia_bootstrap/core_backend_support_result.hepta'
VM_INVOCATIONS=0
PUBLIC_VM_INVOCATIONS=0
OBSERVATIONS=io.StringIO()
PROGRAM=None
SHAPE_RECORDS={}

def forbid_host():
    stack=contextlib.ExitStack()
    for target in (
      'json.loads','json.load','json.JSONDecoder.decode',
      'hepta.hia_json_decode_native.materialize',
      'hepta.hia_program.verify_program',
      'hepta.hia_program_native._Emitter.render',
      'hepta.hia_core_lowering_native.LoweringSession._primitive'):
        stack.enter_context(patch(target,side_effect=AssertionError('host path entered: '+target)))
    stack.enter_context(patch.object(cases,'RETAINED',side_effect=AssertionError('retained prefix entered')))
    return stack

def vm(raw,*,state_delta=0,arena_delta=0,state_size=None,arena_size=None,label='protocol'):
    global VM_INVOCATIONS
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    if type(raw) is not bytes:raise TypeError('exact immutable wire required')
    expected_state,expected_arena=protocol.scratch_sizes(len(raw))
    state_size=expected_state+state_delta if state_size is None else state_size
    arena_size=expected_arena+arena_delta if arena_size is None else arena_size
    state=bytearray(b'\xa5'*state_size);arena=bytearray(b'\xa5'*arena_size)
    if state_size>=protocol.RESULT_BYTES:state[-24:-8]=CHALLENGE
    original_state=bytes(state);original_arena=bytes(arena)
    binding=protocol.Binding.create(raw,SOURCE.read_bytes(),CHALLENGE)
    owners=[_Owner(-1,bytearray(raw)),_Owner(-2,state),_Owner(-3,arena)]
    views=[_View(owners[0],False),_View(owners[1],True),_View(owners[2],True)]
    machine=_Machine(PROGRAM,3_000_000,256<<20,None,256)
    observation={'label':label,'input_bytes':len(raw),'input_sha256':sha256(raw).hexdigest(),
                 'state_bytes':state_size,'arena_bytes':arena_size,'kind':'INDEPENDENT_CORE_VM'}
    try:
        VM_INVOCATIONS+=1
        with forbid_host():
            returned=machine.invoke(machine.functions['f0'],views)[0]
        packet=bytes(state[-protocol.RESULT_BYTES:]) if state_size>=protocol.RESULT_BYTES else bytes(state)
        observation.update(returned=returned,steps=machine.steps,
                           packet_hex=packet.hex(),arena_sha256=sha256(arena).hexdigest(),
                           input_unchanged=bytes(owners[0].data)==raw)
        if bytes(owners[0].data)!=raw:raise AssertionError('immutable VM input changed')
        if returned!=protocol.ABI:
            with forbid_host():result=protocol.decode_result(packet,returned,binding)
            observation['decoded']=asdict(result)
        return returned,packet,bytes(arena),binding,original_state,original_arena,bytes(state)
    except BaseException as error:
        observation['error']={'type':type(error).__name__,'message':str(error),
                              'traceback':traceback.format_exc()}
        raise
    finally:
        OBSERVATIONS.write(json.dumps(observation,sort_keys=True,default=lambda value:value.hex() if type(value) is bytes else str(value))+'\n');OBSERVATIONS.flush()

class OwnedBackendSupportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global PROGRAM
        from hepta.hia_agent_assembly import assemble_program
        cls.plan,cls.rows=cases.load_qualification_cases()
        cls.source_before=cases.source_pins()
        assert sha256(SOURCE.read_bytes()).hexdigest()==cls.plan['source_sha256']
        PROGRAM=assemble_program(SOURCE.read_bytes())

    def test_01_original_oracles_and_complete_vocabulary(self):
        for row in self.rows:
            if row['equivalence_domain']:
                expected,error=cases.reference(row['raw'])
                self.assertEqual((expected,error),(row['expected_status'],row['expected_exception']))
                self.assertEqual(list(cases.location_model(json.loads(row['raw']))),row['expected_position'])
        labels={r['label'] for r in self.rows if r['group']=='vocabulary'}
        for value in cases.VOCAB['schemas']:self.assertIn('schema-'+value,labels)
        for value in cases.VOCAB['opcodes']:self.assertIn('opcode-'+value,labels)
        for value in cases.VOCAB['terminators']:self.assertIn('term-'+value,labels)
        for value in cases.VOCAB['types']:
            for origin in range(4):self.assertIn('type-'+str(origin)+'-'+value,labels)

    def test_02_all_predeclared_vm_cases(self):
        completed=0
        for row in self.rows:
            if not row['vm']:continue
            with self.subTest(group=row['group'],label=row['label']):
                returned,packet,arena,binding,*_=vm(row['raw'],label=row['group']+'/'+row['label'])
                self.assertEqual(returned,row['expected_status'])
                with forbid_host():result=protocol.decode_result(packet,returned,binding)
                if result.status==5:
                    SHAPE_RECORDS.setdefault(result.where,(packet,binding))
                if row['equivalence_domain']:
                    error=result.exception()
                    observed=None if error is None else {
                        'type':type(error).__module__+'.'+type(error).__qualname__,'args':list(error.args)}
                    self.assertEqual(observed,row['expected_exception'])
                    self.assertEqual([result.status,result.function_index,result.block_index,
                                      result.instruction_index,result.where,result.ordinal],row['expected_position'])
            completed+=1
            if completed%25==0:print(json.dumps({'vm_cases_completed':completed}),flush=True)
        self.assertEqual(completed,self.plan['vm_case_count'])
        self.assertEqual(set(SHAPE_RECORDS),set(range(1,10)))

    def test_03_record_and_binding_refusals(self):
        raw=cases.wire(cases.BASE)
        returned,packet,arena,binding,*_=vm(raw,label='record-controls')
        changes={0:0,1:2,2:protocol.ABI,3:len(raw)+1,4:0,7:1,10:0,11:0,12:2,13:0,14:0,15:1}
        for index,value in changes.items():
            modified=bytearray(packet);struct.pack_into('<Q',modified,index*8,value)
            with self.assertRaises(ValueError):protocol.decode_result(bytes(modified),returned,binding)
        for value in (b'',packet[:-1],packet+b'\x00',bytearray(packet)):
            with self.assertRaises(ValueError):protocol.decode_result(value,returned,binding)
        with self.assertRaises(ValueError):protocol.decode_result(packet,1,binding)
        with self.assertRaises(ValueError):protocol.decode_result(packet,True,binding)
        for modified in (
          replace(binding,input_bytes=len(raw)+1),replace(binding,input_sha256=''),
          replace(binding,challenge=b'\x00'*16),replace(binding,source_sha256='bad'),
          replace(binding,image_sha256='0'*64),replace(binding,observation='native-image'),
          replace(binding,observation='other'),replace(binding,arena_bytes=128)):
            with self.assertRaises(ValueError):protocol.decode_result(packet,returned,modified)
        incompatible={
          1:{4:protocol.NONE,5:0,6:0},2:{4:protocol.NONE,5:0,6:0},
          3:{4:protocol.NONE,5:protocol.NONE,6:0},
          4:{4:protocol.NONE,5:protocol.NONE,6:protocol.NONE},
          5:{4:0,5:0,6:0,8:0},6:{4:protocol.NONE,5:protocol.NONE,6:0,8:0},
          7:{4:protocol.NONE,5:protocol.NONE,6:protocol.NONE,8:0},
          8:{5:0,6:0,8:0},9:{4:protocol.NONE,6:0,8:0}}
        for where,changes in incompatible.items():
            original,context=SHAPE_RECORDS[where]
            for index,value in changes.items():
                modified=bytearray(original);struct.pack_into('<Q',modified,index*8,value)
                with self.subTest(shape_where=where,word=index):
                    with self.assertRaises(ValueError):protocol.decode_result(bytes(modified),5,context)
        for where,index in ((2,8),(8,4)):
            original,context=SHAPE_RECORDS[where]
            modified=bytearray(original);struct.pack_into('<Q',modified,index*8,0)
            struct.pack_into('<Q',modified,9*8,protocol.NONE)
            with self.assertRaises(ValueError):protocol.decode_result(bytes(modified),5,context)

    def test_04_short_capacity_is_not_a_result(self):
        for label,kwargs in (
          ('state-minus-one',{'state_delta':-1}),('arena-minus-one',{'arena_delta':-1}),
          ('state-127',{'state_size':127}),('arena-127',{'arena_size':127})):
            returned,packet,arena,binding,before_state,before_arena,state=vm(cases.wire(cases.BASE),label=label,**kwargs)
            self.assertEqual(returned,protocol.ABI)
            self.assertEqual(state,before_state);self.assertEqual(arena,before_arena)
            with self.assertRaises(ValueError):protocol.decode_result(packet,returned,binding)

    def test_05_public_vm_owned_lifetimes(self):
        global PUBLIC_VM_INVOCATIONS
        from tools.hia_selfhost_bulk import Body
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program import execute_program
        raw=cases.wire(cases.BASE);state,arena=protocol.scratch_sizes(len(raw))
        body=Body(0);owners=[];views=[]
        for size,initial in ((len(raw),raw),(state,b''),(arena,b'')):
            owner=body.value('buffer','buffer.new',[body.const('usize',size)])
            view=body.value('mutbuf','borrow.mut',[owner])
            for index,value in enumerate(initial):
                if value:body.effect('buffer.store',[view,body.const('usize',index),body.const('u8',value)])
            owners.append(owner);views.append(view)
        body.effect('loan.end',[views[0]])
        views[0]=body.value('readbuf','borrow.read',[owners[0]])
        result=body.value('u32','call',views,{'function':'f0'})
        for view in views:body.effect('loan.end',[view])
        for owner in owners:body.effect('owner.drop',[owner])
        text=('hia-asm.v1 hepta.hia.program.v8 support_observer\n'
              'fn observe() -> (u32) effects(alloc,read,write,trap) entry(b0)\nblock b0()\n'
              +body.text()+'  ret('+result+')\nend\n'+SOURCE.read_text().split('\n',1)[1])
        program=assemble_program(text)
        PUBLIC_VM_INVOCATIONS+=1
        # execute_program performs its normal public program admission. This
        # witness is separate from the private-view, host-forbidden cases.
        observed=execute_program(program,'observe',[],max_steps=3_000_000)
        self.assertEqual(observed['status'],'returned');self.assertEqual(observed['result'],0)
        self.assertEqual(observed['resources']['live_owners'],0)
        self.assertEqual(observed['resources']['live_local_loans'],0)
        OBSERVATIONS.write(json.dumps({'kind':'PUBLIC_CORE_VM_OWNED_LIFETIME','result':observed},sort_keys=True)+'\n')
        OBSERVATIONS.flush()

    def test_06_source_pins_unchanged(self):
        self.assertEqual(cases.source_pins(),self.source_before)
        self.assertEqual(sha256(SOURCE.read_bytes()).hexdigest(),self.plan['source_sha256'])

class BackendSupportSelectionSourceTests(unittest.TestCase):
    """Real private-file refusals; mocked loader means native executions = 0."""
    def test_retained_prefix_preserves_original_complete_ast_digest(self):
        original = '9a6127742fef8c0d18a809c767ef9e9e9e5daef602b1dfde79d212d24ce49743'
        self.assertEqual(cases.PREFIX_AST_SHA256, original)
        with patch.object(cases, 'digest', wraps=cases.digest) as digest:
            retained = cases._prefix()
        digest.assert_called_once()
        raw = digest.call_args.args[0]
        self.assertEqual((len(raw), sha256(raw).hexdigest()), (3596, original))
        self.assertIn(b'keywords=[]', raw)
        self.assertIn(b'orelse=[]', raw)
        self.assertTrue(raw.endswith(b', type_ignores=[])'))
        self.assertIsNone(retained(type('Input', (), {'document': cases.BASE})()))

    def test_retained_prefix_semantic_changes_rejected_before_compilation(self):
        original = ast.parse((ROOT/'tools/hia_core_emitter_policy.py').read_text())
        for change in ('schema-name', 'membership', 'message', 'keyword',
                       'otherwise', 'removed-statement'):
            module = copy.deepcopy(original)
            emitter = next(n for n in module.body
                           if isinstance(n, ast.ClassDef) and n.name == '_Emitter')
            render = next(n for n in emitter.body
                          if isinstance(n, ast.FunctionDef) and n.name == 'render')
            prefix = ast.Module(body=render.body[:2], type_ignores=[])
            if change == 'schema-name':
                next(n for n in ast.walk(prefix)
                     if isinstance(n, ast.Name) and n.id == 'CORE_SCHEMAS').id = '_TYPES'
            elif change == 'membership':
                next(n for n in ast.walk(prefix)
                     if isinstance(n, ast.Compare)).ops[0] = ast.In()
            elif change == 'message':
                next(n for n in ast.walk(prefix)
                     if isinstance(n, ast.Constant)
                     and n.value == 'Core schema lacks a reviewed direct lowering').value += '!'
            elif change == 'keyword':
                next(n for n in ast.walk(prefix)
                     if isinstance(n, ast.Call)).keywords.append(
                         ast.keyword(arg='unexpected', value=ast.Constant(value=True)))
            elif change == 'otherwise':
                render.body[0].orelse.append(ast.Pass())
            else:
                del render.body[0]
            with self.subTest(change=change), \
                    patch.object(cases.ast, 'parse', return_value=module), \
                    patch.object(cases, 'compile', create=True) as compile_prefix:
                with self.assertRaisesRegex(ValueError, '^retained prefix AST differs$'):
                    cases._prefix()
                compile_prefix.assert_not_called()

    def test_generated_source_capacity_and_frozen_cases(self):
        from tools.generate_hia_core_backend_support_result import document
        from hepta.hia_agent_assembly import render_assembly
        value=document()
        self.assertEqual(render_assembly(value).encode(),SOURCE.read_bytes())
        blocks=[b for fn in value['functions'] for b in fn['blocks']]
        self.assertLessEqual(len(value['functions']),128)
        self.assertLessEqual(len(blocks),1536)
        self.assertLessEqual(sum(len(b['ops'])+1 for b in blocks),8192)
        self.assertLessEqual(max(len(fn['blocks']) for fn in value['functions']),256)
        self.assertLessEqual(max(len(fn['params']) for fn in value['functions']),16)
        self.assertLessEqual(max(len(b['params']) for b in blocks),16)
        plan,rows=cases.load_frozen()
        self.assertEqual((plan['case_count'],sum(r['vm'] for r in rows)),(284,278))
        combined,all_rows=cases.load_qualification_cases()
        self.assertEqual((combined['case_count'],sum(r['vm'] for r in all_rows)),(328,322))
        self.assertEqual(len(cases.numeric_cases()),44)
        self.assertEqual(len(cases.protocol_plan()['observation_labels']),85)
        self.assertEqual(len(cases.protocol_plan()['native_entry_labels']),17)

    def test_frozen_original_prefix_and_all_reference_expectations(self):
        before=cases.source_pins()
        _,rows=cases.load_qualification_cases()
        for row in rows:
            if row['equivalence_domain']:
                self.assertEqual(cases.reference(row['raw']),
                                 (row['expected_status'],row['expected_exception']))
                self.assertEqual(list(cases.location_model(json.loads(row['raw']))),
                                 row['expected_position'])
        self.assertEqual(cases.source_pins(),before)

    def test_retained_prefix_uses_complete_original_ast_dump(self):
        original_dump = cases.ast.dump
        observed = []
        def capture_dump(node, *args, **kwargs):
            text = original_dump(node, *args, **kwargs)
            observed.append((kwargs, text))
            return text
        with patch.object(cases.ast, 'dump', side_effect=capture_dump):
            retained = cases._prefix()
        self.assertTrue(callable(retained))
        self.assertEqual(len(observed), 1)
        options, text = observed[0]
        self.assertEqual(sha256(text.encode()).hexdigest(), cases.PREFIX_AST_SHA256)
        for field in ('keywords=[]', 'orelse=[]', 'ifs=[]', 'type_ignores=[]'):
            self.assertIn(field, text)
        if sys.version_info >= (3, 13):
            self.assertIs(options.get('show_empty'), True)
        else:
            self.assertNotIn('show_empty', options)

    def test_retained_prefix_semantic_mutations_still_refuse_before_exec(self):
        original_parse = cases.ast.parse
        source = (ROOT/'tools/hia_core_emitter_policy.py').read_text()
        for mutation in ('schema-code', 'terminator-set', 'opcode-condition',
                         'delayed-type-order'):
            with self.subTest(mutation=mutation):
                tree = original_parse(source)
                emitter = next(node for node in tree.body
                               if isinstance(node, cases.ast.ClassDef)
                               and node.name == '_Emitter')
                render = next(node for node in emitter.body
                              if isinstance(node, cases.ast.FunctionDef)
                              and node.name == 'render')
                functions = render.body[1]
                blocks = functions.body[1]
                if mutation == 'schema-code':
                    render.body[0].body[0].value.args[1].value = 'E_MUTATED'
                elif mutation == 'terminator-set':
                    blocks.body[1].test.comparators[0].elts.pop()
                elif mutation == 'opcode-condition':
                    blocks.body[2].body[0].test.ops[0] = cases.ast.In()
                else:
                    functions.body.insert(1, functions.body.pop(2))
                executions = []
                def forbidden_exec(*args, **kwargs):
                    executions.append(True)
                    raise AssertionError('unadmitted prefix was executed')
                with (patch.object(cases.ast, 'parse', return_value=tree),
                      patch.dict(cases.__dict__, {'exec': forbidden_exec})):
                    with self.assertRaisesRegex(ValueError, '^retained prefix AST differs$'):
                        cases._prefix()
                self.assertEqual(executions, [])

    def test_source_resource_is_anchored_to_own_module(self):
        with patch('hepta.hia_native_admission_io.source_resource_path',return_value=SOURCE) as resolve:
            self.assertEqual(protocol.source_path(),SOURCE)
        resolve.assert_called_once_with(protocol.__file__,
            'examples/hia_bootstrap/core_backend_support_result.hepta')

    @contextlib.contextmanager
    def installation(self):
        import tempfile,types
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            paths={key:root/name for key,name in
                   (('source','source.hepta'),('image','image.bin'),('manifest','manifest.json'))}
            paths['source'].write_bytes(SOURCE.read_bytes())
            paths['image'].write_bytes(b'not executable; loader is mocked')
            value={'schema':protocol.IMAGE_SCHEMA,
                   'source_sha256':sha256(paths['source'].read_bytes()).hexdigest(),
                   'image_path':'image.bin','image_sha256':sha256(paths['image'].read_bytes()).hexdigest(),
                   'compiler_sha256':'a'*64}
            paths['manifest'].write_text(json.dumps(value))
            expected=sha256(paths['manifest'].read_bytes()).hexdigest()
            image=object.__new__(protocol.NativeBackendSupportResult)
            image.admitted_manifest_sha256=expected
            image.admitted_source_sha256=value['source_sha256']
            image.image_sha256=value['image_sha256']
            image._mapping=types.SimpleNamespace(closed=False)
            image._image_address=4096
            image._image_size=len(paths['image'].read_bytes())
            image._entry=lambda *args:None
            observed={'loaded_bytes':image._image_size,'loaded_sha256':value['image_sha256'],
                      'mapping_permissions':'r-xp','identity':image._observation_identity()}
            with (patch.object(protocol,'source_path',return_value=paths['source']),
                  patch('hepta.hia_json_preflight_native._installed_json_image',return_value=image) as loader,
                  patch.object(protocol,'_loaded_image_observation',return_value=observed)):
                yield paths,expected,image,loader

    def test_real_file_bytes_replacement_metadata_and_symlink_refusals(self):
        import os
        for name in ('source','image','manifest'):
            for mode in ('bytes','replacement','metadata','symlink'):
                with self.subTest(file=name,mode=mode),self.installation() as (paths,pin,image,loader):
                    selected=protocol.BackendSupportResultSelection(str(paths['manifest']),pin)
                    path=paths[name]
                    raw=path.read_bytes()
                    if mode=='bytes':path.write_bytes(raw+b' ')
                    elif mode=='replacement':
                        other=path.with_name(path.name+'.replacement');other.write_bytes(raw);os.replace(other,path)
                    elif mode=='metadata':
                        path.chmod(path.stat().st_mode ^ 0o100)
                    else:
                        target=path.with_name(path.name+'.target');target.write_bytes(raw)
                        path.unlink();path.symlink_to(target)
                    with self.assertRaises((ValueError,OSError)):
                        selected.check()
                    self.assertEqual(loader.call_count,1)

    def test_call_finally_rejects_real_file_drift_and_preserves_original_error_without_drift(self):
        for name in ('source','image','manifest'):
            with self.subTest(file=name),self.installation() as (paths,pin,image,loader):
                selected=protocol.BackendSupportResultSelection(str(paths['manifest']),pin)
                def change(*args):
                    paths[name].write_bytes(paths[name].read_bytes()+b' ')
                    raise RuntimeError('injected call exception')
                with patch.object(protocol.NativeBackendSupportResult,'diagnose',side_effect=change):
                    with self.assertRaisesRegex(ValueError,'selected file changed'):
                        selected.diagnose(b'{}')
        with self.installation() as (paths,pin,image,loader):
            selected=protocol.BackendSupportResultSelection(str(paths['manifest']),pin)
            original=RuntimeError('original')
            with patch.object(protocol.NativeBackendSupportResult,'diagnose',side_effect=original):
                with self.assertRaises(RuntimeError) as raised:selected.diagnose(b'{}')
                self.assertIs(raised.exception,original)

    def test_manifest_and_source_binding_fail_before_loading(self):
        with self.installation() as (paths,pin,image,loader):
            with self.assertRaises(ValueError):
                protocol.BackendSupportResultSelection(str(paths['manifest']),'0'*64)
            loader.assert_not_called()
            paths['source'].write_bytes(paths['source'].read_bytes()+b' ')
            with self.assertRaises(ValueError):
                protocol.BackendSupportResultSelection(str(paths['manifest']),pin)
            loader.assert_not_called()
        with self.installation() as (paths,pin,image,loader):
            image.admitted_manifest_sha256='0'*64
            with self.assertRaises(ValueError):
                protocol.BackendSupportResultSelection(str(paths['manifest']),pin)

    def test_loaded_owner_pointer_entry_identity_and_closed_mapping_refusals(self):
        import types
        for change in ('owner','mapping','address','size','entry','identity','closed','loaded-observation'):
            with self.subTest(change=change),self.installation() as (paths,pin,image,loader):
                selected=protocol.BackendSupportResultSelection(str(paths['manifest']),pin)
                if change=='owner':selected._image=object()
                elif change=='mapping':image._mapping=types.SimpleNamespace(closed=False)
                elif change=='address':image._image_address+=1
                elif change=='size':image._image_size+=1
                elif change=='entry':image._entry=lambda *args:None
                elif change=='identity':image.image_sha256='0'*64
                elif change=='closed':image._mapping.closed=True
                if change=='loaded-observation':
                    with patch.object(protocol,'_loaded_image_observation',return_value={}):
                        with self.assertRaises(ValueError):selected.check()
                else:
                    with self.assertRaises(ValueError):selected.check()

    def test_loaded_observation_requires_RX_and_actual_loaded_bytes(self):
        import types
        image=object.__new__(protocol.NativeBackendSupportResult)
        image._mapping=types.SimpleNamespace(closed=False);image._image_address=4096;image._image_size=4
        import ctypes
        entry_type=ctypes.CFUNCTYPE(ctypes.c_uint64,*([ctypes.c_void_p,ctypes.c_uint64]*3))
        image._entry=entry_type(4096)
        image.image_sha256=sha256(b'CODE').hexdigest()
        image.admitted_source_sha256='a'*64;image.admitted_manifest_sha256='b'*64
        for maps,data,allowed in (
                ('1000-2000 r-xp 0 00:00 0\n',b'CODE',True),
                ('1000-2000 rwxp 0 00:00 0\n',b'CODE',False),
                ('1000-2000 r--p 0 00:00 0\n',b'CODE',False),
                ('1000-2000 r-xp 0 00:00 0\n',b'EVIL',False),
                ('1001-2000 r-xp 0 00:00 0\n',b'CODE',False),
                ('1000-2000 r-xp 0 00:00 0\n'*2,b'CODE',False)):
            with patch('pathlib.Path.read_text',return_value=maps),patch('ctypes.string_at',return_value=data):
                if allowed:self.assertEqual(protocol._loaded_image_observation(image)['loaded_sha256'],image.image_sha256)
                else:
                    with self.assertRaises(ValueError):protocol._loaded_image_observation(image)
        for entry in (lambda *a:0,entry_type(4097),ctypes.CFUNCTYPE(ctypes.c_uint32)(4096)):
            image._entry=entry
            with self.assertRaises(ValueError):protocol._loaded_image_observation(image)
        for change in ('argtypes','restype'):
            image._entry=entry_type(4096)
            setattr(image._entry,change,() if change=='argtypes' else ctypes.c_uint32)
            with self.assertRaises(ValueError):protocol._loaded_image_observation(image)

    def test_selection_result_binding_and_unexpected_return_refused(self):
        with self.installation() as (paths,pin,image,loader):
            selected=protocol.BackendSupportResultSelection(str(paths['manifest']),pin)
            raw=b'{}'
            binding=protocol.Binding(len(raw),sha256(raw).hexdigest(),b'C'*16,
                image.admitted_source_sha256,image.image_sha256,'native-image',128)
            good=protocol.Result(0,None,None,None,0,None,None,120,1,binding)
            for changed in (None,replace(good,binding=replace(binding,input_sha256='0'*64)),
                            replace(good,binding=replace(binding,source_sha256='0'*64)),
                            replace(good,binding=replace(binding,image_sha256='0'*64)),
                            replace(good,binding=replace(binding,observation='core-vm'))):
                with patch.object(protocol.NativeBackendSupportResult,'diagnose',return_value=changed):
                    with self.assertRaises(protocol.ResultProtocolError):selected.diagnose(raw)
            with patch.object(protocol.NativeBackendSupportResult,'diagnose',return_value=good):
                self.assertIs(selected.diagnose(raw),good)

if __name__=='__main__':
    unittest.main()
