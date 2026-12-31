"""Independent retained-prefix oracle and fixed candidate fixtures."""
from __future__ import annotations
import ast
import base64
import copy
from hashlib import sha256
import gzip
import json
from pathlib import Path
import types
import io
import os
import sys
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
PREFIX_AST_SHA256 = '9a6127742fef8c0d18a809c767ef9e9e9e5daef602b1dfde79d212d24ce49743'
VOCAB = {"opcodes":["bit.and","bit.not","bit.or","bit.xor","bool.and","bool.not","bool.or","borrow.mut","borrow.read","buffer.copy","buffer.copy_range","buffer.fill","buffer.fill_range","buffer.len","buffer.load","buffer.load.u64.be","buffer.load.u64.le","buffer.move_within","buffer.new","buffer.store","buffer.store.u64.be","buffer.store.u64.le","buffer.swap","buffer.try_new","call","chain.empty","chain.head_mut","chain.head_read","chain.is_empty","chain.pop","chain.try_push","compare.eq","compare.ge","compare.gt","compare.le","compare.lt","compare.ne","const","int.add.checked","int.add.wrap","int.cast","int.div.checked","int.mul.checked","int.mul.wrap","int.neg.checked","int.rem.checked","int.shl.checked","int.shr.checked","int.sub.checked","int.sub.wrap","loan.end","owner.drop","owner.move","select"],"schemas":["hepta.hia.program.v1","hepta.hia.program.v2","hepta.hia.program.v3","hepta.hia.program.v4","hepta.hia.program.v5","hepta.hia.program.v6","hepta.hia.program.v7","hepta.hia.program.v8","hepta.hia.program.v9"],"terminators":["branch","jump","ret","trap"],"types":["bool","buffer","chain","i16","i32","i64","i8","isize","mutbuf","readbuf","u16","u32","u64","u8","unit","usize"]}
MAX_BYTES, MAX_NODES, MAX_DEPTH = 8388608, 262144, 64
OLD_MESSAGES = {
    1: 'E_HIA_PROGRAM_PROFILE: Core schema lacks a reviewed direct lowering',
    2: 'E_HIA_PROGRAM_PROFILE: terminator lacks a reviewed direct lowering',
    3: 'E_HIA_PROGRAM_PROFILE: opcode lacks a reviewed direct lowering',
    4: 'E_HIA_PROGRAM_PROFILE: type lacks a reviewed direct lowering',
}
BASE = {'schema': 'hepta.hia.program.v8', 'module': 'support_scan', 'functions': [
    {'name': 'identity', 'params': [{'name': 'x', 'type': 'u64'}],
     'returns': ['u64'], 'effects': [], 'entry': 'entry', 'blocks': [
         {'id': 'entry', 'params': [{'name': 'x', 'type': 'u64'}],
          'ops': [], 'term': {'op': 'ret', 'values': ['x']}}]}],
    'exports': ['identity']}

def digest(raw):
    return sha256(raw).hexdigest()

def wire(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()

def source_pins():
    from hepta import hia_program_native as backend
    if (sorted(backend.CORE_SCHEMAS) != VOCAB['schemas']
            or sorted(backend.SUPPORTED_OPCODES) != VOCAB['opcodes']
            or sorted(backend._TYPES) != VOCAB['types']):
        raise ValueError('retained backend vocabulary differs')
    return {name: digest((ROOT/name).read_bytes()) for name in (
        'hepta/hia_program_native.py', 'hepta/hia_opcodes.py',
        'tools/hia_core_emitter_policy.py', 'tests/test_hia_agent_data_json_native.py',
        'tools/generate_hia_agent_data_json.py', 'tools/generate_hia_json_decode.py')}

def _prefix():
    from hepta import hia_program_native as backend
    module = ast.parse((ROOT / 'tools/hia_core_emitter_policy.py').read_text())
    cls = next(n for n in module.body if isinstance(n, ast.ClassDef) and n.name == '_Emitter')
    render = copy.deepcopy(next(n for n in cls.body if n.name == 'render'))
    render.body = render.body[:2]
    # The original digest includes every empty list field (CPython 3.12's
    # representation). Since 3.13 ast.dump omits those fields by default.
    # Keep the complete original representation and digest on both versions.
    dump_options = {'show_empty': True} if sys.version_info >= (3, 13) else {}
    expected = digest(ast.dump(ast.Module(body=render.body, type_ignores=[]),
                              annotate_fields=True, include_attributes=False,
                              indent=None, **dump_options).encode())
    if expected != PREFIX_AST_SHA256:
        raise ValueError('retained prefix AST differs')
    render.name = 'retained_render_prefix'
    namespace = {'CORE_SCHEMAS': frozenset(VOCAB['schemas']),
                 'SUPPORTED_OPCODES': frozenset(VOCAB['opcodes']),
                 '_TYPES': frozenset(VOCAB['types']), '_reject': backend._reference_reject}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[render], type_ignores=[])),
                 '<exact-retained-render-prefix>', 'exec'), namespace)
    return namespace['retained_render_prefix']

