"""HIA control for the public dataclass replacement protocol.

HIAVXQ01 is independent of the already-qualified record, state and report
wires.  The original constructor remains non-authoritative.  All metadata,
globals, field observations and the final keyword constructor are real objects.
"""
from tools.hia_verified_record_report_source import (
    GLOBAL, GET, LITERAL, CALL0, CALL1, CALL2, TRUTH, IS, CONTAINS,
    ITER, NEXT, DROP, RET, LOCAL, protocol_source,
)

LITERALS = (
    'self', 'changes', 'f', 'getattr', '_FIELDS', 'values', '_field_type',
    '_FIELD_CLASSVAR', 'init', 'name', '_FIELD_INITVAR', 'default', 'MISSING',
    'TypeError', 'field ', ' is declared with init=False, it cannot be ',
    'specified with replace()', 'InitVar ', ' must be specified with replace()',
    '__class__', 'ValueError',
)
PUT, CALLKW, FORMAT, REPR, JOIN, RAISE = range(160, 166)


def program():
    nodes = []
    def lit(name): return LITERALS.index(name)
    def node(op, a=0, b=0, c=0, d=0, yes=None, no=None, error=0):
        nodes.append([op, a, b, c, d, yes, no, error])
        return len(nodes)
    def jump(at, yes, no=None):
        nodes[at-1][5:7] = [yes, yes if no is None else no]
    def drops(*slots):
        for slot in slots: node(DROP, slot)
    def global_(name, slot): node(GLOBAL, lit(name), 0, slot)
    def get(value, name, slot): node(GET, value, lit(name), slot)
    def literal(name, slot): node(LITERAL, lit(name), 0, slot)
    def error(kind):
        # LOAD_GLOBAL TypeError precedes the dynamic f.name formatting.
        global_('TypeError', 10)
        literal('field ' if kind == 'init' else 'InitVar ', 5)
        get(20, 'name', 11)
        node(FORMAT if kind == 'init' else REPR, 11, 0, 6)
        drops(11)
        if kind == 'init':
            literal(' is declared with init=False, it cannot be ', 7)
            literal('specified with replace()', 8)
            node(JOIN, 5, 4, 9)
            drops(8)
        else:
            literal(' must be specified with replace()', 7)
            node(JOIN, 5, 3, 9)
        drops(7, 6, 5)
        node(CALL1, 10, 9, 11)
        drops(9, 10)
        node(RAISE, 11, yes=0, no=0)

    node(LOCAL, 0, lit('self'))
    node(LOCAL, 1, lit('changes'))
    global_('getattr', 4)
    global_('_FIELDS', 5)
    node(CALL2, 4, 0, 5, 6)
    drops(5, 4)
    get(6, 'values', 7)
    drops(6)
    node(CALL0, 7, 0, 8)
    drops(7)
    node(ITER, 8, 0, 19)
    drops(8)
    again = node(NEXT, 19, 0, 20)
    body = len(nodes)+1
    node(LOCAL, 20, lit('f'))
    get(20, '_field_type', 4)
    global_('_FIELD_CLASSVAR', 5)
    classvar = node(IS, 4, 5)
    skipped = len(nodes)+1
    drops(5)
    node(DROP, 4, yes=again, no=again)
    considered = len(nodes)+1
    drops(5, 4)
    get(20, 'init', 4)
    initialized = node(TRUTH, 4)

    no_init = len(nodes)+1
    drops(4)
    get(20, 'name', 4)
    forbidden = node(CONTAINS, 1, 4)
    forbidden_error = len(nodes)+1
    drops(4)
    error('init')
    not_changed = node(DROP, 4, yes=again, no=again)

    init = len(nodes)+1
    drops(4)
    get(20, 'name', 4)
    changed = node(CONTAINS, 1, 4)
    already_changed = node(DROP, 4, yes=again, no=again)
    absent = len(nodes)+1
    drops(4)
    get(20, '_field_type', 4)
    global_('_FIELD_INITVAR', 5)
    initvar = node(IS, 4, 5)
    maybe_required = len(nodes)+1
    drops(5, 4)
    get(20, 'default', 4)
    global_('MISSING', 5)
    required = node(IS, 4, 5)
    missing = len(nodes)+1
    drops(5, 4)
    error('initvar')
    present = len(nodes)+1
    drops(5, 4)
    present_jump = len(nodes)
    ordinary = len(nodes)+1
    drops(5, 4)
    copied = len(nodes)+1
    # Python evaluates the right-hand getattr before the subscript key.
    global_('getattr', 4)
    get(20, 'name', 5)
    node(CALL2, 4, 0, 5, 6)
    drops(5, 4)
    get(20, 'name', 4)
    node(PUT, 1, 4, 6)
    drops(4)
    node(DROP, 6, yes=again, no=again)
    done = len(nodes)+1
    drops(19)
    get(0, '__class__', 4)
    node(CALLKW, 4, 1, 5)
    drops(4)
    node(RET, 5, yes=0, no=0)

    jump(again, body, done)
    jump(classvar, skipped, considered)
    jump(initialized, init, no_init)
    jump(forbidden, forbidden_error, not_changed)
    jump(changed, already_changed, absent)
    jump(initvar, maybe_required, ordinary)
    jump(required, missing, present)
    jump(present_jump, copied)
    for index, row in enumerate(nodes):
        if row[5] is None: row[5] = index+2
        if row[6] is None: row[6] = row[5]
        assert all(type(value) is int and 0 <= value <= 255 for value in row), row
    assert len(nodes) < 256
    return nodes


def source_program():
    # The 3.12 standard replacement routine raises ValueError at these two
    # metadata refusals; the 3.14 public protocol raises TypeError.  HIA
    # selects the appropriate actual module global from the request profile.
    transform = f'''    if version==12 and (row&255)=={GLOBAL} and ((row>>8)&255)=={LITERALS.index('TypeError')}:
        row=(row&{((1<<64)-1) ^ (255<<8)})|{LITERALS.index('ValueError')<<8}
'''
    return protocol_source('replace', 'X', {0: program()}, LITERALS, 1, transform)
