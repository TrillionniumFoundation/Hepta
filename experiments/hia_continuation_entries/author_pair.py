"""Author an adapter preserving both caller buffers across HIA transitions."""
import struct


def assemble(k,o,w,a,b):
    move = bytes.fromhex
    def word(value):
        return struct.pack('<I',value)
    # Save workspace+message length, copy k initial bytes to workspace.
    head = move('4889f0 4889fe 4c89c7 b9')+word(k)+move('f3a4 4889f7 4889c6 4881ee')+word(k)
    # Set exact output and workspace sizes. Save both pointers for readback.
    head += move('b9')+word(o)+move('41b9')+word(w)+move('52 4150 4883ec08 e8')
    # Copy the requested workspace prefix behind the output prefix, then EAX.
    tail = move('4883c408 5e 5f 4881c7')+word(a)+move('b9')+word(b)+move('f3a4 ab b8')+word(a+b+4)+move('c3')
    # Initialize o caller-owned output bytes before restoring the w caller-owned state.
    begin=move('4989f3 4889fe 4889d7 b9')+word(o)+move('f3a4 4889f7 4c89de 4881ee')+word(o)+move('909090')
    assert len(begin)==32
    return begin+head+word(len(tail))+tail


def source():
    head = assemble(0,0,0,0,0)
    slots = ('init','out','work','capture','state','reply')
    lines = ['hia-asm.v1 hepta.hia.program.v9 selfhost_exec',
             'fn make(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(begin)',
             'block begin(s:readbuf,o:mutbuf,w:mutbuf)',
             '  n:usize = buffer.len(s)',
             '  min:usize = const() {"value":126}',
             '  max:usize = const() {"value":800048}',
             '  enough:bool = compare.ge(n,min)',
             '  room:bool = compare.le(n,max)',
             '  safe:bool = bool.and(enough,room)',
             '  branch safe sizes(s,o,n) bad()',
             'block sizes(frame:readbuf,image:mutbuf,total:usize)']
    for i,name in enumerate(slots):
        lines += [f'  r{i}:usize = const() {{"value":{8*i}}}',
                  f'  {name}:u64 = buffer.load.u64.le(frame,r{i})']
    lines += ['  oc:u64 = const() {"value":8388608}',
              '  wc:u64 = const() {"value":16777216}',
              '  extra:u64 = const() {"value":4}',
              '  count:u64 = int.add.wrap(capture,state)',
              '  expected:u64 = int.add.wrap(count,extra)']
    checks = [('le','out','oc'),('le','work','wc'),('le','init','work'),('le','init','oc'),
              ('le','capture','out'),('le','state','work'),('eq','reply','expected'),('le','reply','oc')]
    before = 'c0'
    for i,(op,x,y) in enumerate(checks):
        lines.append(f'  c{i}:bool = compare.{op}({x},{y})')
        if i:
            lines.append(f'  ok{i}:bool = bool.and({before},c{i})')
            before = f'ok{i}'
    lines += [f'  branch {before} emit(frame,image,total) bad()',
              'block emit(msg:readbuf,dst:mutbuf,span:usize)']
    for i in range(0,len(head),8):
        word = int.from_bytes(head[i:i+8],'little')
        lines += [f'  pos{i}:usize = const() {{"value":{i}}}',
                  f'  part{i}:u64 = const() {{"value":{word}}}',
                  f'  _ = buffer.store.u64.le(dst,pos{i},part{i})']
    lines += ['  width:usize = const() {"value":4}']
    for index,position in [(1,10),(1,25),(0,42),(0,57),(1,62),(2,68),(3,93),(4,98),(5,106)]:
        lines += [f'  patch{position}:usize = const() {{"value":{position}}}',
                  f'  _ = buffer.copy_range(dst,msg,patch{position},pos{8*index},width)']
    lines += [f'  prefix:usize = const() {{"value":{len(head)}}}',
              '  bytes:usize = int.sub.wrap(span,pos48)',
              '  _ = buffer.copy_range(dst,msg,prefix,pos48,bytes)',
              '  end:usize = int.add.wrap(prefix,bytes)',
              '  count32:u32 = int.cast(end) {"mode":"wrap"}',
              '  ret(count32)',
              'block bad()',
              '  fail:u32 = const() {"value":4294967295}',
              '  ret(fail)',
              'end']
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    print(source(),end='')
