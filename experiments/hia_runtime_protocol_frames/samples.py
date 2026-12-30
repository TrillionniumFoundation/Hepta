"""Pure HRAWI001 operation 2. Labels are bytes, never resources."""
from itertools import product
from struct import pack

IDS = ALL = (254, 256)
SUPPORT = ()
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 2048, 0xffffffff
WORK = {i: 4096 for i in ALL}
PARTS = ('', 'note/', 'unit/chapter/', '示例/สี/')
LEAVES = ('a', 'file.name', 'two words', '蓝', 'key🙂', 'x'*127)


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def packet(value, extra=b''):
    return b'HRAWI001'+pack('<QQQ', 2, len(value), len(extra))+bytes(32)+value+extra


def expected(value):
    parent, sep, leaf = value.rstrip(b'/').rpartition(b'/')
    need(leaf and leaf not in (b'.', b'..'), 'ordinary label')
    output = parent+sep+b'.octofs_tmp_'+leaf+b'.tmp'
    return b'HRAWR001'+pack('<QQQ', 2, 0, len(output))+output


def exercise(check):
    for j, (parent, leaf, slash) in enumerate(product(PARTS, LEAVES, ('', '/'))):
        raw = (parent+leaf+slash).encode()
        want = expected(raw)
        results = [check(i, 'label-'+str(j), packet(raw), len(want), want) for i in IDS]
        need(results[0] == results[1] == want, j)
    for i in IDS:
        check(i, 'short', packet(b'label')[:-1], BAD, b'', 'reject')
        check(i, 'extra', packet(b'label', b'1'), BAD, b'', 'reject')
