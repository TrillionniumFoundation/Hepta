"""Reproduce the separate borrowed-argument probe using the existing HIA author."""
from hashlib import sha256
from pathlib import Path
import sys

REPLACEMENT = '''
def probe(s:readbuf, o:mutbuf, w:mutbuf, start:u64) -> u64:
    # Subtract 32 from the aligned stack. The 8-byte payload has sentinels
    # on both sides. Every byte and the full result register must agree.
    pc = emit(o, start, 1, 0x53)
    pc = emit(o, pc, 4, 0x20ec8348)
    pc = imm(o, pc, 3, 0x31cab1e1a6f83123)
    pc = emit(o, pc, 4, 0x241c8948)
    pc = emit(o, pc, 5, 0x10245c8948)
    pc = imm(o, pc, 0, load_word(s, 40))
    pc = emit(o, pc, 5, 0x0824448948)
    pc = emit(o, pc, 5, 0x08247c8d48)
    pc = imm(o, pc, 6, 8)
    pc = imm(o, pc, 2, load_word(s, 56))
    pc = imm(o, pc, 1, load_word(s, 64))
    pc = imm(o, pc, 8, load_word(s, 72))
    pc = invoke(o, w, pc, 2)
    pc = imm(o, pc, 2, load_word(s, 24))
    pc = emit(o, pc, 3, 0xd03948)
    unequal = branch(o, pc, 5)
    pc = imm(o, unequal, 2, load_word(s, 48))
    pc = emit(o, pc, 5, 0x0824543948)
    wrong = branch(o, pc, 5)
    pc = emit(o, wrong, 4, 0x241c3948)
    lower = branch(o, pc, 5)
    pc = emit(o, lower, 5, 0x10245c3948)
    upper = branch(o, pc, 5)
    pc = emit(o, upper, 2, 0xc031)
    pc = emit(o, pc, 4, 0x20c48348)
    pc = emit(o, pc, 1, 0x5b)
    pc = emit(o, pc, 1, 0xc3)
    fix(o, unequal, pc)
    fix(o, wrong, pc)
    fix(o, lower, pc)
    fix(o, upper, pc)
    pc = imm(o, pc, 0, 1)
    pc = emit(o, pc, 4, 0x20c48348)
    pc = emit(o, pc, 1, 0x5b)
    return emit(o, pc, 1, 0xc3)
'''


def main():
    root, allocator = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    pin = sha256((allocator / 'author_allocator.py').read_bytes()).hexdigest()
    if pin != '47ee7f5a22d0eff4766a378bf885db59406c1f519a420e040ec52fe9e37f81f3':
        raise RuntimeError('unexpected allocator author')
    sys.path.insert(0, str(allocator))
    import author_allocator as author
    original = author.SOURCE
    author.SOURCE = (original[:original.index('\ndef probe(')] + REPLACEMENT
                     + original[original.index('\ndef exercise('):])
    sys.stdout.buffer.write(author.emit(root))


if __name__ == '__main__':
    main()
