"""Extend the audited typed HIA pipeline author with two explicit record routes."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

BASE = 'cff8231dddf4d129495807494fb211ed9069b47d583d08f5d94f691a042ad120'

DETECT = r'''
    x86("41 81 3c 24")
    pc = emit(o, pc, 4, CORE_TAG)
    pc = branch(o, w, pc, 4, CORE)
    x86("41 81 3c 24")
    pc = emit(o, pc, 4, RECORD_TAG)
    pc = branch(o, w, pc, 4, RECORD)
'''

LOWER = r'''
    pc = branch(o, w, pc, 16, FIRST_CHECK)
    # HBC0 returns validated primitive JSON. HBC1 also promotes, rechecks and emits.
    label(w, CORE, pc)
    pc = immediate(o, pc, 3, 4)
    pc = branch(o, w, pc, 16, LOWER)
    label(w, RECORD, pc)
    pc = immediate(o, pc, 3, 3)
    label(w, LOWER, pc)
    pc = strip(o, pc)
    x86("45 31 f6")
    pc = transform(o, w, pc, 11, 35, 36, 3)
    label(w, FIRST_CHECK, pc)
    pc = admit(o, w, pc, 13, 17, 4)
    x86("83 fb 04")
    pc = branch(o, w, pc, 5, ADAPT)
    x86("4d 89 ee")
    pc = branch(o, w, pc, 16, READY)
    label(w, ADAPT, pc)
'''


def generate(root, base):
    raw = (base / 'author.py').read_bytes()
    if sha256(raw).hexdigest() != BASE:
        raise ValueError('unexpected pipeline author')
    text = raw.decode()
    for old, new in [
        ('mode > 9:', 'mode > 10:'),
        ('count = 11', 'count = 12'),
        ('sym(o, symbols, 10, FLAT, 0, 0)',
         'sym(o, symbols, 10, FLAT, 0, 0)\n        sym(o, symbols, 11, RECORDS, 0, 0)'),
        ('sym(o, symbols, 1, FLAT, 1, end - start)',
         'sym(o, symbols, 1, FLAT, 1, end - start)\n        if mode == 10:\n'
         '            sym(o, symbols, 1, RECORDS, 1, end - start)'),
        ('load_word(w, 0) != 12:', 'load_word(w, 0) != 13:'),
        ('35 MiB', '39 MiB'), ('35 * MIB', '39 * MIB'),
        ('    pc = branch(o, w, pc, 4, V6)', '    pc = branch(o, w, pc, 4, V6)'+DETECT),
        ('    pc = admit(o, w, pc, 13, 17, 4)', LOWER),
        ("FLAT='hia_render_flat',", "FLAT='hia_render_flat', RECORDS='hia_records',"),
        ('HIAXKL02', 'HIAXKL03'),
        ('EXPORTED=16,', """EXPORTED=16, CORE=18, RECORD=19, LOWER=20, FIRST_CHECK=21, ADAPT=22,
                  CORE_TAG=int.from_bytes(b'HBC0', 'little'), RECORD_TAG=int.from_bytes(b'HBC1', 'little'),""")]:
        if text.count(old) != 1:
            raise ValueError(old)
        text = text.replace(old, new)
    namespace = {'__name__': 'record_package_author'}
    exec(compile(text, str(base / 'author.py'), 'exec'), namespace)
    return namespace['generate'](root)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('base', type=Path)
    args = p.parse_args()
    sys.stdout.buffer.write(generate(args.root.resolve(), args.base.resolve()))
