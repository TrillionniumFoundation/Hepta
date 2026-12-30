"""Independent source cases. The image build never uses these fixtures."""
from copy import deepcopy
import json


def wire(doc):
    return json.dumps(doc, sort_keys=True, separators=(',', ':')).encode()


def val(name, typ):
    return dict(name=name, type=typ)


def op(opcode, args=(), out=(), **attrs):
    return dict(op=opcode, args=list(args), out=[val(*p) for p in out], attrs=attrs)


def fn(name, params, returns, ops, values, effects):
    params = [val(*p) for p in params]
    block = dict(id='begin', params=params, ops=ops, term=dict(op='ret', values=values))
    return dict(name=name, params=params, returns=returns, effects=effects,
                entry=block['id'], blocks=[block])


def make(item, result, sequence, reverse=False):
    """Independent three-type protocols with distinct action sets, IDs and layouts."""
    state = dict(name='Packet', args=['chain',item])
    step = dict(name='Event', args=[state, result])
    pair = dict(name='Packet', kind='record', params=['A','B'],
                fields=[val('list','A'),val('counter','B')])
    variants = [dict(name='pending',fields=[val('on_hold','Left')]),
                dict(name='ready',fields=[val('payload','Right')])]
    events = dict(name='Event', kind='enum', params=['Left','Right'],
                  variants=variants[::-1] if reverse else variants)
    job = dict(name='Work', kind='task', params=[], state=state, result=result,
               poll='advance', cancel='stop')
    init = [op('record.unpack', ['packet'], [('list','chain'),('counter',item)]),
            op('owner.drop',['list'])]
    answer = -3 if result.startswith('i') else 37
    activated = init + [op('const',out=[('result',result)],value=answer),
                        op('enum.make',['result'],[('event',step)],variant='ready')]
    advance = fn('advance',[('packet',state)],[step],activated,['event'],['alloc'])
    stop = fn('stop',[('packet',state)],[],init,[],['alloc'])
    out = [op('chain.empty',out=[('first','chain')]),
           op('record.make',['first','size'],[('init',state)]),
           op('task.create',['init'],[('work0','Work')])]
    results, names = [], []
    for i,action in enumerate(sequence.split()):
        suffix = 'work'+str(i+1)
        fields = [(suffix,'Work')]
        if action == 'join':
            results, names = [result],[suffix]
            fields = [(suffix,result)]
        elif action == 'close':
            fields = []
        out.append(op('task.'+action,['work'+str(i)],fields))
    main = fn('drive',[('size',item)],results,out,names,['alloc','trap'])
    return dict(schema='hepta.hia.composite.v2',module='scheduler',
                types=[job,pair,events],functions=[main,advance,stop])


def positives(raw):
    yield 'original', raw
    yield 'exact-128KiB', raw + b' '*(131072-len(raw))
    yield 'escaped-name', raw.replace(b'"ChainTask"',br'"Chain\u0054ask"')
    renamed = raw
    for a,b in [('ChainTask','Task1'),('Frame','Holder'),('Pair','PairOf'),('Step','Status'),
                ('Result','Output'),('ok','valid'),('error','fallback'),('poll_chain','run_once'),
                ('cancel_chain','cancel_once'),('chain_task','zz'),('chain_stored_loan','zzz'),
                ('build_chain','init_list'),('drain_chain','walk_list'),('first','x'),('second','y')]:
        renamed = renamed.replace(('"'+a+'"').encode(),('"'+b+'"').encode())
    yield 'renamed-and-resorted', renamed
    yield 'cast-and-aggregate-width', raw.replace(b'"u64"',b'"u32"')
    for n in [0,1,254,255]:
        yield 'write-'+str(n), raw.replace(b'"value": 99', ('"value": '+str(n)).encode())
    doc = json.loads(raw)
    doc['functions'].reverse()
    doc['types'].reverse()
    yield 'declaration-order', wire(doc)
    doc = json.loads(raw)
    pair,step,result,frame,task = doc['types']
    build,drain,poll,cancel,driver,stored = doc['functions']
    step['variants'].reverse()
    yield 'ready-first', wire(doc)
    cases = driver['blocks'][3]['term']['cases']
    cases.reverse()
    result['params'].reverse()
    result['variants'].reverse()
    yield 'both-orders-changed', wire(doc)
    frame['fields'].reverse()
    stored['blocks'][2]['ops'][-1]['args'].reverse()
    stored['blocks'][3]['ops'][0]['out'].reverse()
    yield 'views-alias-order', wire(doc)
    driver['blocks'].reverse()
    yield 'helper-request-order', wire(doc)
    with_tag = op('enum.tag',['result'],[('observed','u32')])
    driver['blocks'][-4]['ops'].append(with_tag)
    yield 'match-tag-alias', wire(doc)
    doc = json.loads(raw)
    doc['functions'][2]['effects'].append('write')
    doc['functions'][3]['effects'].extend(['read','trap'])
    yield 'merged-helper-effects', wire(doc)
    source = json.loads(raw)
    source['functions'].pop()
    source['types'].pop(3)
    yield 'without-frame', wire(source)
    schedules = ['cancel close', 'start poll join', 'start cancel cancel close',
                 'start poll poll poll join', 'start poll cancel close']
    for i,(item,result) in enumerate([('u8','usize'),('isize','i16'),('u32','u8'),('u64','u32')]):
        for j,seq in enumerate(schedules):
            yield f'fresh-{item}-{result}-{j}', wire(make(item,result,seq,(i+j)%2 == 1))


