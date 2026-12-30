"""Author a HIA packer with a fixed 13-module in-process rebuild route."""
import argparse
from pathlib import Path
from hashlib import sha256
import sys

DETECT = r'''
    x86("48 b8")
    pc = emit(o, pc, 8, BUNDLE)
    x86("49 39 04 24")                  # cmp [r12],rax
    pc = branch(o, w, pc, 4, BUILD)
    x86("49 81 fd 00 00 10 00")         # other requests still limited to 1 MiB
    pc = branch(o, w, pc, 7, SPACE)
'''

# The ordinary assembler uses [0,39) MiB. Only its mutually exclusive
# rebuild path uses the following layout, with all offsets in MiB.
# [0,4) inputs, [4,5) link length and ordinal, [5,6) canonical text,
# [6,7) normalizer scratch, [8,10) pack input header and machine code,
# [10,13) emitter work, [13,15) object, [15,16) pack work,
# [16,24) HIALNK01, [24,28) new ELF, [28,44) linker work.
BUILD_CODE = r'''
    pc = branch(o, w, pc, 16, READY)
    label(w, BUILD, pc)
    x86("49 8d 5c 24 08")                # rbx cursor
    x86("4f 8d 34 2c")                   # r14 one past end
    pc = address(o, pc, 7, 16)
    x86("48 b8")
    pc = emit(o, pc, 8, LINK_MAGIC)
    x86("48 ab")
    pc = immediate(o, pc, 0, 14)         # start + 13 objects
    x86("48 ab")
    pc = immediate(o, pc, 0, 9)
    x86("48 ab 31 c0 48 ab")             # entry length and zero arguments
    x86("48 b8")
    pc = emit(o, pc, 8, ENTRY_WORD)
    x86("48 ab c6 07 65")                # hia_prob + e
    pc = address(o, pc, 1, 4)
    pc = immediate(o, pc, 0, 41)
    x86("48 89 01 31 c0")
    x86("48 89 41 08")                   # mode zero builds entry object
    pc = immediate(o, pc, 13, 16)
    pc = branch(o, w, pc, 16, PACKAGE)

    label(w, NEXT_SOURCE, pc)
    x86("4c 89 f0 48 29 d8")             # remaining input
    x86("48 83 f8 08")
    pc = branch(o, w, pc, 2, BAD)
    x86("4c 8b 2b 48 83 c3 08")          # r13 length
    x86("48 83 e8 08 4c 39 e8")
    pc = branch(o, w, pc, 2, BAD)
    x86("49 81 fd 00 00 10 00")
    pc = branch(o, w, pc, 7, SPACE)
    x86("4d 85 ed")
    pc = branch(o, w, pc, 4, BAD)
    x86("49 89 df 4c 01 eb")             # r15 start, rbx next
    pc = transform(o, w, pc, 3, 5, 6, 1)
    # Generate one raw module at 8 MiB + 16. The 16-byte space preceding it
    # belongs to the pack request, and the raw bytes are never executed.
    x86("4c 89 ff 4c 89 ee")
    pc = address(o, pc, 2, 8)
    x86("48 83 c2 10")
    pc = immediate(o, pc, 1, MIB)
    pc = address(o, pc, 8, 10)
    pc = immediate(o, pc, 9, 3 * MIB)
    pc = invoke(o, w, pc, 4)
    pc = validate(o, w, pc)
    x86("44 8d 68 10")                   # r13d = 16 + raw length

    label(w, PACKAGE, pc)
    pc = address(o, pc, 15, 8)
    x86("48 b8")
    pc = emit(o, pc, 8, REQUEST)
    x86("49 89 07")
    pc = address(o, pc, 1, 4)
    x86("48 8b 41 08 49 89 47 08")
    pc = call_buffer(o, w, pc, 13, 13, 15, 2, 1)
    pc = validate(o, w, pc)
    x86("89 c0")                        # zero extend object length
    pc = address(o, pc, 2, 4)
    x86("48 8b 0a")                     # rcx = link bytes used
    x86("48 8d 7c 01 08")               # rdi = rcx + rax + 8
    x86("48 81 ff 00 00 80 00")
    pc = branch(o, w, pc, 7, SPACE)
    x86("48 89 3a")
    pc = address(o, pc, 7, 16)
    x86("48 01 cf 48 ab 48 89 c1")      # length field, rcx = length
    pc = address(o, pc, 6, 13)
    x86("fc f3 a4")                     # append full object
    x86("48 ff 42 08 48 83 7a 08")
    x86("0e")                           # continue until mode 13 was appended
    pc = branch(o, w, pc, 2, NEXT_SOURCE)
    x86("4c 39 f3")
    pc = branch(o, w, pc, 5, BAD)
    x86("4c 8b 2a")
    pc = address(o, pc, 15, 16)
    pc = call_buffer(o, w, pc, 14, 24, 28, 4, 16)
    x86("83 f8 fe")
    pc = branch(o, w, pc, 4, SPACE)
    x86("3d 00 00 40 00")
    pc = branch(o, w, pc, 7, BAD)
    x86("3d 00 10 00 00")
    pc = branch(o, w, pc, 2, BAD)
    pc = address(o, pc, 15, 24)
    x86("41 81 3f 7f 45 4c 46")
    pc = branch(o, w, pc, 5, BAD)
    x86("41 81 7f 10 02 00 3e 00")
    pc = branch(o, w, pc, 5, BAD)
    x86("41 89 c6")
'''


