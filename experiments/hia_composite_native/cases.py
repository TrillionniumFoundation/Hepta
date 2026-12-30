"""Generate test inputs. The HIA lowerer and the native build do not use this file."""
import copy
import json
import random


def wire(document):
    return json.dumps(document, separators=(',',':'), sort_keys=True).encode()


def param(name, typ):
    return dict(name=name, type=typ)


def op(opcode, args=(), out=(), **attrs):
    return dict(op=opcode, args=list(args), out=[param(*item) for item in out], attrs=attrs)


def synthetic(width, rounds, seed):
    """Vary types, member order, construction order and mutable typestates."""
    rand = random.Random(seed)
    scalar = ['u8', 'u32', 'bool', 'usize']
    members = {'packet': 'buffer'}
    members.update({'f'+str(i): rand.choice(scalar) for i in range(1, width)})
    order = list(members)
    rand.shuffle(order)
    layout = dict(name='Frame', kind='record', params=[], fields=[param(k, members[k]) for k in order])
    initialized = set()

    def partial():
        return dict(partial='Frame', initialized=[k for k in order if k in initialized])

    current = 's0'
    seq = [op('record.begin', out=[(current, partial())])]
    insertion = list(members)
    rand.shuffle(insertion)
    for j, field in enumerate(insertion, 1):
        data = 'v'+str(j)
        typ = members[field]
        if typ == 'buffer':
            seq.append(op('buffer.try_new', ['bytes'], [(data, typ), ('allocated', 'bool')]))
        else:
            num = (rand.randrange(2) == 1) if typ == 'bool' else rand.randrange(256)
            seq.append(op('const', out=[(data, typ)], value=num))
        initialized.add(field)
        new = 's'+str(j)
        seq.append(op('record.insert', [current, data], [(new, partial())], field=field))
        current = new
    for j in range(rounds):
        field = rand.choice(order)
        initialized.remove(field)
        data, rest, new = 'item'+str(j), 'left'+str(j), 'again'+str(j)
        seq.append(op('record.take', [current], [(data, members[field]), (rest, partial())], field=field))
        initialized.add(field)
        seq.append(op('record.insert', [rest, data], [(new, partial())], field=field))
        current = new
    if width > 1:
        seq.append(op('record.get', [current], [('captured', members['f1'])], field='f1'))
    seq.append(op('record.finish', [current], [('whole', 'Frame')]))
    if width == 1 and rounds % 2:
        initialized.clear()
        seq.append(op('record.take', ['whole'], [('read_packet','buffer'),('leftover',partial())],
                      field='packet'))
        seq.append(op('record.abandon',['leftover']))
    else:
        seq.append(op('record.unpack', ['whole'], [('read_'+k, members[k]) for k in order]))
    seq += [op('buffer.len', ['read_packet'], [('size','usize')]), op('owner.drop', ['read_packet'])]
    output, result = 'size', 'usize'
    if width > 1 and rounds % 2:
        output, result = 'captured', members['f1']
    params = [param('bytes', 'usize')]
    block = dict(id='begin', params=params, ops=seq, term=dict(op='ret', values=[output]))
    fn = dict(name='test'+str(seed), params=params, effects=['alloc'], entry='begin',
              returns=[result], blocks=[block])
    return dict(schema='hepta.hia.composite.v3', module='mailbox'+str(width), types=[layout], functions=[fn])


