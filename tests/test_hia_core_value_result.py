"""Original HIA status and complete value-diagnostic differential controls."""
from __future__ import annotations
import ast, copy, json, struct, unittest
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from hepta import hia_core_value_result as result

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'examples/hia_bootstrap/core_value_result.hepta'
ORIGINAL_SOURCE=Path(__import__('tools.generate_hia_core_admission',fromlist=['x']).__file__).resolve().parents[1]/'examples/hia_bootstrap/core_admission.hepta'
OBSERVATIONS=[]
RAW_OBSERVATIONS=[]
VM_CALLS={'original':0,'candidate':0}
PACKETS={}
VM_OBSERVER=None

def wire(value):
    return json.dumps(value,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()

def parameter(name,typ):
    return {'name':name,'type':typ}

def instruction(op,args=(),out=(),**attrs):
    return {'op':op,'args':list(args),'out':[parameter(*p) for p in out],'attrs':attrs}

def block(name,params,ops,term):
    return {'id':name,'params':[parameter(*p) for p in params],'ops':ops,'term':term}

def function(name='f',params=(('x','u32'),),returns=('u32',),blocks=None):
    if blocks is None:
        blocks=[block('entry',params,[],{'op':'ret','values':['x']})]
    return {'name':name,'params':[parameter(*p) for p in params],'returns':list(returns),
            'effects':['alloc','read','write','trap'],'entry':'entry','blocks':blocks}

def program(fn=None):
    return {'schema':'hepta.hia.program.v9','module':'value_result','functions':[fn or function()]}

def cases():
    yield 'accepted-identity',wire(program()),0
    for missing in ('missing','m'*128):
        p=program();p['functions'][0]['blocks'][0]['ops']=[instruction('unknown.op',[missing])]
        yield 'instruction-undefined-'+str(len(missing)),wire(p),1
    p=program();p['functions'][0]['blocks'][0]['ops']=[instruction('unknown.op',['x','missing','x','late'])]
    yield 'instruction-ordered-duplicate-related',wire(p),1
    yield 'instruction-json-escaped-name',wire(p).replace(b'"missing"',b'"mi\\u0073sing"'),1
    p=program();p['functions'][0]['blocks'][0]['ops']=[
        instruction('const',[],[('first','u32')],value=1),
        instruction('unknown.op',['earlier','later'])]
    yield 'instruction-second-index-first-arg',wire(p),1
    p=program(function(blocks=[
        block('entry',[('x','u32')],[],{'op':'jump','target':'next','args':['x']}),
        block('next',[('y','u32')],[instruction('unknown.op',['x','y'])],{'op':'ret','values':['y']})]))
    yield 'instruction-nonlocal',wire(p),2
    for op in ('unknown.op','buffer.len','owner.drop'):
        p=program(function(params=[('owner','buffer')],returns=[],blocks=[
            block('entry',[('owner','buffer')],[instruction('owner.drop',['owner']),
                instruction(op,['owner'])],{'op':'ret','values':[]})]))
        yield 'instruction-consumed-before-'+op,wire(p),3
    p=program();p['functions'][0]['blocks'][0]['term']={'op':'ret','values':['missing','x']}
    yield 'return-undefined-before-arity',wire(p),1
    p=program(function(params=[('owner','buffer')],returns=['buffer'],blocks=[
        block('entry',[('owner','buffer')],[instruction('owner.drop',['owner'])],{'op':'ret','values':['owner']})]))
    yield 'return-consumed',wire(p),3
    p=program(function(blocks=[
        block('entry',[('x','u32')],[],{'op':'jump','target':'next','args':['x']}),
        block('next',[('y','u32')],[],{'op':'ret','values':['x']})]))
    yield 'return-nonlocal',wire(p),2
    p=program(function(blocks=[
        block('entry',[('x','u32')],[],{'op':'jump','target':'next','args':['missing']}),
        block('next',[('y','u32')],[],{'op':'ret','values':['y']})]))
    yield 'edge-undefined',wire(p),1
    p=program(function(params=[('owner','buffer')],returns=[],blocks=[
        block('entry',[('owner','buffer')],[instruction('owner.drop',['owner'])],
              {'op':'jump','target':'next','args':['owner']}),
        block('next',[('dst','buffer')],[instruction('owner.drop',['dst'])],{'op':'ret','values':[]})]))
    yield 'edge-consumed',wire(p),3
    p=program(function(blocks=[
        block('entry',[('x','u32')],[],{'op':'jump','target':'middle','args':['x']}),
        block('middle',[('y','u32')],[],{'op':'jump','target':'last','args':['x']}),
        block('last',[('z','u32')],[],{'op':'ret','values':['z']})]))
    yield 'edge-nonlocal',wire(p),2
    for mode in ('condition','then','else'):
        term={'op':'branch','cond':'c','then':{'target':'left','args':['x']},
              'else':{'target':'right','args':['missing_else']}}
        if mode in ('condition','then'): term['then']['args']=['missing_then']
        if mode=='condition': term['cond']='missing_condition'
        p=program(function(params=[('x','u32'),('c','bool')],blocks=[
            block('entry',[('x','u32'),('c','bool')],[],term),
            block('left',[('l','u32')],[],{'op':'ret','values':['l']}),
            block('right',[('r','u32')],[],{'op':'ret','values':['r']})]))
        yield 'branch-'+mode+'-precedence',wire(p),1
    p=program();p['functions'][0]['blocks'][0]['ops']=[instruction('unknown.op',['missing'])]
    q=copy.deepcopy(p);q['schema']='hepta.hia.program.v99'
    yield 'unprojected-schema-before-value',wire(q),None
    q=copy.deepcopy(p);q['exports']=['absent_export']
    yield 'unprojected-export-before-body',wire(q),None
    q=copy.deepcopy(p);bad=function('later');bad['params'][0]['type']='unknown';q['functions'].append(bad)
    yield 'unprojected-later-shape-before-earlier-body',wire(q),None
    q=program();q['functions'][0]['blocks'][0]['ops']=[
        instruction('unknown.op',['x']),instruction('unknown.op',['missing'])]
    yield 'unprojected-earlier-opcode-before-later-value',wire(q),None
    q=program();q['functions'][0]['blocks'][0]['ops']=[
        instruction('const',[],[('bad','u32')],value=True),instruction('unknown.op',['missing'])]
    yield 'unprojected-earlier-literal-before-later-value',wire(q),None
    q=program(function(params=[('owner','buffer')],returns=[],blocks=[
        block('entry',[('owner','buffer')],[
            instruction('borrow.read',['owner'],[('view','readbuf')]),
            instruction('owner.drop',['owner']),instruction('unknown.op',['missing'])],
            {'op':'ret','values':[]})]))
    yield 'unprojected-earlier-loan-before-later-value',wire(q),None
    p=program();p['functions'][0]['blocks'][0]['ops']=[instruction('const',[],[('n','u32')],value=0)]
    raw=wire(p)
    for token in (b'1.0',b'1e0',b'-0.0',b'1e999'):
        yield 'retained-core-number-domain-'+token.decode(),raw.replace(b'"value":0',b'"value":'+token),None
    for label,raw in [('empty',b''),('syntax',b'{'),('duplicate',b'{"schema":0,"schema":1}')]:
        yield 'unprojected-json-'+label,raw,None

def reference(raw):
    from hepta.hia_program import verify_program,HIAProgramRejected
    try: verify_program(raw)
    except HIAProgramRejected as error:
        return (type(error).__name__,error.code,str(error),
                None if error.location is None else tuple(error.location.items()),tuple(error.related_values))
    return None

@lru_cache(maxsize=2)
def checked(original=False):
    from hepta.hia_agent_assembly import assemble_program
    return assemble_program((ORIGINAL_SOURCE if original else SOURCE).read_bytes())

def vm(raw,original=False,state_delta=0,arena_delta=0):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    from hepta.hia_core_admission_native import scratch_sizes as old_sizes
    machine=_Machine(checked(original),3000000,256<<20,None,256)
    sizes=old_sizes(len(raw)) if original else result.scratch_sizes(len(raw))
    state,arena=bytearray(sizes[0]+state_delta),bytearray(sizes[1]+arena_delta)
    binding=result.InvocationBinding(len(raw),sha256(raw).hexdigest(),0,
        bytes.fromhex('254ea7ca14874b94ac0e04a2a6da45cc'),sha256(SOURCE.read_bytes()).hexdigest(),None,'core-vm')
    if not original and len(state)>=result.TRAILER_BYTES:
        state[-result.TRAILER_BYTES:-result.TRAILER_BYTES+16]=binding.challenge
    source=bytearray(raw)
    owners=[_Owner(-1,source),_Owner(-2,state),_Owner(-3,arena)]
    views=[_View(owners[0],False),_View(owners[1],True),_View(owners[2],True)]
    returned=None
    try:
        with (patch('json.loads',side_effect=AssertionError('host input parser')),
              patch('hepta.hia_program.verify_program',side_effect=AssertionError('host verifier')),
              patch('hepta.hia_program._decode',side_effect=AssertionError('host decode')),
              patch('hepta.hia_program._verify_function',side_effect=AssertionError('host body')),
              patch('hepta.hia_program._BlockCheck.value',side_effect=AssertionError('host value resolution'))):
            VM_CALLS['original' if original else 'candidate']+=1
            returned=machine.invoke(machine.functions['f0'],views)[0]
    finally:
        if VM_OBSERVER is not None:
            VM_OBSERVER('original' if original else 'candidate',raw,bytes(source),
                        bytes(state),bytes(arena),binding,returned,machine.steps)
    assert source==raw
    return returned,bytes(state),bytes(arena),binding,machine.steps

class CoreValueSourceTests(unittest.TestCase):
    def test_01_exact_original_algorithms_and_capacity(self):
        from tools import generate_hia_core_value_result as author
        from tools import generate_hia_core_admission as original
        from hepta.hia_agent_assembly import render_assembly,assemble_program
        class Strip(ast.NodeTransformer):
            def visit_Expr(self,node):
                if (isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Name)
                        and node.value.func.id in ('vset','value_record')):
                    return None
                return self.generic_visit(node)
        before=ast.parse(original.source_program()).body
        after=author.retained_functions()
        self.assertEqual(len(before),len(after))
        changed=[]
        for old,new in zip(before,after):
            if ast.dump(old)!=ast.dump(new):
                changed.append(old.name)
            self.assertEqual(ast.dump(old),ast.dump(Strip().visit(new)),old.name)
        self.assertEqual(changed,['value','check_block'])
        doc=author.document();fs=doc['functions'];bs=[b for f in fs for b in f['blocks']]
        self.assertEqual((len(fs),len(bs),sum(len(b['ops'])+1 for b in bs)),(81,1477,7581))
        self.assertLessEqual(max(len(f['blocks']) for f in fs),256)
        self.assertLessEqual(max(len(f['params']) for f in fs),16)
        self.assertLessEqual(max(len(b['params']) for b in bs),16)
        raw=render_assembly(doc).encode()
        self.assertEqual(raw,SOURCE.read_bytes())
        self.assertEqual(json.loads(assemble_program(raw).canonical_bytes),doc)

    def test_10_all_frozen_raw_old_new_and_complete_value_tuples(self):
        from hepta.hia_core_admission_native import ERROR_CODES
        frozen=list(cases())
        self.assertEqual(len(frozen),32)
        for label,raw,reason in frozen:
            with self.subTest(label=label):
                expected=reference(raw)
                old_status,*_,old_steps=vm(raw,True)
                status,state,arena,binding,steps=vm(raw)
                self.assertEqual(old_status,status,label)
                with (patch('json.loads',side_effect=AssertionError('projection JSON')),
                      patch('hepta.hia_program.verify_program',side_effect=AssertionError('projection verifier')),
                      patch('hepta.hia_program._verify_function',side_effect=AssertionError('projection body')),
                      patch('hepta.hia_program._BlockCheck.value',side_effect=AssertionError('projection value'))):
                    diagnostic=result.decode_result(state,arena,status,binding)
                    error=diagnostic.exception()
                if reason==0:
                    self.assertIsNone(expected)
                    self.assertIsNone(error)
                    actual=None
                elif reason is None:
                    self.assertIsNotNone(expected)
                    self.assertEqual(diagnostic.disposition,'UNPROJECTED_CORE_REFUSAL')
                    self.assertIs(type(error),result.UnprojectedCoreRefusal)
                    self.assertEqual(ERROR_CODES[status],expected[1])
                    self.assertIsNone(diagnostic.code)
                    self.assertIsNone(diagnostic.message)
                    self.assertIsNone(diagnostic.location)
                    self.assertEqual(diagnostic.related_values,())
                    actual=('unprojected',status)
                else:
                    self.assertEqual(diagnostic.reason,result.REASONS[reason])
                    actual=(type(error).__name__,error.code,str(error),
                            tuple(error.location.items()),tuple(error.related_values))
                    self.assertEqual(actual,expected)
                OBSERVATIONS.append({'label':label,'input_sha256':sha256(raw).hexdigest(),
                    'input_bytes':len(raw),'expected_reason':reason,'old_status':old_status,
                    'status':status,'reason':diagnostic.reason,'disposition':diagnostic.disposition,
                    'reference_tuple':expected,'projected_tuple':actual,
                    'old_steps':old_steps,'steps':steps,'input_unchanged':True,
                    'frame_sha256':sha256(state[-result.TRAILER_BYTES:-result.CONTEXT_BYTES]).hexdigest()})
                RAW_OBSERVATIONS.append((label,raw,status,state,arena,binding))
                if len(OBSERVATIONS)%8==0:
                    print(json.dumps({'source_vm_progress':len(OBSERVATIONS),'calls':VM_CALLS}),flush=True)

    def test_20_real_producer_protocol_and_owned_span_refusals(self):
        raw=next(raw for label,raw,_ in cases() if label=='instruction-ordered-duplicate-related')
        status,state,arena,binding,_=vm(raw)
        baseline=result.decode_result(state,arena,status,binding)
        self.assertEqual(baseline.related_values,('x','missing','x','late'))
        frame=len(state)-result.TRAILER_BYTES
        words=struct.unpack_from('<32Q',state,frame)
        def word(index,value):
            changed=bytearray(state);struct.pack_into('<Q',changed,frame+index*8,value);return bytes(changed)
        mutations=[
            ('nonce',word(0,words[0]^1),arena,status),
            ('echo',word(9,words[9]^1),arena,status),
            ('scope',word(4,3),arena,status),
            ('version',word(3,2),arena,status),
            ('input',word(7,len(raw)+1),arena,status),
            ('reserved',word(22,1),arena,status),
            ('wrong-reason-status',word(6,3),arena,status),
            ('unknown-reason',word(6,99),arena,status),
            ('unprojected-with-fields',word(8,2),arena,status),
            ('false-accepted',word(5,0),arena,0),
            ('location',word(11,0),arena,status),
            ('terminator-with-args',word(11,2),arena,status),
            ('operation',word(18,result.MAX_NODES),arena,status),
            ('overlap-state',word(19,0),arena,status),
            ('overlap-trailer',word(19,frame),arena,status),
            ('related-count',word(20,result.MAX_NODES+1),arena,status),
            ('related-bytes',word(21,words[21]+8),arena,status),
            ('fn-span',word(12,0),arena,status),
            ('fn-length',word(13,129),arena,status),
            ('short-state',state[:-1],arena,status),
            ('short-arena',state,arena[:-1],status)]
        bad=bytearray(state);struct.pack_into('<Q',bad,words[19],0)
        mutations.append(('related-span',bytes(bad),arena,status))
        bad=bytearray(arena);struct.pack_into('<Q',bad,0,0)
        mutations.append(('arena-magic',state,bytes(bad),status))
        bad=bytearray(arena);bad[words[12]]=255
        mutations.append(('arena-identifier-bytes',state,bytes(bad),status))
        self.assertEqual(len(mutations),24)
        for label,s,a,r in mutations:
            with self.subTest(protocol=label),self.assertRaises(result.ResultProtocolError):
                result.decode_result(s,a,r,binding)
        self.assertEqual(result.decode_result(state,arena,status,binding),baseline)
        RAW_OBSERVATIONS.append(('protocol-baseline',raw,status,state,arena,binding))

    def test_30_original_short_scratch_refusal(self):
        raw=wire(program())
        for state_delta,arena_delta in ((-1,0),(0,-1)):
            returned,*_=vm(raw,state_delta=state_delta,arena_delta=arena_delta)
            self.assertEqual(returned,result.ABI)

