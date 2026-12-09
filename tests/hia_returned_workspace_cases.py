"""Finite v5 examples and explicit fixture-only name tables.

No function in this file is imported by the workspace runtime bridge. The
literal tables below do not resolve an arbitrary program: unknown fixture
names raise. The unchanged reference composite/primitive verifier is the
independent expected-result authority, never a native fallback.
"""
from __future__ import annotations

import copy

from tests.hia_typed_workspace_cases import function, imported, module, parameter, record
from tests.hia_resource_workspace_cases import block, op, ret

SCHEMA = 'hepta.hia.core-workspace.v5'
DECLARATION_SCHEMA = 'hepta.hia.composite.v4'


def returning(name, parameter_name, parameter_type, result_type, operations, value, fields):
    fn = function(name, [parameter(parameter_name, parameter_type)], [result_type], operations, [value])
    fn['effects'] = ['read', 'write', 'trap']
    fn['return_loans'] = [{'param': parameter_name, 'fields': list(fields)}]
    return fn


def three_modules():
    read_leaf = returning('read_leaf', 'leaf', 'LRead', 'readbuf', [
        op('record.unpack', ['leaf'], [('padding', 'usize'), ('view', 'readbuf')]),
    ], 'view', ['view'])
    read_envelope = returning('read_envelope', 'original', 'ERead', 'readbuf', [
        op('record.unpack', ['original'], [('marker', 'u8'), ('inner', 'LRead')]),
        op('call', ['inner'], [('forwarded', 'readbuf')], function='read_leaf'),
    ], 'forwarded', ['leaf', 'view'])
    mut_leaf = returning('mut_leaf', 'leaf', 'LMut', 'mutbuf', [
        op('record.unpack', ['leaf'], [('padding', 'usize'), ('view', 'mutbuf')]),
    ], 'view', ['view'])
    mut_envelope = returning('mut_envelope', 'original', 'EMut', 'mutbuf', [
        op('record.unpack', ['original'], [('marker', 'u8'), ('inner', 'LMut')]),
        op('call', ['inner'], [('forwarded', 'mutbuf')], function='mut_leaf'),
    ], 'forwarded', ['leaf', 'view'])
    main = {
        'name': 'main', 'params': [parameter('x', 'u64')], 'returns': ['u64'],
        'effects': ['alloc', 'read', 'write', 'trap'], 'entry': 'entry', 'blocks': [
            block('entry', [('x', 'u64')], [
                op('const', out=[('size', 'usize')], value=1),
                op('buffer.try_new', ['size'], [('allocated', 'buffer'), ('ok', 'bool')]),
            ], {'op': 'branch', 'cond': 'ok',
                'then': {'target': 'success', 'args': ['allocated', 'x']},
                'else': {'target': 'failed', 'args': ['allocated']}}),
            block('failed', [('empty', 'buffer')], [
                op('owner.drop', ['empty']), op('const', out=[('failure', 'u64')], value=250),
            ], ret('failure')),
            block('success', [('storage', 'buffer'), ('value', 'u64')], [
                op('const', out=[('zero', 'usize')], value=0),
                op('const', out=[('marker', 'u8')], value=0),
                op('int.cast', ['value'], [('byte', 'u8')], mode='wrap'),
                op('borrow.mut', ['storage'], [('mutable', 'mutbuf')]),
                op('record.make', ['zero', 'mutable'], [('mleaf', 'MLeaf')]),
                op('record.make', ['marker', 'mleaf'], [('menvelope', 'MEnvelope')]),
                op('call', ['menvelope'], [('write_child', 'mutbuf')], function='write'),
                op('buffer.store', ['write_child', 'zero', 'byte']),
                op('loan.end', ['write_child']),
                op('record.unpack', ['menvelope'], [('mflag', 'u8'), ('mleaf_after', 'MLeaf')]),
                op('record.unpack', ['mleaf_after'], [('mpad', 'usize'), ('mparent', 'mutbuf')]),
                op('loan.end', ['mparent']),
                op('borrow.read', ['storage'], [('readable', 'readbuf')]),
                op('record.make', ['zero', 'readable'], [('rleaf', 'RLeaf')]),
                op('record.make', ['marker', 'rleaf'], [('renvelope', 'REnvelope')]),
                op('call', ['renvelope'], [('read_child', 'readbuf')], function='read'),
                op('buffer.load', ['read_child', 'zero'], [('answer_byte', 'u8')]),
                op('loan.end', ['read_child']),
                op('record.unpack', ['renvelope'], [('rflag', 'u8'), ('rleaf_after', 'RLeaf')]),
                op('record.unpack', ['rleaf_after'], [('rpad', 'usize'), ('rparent', 'readbuf')]),
                op('loan.end', ['rparent']),
                op('owner.drop', ['storage']),
                op('int.cast', ['answer_byte'], [('answer', 'u64')], mode='wrap'),
            ], ret('answer')),
        ],
    }
    result = {'schema': SCHEMA, 'entry': 'app', 'modules': [
        module('app', [], [main], imports=[imported('read', 'access', 'read_envelope'),
                                        imported('write', 'access', 'mut_envelope')],
            exports=['main'], type_imports=[imported('RLeaf', 'types', 'ReadLeaf'),
                imported('REnvelope', 'types', 'ReadEnvelope'), imported('MLeaf', 'types', 'MutLeaf'),
                imported('MEnvelope', 'types', 'MutEnvelope')]),
        module('access', [], [read_leaf, read_envelope, mut_leaf, mut_envelope],
            exports=['read_leaf', 'read_envelope', 'mut_leaf', 'mut_envelope'],
            type_imports=[imported('LRead', 'types', 'ReadLeaf'), imported('ERead', 'types', 'ReadEnvelope'),
                imported('LMut', 'types', 'MutLeaf'), imported('EMut', 'types', 'MutEnvelope')]),
        module('types', [record('ReadLeaf', [('padding', 'usize'), ('view', 'readbuf')]),
                         record('ReadEnvelope', [('marker', 'u8'), ('leaf', 'ReadLeaf')]),
                         record('MutLeaf', [('padding', 'usize'), ('view', 'mutbuf')]),
                         record('MutEnvelope', [('marker', 'u8'), ('leaf', 'MutLeaf')])], [],
            type_exports=['ReadLeaf', 'ReadEnvelope', 'MutLeaf', 'MutEnvelope']),
    ]}
    for item in result['modules']:
        item['core']['schema'] = DECLARATION_SCHEMA
    return result


