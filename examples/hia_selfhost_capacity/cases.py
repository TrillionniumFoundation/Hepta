"""Reuse the original capacity fixtures and extend them without changing any gates."""
from tools.hia_selfhost_capacity import instruction_capacity_source
from tools.hia_selfhost_cases import HEADER, backward_chain_source, scalar_function
from tools.hia_selfhost_cfg_worklist import reverse_source


def functions(count):
    source = backward_chain_source()
    if count > 128:
        source = source.replace(b'"f127"', ('"f%d"' % (count - 1)).encode(), 1)
        source += ''.join(scalar_function(i, i - 1) for i in range(128, count)).encode()
    return source, count - 1


def blocks(count):
    # Link complete 256-block reverse traversals carrying a borrowed view.
    full, tail = divmod(count, 256)
    if tail not in (0, 1):
        raise ValueError('this fixture only adds one final block')
    reverse = reverse_source(loan=True).decode().split('\n', 1)[1]
    rows = [HEADER.split('\n', 1)[0] + '\n']
    for i in range(full):
        fn = reverse.replace('fn f0(', 'fn f%d(' % i, 1)
        if i + 1 < full + tail:
            fn = fn.replace('  v3:readbuf', '  extra:u32 = call(v0,v1,v2) {"function":"f%d"}\n  v3:readbuf' % (i + 1), 1)
        rows.append(fn)
    if tail:
        entry = HEADER.split('\n', 1)[1].replace('fn f0(', 'fn f%d(' % full, 1)
        rows.append(entry + '  v3:u32 = const() {"value":7}\n  ret(v3)\nend\n')
    return ''.join(rows).encode(), 7


def operations(count):
    if count <= 8193:
        return instruction_capacity_source(count)
    # Two unmodified 1024-instruction bodies inserted into the call chain.
    source, value = instruction_capacity_source(count - 2048)
    template = source[source.index(b'fn f1('):source.index(b'fn f2(')]
    one = template.replace(b'fn f1(', b'fn add_one(').replace(b'"f2"', b'"add_two"')
    two = template.replace(b'fn f1(', b'fn add_two(').replace(b'"f2"', b'"f1"')
    source = source.replace(b'"f1"', b'"add_one"', 1)
    split = source.index(b'fn f1(')
    return source[:split] + one + two + source[split:], value + 2044


def cases():
    for fixture, old, new in ((functions, 128, 192), (blocks, 1536, 2048), (operations, 8192, 9728)):
        for size in (old, old + 1, new, new + 1):
            source, expected = fixture(size)
            yield fixture.__name__, size, source, expected, size <= old, size <= new
