"""Explicit typed readonly-call extension for the independent A64 compiler.

The retained compiler rejects a mutable loan passed to a readonly formal even
though primitive Core permits that temporary shared borrow. This successor
validates the complete callee signature and alias group before producing any
returned loan. Owner arguments, CFG edges and non-call instructions retain the
original duplicate-resource refusals. Historical x86 compiler bytes are not
changed by this authoring extension.
"""
from __future__ import annotations

PROFILE = 'hepta.hia.selfhost-typed-readonly-call-extension.v1'


def apply(functions, *, call_opcode, function_base, function_stride):
    changed = set()

    def replace(name, before, after):
        value = functions[name]
        if value.count(before) != 1:
            raise ValueError('retained typed-call owner changed: ' + name)
        functions[name] = value.replace(before, after)
        changed.add(name)

    replace('args',
            '((t >= 7 and t <= 9) or (is_edge == 1 and t == 6))',
            '((t >= 8 and t <= 9) or (t == 7 and is_edge != 2) or (is_edge == 1 and t == 6))')
    replace('instruction', 'n = args(s, w, 0)',
            f'n = args(s, w, choose(op == {call_opcode}, 2, 0))')
    replace('instruction', '            loan_call(w, n)\n', '')
    marker = '''            x = read_function_name(s, w, 0)
            expect(s, w, 125)
'''
    validation = f'''            # Discovery has no live loan state. The later validation pass has
            # all function signatures, including forward calls, before any
            # typed call or returned child is admitted.
            if byte(w, 432) == 0:
                if state_get32(w, 40) != 0 or x >= get(w, 1024):
                    return fail(w, 23)
                fb = {function_base} + x * {function_stride}
                if n != get(w, fb + 24):
                    return fail(w, 24)
                i = 0
                typ = 0
                formal = 0
                while i < n:
                    typ = variable(w, get(w, 569344 + i * 8))
                    formal = get(w, fb + 48 + i * 8)
                    if typ != formal and (typ != 7 or formal != 6):
                        return fail(w, 25)
                    i = i + 1
                loan_call(w, n, fb)
                if state_get32(w, 40) != 0:
                    return 0
'''
    replace('instruction', marker, marker + validation)
    replace('instruction',
            '                    if typ != get(w, fb + 48 + i * 8):\n',
            '                    if typ != get(w, fb + 48 + i * 8) and (typ != 7 or get(w, fb + 48 + i * 8) != 6):\n')
    replace('loan_call', 'def loan_call(w:mutbuf, n:u64) -> u64:',
            'def loan_call(w:mutbuf, n:u64, base:u64) -> u64:')
    replace('loan_call',
            '            else:\n                loan_access(w, v)\n',
            '''            else:
                if get(w, base + 48 + i * 8) == 6:
                    loan_borrow(w, v, 6)
                else:
                    loan_access(w, v)
''')
    replace('loan_call',
            '                    if variable(w, v) >= 7 or variable(w, other) >= 7:\n',
            '                    if get(w, base + 48 + i * 8) != 6 or get(w, base + 48 + j * 8) != 6:\n')
    return changed
