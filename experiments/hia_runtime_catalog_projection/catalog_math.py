"""Predict both public HRCFGA01 layouts from the fixed field positions."""
from chain_math import q, compact
from catalog import need

GATES = (200, 376, 377, 448)
SUPPORT = (296, 298)
IDS = tuple(sorted(GATES+SUPPORT))


def aligned(data):
    return data.ljust((len(data)+7) & ~7, b'\0')


def typed(label, target, directory, platform, enabled, fields):
    # Initial directory, map key and host text each occupy whole 8-byte words.
    host = 592+len(aligned(label))
    first = host+64
    address = first+64*fields
    state = address+len(aligned(target))
    extent = state+len(aligned(directory))
    root = b'HRCFGA01'+q(extent, 136, 100)+bytes(96)+aligned(b'/tile')
    root += q(100, 0, 200, 6)+bytes(32)
    root += q(6, 264, 0, 0, 584, 5, 0, 0)
    root += q(206, 328)+bytes(48)
    root += q(300, 392, host, 1)+bytes(32)
    root += q(302, 456)+bytes(48)
    root += q(303, 520)+bytes(48)
    root += bytes(64)+aligned(b'/tile')+aligned(label)
    need(len(root) == host and fields in (19, 20), 'map key')
    root += q(101, 0, first, fields, 0, 0, 592, len(label))
    cells = [(0,), (0,), (11, 0, 1), (1, 0, 0, address, len(target)),
             (10, 0, platform), (1, 0, 0, state, len(directory)), (2, 0, int(enabled))]
    cells += [(2,)]*4+[(201,)]*7+[(301,)]
    if fields == 20:
        cells.append((0,))
    for j, (kind, *payload) in enumerate(cells, 1):
        link = first+j*64 if j < fields else 0
        root += q(kind, link, *payload).ljust(64, b'\0')
    need(len(root) == address, 'host field table')
    return root+aligned(target)+aligned(directory)


def query(name, arena):
    n = len(arena)
    return (b'HPCFQ001'+q(len(name), n+56, 0)+name+b'HRCFGM01'+q(0, 0, n+24)
            +b'HRCFGI01'+q(3, n)+arena)


def checks():
    for key, label, directory, platform, enabled in (
            ('A', 'fixture.invalid', '/tile', 0, True),
            ('cell-blue', 'other.invalid', '/blue_dir', 1, True),
            ('B', 'dry.invalid', '/dry', 0, False)):
        item = dict(execution_mode='operator', ssh_target=label, remote_state_dir=directory,
                    allow_execute=enabled, platform=('linux', 'macos')[platform])
        text = compact(dict(state_dir='/tile', controller_workspace_roots=[], hosts={key: item}))
        src = b'HRCFGJ01'+q(2, 100, 5, len(text))+b'/tile'+text
        name, tag, base = key.encode(), label.encode(), directory.encode()
        tables = {}
        for i, n in [(296, 19), (298, 20)]:
            data = typed(name, tag, base, platform, enabled, n)
            tables[n] = data
            yield i, f'build-{n}', src, len(data), data, 'dependency', None, ()
        for i in GATES:
            n = 19 if i == 376 else 20
            if i == 200:
                out = b'PJBOP001'+q(1, 0, 0, len(name), len(tag), len(base), 1)+name+tag+base
            elif enabled:
                body = b'HPCFI001'+q(platform, len(tag))+tag
                out = b'HRCFGM01'+q(0, 0, len(body))+body
            else:
                error = b'operator process inspection is disabled'
                out = b'HRCFGM01'+q(1, 0, len(error))+error
            role = 'positive' if enabled else 'control'
            yield i, 'catalog-'+key, query(name, tables[n]), len(out), out, role, None, ()
            if key == 'A':
                yield i, 'different-layout', query(name, tables[39-n]), 0xffffffff, b'', 'reject', None, ()
