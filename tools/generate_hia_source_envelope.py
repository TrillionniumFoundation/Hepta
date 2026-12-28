"""Author the standalone HIA command that forms the six current source-bundle shapes."""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_source_build import BUNDLE_MAGIC, POLICY
from tools.generate_hia_source_build_bootstrap import words

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/source_envelope.hepta'
GROUPS = (
    ('C', ('cli-control', 'cli-format')),
    ('E', ('machine_encoding',)),
    ('I', ('release-policy', 'release-packer', 'release-sha256')),
    ('H', ('frame', 'release')),
    ('P', ('cli',)),
    ('S', ('policy', 'sha256', 'selection', 'packer')),
)


def group(tag, labels):
    n = len(labels)
    names = [(label + '.hepta').encode() for label in labels]
    text = f'''
def envelope{tag}(s:readbuf, o:mutbuf) -> u32:
    pos = 1
'''
    for i in range(n):
        text += f'''    if length(s) - pos < 8:
        return 4294967295
    n{i} = uint(s, pos, 8)
    p{i} = pos + 8
    if n{i} == 0 or n{i} > length(s) - p{i}:
        return 4294967295
    pos = p{i} + n{i}
'''
    overhead = 24 + sum(24 + len(name) for name in names)
    text += f'''    if pos != length(s):
        return 4294967295
    if {overhead} + length(s) - {1 + n * 8} > length(o):
        return 4294967294
    write(o, 0, {BUNDLE_MAGIC}, 8)
    write(o, 8, {n}, 8)
    write(o, 16, 0, 8)
    pos = 24
'''
    for i, name in enumerate(names):
        text += f'''    write(o, pos, {len(name)}, 8)
    write(o, pos + 8, 256, 8)
    write(o, pos + 16, n{i}, 8)
'''
        for offset, word, size in words(name):
            text += f'    write(o, pos + {24 + offset}, {word}, {size})\n'
        text += f'''    pos = pos + {24 + len(name)}
    copy_bytes(s, o, p{i}, pos, n{i})
    pos = pos + n{i}
'''
    return text + '    return pos\n'


def source():
    text = '''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576:
        return 4294967295
    tag = byte(s, 0)
    if tag == 76:
        if length(s) + 7 > length(o):
            return 4294967294
        write(o, 0, length(s) - 1, 8)
        copy_bytes(s, o, 1, 8, length(s) - 1)
        return length(s) + 7
'''
    for tag, _ in GROUPS:
        text += f'''    if tag == {ord(tag)}:
        return envelope{tag}(s, o)
'''
    text += '    return 4294967295\n'
    for tag, labels in GROUPS:
        text += group(tag, labels)
    return text + POLICY[POLICY.index('\ndef copy_bytes('):]


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
