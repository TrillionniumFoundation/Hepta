"""Typed boundary programs with a live read loan and two scalar transfer slots."""
HEADER = 'hia-asm.v1 hepta.hia.program.v9 selfhost'
MAIN = 'a:readbuf,b:mutbuf,c:mutbuf'


def edge(kinds, *, schema=9, late=False, first=False):
    size = 16 + len(kinds)
    types = ['readbuf','mutbuf','mutbuf','readbuf'] + ['u64'] * 12 + list(kinds)
    actual = ['a','b','c','loan'] + ['v%d'%i for i in range(4,size)]
    start = ['block start('+MAIN+')','  loan:readbuf = borrow.read(b)']
    if kinds and kinds[0]=='readbuf':
        start += ['  base:u64 = const() {"value":1}']
        actual[0], types[0], actual[16] = 'base', 'u64', 'a'
    for i in range(4,size):
        if types[i]=='readbuf':
            continue
        literal = 'true' if types[i]=='bool' else str(2*i)
        start.append(f'  v{i}:{types[i]} = const() {{"value":{literal}}}')
    start.append('  jump body(' + ','.join(actual) + ')')
    body = ['block body(' + ','.join('p%d:%s'%(i,t) for i,t in enumerate(types)) + ')',
            '  _ = loan.end(p3)']
    index = 15 if types[-1]=='readbuf' else 16 if first else size-1
    if types[index]=='bool':
        body += ['  one:u32 = const() {"value":1}', '  zero:u32 = const() {"value":0}',
                 f'  picked:u32 = select(p{index},one,zero)']
    else:
        body += [f'  picked:u32 = int.cast(p{index}) {{"mode":"wrap"}}']
    body += ['  ret(picked)']
    lines = [HEADER.replace('.v9 ',f'.v{schema} '),
             'fn f0('+MAIN+') -> (u32) effects(read,write,trap) entry(start)']
    lines.extend(body+start if late else start+body)
    return ('\n'.join(lines)+'\nend\n').encode()


def maximum(over=False):
    # Make the final slot in record 3071 observable via the first entry.
    lines = [HEADER]
    for i in range(12):
        formal = MAIN if i==0 else ''
        lines.append(f'fn f{i}({formal}) -> (u32) effects(read,write,trap) entry(b0)')
        for j in range(256):
            args = formal if j==0 else ''
            if i==11 and j==255:
                args = ','.join(f'p{k}:u64' for k in range(18))
            lines.append(f'block b{j}({args})')
            if i==11 and j==254:
                for k in range(18):
                    lines.append(f'  v{k}:u64 = const() {{"value":{k+100}}}')
                lines.append('  jump b255('+','.join(f'v{k}' for k in range(18))+')')
            elif j<255:
                lines.append(f'  jump b{j+1}()')
            elif i<11:
                lines.extend([f'  y:u32 = call() {{"function":"f{i+1}"}}','  ret(y)'])
            else:
                lines.extend(['  y:u32 = int.cast(p17) {"mode":"wrap"}','  ret(y)'])
        lines.append('end')
    if over:
        lines += ['fn f12() -> (u32) effects() entry(last)','block last()','  v:u32 = const() {"value":1}','  ret(v)','end']
    return ('\n'.join(lines)+'\n').encode()


def function_count(count, call):
    head = [HEADER,'fn f0('+MAIN+') -> (u32) effects(read,write,trap) entry(start)',
            'block start('+MAIN+')','  value:u64 = const() {"value":1}']
    if call:
        head.append('  code:u32 = call('+','.join(['value']*count)+') {"function":"helper"}')
    else:
        head.append('  code:u32 = const() {"value":0}')
    formal = ','.join(f'v{i}:u64' for i in range(count))
    head += ['  ret(code)','end',f'fn helper({formal}) -> (u32) effects() entry(block0)',
             f'block block0({formal})','  result:u32 = int.cast(v0) {"mode":"wrap"}','  ret(result)','end']
    return ('\n'.join(head)+'\n').encode()


def cases():
    yield 'old-16', edge([]), True, 30
    yield 'word-17', edge(['u64']), False, 32
    yield 'flag-17', edge(['bool']), False, 1
    yield 'two-18', edge(['u64','u64']), False, 34
    yield 'first-18', edge(['u64','bool'],first=True), False, 32
    yield 'last-18', edge(['u64','bool']), False, 1
    yield 'record-zero', edge(['bool','u64'],late=True), False, 34
    yield 'record-3071', maximum(), False, 117
    yield 'call-16', function_count(16,True), True, 1
    yield 'edge-19', edge(['u64']*3), False, None
    yield 'resource-17', edge(['readbuf']), False, None
    yield 'byte-17', edge(['u8']), False, None
    yield 'u32-17', edge(['u32']), False, None
    yield 'v8-17', edge(['u64'],schema=8), False, None
    yield 'tagged-17', b'HBR1'+edge(['u64']), False, None
    yield 'function-17', function_count(17,False), False, None
    yield 'call-17', function_count(17,True), False, None
    yield 'record-3072', maximum(True), False, None
