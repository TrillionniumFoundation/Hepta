"""Read the fixed x86-64 request dispatcher, without loading it as executable code."""
import struct


def require(ok, why):
    if not ok:
        raise ValueError(why)


def dispatch(code, calls):
    """Check all bytes from the successful read through the start of writing."""
    pos = 0xbe
    targets = {'bad': 0x5f0, 'size': 0x5fa, 'write': 0x5b0}
    jumps, visited, checks = [], [], []

    def raw(pattern):
        nonlocal pos
        want = bytes.fromhex(pattern) if isinstance(pattern, str) else pattern
        require(code[pos:pos+len(want)] == want, f'unexpected instruction at {pos:x}')
        pos += len(want)

    def mark(name):
        targets[name] = pos

    def branch(pattern, label):
        nonlocal pos
        raw(pattern)
        offset, = struct.unpack_from('<i', code, pos)
        pos += 4
        jumps.append((pos + offset, label))

    def count(n):
        raw(struct.pack('<I', n << 20))

    def invoke(target, output, scratch, out_size=1, work_size=1, adjust=False):
        raw('4c89ff 4c89ee 498d9424')  # input pointer and length, output base
        count(output)
        if adjust:
            raw('4c01f2')
        raw('b9')
        count(out_size)
        if adjust:
            raw('4c29f1')
        raw('4d8d8424')
        count(scratch)
        raw('41b9')
        count(work_size)
        raw('e8')
        visited.append((pos, 'hia_'+target))
        raw('00000000')

    def length():
        raw('83f8fe')
        branch('0f84', 'size')
        raw('3d00001000')
        branch('0f87', 'bad')
        raw('85c0')
        branch('0f84', 'bad')

    def stage(target, output, scratch, work=1):
        invoke(target, output, scratch, work_size=work)
        length()
        raw('4189c5 4d8dbc24')  # r13d = returned length, r15 = new source
        count(output)

    def admission(out, temp, size):
        invoke('admit', out, temp, size, size)
        if size == 4:
            raw('83f8fd')
            branch('0f84', 'size')
        raw('83f8fe')
        branch('0f84', 'size')
        raw('85c0')
        checks.append(pos+1)
        branch('0f85', 'bad')  # only zero permits the next step

    raw('4983fd04')
    branch('0f86', 'bad')
    raw('4d89e7 31db 41813c24')
    raw(b'HBV1')
    branch('0f84', 'v6')
    raw('41813c24')
    raw(b'HBC0')
    branch('0f84', 'core')
    raw('41813c24')
    raw(b'HBC1')
    branch('0f84', 'record')
    raw('41813c24')
    raw(b'HBJ1')
    branch('0f85', 'frame')
    raw('4983c704 4983ed04 bb01000000')
    mark('frame')
    invoke('prefix', 1, 3)
    raw('4189c6 4d39ee')
    branch('0f83', 'bad')
    raw('4d01f7 4d29f5 85db')
    branch('0f84', 'normalize')
    raw('4983fe04')
    branch('0f84', 'bad')
    branch('e9', 'first')
    mark('core')
    raw('bb04000000')
    branch('e9', 'lower')
    mark('record')
    raw('bb03000000')
    mark('lower')
    raw('4983c704 4983ed04 4531f6')
    invoke('records', 35, 36, work_size=3)
    raw('83f8ff')  # only the explicit INVALID result triggers the task route
    checks.append(pos+1)
    branch('0f85', 'lowered')
    invoke('tasks', 35, 36, work_size=3)
    mark('lowered')
    length()
    raw('4189c5 4d8dbc24')
    count(35)
    mark('first')
    admission(13, 17, 4)
    raw('83fb04')
    branch('0f85', 'adapt')
    raw('4d89ee')
    branch('e9', 'write')
    mark('adapt')
    stage('version', 9, 29, 3)
    admission(21, 25, 4)
    raw('4d85f6')
    branch('0f85', 'external')
    stage('render', 7, 8)
    branch('e9', 'normalize')
    mark('external')
    stage('render_flat', 7, 32, 3)
    branch('e9', 'normalize')
    mark('v6')
    raw('4983c704 4983ed04 bb02000000')
    stage('frontend', 9, 10)
    stage('gate', 11, 12)
    admission(13, 17, 1)
    stage('render', 1, 8)
    raw('4d89ee')
    branch('e9', 'emit')
    mark('normalize')
    invoke('normalize', 1, 3, adjust=True)
    length()
    raw('89c0 4901c6 4981fe00001000')
    branch('0f87', 'size')
    mark('emit')
    raw('4d8dbc2400001000 4d89f5')
    stage('emit', 2, 4, 3)
    raw('4d89ee 85db')
    branch('0f84', 'write')
    raw('4983fe14')
    branch('0f82', 'bad')
    for instruction in ['41813f7f454c46', '41817f0402010100', '49837f0800', '41817f1001003e00']:
        raw(instruction)
        branch('0f85', 'bad')
    require(pos == targets['write'] and visited == calls, 'unexpected call sequence')
    require(all(targets[name] == dest for dest, name in jumps), 'unexpected branch destination')
    pos = targets['bad']
    raw('b802000000 e919000000 b803000000 e90f000000')
    pos = 0x613
    raw('415f415e415d415c5bc3')
    require(pos == len(code), 'unexpected extra entry code')
    return checks, len(jumps)


def readback(folder):
    from check_link import parts, verify
    names = 'start prefix normalize shared frontend gate admit version render render-flat records tasks'.split()
    objects = [(folder / (name+'.o')).read_bytes() for name in names]
    app = (folder / 'hia-complete').read_bytes()
    require(verify(objects, app) == 14, 'wrong linked ELF')
    code, definitions, calls = parts(objects[0])
    require(definitions == {'hia_probe': 0}, 'wrong start function')
    checks, branches = dispatch(code, calls)
    for name, obj in zip(names[1:], objects[1:], strict=True):
        body, definitions, fixes = parts(obj)
        label = 'hia_' + ('emit' if name == 'shared' else name.replace('-', '_'))
        require(body == (folder / (name + '.raw')).read_bytes() and
                definitions == {label: 0} and not fixes, 'wrong flat kernel ' + label)
    for offset in checks:
        changed = bytearray(code)
        changed[offset] ^= 1  # change jne to je
        try:
            dispatch(changed, calls)
        except ValueError:
            continue
        raise ValueError('accepted inverted admission test')
    for offset, _ in calls:
        altered = bytearray(app)
        altered[256 + offset] ^= 1
        try:
            verify(objects, altered)
        except ValueError:
            continue
        raise ValueError('missed a changed static call')
    return dict(linked_bytes=len(app), start_bytes=len(code), dispatch_branches=branches,
                entry_calls=calls, altered_calls_rejected=len(calls), inverted_tests_rejected=checks)
