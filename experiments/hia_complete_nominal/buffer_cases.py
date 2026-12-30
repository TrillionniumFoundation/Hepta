"""Buffer task inputs, including programs synthesized without example bodies."""
import json
from copy import deepcopy


def wire(doc):
    return json.dumps(doc, separators=(',', ':'), sort_keys=True).encode('ascii')


def produce(base):
    # Replace the owner source before constructing a fresh task.
    doc = json.loads(wire(base).replace(b'"chain"', b'"buffer"'))
    doc['schema'] = 'hepta.hia.composite.v1'
    fn, poll, _ = doc['functions']
    alloc = dict(op='buffer.try_new',args=['size0'],attrs={},
                 out=[dict(name='first',type='buffer'),dict(name='ok',type='bool')])
    zero = dict(op='const',args=[],attrs=dict(value=0),out=[dict(name='size0',type='usize')])
    fn['blocks'][0]['ops'][:1] = [zero,alloc]
    poll['effects'].append('trap')
    return doc


def positives(raw, chain):
    yield 'original', raw
    yield 'boundary', raw + b' ' * (131072 - len(raw))
    yield 'escaped', raw.replace(b'"Work"',br'"W\u006frk"')
    doc = json.loads(raw)
    doc['types'].reverse()
    doc['functions'].reverse()
    yield 'reordered', wire(doc)
    doc = json.loads(raw)
    doc['types'][1]['variants'].reverse()
    yield 'ready-first', wire(doc)
    renamed = wire(doc)
    for old, new in [('Work','Future'),('Step','Update'),('Pair','Process'),
                     ('LoanFrame','Resources'),('cancel_owned','release_buffer'),
                     ('poll_owned','advance_buffer'),('task_case','entry_task')]:
        renamed = renamed.replace(('"'+old+'"').encode(), ('"'+new+'"').encode())
    yield 'renamed', renamed
    for n in (0,1,2,255,256,2048,65535):
        doc = json.loads(raw)
        doc['functions'][2]['blocks'][0]['ops'][0]['attrs']['value'] = n
        yield 'buffer-size-'+str(n), wire(doc)
    for i, (typ,result) in enumerate([('u8','usize'),('usize','u64'),('i32','u8'),('u64','i16')]):
        for j, steps in enumerate(['cancel close', 'start cancel cancel close',
                                   'start poll join', 'start poll poll cancel close',
                                   'start poll cancel join']):
            base = chain.make(typ, result, steps, reverse=bool((i+j) % 2))
            yield f'constructed-{i}-{j}', wire(produce(base))


def negatives(raw):
    source = json.loads(raw)
    def change(name, *path):
        doc = deepcopy(source)
        obj = doc
        for k in path[:-2]:
            obj = obj[k]
        obj[path[-2]] = path[-1]
        return name, wire(doc)
    yield change('unknown-task', 'types',2,'name','Unknown')
    yield change('poll-no-callee','types',2,'poll','nobody')
    yield change('wrong-unit','types',2,'result','unit')
    yield change('missing-effect','functions',0,'effects',[])
    yield change('duplicate-effect','functions',1,'effects',['alloc','alloc'])
    yield change('wrong-return','functions',2,'returns',['buffer'])
    yield change('unknown-entry','functions',1,'entry','somewhere')
    yield change('reserved-id','functions',2,'name','h2internal_1')
    yield change('same-fn','functions',2,'name','poll_owned')
    yield change('primitive-name','types',0,'name','u8')
    yield change('type-name','types',0,'params',['Pair','U'])
    yield change('duplicate-name','types',0,'params',['T','T'])
    yield change('illegal-owner','types',2,'state','args',0,'chain')
    yield change('task-param','types',2,'params',['Param'])
    yield change('variant','types',1,'variants',0,'name','ready')
    yield change('bad-call','functions',2,'blocks',3,'ops',0,'op','task.resume')
    yield change('wrong-arg','functions',2,'blocks',3,'ops',0,'args',['nothing'])
    yield change('reused-owner','functions',2,'blocks',3,'ops',1,'args',['pending_task'])
    yield change('branch-missing','functions',2,'blocks',0,'term','then','args',[])
    yield change('unclosed','functions',1,'blocks',0,'ops',source['functions'][1]['blocks'][0]['ops'][:1])
    yield change('unknown-cast','functions',0,'blocks',1,'ops',5,'attrs',{'mode':'other'})
    yield change('missing-variant','functions',0,'blocks',1,'ops',8,'attrs',{})
    yield change('bad-comparison','functions',0,'blocks',0,'ops',2,'out',0,'type','usize')
    yield change('unknown-extra','types',3,'fields',0,'why',1)