def generate(root, base, records, nominal):
    path = nominal / 'pack_author.py'
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != 'e2a84b84a8e7eee73f5f720f72d0f3fab60a23492f9035d7b9073b10d4179d31':
        raise ValueError("unexpected packer source")
    source = raw.decode().replace("    package = dict(__name__='pack_complete_nominal')",
                                  "    return text")
    ns = dict(__name__='assembled_packer')
    exec(compile(source, str(path), 'exec'), ns)
    text = ns['generate'](root, base, records)
    for old, new in [
        ('key > 24 or', 'key > 26 or'),
        ('mode > 11:', 'mode > 13:'),
        ('count = 13', 'count = 15'),
        ('sym(o, symbols, 12, TASKS, 0, 0)',
         'sym(o, symbols, 12, TASKS, 0, 0)\n        sym(o, symbols, 13, PACKER, 0, 0)\n'
         '        sym(o, symbols, 14, LINKER, 0, 0)'),
        ('sym(o, symbols, 1, TASKS, 1, end - start)',
         'sym(o, symbols, 1, TASKS, 1, end - start)\n        if mode == 12:\n'
         '            sym(o, symbols, 1, PACKER, 1, end - start)\n        if mode == 13:\n'
         '            sym(o, symbols, 1, LINKER, 1, end - start)'),
        ('load_word(w, 0) != 14:', 'load_word(w, 0) != 18:'),
        ("TASKS='hia_tasks',", "TASKS='hia_tasks', PACKER='hia_pack', LINKER='hia_link',"),
        ('HIAXKL04', 'HIAXKL05'),
        ('39 MiB','44 MiB'), ('39 * MIB', '44 * MIB'),
        ('2, MIB + 1)', '2, 4 * MIB + 1)'),
        ('    x86("49 81 fd 00 00 10 00")', '    x86("49 81 fd 00 00 40 00")'),
        ('EXPORTED=16,', """EXPORTED=16, BUILD=24, NEXT_SOURCE=25, PACKAGE=26,
                  BUNDLE=int.from_bytes(b'HIABLD01', 'little'),
                  ENTRY_WORD=int.from_bytes(b'hia_prob', 'little'),
                  LINK_MAGIC=int.from_bytes(b'HIALNK01', 'little'),"""),
        ('    label(w, PROCESS, pc)', '    label(w, PROCESS, pc)'+DETECT),
        ('    label(w, READY, pc)', BUILD_CODE+'    label(w, READY, pc)')]:
        if text.count(old) != 1:
            raise ValueError(old)
        text = text.replace(old, new)
    code = dict(__name__='single_rebuild')
    exec(compile(text, str(base / 'author.py'), 'exec'), code)
    return code['generate'](root).replace(b' selfhost_exec\n', b' rebuild_packer\n', 1)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'base', 'records', 'nominal'):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    sys.stdout.buffer.write(generate(*(p.resolve(strict=True) for p in vars(args).values())))
