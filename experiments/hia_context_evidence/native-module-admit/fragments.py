"""Deterministically author HIA byte stores for constant JSON punctuation only."""
def write():
    body=['fn write_workspace(a:readbuf,b:readbuf,d:readbuf,out:mutbuf,m:usize,q:usize,l:usize,s:usize,na:usize,nb:usize) -> (usize) effects(read,write,trap) entry(entry)',
          'block entry(*)','  z:usize = const 0','  one:usize = const 1','  seven:usize = const 7',
          '  alias:usize = int.add.wrap(m,seven)','  sep:usize = int.add.wrap(alias,q)',
          '  module:usize = int.add.wrap(sep,one)','  dot:usize = int.add.wrap(module,l)',
          '  symbol:usize = int.add.wrap(dot,one)']
    offset='z'
    def add(width):
        nonlocal offset
        if type(width) is int:
            body.append(f'  step{len(body)}:usize = const {width}')
            width=f'step{len(body)-1}'
        dest=f'at{len(body)}'
        body.append(f'  {dest}:usize = int.add.wrap({offset},{width})')
        offset=dest
    pieces=['{"schema":"hepta.hia.core-workspace.v1","entry":"',('d','z','m'),'","modules":[{"core":',
            ('a','z','na'),',"exports":["entry"],"imports":[{"alias":"',('d','alias','q'),
            '","module":"',('d','module','l'),'","symbol":"',('d','symbol','s'),'"}]},{"core":',
            ('b','z','nb'),',"exports":["',('d','symbol','s'),'"],"imports":[]}]}']
    assert sum(len(s) for s in pieces if type(s) is str)<512
    for p in pieces:
        if type(p) is tuple:
            src,begin,n=p
            body.append(f'  _ = buffer.copy_range(out,{src},{offset},{begin},{n})')
            add(n)
            continue
        body.append('  # '+p)
        raw=p.encode()
        while raw:
            width=8 if len(raw)>=8 else 1
            typ='u64' if width==8 else 'u8'
            suffix='.u64.le' if width==8 else ''
            value=int.from_bytes(raw[:width],"little")
            name=f'v{len(body)}'
            body.append(f'  {name}:{typ} = const {value}')
            body.append(f'  _ = buffer.store{suffix}(out,{offset},{name})')
            add(width)
            raw=raw[width:]
    return ('\n'.join(body+[f'  ret({offset})','end',''])).encode()


if __name__=='__main__':
    import sys
    sys.stdout.buffer.write(write())