RETAINED = _prefix()

def member(value):
    """Test-only domain checker; never a candidate/runtime admission."""
    if type(value) is not dict or type(value.get('schema')) is not str:
        return False
    functions = value.get('functions')
    if type(functions) is not list:
        return False
    def params(rows):
        return type(rows) is list and all(type(row) is dict and type(row.get('type')) is str for row in rows)
    for fn in functions:
        if type(fn) is not dict or not params(fn.get('params')):
            return False
        if type(fn.get('returns')) is not list or any(type(t) is not str for t in fn['returns']):
            return False
        if type(fn.get('blocks')) is not list:
            return False
        for block in fn['blocks']:
            if type(block) is not dict or not params(block.get('params')):
                return False
            if type(block.get('term')) is not dict or type(block['term'].get('op')) is not str:
                return False
            if type(block.get('ops')) is not list:
                return False
            for ins in block['ops']:
                if type(ins) is not dict or type(ins.get('op')) is not str or not params(ins.get('out')):
                    return False
    return True

def reference(raw):
    value = json.loads(raw)
    if not member(value):
        raise ValueError('outside declared equivalence domain')
    try:
        RETAINED(types.SimpleNamespace(document=value))
    except BaseException as error:
        label = next((key for key, message in OLD_MESSAGES.items() if error.args == (message,)), None)
        if label is None:
            raise AssertionError('unexpected retained exception') from error
        return label, {'type': type(error).__module__ + '.' + type(error).__qualname__,
                       'args': list(error.args)}
    return 0, None

def location_model(value):
    """Independent list-accumulating index oracle; not the HIA algorithm."""
    if value['schema'] not in VOCAB['schemas']:
        return (1, None, None, None, 5, None)
    for fi, fn in enumerate(value['functions']):
        collected = [(p['type'], (fi, None, None, 1, i)) for i, p in enumerate(fn['params'])]
        collected += [(t, (fi, None, None, 2, i)) for i, t in enumerate(fn['returns'])]
        for bi, block in enumerate(fn['blocks']):
            collected += [(p['type'], (fi, bi, None, 3, i)) for i, p in enumerate(block['params'])]
            if block['term']['op'] not in VOCAB['terminators']:
                return (2, fi, bi, None, 6, None)
            for ii, ins in enumerate(block['ops']):
                if ins['op'] not in VOCAB['opcodes']:
                    return (3, fi, bi, ii, 7, None)
                collected += [(p['type'], (fi, bi, ii, 4, i)) for i, p in enumerate(ins['out'])]
        for typ, position in collected:
            if typ not in VOCAB['types']:
                return (4, *position)
    return (0, None, None, None, 0, None)

GROUPS = ('vocabulary','precedence','wire','shapes','json','byte-limits','node-limits','depth-limits')
GROUP_COUNTS = (132,45,8,85,8,2,2,2)
FROZEN_CASES_SHA256 = 'd1fbfc0f1223489563f8c0e4f3726c0e20767c44904083a6b648f037fdbf4000'
FROZEN_SOURCE_SHA256 = '5c950f321fa992738cd204d9ee5c14da027d0e039891e5aff3939558f3e579c4'
FROZEN_CASES = ROOT / 'tests/fixtures/hia_core_backend_support_v1.jsonl.gz'
SOURCE = ROOT / 'examples/hia_bootstrap/core_backend_support_result.hepta'

