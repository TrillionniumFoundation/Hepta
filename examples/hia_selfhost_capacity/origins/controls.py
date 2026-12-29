"""Return-contract checks on the original source, primitive JSON and relocatable object."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path.cwd()))
from hepta import hia_program as core

MODES = (b'elaborate\n',b'composite\n')


def compact(x):
    return json.dumps(x,separators=(',',':')).encode()


def reference():
    return json.loads((Path(__file__).parent/'view.v4.fixture').read_bytes())


def named(name,typ):
    return dict(name=name,type=typ)


def row(name, fields):
    return dict(name=name,kind='record',params=[],fields=fields)


def projection(index, nested=False):
    doc = reference()
    fn = doc['functions'][0]
    block = fn['blocks'][0]
    pair = [named('first','readbuf'),named('second','readbuf')]
    view = named('pair','Views')
    doc['types'] = [row('Views',pair)]
    block['ops'] = [dict(op='record.unpack',args=['pair'],out=pair,attrs={})]
    path = [pair[index]['name']]
    block['term']['values'] = [path[0]]
    if nested:
        fields = [named('before','readbuf'),view]
        doc['types'].append(row('Holder',fields))
        block['ops'].insert(0,dict(op='record.unpack',args=['owner'],out=fields,attrs={}))
        view = named('owner','Holder')
        path = ['pair']+path
    fn['params'] = block['params'] = [view]
    fn['return_loans'] = [dict(param=view['name'],fields=path)]
    return doc


def value_only():
    doc = reference()
    fn = doc['functions'][0]
    fn['params'] = fn['blocks'][0]['params'] = [named('incoming','u32')]
    fn['returns'] = ['u32']
    fn['return_loans'] = [None]
    return doc


def caller():
    return json.loads((Path(__file__).parent/'caller.v4.fixture').read_bytes())


def valid():
    yield 'caller',caller()
    yield 'source',reference()
    yield 'field_0',projection(0)
    yield 'field_1',projection(1)
    yield 'nested_field_2',projection(1,True)
    doc = reference()
    fn = doc['functions'][0]
    fn['params'] = fn['blocks'][0]['params'] = [named('incoming','mutbuf')]
    fn['returns'] = ['mutbuf']
    yield 'mutable',doc
    yield 'null',value_only()
    doc = value_only()
    del doc['functions'][0]['return_loans']
    yield 'omitted_nonloan',doc
    doc = reference()
    fn = doc['functions'][0]
    fn['params'] = fn['blocks'][0]['params'] = [named('incoming','readbuf'),named('tag','u32')]
    fn['returns'].append('u32')
    fn['return_loans'].append(None)
    fn['blocks'][0]['term']['values'].append('tag')
    yield 'mixed_slots',doc
    doc = projection(1)
    helper = deepcopy(reference()['functions'][0])
    helper['name'] = 'forward'
    doc['functions'].append(helper)
    yield 'two_functions',doc
    doc = json.loads(Path('examples/hia_program/partial_record.hepta').read_bytes())
    doc['schema'] = 'hepta.hia.composite.v4'
    yield 'partial_v4',doc


def malformed():
    declaration = dict(param='incoming',fields=[])
    for key,entries in [
            ('empty',[]), ('extra_slot',[declaration,None]), ('null_loan',[None]),
            ('undeclared',[dict(param='missing',fields=[])]),
            ('scalar_path',[dict(param='incoming',fields=['extra'])]),
            ('missing_path',[dict(param='incoming')]),
            ('not_an_object',['incoming']), ('not_a_vector',declaration),
            ('unknown_field',[dict(declaration,slot=0)])]:
        doc = reference()
        doc['functions'][0]['return_loans'] = entries
        yield key,doc
    doc = reference()
    del doc['functions'][0]['return_loans']
    yield 'omitted_loan',doc
    doc = reference()
    doc['functions'][0]['returns'] = ['mutbuf']
    yield 'wrong_permission',doc
    doc = value_only()
    doc['functions'][0]['return_loans'] = [declaration]
    yield 'scalar_result',doc
    doc = reference()
    doc['schema'] = 'hepta.hia.composite.v3'
    yield 'earlier_version',doc
    for key,path in [('wrong_field',['second']),('unknown_field_name',['last']),
                     ('unresolved',[]),('nonname',[1]),('too_deep',['first']*33)]:
        doc = projection(0)
        doc['functions'][0]['return_loans'][0]['fields'] = path
        yield key,doc
    doc = projection(1,True)
    doc['functions'][0]['return_loans'][0]['fields'][1] = 'first'
    yield 'wrong_nested',doc
    doc = caller()
    ops = doc['functions'][1]['blocks'][0]['ops']
    ops[4],ops[5] = ops[5],ops[4]
    yield 'parent_before_child',doc


def run(out, previous):
    approved = dict(valid())
    refused = dict(malformed())
    need = previous['need']
    call = previous['call']
    digest = previous['digest']
    accepted = previous['accepted']
    rejected = previous['rejected']
    prior = out/'prior-compiler'
    tool = out/'second/compiler'
    positives = {}
    for key,doc in approved.items():
        raw = compact(doc)
        for mode in MODES:
            call(prior,mode+raw,2)
        wire = call(tool,MODES[0]+raw)
        expected = core.verify_program(raw)
        need(expected.as_dict()==json.loads(wire), 'public authority '+key)
        export = expected.as_dict()['exports']
        if export:
            reference_object = call(prior,wire)
            need(reference_object[:6]==b'\x7fELF\x02\x01' and
                 reference_object[16:20]==b'\x01\x00\x3e\x00','Linux x86-64 relocatable')
            product = digest(reference_object)
        else:
            call(prior,wire,2)
            call(tool,wire,2)
            call(tool,MODES[1]+raw,2)
            product = None
        result = accepted(tool,raw,product)
        reordered = json.dumps(doc,sort_keys=True,separators=(',',':')).encode()
        repeat = accepted(tool,reordered,product)
        need(result['canonical_sha256']==repeat['canonical_sha256'], 'order-independent '+key)
        if not export:
            call(tool,MODES[1]+reordered,2)
        if key=='source':
            need(not export and (out/'view.json').read_bytes()==wire, 'private-only module')
        if key=='caller':
            need(export==['length_after_forward'] and (out/'caller.json').read_bytes()==wire and
                 (out/'caller.reference').read_bytes()==(out/'caller.o').read_bytes()==reference_object,
                 'saved caller and scalar boundary')
        positives[key] = dict(compact=result,sorted=repeat,exports=export,composite_exit=0 if export else 2)
    negatives = {key:rejected(tool,compact(doc)) for key,doc in refused.items()}
    old = previous['examples'](out)
    invalid = {key:rejected(tool,compact(doc)) for key,doc in previous['malformed']()}
    need((len(positives),len(negatives),len(invalid))==(11,20,30),'complete inventories')
    thresholds = {}
    for key in ('nested','operation'):
        make = previous[key]
        shallow = compact(make(63))
        deep = compact(make(65))
        valid63 = accepted(tool,shallow,digest(call(prior,MODES[1]+shallow)))
        invalid65 = rejected(tool,deep)
        need(invalid65['public_code']=='E_HIA_LIMIT','depth 65')
        thresholds[key] = dict(depth63=valid63,depth65=invalid65)
    partial = compact(previous['nested'](64))
    core.verify_program(partial)
    for mode in MODES:
        call(tool,mode+partial,2)
    return dict(accepted=positives,refusals=negatives,prior_inputs=old,prior_refusals=invalid,
                thresholds=thresholds,unsupported_depth64_partial_sha256=digest(partial))
