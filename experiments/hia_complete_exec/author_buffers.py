"""Regenerate the small two- and three-view test caller from HIA authoring text."""
from hashlib import sha256
from pathlib import Path
import sys


def generate(root, allocator):
    path = allocator / 'author_allocator.py'
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != '47ee7f5a22d0eff4766a378bf885db59406c1f519a420e040ec52fe9e37f81f3':
        raise ValueError('unexpected allocator author')
    ns = {'__name__':'fixture_caller'}
    exec(compile(raw,str(path),'exec'),ns)
    # Four guard words surround the three inputs in an aligned 64-byte frame.
    # The first stack slot is the final scalar for the seven-argument convention.
    probe = '''
def probe(s:readbuf, o:mutbuf, w:mutbuf, start:u64) -> u64:
    pc = emit(o, start, 1, 0x53)
    pc = emit(o, pc, 4, 0x40ec8348)
    pc = imm(o, pc, 0, load_word(s, 72))
    pc = emit(o, pc, 4, 0x24048948)
    pc = imm(o, pc, 3, 0x6f8c2b5d4e7a1391)
'''
    for offset in (8,24,40,56):
        probe += f'    pc = emit(o, pc, 5, 0x{offset:02x}245c8948)\n'
    for slot, source in zip((16,32,48),(40,48,56),strict=True):
        probe += f'    pc = imm(o, pc, 0, load_word(s, {source}))\n'
        probe += f'    pc = emit(o, pc, 5, 0x{slot:02x}24448948)\n'
    probe += '''
    pc = emit(o, pc, 5, 0x10247c8d48)
    pc = imm(o, pc, 6, 8)
    pc = emit(o, pc, 5, 0x2024548d48)
    pc = imm(o, pc, 1, 8)
    if load_word(s, 16) == 3:
        pc = emit(o, pc, 5, 0x3024448d4c)
        pc = imm(o, pc, 9, 8)
    else:
        pc = imm(o, pc, 8, load_word(s, 72))
    pc = invoke(o, w, pc, 2)
    pc = imm(o, pc, 2, load_word(s, 24))
    pc = emit(o, pc, 3, 0xd03948)
    check0 = branch(o, pc, 5)
    pc = check0
    second = load_word(s, 64)
    third = load_word(s, 56)
    if load_word(s, 16) == 3:
        second = load_word(s, 48)
        third = load_word(s, 64)
'''
    for i, offset in enumerate((8,16,24,32,40,48,56),1):
        reg = '5c'
        if offset in (16,32,48):
            source = {16:'load_word(s, 40)',32:'second',48:'third'}[offset]
            probe += f'    pc = imm(o, pc, 2, {source})\n'
            reg = '54'
        probe += f'    pc = emit(o, pc, 5, 0x{offset:02x}24{reg}3948)\n'
        probe += f'    check{i} = branch(o, pc, 5)\n    pc = check{i}\n'
    probe += '''    pc = emit(o, pc, 2, 0xc031)
    pc = emit(o, pc, 4, 0x40c48348)
    pc = emit(o, pc, 2, 0xc35b)
'''
    probe += ''.join(f'    fix(o, check{i}, pc)\n' for i in range(8))
    probe += '''    pc = imm(o, pc, 0, 1)
    pc = emit(o, pc, 4, 0x40c48348)
    return emit(o, pc, 2, 0xc35b)
'''
    old = ns['SOURCE']
    ns['SOURCE'] = old[:old.index('\ndef probe(')] + probe + old[old.index('\ndef exercise('):]
    return ns['emit'](root)


if __name__ == '__main__':
    sys.stdout.buffer.write(generate(*(Path(x).resolve(strict=True) for x in sys.argv[1:])))