def load_frozen():
    """Read the original bytes; do not regenerate or substitute expected cases."""
    payload = FROZEN_CASES.read_bytes()
    if digest(payload) != FROZEN_CASES_SHA256:
        raise ValueError('frozen backend-support fixture payload differs')
    rows = []
    with gzip.GzipFile(fileobj=io.BytesIO(payload), mode='rb') as stream:
        for line in stream:
            row = json.loads(line)
            raw = base64.b64decode(row.pop('input_base64'), validate=True)
            if len(raw) != row['input_bytes'] or digest(raw) != row['input_sha256']:
                raise ValueError('frozen backend-support input differs')
            rows.append({**row, 'raw': raw})
    if (len(rows) != 284 or sum(row['vm'] for row in rows) != 278
            or tuple(sum(row['group'] == group for row in rows) for group in GROUPS) != GROUP_COUNTS
            or len({(row['group'], row['label']) for row in rows}) != 284):
        raise ValueError('frozen backend-support denominator differs')
    if digest(SOURCE.read_bytes()) != FROZEN_SOURCE_SHA256:
        raise ValueError('frozen backend-support HIA differs')
    return {'source_sha256': FROZEN_SOURCE_SHA256, 'vm_case_count': 278,
            'case_count': 284, 'payload_sha256': FROZEN_CASES_SHA256}, rows


NUMERIC_REFERENCE_LEXEMES_SHA256 = '1df9bc52af77f1b995940e1429130ffb0f972ac9708ed237a050f8590d3216cc'
NUMERIC_SUPPLEMENT_COUNT = 44

def numeric_cases():
    """Fixed additive controls; the original 284 compressed rows stay intact."""
    reference_path=ROOT/'tests/test_hia_agent_data_json_native.py'
    lexemes={}
    for node in ast.parse(reference_path.read_bytes()).body:
        if (isinstance(node,ast.Assign) and len(node.targets)==1
                and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('GOOD','BAD')):
            if node.targets[0].id in lexemes:
                raise ValueError('duplicate original numeric fixture assignment')
            lexemes[node.targets[0].id]=ast.literal_eval(node.value)
    encoded=json.dumps({name:[base64.b64encode(raw).decode() for raw in values]
                        for name,values in lexemes.items()},
                       sort_keys=True,separators=(',',':')).encode()
    if (set(lexemes)!={'GOOD','BAD'} or len(lexemes['GOOD'])!=18 or len(lexemes['BAD'])!=19
            or digest(encoded)!=NUMERIC_REFERENCE_LEXEMES_SHA256):
        raise ValueError('original numeric grammar controls differ')
    rows=[]
    def add(label,raw,*,equivalent,expected=0):
        error=location=None
        if equivalent:
            actual,error=reference(raw)
            if actual!=expected:
                raise ValueError('additive numeric retained-prefix oracle differs')
            location=list(location_model(json.loads(raw)))
        rows.append({'group':'numeric-json','label':label,'raw':raw,
                     'expected_status':expected,'expected_exception':error,
                     'expected_position':location,'equivalence_domain':equivalent,'vm':True,
                     'input_bytes':len(raw),'input_sha256':digest(raw)})
    base=wire(BASE)
    for index,raw in enumerate(lexemes['GOOD']):
        add('grammar-good-'+str(index).zfill(2),base[:-1]+b',"metadata":'+raw+b'}',equivalent=True)
    for index,raw in enumerate(lexemes['BAD']):
        add('grammar-bad-'+str(index).zfill(2),base[:-1]+b',"metadata":'+raw+b'}',
            equivalent=False,expected=0xffffffff)
    value=copy.deepcopy(BASE);value['metadata']=1.0
    add('ignored-root-metadata-1.0',wire(value),equivalent=True)
    value=copy.deepcopy(BASE)
    value['functions'][0]['blocks'][0]['ops']=[{
        'op':'const','args':[],'out':[{'name':'float_attr','type':'u64'}],'attrs':{'value':1.0}}]
    add('ignored-const-attrs-value-1.0',wire(value),equivalent=True)
    add('numeric-duplicate-decoded-key',
        base[:-1]+b',"metadata":{"x":1.0,"\\u0078":2e1}}',
        equivalent=False,expected=0xfffffffc)
    for origin in range(1,5):
        value=copy.deepcopy(BASE);fn=value['functions'][0];block=fn['blocks'][0]
        if origin==1:fn['params'][0]['type']=1.0
        elif origin==2:fn['returns']=[1.0]
        elif origin==3:block['params'][0]['type']=1.0
        else:block['ops']=[{'op':'const','args':[],'out':[{'name':'y','type':1.0}],'attrs':{}}]
        add('floating-type-origin-'+str(origin),wire(value),equivalent=False,expected=5)
    assert len(rows)==NUMERIC_SUPPLEMENT_COUNT and len({r['label'] for r in rows})==NUMERIC_SUPPLEMENT_COUNT
    return rows

