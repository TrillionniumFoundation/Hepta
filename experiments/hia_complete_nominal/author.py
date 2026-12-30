"""Generalize the HIA task lowerer to both buffer and chain state protocols."""
from hashlib import sha256
from pathlib import Path
import argparse
import sys

CHAIN = '2e43047676b778e682affb109911e4ff4ee602b520e2172aa8e41e5cd7ae02f6'

def author(root, records, enums, tasks, chains):
    src = (chains / 'author.py').read_bytes()
    if sha256(src).hexdigest() != CHAIN:
        raise ValueError('unexpected task lowerer')
    ns = dict(__name__='combined_task')
    exec(compile(src, str(chains / 'author.py'), 'exec'), ns)
    edit = ns['edit']
    ns['TABLES'].update(PROFILE=2097280)
    ns['BODY'] = edit(ns['BODY'], """    if eq(w, field(w, 0, K_schema), 'hepta.hia.composite.v2') != 1:""", """    if eq(w, field(w, 0, K_schema), 'hepta.hia.composite.v1') == 1:
        put(w, PROFILE, 1)
    elif eq(w, field(w, 0, K_schema), 'hepta.hia.composite.v2') == 1:
        put(w, PROFILE, 2)
    else:""")
    ns['BODY'] = edit(ns['BODY'], """    Q(',"schema":"hepta.hia.program.v7"}')""", """    if get(w, PROFILE) == 1:
        Q(',"schema":"hepta.hia.program.v6"}')
    else:
        Q(',"schema":"hepta.hia.program.v7"}')""")
    ns['LAYOUT'] = edit(ns['LAYOUT'], 'get(w, U) != CHAIN:',
                        'get(w, U) != choose(get(w, PROFILE) == 1, OWNER, CHAIN):')
    ns['LAYOUT'] = edit(ns['LAYOUT'], 'if get(w, RESULT_DECL) != NIL or',
                        'if get(w, PROFILE) == 1 or get(w, RESULT_DECL) != NIL or')
    ns['LAYOUT'] = edit(ns['LAYOUT'], 'if t == OWNER or t == CHAIN:',
                        '''if t == CHAIN and get(w, PROFILE) == 1:
            return 0
        if t == OWNER or t == CHAIN:''')
    ns['LAYOUT'] = edit(ns['LAYOUT'], '        return primitive_id(w, ref)',
                        '''        prim = primitive_id(w, ref)
        if prim == CHAIN and get(w, PROFILE) == 1:
            return 0
        return prim''')
    ns['OPS'] = edit(ns['OPS'], '    if allowed(w, op) == 1:', '''    if get(w, PROFILE) == 1 and count(w, op) >= 6 and kind(w, op) == 4:
        if match_prefix(w, get(w, 88 + op * 56), 'chain.') == 1:
            return 0
    if allowed(w, op) == 1:''')

    original = ns['checked']
    def checked(path, digest):
        component = original(path, digest)
        if path == records / 'author.py':
            component['PRIMITIVES'] += ('int.mul.checked','int.sub.checked')
        elif path == tasks / 'generate.py':
            generate = component['generate']
            def expanded(*args, body, **options):
                body = edit(body, "or eq(w, field(w, attrs, K_mode), 'wrap') != 1:",
                            """or (eq(w, field(w, attrs, K_mode), 'wrap') != 1 and eq(w, field(w, attrs, K_mode), 'checked') != 1):""")
                return generate(*args, body=body, **options)
            component['generate'] = expanded
        return component
    ns['checked'] = checked
    return ns['generate'](root, records, enums, tasks)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'records', 'enums', 'tasks', 'chains'):
        cli.add_argument(name, type=Path)
    paths = [p.resolve(strict=True) for p in vars(cli.parse_args()).values()]
    sys.stdout.buffer.write(author(*paths).replace(b' chain_lower\n', b' task_lower\n', 1))