def positives(partial, stored):
    yield 'original-partial', partial
    yield 'original-stored', stored
    yield 'escaped-name', partial.replace(b'OwnedValue', br'Owned\u0056alue')
    yield 'exact-128KiB', partial + b' ' * (131072-len(partial))
    renamed = partial
    for x, y in [('data','content'), ('size','amount'), ('OwnedValue','Entry'), ('marker','tag'),
                 ('replace','swap'), ('original','before')]:
        renamed = renamed.replace(('"'+x+'"').encode(), ('"'+y+'"').encode())
    renamed = renamed.replace(b': "entry"', b': "initial"')
    yield 'renamed-fields-param-entry-function', renamed.replace(b'17',b'254')
    for value in [0, 255]:
        yield 'stored-byte-'+str(value), stored.replace(b'"value": 91', ('"value": '+str(value)).encode())
    doc = json.loads(stored)
    first, last = doc['functions'][0]['blocks']
    first['term'] = dict(op='jump', **first['term']['then'])
    yield 'jump', wire(doc)
    for group in (doc['types'][0]['fields'], first['ops'][-1]['args'], last['ops'][0]['out']):
        group.reverse()
    yield 'ordered-views', wire(doc)
    for width in range(1, 7):
        for rounds in [0, 1, 4, 9]:
            seed = 100 * width + rounds
            yield 'generated-'+str(seed), wire(synthetic(width, rounds, seed))


def negatives(partial, stored):
    yield 'duplicate-key', b'{"module":"dup",'+partial[1:]
    yield 'invalid-utf8', partial+b'\xff'
    yield 'unknown-top-level', b'{"other":0,'+partial[1:]
    yield 'truncated', partial[:-4]
    yield 'bad-name', partial.replace(b'"OwnedValue"', b'"__hia_X"')
    yield 'internal-name', partial.replace(b'"detached"', b'"h2internal_1"')
    yield 'duplicate-field', partial.replace(b'"data"', b'"marker"')
    yield 'bad-literal', partial.replace(b'"value": 17', b'"value": 256')
    yield 'unknown-op', partial.replace(b'record.insert', b'record.no_such_op')
    yield 'loan-after-end', stored.replace(b'"parent",\n                "zero"', b'"child",\n                "zero"')
    yield 'live-reader', stored.replace(b'"op": "loan.end"', b'"op": "owner.drop"', 1)
    yield 'reused-ssa', partial.replace(b'"replacement_ok"', b'"original_ok"')
    yield 'wrong-result', partial.replace(b'"length"\n            ]', b'"observed_marker"\n            ]')
    yield 'wrong-type-name', partial.replace(b'"partial": "OwnedValue"', b'"partial": "Unknown"', 1)
    doc = json.loads(partial)
    fn = doc['functions'][0]
    ops = fn['blocks'][0]['ops']
    for label, i, key, value in [
            ('missing-field', 2, 'attrs', {}),
            ('unknown-field', 2, 'attrs', {'field':'unknown'}),
            ('undefined', 2, 'args', ['absent','original']),
            ('reused-partial', 4, 'args', ['empty','marker']),
            ('double-init', 4, 'attrs', {'field':'data'}),
            ('uninitialized', 5, 'args', ['has_data']),
            ('unconsumed', 6, 'args', ['original']),
            ('unfinished', 9, 'args', ['without_data']),
            ('illegal-alias', 11, 'args', ['replacement']),
            ('unknown-attr', 9, 'attrs', {'field':'data'}),
            ('mismatched-input', 3, 'args', ['size']),
            ('wrong-arity', 7, 'out', [param('replacement','buffer')]),
            ('wrong-owner', 10, 'out', [param('data','u8'), param('observed_marker','buffer')])]:
        changed = copy.deepcopy(doc)
        changed['functions'][0]['blocks'][0]['ops'][i][key] = value
        yield label, wire(changed)
    ops[4]['out'][0]['type']['initialized'].reverse()
    yield 'wrong-field-order', wire(doc)
    doc = json.loads(stored)
    entry, rest = doc['functions'][0]['blocks']
    entry['term']['then']['args'] = []
    yield 'dropped-on-one-edge', wire(doc)
    entry['term']['then']['args'] = ['stored_value']
    rest['ops'][0]['out'][1]['type'] = 'readbuf'
    yield 'loan-type', wire(doc)
    doc = json.loads(stored)
    doc['functions'][0]['effects'].remove('write')
    yield 'missing-effect', wire(doc)