def load_qualification_cases():
    original,rows=load_frozen()
    supplement=numeric_cases()
    return {**original,'original_case_count':284,'numeric_supplement_cases':44,
            'case_count':328,'vm_case_count':322},rows+supplement


def exception_record(error):
    return None if error is None else {
        'type': type(error).__module__ + '.' + type(error).__qualname__,
        'args': list(error.args)}

INPUT_EXCEPTION_MESSAGES = {
    5:'input is outside the owned backend-support shape profile',
    0xffffffff:'owned backend-support JSON syntax or Unicode refusal',
    0xfffffffe:'owned backend-support JSON byte/node/depth limit',
    0xfffffffc:'owned backend-support duplicate decoded JSON key',
}

def expected_exception(row):
    if row['equivalence_domain']:
        return row['expected_exception']
    return {'type':'hepta.hia_core_backend_support_result.BackendSupportInputRejected',
            'args':[INPUT_EXCEPTION_MESSAGES[row['expected_status']]]}

def position(diag):
    return [diag.status,diag.function_index,diag.block_index,
            diag.instruction_index,diag.where,diag.ordinal]

SHAPE_BASELINES = (
    (1,'params-0'),(2,'returns-0'),(3,'block-params-0'),(4,'instruction-out-0'),
    (5,'schema-0'),(6,'term-0'),(7,'instruction-op-0'),(8,'functions-0'),(9,'blocks-0'),
)
SHAPE_INCOMPATIBLE = {
    1:{4:None,5:0,6:0},2:{4:None,5:0,6:0},
    3:{4:None,5:None,6:0},4:{4:None,5:None,6:None},
    5:{4:0,5:0,6:0,8:0},6:{4:None,5:None,6:0,8:0},
    7:{4:None,5:None,6:None,8:0},8:{5:0,6:0,8:0},9:{4:None,6:0,8:0},
}

def protocol_plan():
    baselines = [('base','vocabulary','base')]
    baselines += [('shape-'+str(where),'shapes',label) for where,label in SHAPE_BASELINES]
    labels = ['native-packet-'+name for name,_,_ in baselines]
    labels += ['packet-word-'+str(i) for i in (0,1,2,3,4,7,10,11,12,13,14,15)]
    labels += ['packet-shape-'+str(i) for i in range(4)]
    labels += ['returned-'+str(i) for i in range(2)]
    labels += ['binding-'+str(i) for i in range(8)]
    labels += ['shape-'+str(where)+'-word-'+str(index)
               for where,changes in SHAPE_INCOMPATIBLE.items() for index in changes]
    labels += ['shape-missing-node-'+str(where) for where in (2,8)]
    shorts = ['state-minus-one','arena-minus-one','state-127','arena-127']
    for label in shorts:
        labels += ['short-native-'+label,'short-frame-'+label]
    labels += ['public-over-byte-direct','public-over-byte-selection','wrong-manifest-hash']
    for drift in ('source','image','manifest'):
        labels += ['real-during-call-drift-'+drift,'custody-'+drift+'-mapped-original-bytes']
    native = ['native-packet-'+name for name,_,_ in baselines]
    native += ['short-native-'+label for label in shorts]
    native += ['real-during-call-drift-'+drift for drift in ('source','image','manifest')]
    assert len(labels) == 85 and len(set(labels)) == 85 and len(native) == 17
    return {'baselines': [list(row) for row in baselines],
            'observation_labels': labels, 'native_entry_labels': native}

