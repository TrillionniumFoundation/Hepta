"""Source-language comparisons for the two explicit composite requests."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import sys
from unittest.mock import patch

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from hepta import hia_program as core

OLD = '2ce8afa4b6c2d7373f527e3efb11d146a4e143c19df57008854a095571849625'
NEW = '67658659e04e696bc7de1c2b28e76eb7e0a06185eccb5945cf5fc551029c8f43'
PLANS = 'b1b67bdeec4b2ea5685c5c1c61932d16cdbcd120af71b22c5097c5f69d438173'
MODES = (b'elaborate\n', b'composite\n')


def digest(raw):
    return sha256(raw).hexdigest()


def need(value, message):
    if not value:
        raise ValueError(message)


def compact(document):
    return json.dumps(document, separators=(',',':')).encode()


def call(tool, raw, code=0):
    proc = subprocess.run([tool], input=raw, capture_output=True, timeout=180, env={'PATH':''})
    need(proc.returncode == code and not proc.stderr and bool(proc.stdout)==(code==0),
         f'{tool.name} on {digest(raw)} required {code}, got {proc.returncode} with {len(proc.stdout)} bytes')
    return proc.stdout


def source(name):
    if name == 'composite_v2':
        return json.loads((ROOT/'examples/hia_recursive_chain/composite_v2.hepta').read_bytes())
    return json.loads((ROOT/'examples/hia_program'/(name+'.hepta')).read_bytes())


def field(name, typ):
    return dict(name=name,type=typ)


def record(name, fields, params=None):
    return dict(name=name, kind='record', params=params or [], fields=fields)


def nested(depth):
    doc = source('partial_record')
    item = 'Z'
    for _ in range((depth-5)//2):
        item = dict(name='Box', args=[item])
    if depth % 2 == 0:
        item = dict(partial=item, initialized=[])
    doc['types'].extend([record('Box', [], ['Item']),
                         record('Envelope', [field('stored', item)], ['Z'])])
    return doc


def measure(doc):
    if type(doc) not in (list,dict):
        return 0
    values = doc.values() if isinstance(doc,dict) else doc
    return max((measure(v)+1 for v in values), default=0)


def malformed():
    for label, definition in [
            ('unused_unknown', record('Unused',[field('value','NotDeclared')])),
            ('unused_cycle', record('Unused',[field('value','Unused')])),
            ('unused_reserved', record('u32',[])),
            ('unused_repeated_parameter', record('Unused',[],['V','V'])),
            ('unused_repeated_field', record('Unused',[field('x','u8'),field('x','u8')])),
            ('unused_field_budget', record('Unused',[field('x'+str(i),'u8') for i in range(65)])),
            ('unused_unsupported_kind', dict(name='Unused',params=[],kind='other')),
            ('unused_unknown_key', dict(record('Unused',[]),other=[])),
            ('unused_wrong_arity', record('Unused',[field('value',dict(name='Choice',args=['u8']))])),
            ('unused_partial_in_v1', record('Unused',[field('value',dict(partial='Unused',initialized=[]))]))]:
        doc = source('generic_owned_enum')
        doc['types'].append(definition)
        yield label,doc
    doc = source('generic_owned_enum')
    doc['types'].append(deepcopy(doc['types'][0]))
    yield 'duplicate_nominal',doc
    doc = source('generic_owned_enum')
    variants = doc['types'][0]['variants']
    variants[1]['name'] = variants[0]['name']
    yield 'duplicate_variant',doc
    for label,key,value in [('task_state','state','u32'), ('task_result','result','bool'),
                            ('task_parameters','params',['T']), ('task_cancel','cancel','poll_owned'),
                            ('task_poll','poll','cancel_owned')]:
        doc = source('cooperative_task')
        next(t for t in doc['types'] if t['kind']=='task')[key] = value
        yield label,doc
    doc = source('stored_loan_record')
    doc['functions'][0]['returns'] = ['Stored']
    yield 'escaping_stored_loan',doc
    doc = source('stored_loan_record')
    ops = doc['functions'][0]['blocks'][1]['ops']
    del ops[next(i for i,op in enumerate(ops) if op['op']=='loan.end')]
    yield 'missing_loan_end',doc
    for label, initialized in [('partial_duplicate',['data','data']),
                               ('partial_order',['marker','data']), ('partial_unknown',['other'])]:
        doc = source('partial_record')
        doc['functions'][0]['blocks'][0]['ops'][4]['out'][0]['type']['initialized'] = initialized
        yield label,doc
    doc = source('partial_record')
    doc['functions'][0]['blocks'][0]['ops'].pop()
    yield 'missing_owner_drop',doc
    doc = source('partial_record')
    doc['functions'][0]['blocks'][0]['ops'][3]['out'][0]['name'] = 'size'
    yield 'duplicate_binding',doc
    for label,program,schema in [
            ('partial_in_v2','partial_record','hepta.hia.composite.v2'),
            ('chain_in_v1','composite_v2','hepta.hia.composite.v1'),
            ('unknown_schema','generic_owned_enum','hepta.hia.composite.v5'),
            ('ambiguous_v2','generic_owned_enum','hepta.hia.program.v2')]:
        doc = source(program)
        doc['schema'] = schema
        yield label,doc
    doc = source('partial_record')
    doc['functions'][0]['effects'].append(doc['functions'][0]['effects'][0])
    yield 'duplicate_effect',doc
    doc = source('partial_record')
    doc['functions'][0]['name'] = 'h2internal_reserved'
    yield 'reserved_namespace',doc


def accepted(tool,raw,expected=None,wire=None):
    original = core.verify_program(raw)
    need(original.structured_bytes is not None, 'genuine composite input')
    primitive = call(tool, MODES[0]+raw)
    verified = core.verify_program(primitive)
    need(verified.structured_bytes is None and verified.canonical_bytes==original.canonical_bytes
         and json.loads(primitive)==original.as_dict(), 'identical complete Core meaning')
    if wire:
        need(digest(primitive)==wire,'pinned expanded bytes')
    result = dict(source_sha256=digest(raw),source_bytes=len(raw),input_schema=json.loads(raw)['schema'],
                  output_schema=verified.as_dict()['schema'],output_sha256=digest(primitive),
                  canonical_sha256=verified.sha256)
    if expected:
        product = call(tool,MODES[1]+raw)
        need(digest(product)==expected and call(tool,primitive)==product,'verified primitive object')
        result['product_sha256'] = expected
    return result


def rejected(tool,raw):
    try:
        core.verify_program(raw)
    except core.HIAProgramRejected as exc:
        code = exc.code
    else:
        raise ValueError('expected public rejection '+digest(raw))
    for mode in MODES:
        call(tool,mode+raw,2)
    return dict(input_sha256=digest(raw),public_code=code,elaborate_exit=2,composite_exit=2)


def examples(out):
    rows = {}
    plans = (out/'multi.list').read_bytes()
    need(digest(plans)==PLANS,'original programs')
    tool = out/'second/compiler'
    for i,line in enumerate(plans.decode().splitlines(),1):
        name,src,_,_,wire,_,product = line.split()
        raw = (ROOT/name).read_bytes()
        need(digest(raw)==src and raw==(out/f'results/{i}.raw').read_bytes(),'unchanged source')
        original = accepted(tool,raw,product,wire)
        reordered = json.dumps(json.loads(raw),sort_keys=True,separators=(',',':')).encode()
        sorted_keys = accepted(tool,reordered,product)
        need(original['canonical_sha256']==sorted_keys['canonical_sha256'],'object field order')
        need(digest((out/f'results/{i}.json').read_bytes())==wire and
             digest((out/f'results/{i}.o').read_bytes())==product,'saved products')
        rows[name] = dict(original=original,sorted_keys=sorted_keys)
    need(len(rows)==5,'all reference inputs')
    doc = source('cooperative_task')
    raw = compact(doc).replace(b'poll_owned',b'poll_component').replace(b'cancel_owned',b'cancel_job')
    doc = json.loads(raw)
    fns = doc['functions']
    fns[0],fns[1] = fns[1],fns[0]
    rows['renamed'] = accepted(tool, compact(doc),
                              '0e38016c008918bb95ef7e4791f6c92f760ec64a38f01b7bc47402c826b76343')
    return rows


def returned():
    param = field('incoming','readbuf')
    example = dict(schema='hepta.hia.composite.v4',module='return_view',types=[],
                   functions=[dict(name='view', params=[param], returns=['readbuf'],
                     return_loans=[dict(param='incoming',fields=[])], effects=[], entry='start',
                     blocks=[dict(id='start',params=[param],ops=[],term=dict(op='ret',values=['incoming']))])])
    return example


def operation(depth):
    doc = source('partial_record')
    value = 'u8'
    for _ in range((depth-9)//2):
        value = dict(name='Witness',args=[value])
    doc['types'].append(record('Witness',[field('value','usize')],['Item']))
    fn = doc['functions'][0]
    fn['blocks'][0]['ops'].insert(0,dict(op='record.make',args=['size'],out=[field('boxed',value)],attrs={}))
    return doc


def thresholds(out):
    current = out/'second/compiler'
    previous = out/'prior-compiler'
    rows = {}
    for label,make in [('declaration',nested), ('operation',operation)]:
        good = make(63)
        bad = make(65)
        need((measure(good),measure(bad))==(63,65),'JSON depths')
        old = call(previous,MODES[1]+compact(good))
        valid = accepted(current,compact(good),digest(old))
        invalid = rejected(current,compact(bad))
        need(invalid['public_code']=='E_HIA_LIMIT','published depth')
        prior_product = call(previous,MODES[1]+compact(bad))
        rows[label] = dict(depth63=valid,depth65=invalid,
                           prior_depth65_sha256=digest(prior_product))
    return rows


def limitations(out):
    partial = source('partial_record')
    partial['schema'] = 'hepta.hia.composite.v4'
    rows = {}
    for name,doc in [('partial_wrapper_depth64',nested(64)),
                     ('v4_partial',partial),('v4_returned',returned())]:
        raw = compact(doc)
        authority = core.verify_program(raw)
        for mode in MODES:
            call(out/'second/compiler',mode+raw,2)
        call(out/'prior-compiler',MODES[1]+raw,2)
        rows[name] = dict(source_sha256=digest(raw),public_core_sha256=authority.sha256,
                          prior_composite_exit=2,elaborate_exit=2,composite_exit=2)
    return rows


def run(out):
    for name,pin in [('second/compiler',NEW),('prior-compiler',OLD)]:
        need(digest((out/name).read_bytes())==pin,'command '+name)
    negatives = {key:rejected(out/'second/compiler',compact(doc)) for key,doc in malformed()}
    need(len(negatives)==30,'complete malformed input inventory')
    return dict(accepted=examples(out),refusals=negatives,
                thresholds=thresholds(out),unsupported=limitations(out))