def access(document, index=1):
    return document['modules'][1]['core']['functions'][index]


def success_ops(document):
    return document['modules'][0]['core']['functions'][0]['blocks'][2]['ops']


def add_helper(document, helper, *, export=False):
    assert helper['name'] == 'extra'
    document['modules'][1]['core']['functions'].append(helper)
    if export:
        document['modules'][1]['exports'].append('extra')


def expected_composite(document):
    """Literal finite bindings for these examples, not a workspace resolver."""
    type_names = {
        'app': {'RLeaf': 't0', 'REnvelope': 't1', 'MLeaf': 't2', 'MEnvelope': 't3',
                'SameRead': 't0', 'OtherLeaf': 't4'},
        'access': {'LRead': 't0', 'ERead': 't1', 'LMut': 't2', 'EMut': 't3', 'ExtraType': 't4'},
        'types': {'ReadLeaf': 't0', 'ReadEnvelope': 't1', 'MutLeaf': 't2', 'MutEnvelope': 't3',
                  'ReadTwin': 't4', 'Owned': 't4', 'Private': 't4'},
    }
    functions = {
        'app': {'main': 'main', 'read': 'f2', 'write': 'f4'},
        'access': {'read_leaf': 'f1', 'read_envelope': 'f2', 'mut_leaf': 'f3',
                   'mut_envelope': 'f4', 'extra': 'f5'},
        'types': {'private_helper': 'f5'},
    }
    primitives = {'u8','u16','u32','u64','usize','i8','i16','i32','i64','isize','bool','unit',
                  'buffer','readbuf','mutbuf'}
    declarations, bodies = [], []
    for item in document['modules']:
        core = copy.deepcopy(item['core'])
        origin = core['module']
        def typ(value):
            return value if value in primitives else type_names[origin][value]
        for definition in core['types']:
            definition['name'] = type_names[origin][definition['name']]
            for field in definition['fields']:
                field['type'] = typ(field['type'])
            declarations.append(definition)
        for fn in core['functions']:
            fn['name'] = functions[origin][fn['name']]
            for param in fn['params']:
                param['type'] = typ(param['type'])
            fn['returns'] = [typ(t) for t in fn['returns']]
            for body in fn['blocks']:
                for param in body['params']:
                    param['type'] = typ(param['type'])
                for instruction in body['ops']:
                    for param in instruction['out']:
                        param['type'] = typ(param['type'])
                    if instruction['op'] == 'call':
                        instruction['attrs']['function'] = functions[origin][instruction['attrs']['function']]
            # Original formal names and every return_loans.param/fields string
            # intentionally remain untouched. Flattened slot identities are
            # decided only by the existing nominal owner, not by this table.
            bodies.append(fn)
    return {'schema': DECLARATION_SCHEMA, 'module': 'typed_workspace',
            'types': declarations, 'functions': bodies}


