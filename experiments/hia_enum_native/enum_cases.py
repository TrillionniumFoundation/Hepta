"""Independent enum fixtures. None is consumed at image construction time."""
import copy
import json


def wire(document):
    return json.dumps(document, sort_keys=True, separators=(',',':')).encode()


def val(name, typ):
    return dict(name=name, type=typ)


def op(name, args=(), out=(), **attrs):
    return dict(op=name, args=list(args), out=[val(*v) for v in out], attrs=attrs)


def make(layout, active, scalar, direct=False, companion=False):
    """A parameterized family using mixed, empty, owner and scalar payloads."""
    variants = []
    for i, members in enumerate(layout):
        fields = [val('slot'+str(j), kind) for j, kind in enumerate(members)]
        variants.append(dict(name='label'+str(i), fields=fields))
    declaration = dict(kind='enum', name='Reply', params=['T','U'], variants=variants)
    instance = dict(name='Reply', args=['buffer',scalar])
    concrete = dict(T='buffer', U=scalar)
    params = [val('requested','usize')]
    ops = []
    args = []
    for j, field in enumerate(layout[active]):
        kind = concrete.get(field, field)
        name = 'first'+str(j)
        args.append(name)
        if kind == 'buffer':
            ops.append(op('buffer.try_new', ['requested'], [(name,kind),('alloc'+str(j),'bool')]))
        else:
            value = True if kind == 'bool' else (None if kind == 'unit' else 33 + j)
            ops.append(op('const', out=[(name, kind)], value=value))
    ops.append(op('enum.make', args, [('made', instance)], variant='label'+str(active)))
    ops.append(op('enum.tag', ['made'], [('seen','u32')]))
    if companion:
        ops.append(op('buffer.try_new', ['requested'], [('extra','buffer'),('extra_ok','bool')]))
    cases, targets = [], []
    for i, members in enumerate(layout):
        block = 'exit'+str(i)
        case_args = ['requested' if direct else 'offset']
        if companion:
            case_args.append('extra' if direct else 'other')
        cases.append(dict(variant='label'+str(i), target=block, args=case_args))
        items, actions = [], []
        for j, member in enumerate(members):
            name = f'out{i}_{j}'
            typ = concrete.get(member, member)
            items.append(val(name, typ))
            if typ == 'buffer':
                actions.append(op('owner.drop', [name]))
        items.append(val('number'+str(i),'usize'))
        if companion:
            items.append(val('reserve'+str(i), 'buffer'))
            actions.append(op('owner.drop', ['reserve'+str(i)]))
        targets.append(dict(id=block, params=items, ops=actions,
                            term=dict(op='ret', values=['number'+str(i)])))
    term = dict(op='match', value='made' if direct else 'reply', cases=cases[::-1])
    blocks = [dict(id='start', params=params, ops=ops, term=term)]
    if not direct:
        args = ['made','requested']
        moved = [val('reply',instance), val('offset','usize')]
        if companion:
            args.append('extra')
            moved.append(val('other','buffer'))
        blocks[0]['term'] = dict(op='jump', target='check', args=args)
        blocks.append(dict(id='check', params=moved, ops=[], term=term))
    blocks.extend(targets)
    fn = dict(name='inspect', params=params, returns=['usize'], effects=['alloc','trap'],
              entry='start', blocks=blocks)
    return dict(schema='hepta.hia.composite.v1', module='reply', types=[declaration], functions=[fn])


def positives(raw):
    yield 'original', raw
    yield 'renamed', (raw.replace(b'Choice',b'Answer').replace(b'"T"',b'"A"')
                      .replace(b'"E"',b'"B"').replace(b'"error"',b'"invalid"')
                      .replace(b'"ok"',b'"good"').replace(b'"choose"',b'"decide"')
                      .replace(b'"size"',b'"capacity"').replace(b'"value": 10',b'"value": 87'))
    doc = json.loads(raw)
    doc['functions'][0]['blocks'][3]['term']['cases'].reverse()
    yield 'permuted-cases', wire(doc)
    doc['types'][0]['variants'].reverse()
    yield 'permuted-declaration', wire(doc)
    yield 'escaped-label', raw.replace(b'"ok"',br'"\u006fk"')
    for k, layout in enumerate([
            [('T',)],
            [('T','U'), ()],
            [(), ('U',), ('T', 'T')],
            [('T',), ('U',), ('buffer',), ('usize','U')],
            [(), ('T',), ('U',), ('buffer',), ('u32','T')]]):
        for active in range(len(layout)):
            scalar = ['u8','bool','u32','usize','unit'][active]
            for direct in (False,True):
                yield f'layout-{k+1}-active-{active}-direct-{int(direct)}', wire(
                    make(layout, active, scalar, direct=direct, companion=(active+k)%2 == 1))


def negatives(raw):
    base = json.loads(raw)
    for name in ('unknown-generic','empty-type-args','missing-variant','duplicate-case','different-type',
                 'incorrect-tag','bad-case-argument','non-owner','unknown-param','repeated-member',
                 'wrong-destination','payload-missing','repeated-variant','loan-member','missing-owner-drop',
                 'type-redefinition','shadowed-parameter','unsupported-attribute','duplicate-output',
                 'incomplete-effects'):
        doc = copy.deepcopy(base)
        decl = doc['types'][0]
        fn = doc['functions'][0]
        entry, left, right, inspect, yes, no = fn['blocks']
        init = left['ops'][0]
        enum = init['out'][0]['type']
        cases = inspect['term']['cases']
        if name == 'unknown-generic':
            enum['name'] = 'Other'
        elif name == 'empty-type-args':
            enum['args'] = []
        elif name == 'missing-variant':
            cases.pop()
        elif name == 'duplicate-case':
            cases[1]['variant'] = 'ok'
        elif name == 'different-type':
            enum['args'][1] = 'u8'
        elif name == 'incorrect-tag':
            init['attrs']['variant'] = 'other'
        elif name == 'bad-case-argument':
            cases[1]['args'] = ['value']
        elif name == 'non-owner':
            init['args'] = ['flag']
        elif name == 'unknown-param':
            decl['variants'][1]['fields'][0]['type'] = 'P'
        elif name == 'repeated-member':
            decl['variants'][0]['fields'] *= 2
        elif name == 'wrong-destination':
            cases[0]['target'] = 'missing'
        elif name == 'payload-missing':
            init['args'] = []
        elif name == 'repeated-variant':
            decl['variants'][1]['name'] = 'ok'
        elif name == 'loan-member':
            decl['variants'][0]['fields'][0]['type'] = 'mutbuf'
        elif name == 'missing-owner-drop':
            yes['ops'].pop()
        elif name == 'type-redefinition':
            decl['params'][0] = 'Choice'
        elif name == 'shadowed-parameter':
            decl['params'][0] = 'E'
        elif name == 'unsupported-attribute':
            init['attrs']['extra'] = 1
        elif name == 'duplicate-output':
            init['out'][0]['name'] = 'owned'
        elif name == 'incomplete-effects':
            fn['effects'] = ['alloc']
        yield name, wire(doc)
    bad = make([('T',),('T',)],0,'u32',companion=True)
    bad['functions'][0]['blocks'][1]['term']['cases'][0]['args'].pop()
    yield 'drops-other-owner', wire(bad)
    bad = make([('T','T'),('U',)],0,'bool')
    bad['functions'][0]['blocks'][0]['ops'][2]['args'] = ['first0', 'first0']
    yield 'reuses-same-owner', wire(bad)
