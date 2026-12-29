"""Exercise the live HIA initializer, session binding and source-to-object results."""
from copy import deepcopy
import json
import struct


def counters(out, raw, helpers, expected):
    call = helpers['call']
    need = helpers['need']
    probe = out/'probe'
    result = call(probe,raw)
    need(len(result)==145 and result[-1]==1,'typed entry accepted')
    values = struct.unpack('<18Q',result[:144])
    header = list(values[:8])
    session = list(values[8:17])
    size = values[17]
    from hepta.hia_program_composite import _Types, MAX_INSTANTIATIONS, MAX_PARTIAL_DECLARATION_STEPS
    need((MAX_INSTANTIATIONS,MAX_PARTIAL_DECLARATION_STEPS)==(128,32768),'fixed nominal limits')
    owner = _Types(json.loads(raw)['definitions'],recursive_chain=True,partial_records=True)
    need(not owner.active and
         (len(owner.cache),owner.partial_declaration_steps,len(owner.declared_partials))==expected,
         'public nominal initializer counts')
    cached,steps,declared = expected
    need(header==[3544421251336456520,0,0,size-64,cached,0,steps,0] and 64<size<=131072,
         'initializer header')
    need(session==[3544424549871339848,0,16+cached,cached,steps,declared,1,1,1],
         'matching type registry')
    return header,session,size


def metadata(out, row, helpers):
    header,state,size = row
    need = helpers['need']
    observations = {}

    def sample(key,permit,reply=None,registry=None,length=size):
        a,b = header[:],state[:]
        for index,value in (reply or {}).items():
            a[index] = value
        for index,value in (registry or {}).items():
            b[index] = value
        packet = b'@'+struct.pack('<18Q',length,*a,*b)
        observed = helpers['call'](out/'probe',packet)
        need(observed==struct.pack('<18QB',*a,*b,length,int(permit)), 'metadata '+key)
        observations[key] = permit

    sample('unchanged',True)
    for key,index in [('magic',0),('error',1),('unexpected_type',2),('size',3),('stale_cache',4),
                      ('still_active',5),('stale_steps',6),('reserved',7)]:
        sample(key,False,{index: header[index]+1})
    for key,index in [('bad_state',0),('state_error',1),('total',2),('cache',3),('steps',4),
                      ('no_declaration',5),('unfinished',6),('partial_disabled',8)]:
        sample(key,False,registry={index: state[index]^1})
    sample('cache_limit',True,{4:128},{2:144,3:128})
    sample('cache_exceeded',False,{4:129},{2:145,3:129})
    sample('step_limit',True,{6:32768},{4:32768})
    sample('step_exceeded',False,{6:32769},{4:32769})
    sample('unpaid_declaration',False,{6:0},{4:0})
    sample('underreported_size',False,length=size-1)
    return observations


def application(out,doc,helpers,expected):
    need = helpers['need']
    compact = helpers['compact']
    call = helpers['call']
    raw = compact(doc)
    modes = helpers['MODES']
    current = out/'second/compiler'
    prior = out/'prior-compiler'
    for mode in modes:
        call(prior, mode+raw, 2)
    command = compact(dict(op='init',definitions=doc['types'],recursive_chain=True,partial_records=True))
    state = counters(out,command,helpers,expected)
    wire = call(current,modes[0]+raw)
    helpers['fold_call'](out/'hia-verify-core',wire,0,False)
    product = call(prior,wire)
    admitted = helpers['accepted'](current,raw,helpers['digest'](product))
    sorted_keys = json.dumps(doc,sort_keys=True,separators=(',',':')).encode()
    reordered = helpers['accepted'](current,sorted_keys,helpers['digest'](product))
    need(admitted['canonical_sha256']==reordered['canonical_sha256'],'sorted source')
    return dict(core=admitted,sorted_core=reordered,document_depth=helpers['measure'](doc),
                declaration_depth=helpers['measure']({'types':doc['types']}),
                function_depth=helpers['measure']({'functions':doc['functions']}),
                response=state[0],session=state[1]),state
def make(depth, concrete, helpers):
    doc = helpers['nested'](depth)
    if concrete:
        definition = doc['types'][-1]
        definition['params'] = []
        raw = helpers['compact'](definition['fields'])
        helpers['need'](raw.count(b'"Z"')==1, 'one generic argument')
        definition['fields'] = json.loads(raw.replace(b'"Z"',b'"u8"'))
    return doc


def run(out, helpers, origin, fold_call):
    helpers = dict(helpers,fold_call=fold_call)
    current = out/'second/compiler'
    call = helpers['call']
    need = helpers['need']
    compact = helpers['compact']
    digest = helpers['digest']
    rows = {}
    fixture = json.loads((out/'definition.v3.fixture').read_bytes())
    rows['definition'],_ = application(out,fixture,helpers,(0,8,1))
    need(rows['definition']['document_depth']==rows['definition']['declaration_depth']==10,
         'short program depth')
    need(rows['definition']['core']['output_sha256']==digest((out/'definition.json').read_bytes())
         and rows['definition']['core']['product_sha256']==digest((out/'definition.o').read_bytes()),
         'saved example')
    for depth, concrete, expected in [(10,False,(0,8,1)),(10,True,(3,4,1)),
                                       (64,False,(0,62,1)),(64,True,(30,31,1))]:
        key = ('concrete_' if concrete else 'symbolic_')+str(depth)
        rows[key],state = application(out,make(depth,concrete,helpers),helpers,expected)
        need(rows[key]['declaration_depth']==depth and rows[key]['function_depth']==11 and
             rows[key]['document_depth']==max(11,depth),'document and declaration depths '+key)
    synthetic = metadata(out,state,helpers)
    ordinary = compact(dict(op='init',definitions=[],recursive_chain=True,partial_records=True))
    zero = counters(out,ordinary,helpers,(0,0,0))
    invalid = {}
    for concrete in (False,True):
        doc = make(10,concrete,helpers)
        label = 'concrete' if concrete else 'symbolic'
        for reason in ('undeclared_field','wrong_arity','earlier_schema'):
            bad = deepcopy(doc)
            typ = bad['types'][-1]['fields'][0]['type']
            if reason=='undeclared_field':
                typ['initialized'] = ['unknown']
            elif reason=='wrong_arity':
                typ['partial']['args'] = []
            else:
                bad['schema'] = 'hepta.hia.composite.v2'
            invalid[label+'_'+reason] = helpers['rejected'](current,compact(bad))
        too_deep = make(66,concrete,helpers)
        limit = helpers['rejected'](current,compact(too_deep))
        need(limit['public_code']=='E_HIA_LIMIT','retained public limit')
        invalid[label+'_66'] = limit
    old_bad = {name:helpers['rejected'](current,compact(doc)) for name,doc in helpers['malformed']()}
    earlier = helpers['examples'](out)
    origin_bad = {name:helpers['rejected'](current,compact(doc)) for name,doc in origin['malformed']()}
    origins = {}
    for key,doc in origin['valid']():
        raw = compact(doc)
        first,second = helpers['MODES']
        wire = call(out/'prior-compiler',first+raw)
        if json.loads(wire)['exports']:
            image = digest(call(out/'prior-compiler',second+raw))
        else:
            call(current,second+raw,2)
            image = None
        origins[key] = helpers['accepted'](current,raw,image,digest(wire))
    need((len(old_bad),len(origin_bad),len(origins))==(30,20,11),'prior test sets')
    return dict(cases=rows,rejected=invalid,metadata=synthetic,empty=zero,
                earlier=earlier,prior_refusals=old_bad,origins=origins,origin_refusals=origin_bad)
