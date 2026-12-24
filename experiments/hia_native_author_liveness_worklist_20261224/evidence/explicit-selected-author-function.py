def compact_authoring_cfg(document):
    """Compose parameter-only forwarding edges in the authoring output.

    This is not an optimization of programs supplied to the native compiler.
    Both documents pass the ordinary Core verifier. Entry parameters, resource
    parameters, operations, branch conditions and empty forwarding cycles are
    retained. Unobserved scalar-only edge parameters are pruned by a backwards
    fixed point; parallel arguments are substituted simultaneously, never as
    sequential assignments. VM step counts are not an equivalence claim.
    """
    from copy import deepcopy
    from hepta.hia_program import verify_program
    verify_program(document)
    result = deepcopy(document)
    for function in result['functions']:
        def edges(block):
            term = block['term']
            return ([term] if term['op'] == 'jump' else
                    [term['then'], term['else']] if term['op'] == 'branch' else [])

        keep = supplied_native_keep(function)
        for block in function['blocks']:
            for edge in edges(block):
                edge['args'] = [edge['args'][i] for i in keep[edge['target']]]
            block['params'] = [block['params'][i] for i in keep[block['id']]]
        while True:
            candidates = {block['id']: block for block in function['blocks']
                if block['id'] != function['entry'] and not block['ops']
                and block['term']['op'] == 'jump'
                and block['term']['target'] != block['id']
                and set(block['term']['args']) <= {p['name'] for p in block['params']}}
            selected = None
            for name, block in candidates.items():
                seen = {name}
                target = block['term']['target']
                while target in candidates and target not in seen:
                    seen.add(target)
                    target = candidates[target]['term']['target']
                if target not in seen:
                    selected = block
                    break
            if selected is None:
                break
            names = [p['name'] for p in selected['params']]
            for block in function['blocks']:
                for edge in edges(block):
                    if edge['target'] == selected['id']:
                        actual = dict(zip(names, edge['args'], strict=True))
                        edge['args'] = [actual[name] for name in selected['term']['args']]
                        edge['target'] = selected['term']['target']
            function['blocks'] = [b for b in function['blocks'] if b is not selected]
    verify_program(result)
    return result