def prepare(context):
    """Reconcile the frozen oracle before the native plan is sealed."""
    from tools.qualify_hia_core_backend_support_result import save_record
    before = source_pins()
    original, rows = load_qualification_cases()
    for row in rows:
        if row['equivalence_domain']:
            status, error = reference(row['raw'])
            if ((status,error) != (row['expected_status'],row['expected_exception'])
                    or list(location_model(json.loads(row['raw']))) != row['expected_position']):
                raise ValueError('retained original oracle differs from frozen expected result')
    folder = context['base'] / 'fixtures'
    folder.mkdir(mode=0o700)
    original_payload = FROZEN_CASES.read_bytes()
    with (folder/'original-284.jsonl.gz').open('xb') as stream:
        stream.write(original_payload);stream.flush();os.fsync(stream.fileno())
    groups = []
    for group,count in zip(GROUPS+('numeric-json',),GROUP_COUNTS+(44,)):
        selected = [row for row in rows if row['group']==group]
        path = folder/(group+'.jsonl.gz')
        with path.open('xb') as rawout:
            with gzip.GzipFile(fileobj=rawout,mode='wb',mtime=0,filename='') as stream:
                for row in selected:
                    item={k:v for k,v in row.items() if k!='raw'}
                    item['input_base64']=base64.b64encode(row['raw']).decode()
                    stream.write(json.dumps(item,sort_keys=True,separators=(',',':')).encode()+b'\n')
            rawout.flush();os.fsync(rawout.fileno())
        payload=path.read_bytes()
        raw_limits=sum(len(row['raw'])>MAX_BYTES for row in selected)
        groups.append({'group':group,'cases':count,'path':str(path.relative_to(context['base'])),
                       'bytes':len(payload),'sha256':digest(payload),'native_calls':2*count-raw_limits})
    plan={
        'schema':'hepta.hia.core-backend-support-result-qualification-plan.v1',
        'status':'FIXED_BEFORE_NATIVE_EXECUTION','base_commit':context['expected_commit'],
        'source_sha256':FROZEN_SOURCE_SHA256,'retained_prefix_ast_sha256':PREFIX_AST_SHA256,
        'original_frozen_payload_sha256':FROZEN_CASES_SHA256,
        'original_frozen_payload_bytes':len(original_payload),'original_fixture_count':284,
        'original_vm_scheduled_cases':278,'original_large_boundary_cases':6,
        'numeric_supplement_cases':44,'total_vm_scheduled_cases':322,
        'numeric_reference_lexemes_sha256':NUMERIC_REFERENCE_LEXEMES_SHA256,
        'total_fixtures':328,'diagnostic_groups':groups,
        'protocol_plan':protocol_plan(),'protocol_observations':85,'protocol_native_calls':17,
        'total_native_calls':672,'reference_source_snapshot':before,
        'diagnostic_supervision':{
            'wall_seconds_per_group':20,'existing_run_bounded_cleanup_seconds':3,
            'cpu_seconds':10,'address_bytes':256<<20,'stack_bytes':8<<20,
            'file_bytes':16<<20,'descriptors':32,'stdout_stderr_bytes_each':1<<20},
        'retained_exception_projection_only_in_declared_JSON_domain':True,
        'frame_binding_is_not_transferable_proof':True,
        'no_default_selection_or_execution_authority':True,
    }
    assert sum(item['native_calls'] for item in groups)+17==672
    assert source_pins()==before
    save_record(context,'plan.json',plan)
    return plan

if __name__=='__main__':
    from tools.qualify_hia_core_backend_support_result import fixture_context
    plan=prepare(fixture_context())
    print(json.dumps({key:plan[key] for key in ('status','total_fixtures','total_native_calls')}),flush=True)