class CoreValueSelectionSourceTests(unittest.TestCase):
    """Source controls only: every loader/entry in these tests is forbidden or mocked."""
    def test_01_real_source_resource_and_frozen_plan(self):
        from tools import hia_core_value_result_cases as cases_module
        self.assertEqual(result.source_path(),SOURCE)
        self.assertEqual(sha256(SOURCE.read_bytes()).hexdigest(),
                         'd67d0fd79d1811729e59c634ed308270a349fef9733672f5510c644e2c603b77')
        groups=cases_module.build_groups()
        self.assertEqual([len(rows) for rows in groups.values()],[16,16])
        plan=cases_module.protocol_plan()
        self.assertEqual((len(plan['observation_labels']),len(plan['native_entry_labels'])),(51,10))
        self.assertEqual(2*sum(map(len,groups.values()))+len(plan['native_entry_labels']),74)
        self.assertEqual(len(cases_module.MUTATIONS),24)

    def _selected(self,folder,stack):
        import types
        source=Path(folder)/'source.hepta';source.write_bytes(b'control source')
        image_path=Path(folder)/'image.bin';image_path.write_bytes(b'control image')
        manifest=Path(folder)/'manifest.json'
        data={'schema':result.IMAGE_SCHEMA,'source_sha256':sha256(source.read_bytes()).hexdigest(),
              'image_sha256':sha256(image_path.read_bytes()).hexdigest(),
              'image_path':'image.bin','compiler_sha256':'a'*64}
        manifest.write_text(json.dumps(data))
        wanted=sha256(manifest.read_bytes()).hexdigest()
        image=result.NativeCoreValueResult.__new__(result.NativeCoreValueResult)
        image._mapping=types.SimpleNamespace(closed=False)
        image._image_address=128;image._image_size=len(image_path.read_bytes())
        image._entry=object()
        image.image_sha256=data['image_sha256']
        image.admitted_source_sha256=data['source_sha256']
        image.admitted_manifest_sha256=wanted
        identity={'manifest_sha256':wanted,'source_sha256':data['source_sha256'],
                  'image_sha256':data['image_sha256']}
        observation={'loaded_bytes':image._image_size,'loaded_sha256':data['image_sha256'],
                     'mapping_permissions':'r-xp','identity':identity}
        stack.enter_context(patch.object(result,'source_path',return_value=source))
        stack.enter_context(patch('hepta.hia_json_preflight_native._installed_json_image',return_value=image))
        stack.enter_context(patch.object(result,'_loaded_image_observation',return_value=observation))
        selected=result.CoreValueResultSelection(str(manifest),wanted)
        return selected,{'source':source,'image':image_path,'manifest':manifest}

    def test_02_three_real_files_rechecked_before_call(self):
        import tempfile
        from contextlib import ExitStack
        for kind in ('source','image','manifest'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
                selected,paths=self._selected(folder,stack)
                with patch.object(selected.image,'diagnose',side_effect=AssertionError('unexpected native entry')):
                    paths[kind].write_bytes(paths[kind].read_bytes()+b' ')
                    with self.assertRaises(ValueError):selected.diagnose(b'{}')

    def test_03_three_real_files_rechecked_in_finally(self):
        import tempfile
        from contextlib import ExitStack
        for kind in ('source','image','manifest'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
                selected,paths=self._selected(folder,stack)
                def changed(wire):
                    paths[kind].write_bytes(paths[kind].read_bytes()+b' ')
                    raise result.UnprojectedCoreRefusal(0xfffffff0)
                with patch.object(selected.image,'diagnose',side_effect=changed):
                    with self.assertRaises(ValueError):selected.diagnose(b'{}')

    def test_04_bound_image_object_identity_is_rechecked(self):
        import tempfile
        from contextlib import ExitStack
        with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
            selected,_=self._selected(folder,stack)
            selected._image=result.NativeCoreValueResult.__new__(result.NativeCoreValueResult)
            with self.assertRaises(ValueError):selected.check()

    def test_05_real_ffi_pointer_signatures_and_nonexecutable_mapping_refuse_without_entry(self):
        import ctypes,types
        memory=ctypes.create_string_buffer(b'nonexecutable source control')
        address=ctypes.addressof(memory)
        image=result.NativeCoreValueResult.__new__(result.NativeCoreValueResult)
        image._mapping=types.SimpleNamespace(closed=False)
        image._image_address=address;image._image_size=ctypes.sizeof(memory)
        image.image_sha256=sha256(memory.raw).hexdigest()
        image.admitted_source_sha256='1'*64;image.admitted_manifest_sha256='2'*64
        entry_type=ctypes.CFUNCTYPE(ctypes.c_uint64,*([ctypes.c_void_p,ctypes.c_uint64]*3))
        image._entry=entry_type(address);original=image._entry
        with patch.object(result,'_invoke_native_entry',side_effect=AssertionError('FFI must not run')):
            for kind in ('object','address','restype','argtypes','nonexecutable'):
                with self.subTest(kind=kind):
                    try:
                        if kind=='object':image._entry=lambda *args:0
                        elif kind=='address':image._entry=entry_type(address+1)
                        elif kind=='restype':original.restype=ctypes.c_uint32
                        elif kind=='argtypes':original.argtypes=(ctypes.c_void_p,)
                        with self.assertRaises(ValueError):image.diagnose(b'{}')
                    finally:
                        image._entry=original;original.restype=ctypes.c_uint64
                        original.argtypes=tuple([ctypes.c_void_p,ctypes.c_uint64]*3)

    def test_06_bad_manifest_hash_refuses_before_any_image_loader(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            manifest=Path(folder)/'manifest.json';manifest.write_bytes(b'{}')
            with patch('hepta.hia_json_preflight_native._installed_json_image',
                       side_effect=AssertionError('loader must not be entered')):
                with self.assertRaises(ValueError):
                    result.CoreValueResultSelection(str(manifest),'0'*64)