def negatives(raw):
    yield 'duplicate-key', b'{"module":"other",'+raw[1:]
    yield 'bad-utf8', raw+b'\xff'
    yield 'malformed', b'{'
    yield 'reserved', raw.replace(b'"Pair"',b'"h2internal_7"')
    yield 'bad-literal', raw.replace(b'"value": 99',b'"value": 256')
    yield 'bad-cast', raw.replace(b'"wrap"',b'"other"')
    yield 'unsupported-op', raw.replace(b'"chain.empty"',b'"chain.test"')
    doc = json.loads(raw)
    for k in (
        'bad-kind','duplicate-type','type-shadow','repeat-generic','field-bad-generic',
        'step-wrong-name','step-wrong-payload','result-duplicate','frame-duplicate-field',
        'missing-cancel','poll-result','duplicate-fn','undeclared-effect','entry-mismatch',
        'double-use','nonlocal','primitive-on-task','invalid-branch','poll-returns-state',
        'bad-call-arity','bad-call-type','callee-missing','wrong-tag','match-missing-arm',
        'match-duplicate','missing-owner','stale-after-poll','task-consumed','close-with-result',
        'state-width','match-bad-target','drop-before-read','unended-loan',
        'write-through-reader','use-stored-after-transfer','task-extra-attr',
        'loan-in-return','poll-returns-extra','wrong-template-arity','non-scalar-branch',
        'borrow-across-call','poll-effect-missing','rename-reserved'):
        x = deepcopy(doc)
        pair,step,res,frame,job = x['types']
        build,drain,poll,cancel,driver,stored = x['functions']
        blocks = driver['blocks']
        by_id = {b['id']:b for b in blocks}
        cases = by_id['match_result']['term']['cases']
        borrow, use = stored['blocks'][2]['ops'],stored['blocks'][3]['ops']
        actions = by_id['start']['ops']
        if k == 'bad-kind': pair['kind'] = 'object'
        elif k == 'duplicate-type': x['types'].append(pair)
        elif k == 'type-shadow': pair['params'][0] = pair['name']
        elif k == 'repeat-generic': pair['params'][0] = 'U'
        elif k == 'field-bad-generic': pair['fields'][1]['type'] = 'Unknown'
        elif k == 'step-wrong-name': step['variants'][1]['name'] = 'other'
        elif k == 'step-wrong-payload': step['variants'][1]['fields'][0]['type'] = 'S'
        elif k == 'result-duplicate': res['variants'][1]['name'] = 'ok'
        elif k == 'frame-duplicate-field': frame['fields'][2]['name'] = 'writer'
        elif k == 'missing-cancel': job['cancel'] = 'unknown'
        elif k == 'poll-result': job['result'] = 'i64'
        elif k == 'duplicate-fn': x['functions'].append(poll)
        elif k == 'undeclared-effect': build['effects'].remove('alloc')
        elif k == 'entry-mismatch': cancel['params'][0]['name'] = 'different'
        elif k == 'double-use': build['blocks'][3]['ops'].append(op('owner.drop',['fill_payload']))
        elif k == 'nonlocal': actions[0]['args'][0] = 'pending_task'
        elif k == 'primitive-on-task': actions.append(op('owner.drop',['once']))
        elif k == 'invalid-branch': by_id['start']['term']['then']['args'].clear()
        elif k == 'poll-returns-state': poll['blocks'][1]['term']['values'] = ['new_state']
        elif k == 'bad-call-arity': blocks[0]['ops'][0]['args'] = []
        elif k == 'bad-call-type': blocks[0]['ops'][0]['args'] = ['mode']
        elif k == 'callee-missing': blocks[0]['ops'][0]['attrs']['function'] = 'other'
        elif k == 'wrong-tag': blocks[1]['ops'][0]['attrs']['variant'] = 'bogus'
        elif k == 'match-missing-arm': cases.pop()
        elif k == 'match-duplicate': cases[1] = cases[0]
        elif k == 'missing-owner': by_id['error']['ops'].pop(0)
        elif k == 'stale-after-poll': by_id['start']['term']['then']['args'] = ['started']
        elif k == 'task-consumed': actions[1]['args'] = ['new_task']
        elif k == 'close-with-result': by_id['cancel_pending']['ops'][2]['out'] = [val('x','u32')]
        elif k == 'state-width': by_id['loop_task']['ops'][0]['out'][0]['type'] = 'u16'
        elif k == 'match-bad-target': cases[1]['target'] = 'nowhere'
        elif k == 'drop-before-read': use[2],use[3] = use[3],use[2]
        elif k == 'unended-loan': use.pop(6)
        elif k == 'write-through-reader': use[5]['args'][0] = 'child'
        elif k == 'use-stored-after-transfer': borrow.append(op('owner.drop',['borrow_chain']))
        elif k == 'task-extra-attr': actions[0]['attrs'] = dict(state=2)
        elif k == 'loan-in-return': stored['returns'] = ['Frame']
        elif k == 'poll-returns-extra': poll['returns'].append('u64')
        elif k == 'wrong-template-arity': blocks[1]['ops'][0]['out'][0]['type']['args'].pop()
        elif k == 'non-scalar-branch': by_id['start']['term']['cond'] = 'once'
        elif k == 'borrow-across-call': use[6],use[7] = use[7],use[6]
        elif k == 'poll-effect-missing': poll['effects'].remove('read')
        elif k == 'rename-reserved': frame['fields'][1]['name'] = 'h2internal_900'
        else: raise AssertionError(k)
        yield k,wire(x)
