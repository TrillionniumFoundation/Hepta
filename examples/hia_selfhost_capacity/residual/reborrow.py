"""Propose and invert the explicit read-only call plan for pinned programs."""
from hepta.hia_program import verify_program


def need(test, text):
    if not test:
        raise ValueError(text)


def project(original):
    doc = original.as_dict()
    table = {f['name']: f for f in doc['functions']}
    count = 0
    for fn in table.values():
        for block in fn['blocks']:
            kinds = {p['name']: p['type'] for p in block['params']}
            ops = block['ops']
            for i, op in enumerate(ops):
                if op['op'] == 'call':
                    formals = table[op['attrs']['function']]['params']
                    different = [j for j, (a, p) in enumerate(zip(op['args'], formals, strict=True))
                                 if kinds[a] != p['type']]
                    if different:
                        need(len(different) == 2, 'only a shared pair')
                        parent = op['args'][different[0]]
                        need(kinds[parent] == 'mutbuf' and all(op['args'][j] == parent and
                             formals[j]['type'] == 'readbuf' for j in different), 'different origin')
                        alias = 'plan_read_' + str(count)
                        count += 1
                        outputs = {p['name'] for p in op['out'] if p['type'] == 'readbuf'}
                        last = max(k for k, q in enumerate(ops) if q['op'] == 'loan.end' and q['args'][0] in outputs)
                        ops.insert(last + 1, dict(op='loan.end', args=[alias], out=[], attrs={}))
                        ops.insert(i, dict(op='borrow.read', args=[parent], out=[dict(name=alias, type='readbuf')], attrs={}))
                        for j in different:
                            op['args'][j] = alias
                        break
                kinds.update({v['name']: v['type'] for v in op['out']})
    return verify_program(doc)


def certify(original, candidate):
    """Erase only an exact local read, two forwarded actuals and its matching end."""
    source = verify_program(original.as_dict()).as_dict()
    doc = verify_program(candidate.as_dict()).as_dict()
    functions = {f['name']: f for f in source['functions']}
    count = 0
    for fn, before in zip(doc['functions'], source['functions'], strict=True):
        for block, old in zip(fn['blocks'], before['blocks'], strict=True):
            if block == old:
                continue
            ops = block['ops']
            start, = [k for k, q in enumerate(ops) if q['op'] == 'borrow.read'
                      and q['out'][0]['name'].startswith('plan_read_')]
            read, call = ops[start:start+2]
            parent, = read['args']
            ref = read['out'][0]['name']
            need(read == dict(op='borrow.read', args=[parent], out=[dict(name=ref, type='readbuf')], attrs={})
                 and call['op'] == 'call' and len(ops) == len(old['ops']) + 2, 'unexpected insertion')
            env = {p['name']: p['type'] for p in block['params']}
            for q in ops[:start]:
                env.update({v['name']: v['type'] for v in q['out']})
            need(env[parent] == 'mutbuf' and ref not in env, 'parent type or fresh name')
            f = functions[call['attrs']['function']]
            actuals = [j for j, a in enumerate(call['args']) if a == ref]
            need(len(actuals) == 2 and all(f['params'][j]['type'] == 'readbuf' for j in actuals), 'borrow shape')
            formals = {f['params'][j]['name'] for j in actuals}
            results = {v['name']: origin for v, origin in zip(call['out'], f['return_loans'], strict=True)
                       if v['type'] == 'readbuf'}
            need(len(results) == 2 and set(results.values()) == formals, 'shared return origins')
            ends = [i for i in range(start+2, len(ops)) if ops[i]['op'] == 'loan.end'
                    and ops[i]['args'][0] in results]
            need(len(ends) == 2 and {ops[i]['args'][0] for i in ends} == set(results), 'two local ends')
            stop = max(ends) + 1
            need(all(parent not in o['args'] and ref not in o['args'] for o in ops[start+2:stop])
                 and stop < len(ops) and ops[stop] == dict(op='loan.end', args=[ref], attrs={}, out=[]),
                 'lifetime changed')
            for j in actuals:
                call['args'][j] = parent
            del ops[stop], ops[start]
            count += 1
    need(count > 0 and doc == source, 'restored document differs')
    return count


def checked(original):
    candidate = project(original)
    count = certify(original, candidate)
    # Each changed program below is itself valid Core.
    changed = candidate.as_dict()
    changed['module'] += '_other'
    variants = [verify_program(changed), original]
    changed = candidate.as_dict()
    literal = next(q for f in changed['functions'] for b in f['blocks'] for q in b['ops']
                   if q['op'] == 'const' and q['out'][0]['type'] == 'usize' and q['attrs']['value'] == 1)
    literal['attrs']['value'] = 2
    variants.append(verify_program(changed))
    for variant in variants:
        try:
            certify(original, variant)
        except ValueError:
            continue
        raise ValueError('changed program accepted')
    return candidate, count
