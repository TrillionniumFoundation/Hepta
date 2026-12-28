"""Author the HIA framing helper for a source builder without a prior builder."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_source_build import BUNDLE_MAGIC, PACK_MAGIC, POLICY, ROLE_NAMES

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/source_build_bootstrap.hepta'


def words(raw):
    for at in range(0, len(raw), 8):
        data = raw[at:at + 8]
        yield at, int.from_bytes(data, 'little'), len(data)


def header(index):
    version = 9 if index == 1 else 8
    return f'hia-asm.v1 hepta.hia.program.v{version} {ROLE_NAMES[index][:-6]}\n'.encode()


def source():
    # L makes one length-prefixed record. S builds a three-role source bundle.
    # F builds the packer's three-image frame. C and P change only the module name.
    text = '''def boot(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576:
        return 4294967295
    command = byte(s, 0)
    if command == 76:
        if length(s) + 7 > length(o):
            return 4294967294
        write(o, 0, length(s) - 1, 8)
        copy_bytes(s, o, 1, 8, length(s) - 1)
        return length(s) + 7
'''
    for tag, i in (('C', 1), ('P', 2)):
        start = len(header(i)) + 1
        new = header(i).split(b' ', 2)[0] + b' ' + header(i).split(b' ', 2)[1] + b' selfhost_exec\n'
        text += f'''    if command == {ord(tag)}:
        if header{i}(s, 1, length(s) - 1) == 0:
            return 4294967295
        size = length(s) - {start} + {len(new)}
        if size > length(o):
            return 4294967294
'''
        for at, word, n in words(new):
            text += f'        write(o, {at}, {word}, {n})\n'
        text += f'''        copy_bytes(s, o, {start}, {len(new)}, length(s) - {start})
        return size
'''
    text += '''    if command != 83 and command != 70:
        return 4294967295
    pos = 1
'''
    for i in range(3):
        text += f'''    if length(s) - pos < 8:
        return 4294967295
    n{i} = uint(s, pos, 8)
    p{i} = pos + 8
    if n{i} == 0 or n{i} > length(s) - p{i}:
        return 4294967295
    pos = p{i} + n{i}
'''
    overhead = 24 + sum(24 + len(name) for name in ROLE_NAMES)
    text += f'''    if pos != length(s):
        return 4294967295
    if command == 70:
        if 32 + n0 + n1 + n2 > length(o):
            return 4294967294
        write(o, 0, {PACK_MAGIC}, 8)
        write(o, 8, n0, 8)
        write(o, 16, n1, 8)
        write(o, 24, n2, 8)
        copy_bytes(s, o, p0, 32, n0)
        copy_bytes(s, o, p1, 32 + n0, n1)
        copy_bytes(s, o, p2, 32 + n0 + n1, n2)
        return 32 + n0 + n1 + n2
    if header0(s, p0, n0) == 0 or header1(s, p1, n1) == 0 or header2(s, p2, n2) == 0:
        return 4294967295
    if {overhead} + n0 + n1 + n2 > length(o):
        return 4294967294
    write(o, 0, {BUNDLE_MAGIC}, 8)
    write(o, 8, 3, 8)
    write(o, 16, 0, 8)
    pos = 24
'''
    for i, name in enumerate(ROLE_NAMES):
        text += f'''    write(o, pos, {len(name)}, 8)
    write(o, pos + 8, 256, 8)
    write(o, pos + 16, n{i}, 8)
'''
        for at, word, n in words(name.encode()):
            text += f'    write(o, pos + {24 + at}, {word}, {n})\n'
        text += f'''    pos = pos + {24 + len(name)}
    copy_bytes(s, o, p{i}, pos, n{i})
    pos = pos + n{i}
'''
    text += '    return pos\n'
    for i in range(3):
        text += f'''
def header{i}(s:readbuf, at:u64, size:u64) -> u64:
    if size <= {len(header(i))}:
        return 0
'''
        for at, word, n in words(header(i)):
            text += f'''    if uint(s, at + {at}, {n}) != {word}:
        return 0
'''
        text += '    return 1\n'
    return text + POLICY[POLICY.index('\ndef copy_bytes('):]


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