def cases():
    rows = []
    def add(name, document, *, stage=None, code=None, diagnostic_code=None, property):
        row = {'name': name, 'document': document, 'expected_stage': stage, 'expected_code': code,
               'property': property, 'scope': 'V5_RETURNED_LOAN_NATIVE_JSON_CHAIN'}
        if stage in (None, 'nominal'):
            row['reference_composite'] = expected_composite(document)
        if diagnostic_code is not None:
            row['reference_must_reject_with_code'] = diagnostic_code
        rows.append(row)
    def negative(name, edit, code, property):
        document = three_modules();edit(document)
        add(name, document, stage='nominal', diagnostic_code=code, property=property)

    add('three_module_nested_mutable_then_read_return', three_modules(),
        property='read and mutable loans return through exact nested original-parameter slots across three modules')
    doc = three_modules();doc['modules'][0]['type_imports'].append(imported('SameRead','types','ReadLeaf'))
    success_ops(doc)[13]['out'][0]['type'] = 'SameRead'
    add('alias_keeps_declared_nested_origin', doc,
        property='a second alias has the same nominal origin before a returned-loan call')
    doc = three_modules();fn = access(doc)
    fn['params'][0]['name'] = fn['blocks'][0]['params'][0]['name'] = 'f1'
    fn['blocks'][0]['ops'][0]['args'][0] = fn['return_loans'][0]['param'] = 'f1'
    add('formal_name_is_not_internal_function_renaming', doc,
        property='a formal named f1 is preserved as a formal; global function renaming cannot rewrite its origin')
    doc = three_modules()
    for i in (0, 2):
        doc['modules'][2]['core']['types'][i]['fields'][1]['name'] = 't0'
    for fn in doc['modules'][1]['core']['functions']:
        fn['return_loans'][0]['fields'][-1] = 't0'
    add('field_name_is_not_internal_type_renaming', doc,
        property='original field t0 is data in a nominal path, not a type occurrence')
    doc = three_modules();add_helper(doc, returning('extra','incoming','readbuf','readbuf',[], 'incoming', []), export=True)
    add('unused_exported_primitive_parameter_return', doc,
        property='an unused exported loan-return function is still fully admitted and retains its original formal')
    doc = three_modules();add_helper(doc, returning('extra','incoming','mutbuf','readbuf',[
        op('borrow.read',['incoming'],[('child','readbuf')])], 'child', []), export=True)
    add('mutable_parameter_may_return_read_child', doc,
        property='permission may narrow through an explicitly declared direct child')
    doc = three_modules();helper = function('extra',[parameter('x','u64')],['u64'],[],['x']);helper['return_loans']=[None];add_helper(doc,helper)
    add('scalar_return_requires_only_null_origin', doc,
        property='ordinary scalar helpers coexist with returned-loan signatures without changing scalar ABI')
    doc = three_modules();fn=access(doc,0);fn['blocks'][0]['ops'].append(op('borrow.read',['view'],[('child','readbuf')]));fn['blocks'][0]['term']=ret('child')
    add('record_leaf_may_return_direct_read_child', doc,
        property='a leaf record parameter may return a direct child of its own original field')
    doc=three_modules();helper=returning('extra','incoming','readbuf','readbuf',[], 'incoming',[])
    helper['entry']='entry'
    helper['blocks']=[
        block('entry',[('incoming','readbuf')],[],{'op':'jump','target':'forward','args':['incoming']}),
        block('forward',[('renamed','readbuf')],[],ret('renamed'))]
    add_helper(doc,helper,export=True)
    add('CFG_rename_preserves_original_parameter_origin',doc,
        property='the existing Core capability flow preserves a declared origin through a block-parameter rename')

    for version in (2,3,4,6):
        doc=three_modules();doc['schema']='hepta.hia.core-workspace.v'+str(version)
        add('separate_v5_rejects_workspace_v'+str(version),doc,stage='framing',code=0xfffffe00,
            property='this new API does not reinterpret earlier or unknown workspace versions')
    doc=three_modules();doc['modules'][1]['core']['schema']='hepta.hia.composite.v1'
    add('v5_requires_explicit_composite_v4_input',doc,stage='framing',code=0xfffffe00,
        property='a function return annotation cannot silently upgrade a v1 declaration module')
    for typ in ('readbuf','mutbuf','buffer'):
        doc=three_modules();fn=doc['modules'][0]['core']['functions'][0];fn['returns']=[typ]
        add('entry_'+typ+'_return_is_not_scalar_ABI',doc,stage='types',code=0xffffffed,
            property='resource IDs remain forbidden in entry public signatures')
    doc=three_modules();access(doc,0)['params'][0]['type']='Missing'
    add('unused_signature_unknown_type_refused',doc,stage='types',code=0xfffffff2,
        property='every signature reference is checked before entry filtering or nominal erasure')
    doc=three_modules();doc['modules'][2]['type_exports'].remove('ReadLeaf')
    add('nested_public_origin_cannot_be_made_private',doc,stage='types',code=0xfffffff5,
        property='an imported nested loan record still needs declaration-origin visibility')
    doc=three_modules();doc['modules'][2]['core']['types'].append(record('UnusedCycle',[('next','UnusedCycle')]))
    add('unused_by_value_record_cycle_still_refused',doc,stage='types',code=0xffffffe8,
        property='returned-loan annotations do not make recursive by-value storage legal')
    doc=three_modules();doc['modules'][2]['core']['types'].append(record('UnusedChain',[('items','chain')]))
    add('chain_is_not_added_by_composite_v4_schema',doc,stage='types',code=0xfffffff2,
        property='the versioned workspace type owner still admits only the same fifteen primitive spellings')

    negative('missing_return_origin',lambda d:access(d).pop('return_loans'),'E_HIA_FORMAT',
        'loan return cannot omit its exact param/fields origin object')
    negative('null_return_origin',lambda d:access(d).__setitem__('return_loans',[None]),'E_HIA_FORMAT',
        'null is legal only for nonloan results')
    negative('annotation_arity_is_exact',lambda d:access(d).__setitem__('return_loans',[]),'E_HIA_LOAN',
        'return annotations must have exactly the declared return count')
    negative('annotation_outer_type_is_exact',lambda d:access(d).__setitem__('return_loans',{}),'E_HIA_LOAN',
        'a mapping cannot replace the return annotation list')
    negative('origin_rejects_caller_supplied_slot',lambda d:access(d)['return_loans'][0].__setitem__('slot',2),'E_HIA_FORMAT',
        'slot IDs are not accepted in place of native resolution of original formal fields')
    negative('origin_names_original_parameter_not_unpack_alias',lambda d:access(d)['return_loans'][0].__setitem__('param','inner'),'E_HIA_LOAN',
        'an unpacked SSA value is not an original formal parameter')
    negative('origin_unknown_parameter',lambda d:access(d)['return_loans'][0].__setitem__('param','unknown'),'E_HIA_LOAN',
        'unknown original parameter is rejected even when the concrete body could return a loan')
    negative('origin_unknown_nested_field',lambda d:access(d)['return_loans'][0].__setitem__('fields',['leaf','absent']),'E_HIA_LOAN',
        'field paths name exact original declaration fields')
    negative('origin_cannot_skip_nominal_field',lambda d:access(d)['return_loans'][0].__setitem__('fields',['view']),'E_HIA_LOAN',
        'flattened layout equality cannot omit a nested nominal edge')
    negative('origin_path_ends_on_scalar',lambda d:access(d)['return_loans'][0].__setitem__('fields',['marker']),'E_HIA_LOAN',
        'only a primitive incoming read or mutable loan can anchor a returned loan')
    negative('origin_path_cannot_traverse_primitive',lambda d:access(d)['return_loans'][0].__setitem__('fields',['leaf','view','extra']),'E_HIA_LOAN',
        'a primitive loan has no further nominal field path')
    negative('origin_path_is_list',lambda d:access(d)['return_loans'][0].__setitem__('fields','leaf.view'),'E_HIA_LIMIT',
        'a dotted string is not accepted as an implicit field resolver')
    negative('origin_path_preserves_depth_32_limit',lambda d:access(d)['return_loans'][0].__setitem__('fields',['leaf']*33),'E_HIA_LIMIT',
        'new return origins do not raise the original finite path budget')
    negative('read_parameter_cannot_upgrade_mutable_return',lambda d:access(d).__setitem__('returns',['mutbuf']),'E_HIA_LOAN',
        'return annotation permissions are checked before a mutable result can be materialized')

    def owned_origin(d):
        d['modules'][2]['core']['types'].append(record('Owned',[('storage','buffer')]))
        d['modules'][2]['type_exports'].append('Owned')
        d['modules'][1]['type_imports'].append(imported('ExtraType','types','Owned'))
        helper=returning('extra','owned','ExtraType','readbuf',[
            op('record.borrow',['owned'],[('view','readbuf')],field='storage',mode='read')], 'view',['storage'])
        helper['effects']=['alloc','read','trap'];add_helper(d,helper)
    negative('owned_parameter_is_not_incoming_loan_origin',owned_origin,'E_HIA_LOAN',
        'ownership cannot be converted into a returned loan with an owner-parameter annotation')
    def local_origin(d):
        helper=returning('extra','incoming','readbuf','readbuf',[
            op('const',out=[('size','usize')],value=1),
            op('buffer.new',['size'],[('local','buffer')]),
            op('borrow.read',['local'],[('loan','readbuf')])], 'loan',[])
        # Consume both nominal values at return. The unchanged primitive
        # owner must then inspect the loan's actual origin before considering
        # the owner transfer; a nominal live-value error is not the target.
        helper['returns']=['readbuf','buffer']
        helper['return_loans'].append(None)
        helper['blocks'][0]['term']=ret('loan','local')
        helper['effects']=['alloc','read','trap'];add_helper(d,helper)
    negative('local_owned_storage_cannot_escape_as_parameter_loan',local_origin,'E_HIA_LOAN',
        'even a correctly spelled original parameter cannot authorize a loan of unrelated local storage')
    def aggregate_return(d):
        helper=returning('extra','record','LRead','LRead',[], 'record',[]);add_helper(d,helper)
    negative('stored_loan_aggregate_return_is_not_added',aggregate_return,'E_HIA_LOAN',
        'this slice returns only direct primitive loans, never an aggregate containing stored loans')
    def nonloan_annotation(d):
        helper=function('extra',[parameter('value','u64')],['u64'],[],['value'])
        helper['return_loans']=[{'param':'value','fields':[]}];add_helper(d,helper)
    negative('nonloan_result_rejects_origin_object',nonloan_annotation,'E_HIA_LOAN',
        'scalar results do not acquire capability provenance from an annotation')
    def wrong_param(d):
        fn=returning('extra','first','readbuf','readbuf',[], 'first',[])
        fn['params'].append(parameter('second','readbuf'));fn['blocks'][0]['params'].append(parameter('second','readbuf'))
        fn['return_loans'][0]['param']='second';add_helper(d,fn)
    negative('returned_value_must_match_declared_original_parameter',wrong_param,'E_HIA_LOAN',
        'two same-typed incoming views cannot exchange their provenance contracts')
    def joined_origins(d):
        fn=returning('extra','first','readbuf','readbuf',[], 'first',[])
        fn['params'].append(parameter('second','readbuf'))
        fn['entry']='entry'
        fn['blocks']=[
            block('entry',[('first','readbuf'),('second','readbuf')],
                [op('const',out=[('condition','bool')],value=True)],
                {'op':'branch','cond':'condition','then':{'target':'joined','args':['first']},
                 'else':{'target':'joined','args':['second']}}),
            block('joined',[('selected','readbuf')],[],ret('selected'))]
        add_helper(d,fn)
    negative('CFG_join_cannot_merge_different_original_parameter_origins',joined_origins,'E_HIA_LOAN',
        'the existing primitive join rule must compare original capability origins on every predecessor')
    def grandchild(d):
        helper=returning('extra','original','mutbuf','readbuf',[
            op('borrow.mut',['original'],[('child','mutbuf')]),
            op('borrow.read',['child'],[('grandchild','readbuf')])], 'grandchild',[])
        helper['returns']=['readbuf','mutbuf']
        helper['return_loans'].append({'param':'original','fields':[]})
        helper['blocks'][0]['term']=ret('grandchild','child')
        add_helper(d,helper)
    negative('returned_grandchild_is_not_direct_child',grandchild,'E_HIA_LOAN',
        'returning a grandchild cannot leave an unreturned local intermediate loan live')
    def end_parameter(d):
        helper=function('extra',[parameter('incoming','readbuf')],['u64'],[
            op('loan.end',['incoming']),op('const',out=[('result','u64')],value=0)],['result'])
        helper['return_loans']=[None];add_helper(d,helper)
    negative('callee_cannot_end_its_original_parameter_loan',end_parameter, 'E_HIA_LOAN',
        'a callee does not own the lifetime of its caller-provided loan')

    def drop_owner(d):
        ops=success_ops(d)
        ops[:]=ops[:7]+[op('owner.drop',['storage'])]+ops[7:12]+[
            op('const',out=[('answer','u64')],value=42)]
    negative('caller_cannot_drop_owner_while_returned_mutable_is_live',drop_owner,'E_HIA_LOAN',
        'caller owner-drop keeps the complete returned-loan ancestry live')
    def move_owner(d):
        ops=success_ops(d)
        ops.insert(7,op('owner.move',['storage'],[('moved','buffer')]))
        for instruction in ops[8:]:
            instruction['args']=['moved' if value=='storage' else value
                                 for value in instruction['args']]
    negative('caller_cannot_move_owner_while_returned_mutable_is_live',move_owner,'E_HIA_LOAN',
        'owner movement cannot detach an outstanding returned mutable view')
    def second_mutable(d):
        success_ops(d)[7:7]=[op('borrow.mut',['storage'],[('second','mutbuf')]),
                             op('loan.end',['second'])]
    negative('caller_cannot_take_second_mutable_loan',second_mutable,'E_HIA_LOAN',
        'second exclusive borrow remains rejected while the first returned child is live')
    def parent_access(d, *, end):
        ops=success_ops(d)
        instruction=(op('loan.end',['mparent']) if end else
            op('buffer.load',['mparent','zero'],[('premature','u8')]))
        ops[:]=ops[:7]+ops[9:11]+[instruction]+ops[7:9]+([] if end else ops[11:12])+ops[12:]
    negative('caller_parent_cannot_be_used_while_child_is_live',
        lambda d:parent_access(d,end=False),'E_HIA_LOAN',
        'a returned mutable child suspends its parent in the caller')
    negative('caller_cannot_end_parent_before_returned_child',
        lambda d:parent_access(d,end=True),'E_HIA_LOAN',
        'parent ending cannot invalidate a returned live descendant')

    def twin(d):
        d['modules'][2]['core']['types'].append(record('ReadTwin',[('padding','usize'),('view','readbuf')]))
        d['modules'][2]['type_exports'].append('ReadTwin')
        d['modules'][0]['type_imports'].append(imported('OtherLeaf','types','ReadTwin'))
        success_ops(d)[13]['out'][0]['type']='OtherLeaf'
    negative('same_layout_inner_nominal_origin_cannot_fill_envelope',
        twin,'E_HIA_TYPE',
        'a structurally identical inner leaf from another declaration is rejected before flattening')
    def wrong_out(d):
        d['modules'][2]['core']['types'].append(record('ReadTwin',[('padding','usize'),('view','readbuf')]))
        d['modules'][2]['type_exports'].append('ReadTwin')
        d['modules'][1]['type_imports'].append(imported('ExtraType','types','ReadTwin'))
        access(d)['blocks'][0]['ops'][0]['out'][1]['type']='ExtraType'
    negative('nested_unpack_out_must_keep_original_inner_identity',wrong_out,'E_HIA_TYPE',
        'nested output cannot be relabeled to a same-layout declaration before returning its leaf')
    doc=three_modules();helper=returning('extra','incoming','readbuf','readbuf',[], 'incoming',[])
    helper['return_loans'][0]['param']='not_original';add_helper(doc,helper,export=True)
    add('unused_exported_bad_origin_is_not_filtered',doc,stage='nominal',diagnostic_code='E_HIA_LOAN',
        property='all exported library functions are checked even when entry never calls them')
    return rows
