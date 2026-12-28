"""Author the three HIA transaction frames using exact reviewed image lengths."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_source_build import POLICY

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/agent_transaction_build.hepta'
ROLES = {
    'B': (b'HIA3PK01', (311772, 146474, 198044)),
    'S': (b'HIAWPK01', (311772,)),
    'I': (b'HIALPK01', (145430,)),
}


def source():
    text = '''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 3 or length(s) > 1048576:
        return 4294967295
'''
    for tag in ROLES:
        text += f'''    if byte(s, 0) == 70 and byte(s, 1) == {ord(tag)}:
            return frame_{tag}(s, o)
'''
    text += '    return 4294967295\n'
    for tag, (raw, extents) in ROLES.items():
        magic = int.from_bytes(raw, 'little')
        size = 8 * len(extents) + sum(extents)
        text += f'''
def frame_{tag}(s:readbuf, o:mutbuf) -> u32:
    if length(s) != {2 + size}:
        return 4294967295
'''
        cursor = 2
        for length in extents:
            text += f'''    if uint(s, {cursor}, 8) != {length}:
        return 4294967295
'''
            cursor += 8 + length
        text += f'''    if length(o) < {8 + size}:
        return 4294967294
'''
        for i, value in enumerate((magic, *extents)):
            text += f'    write(o, {i * 8}, {value}, 8)\n'
        cursor, target = 2, 8 + 8 * len(extents)
        for length in extents:
            text += f'    copy_bytes(s, o, {cursor + 8}, {target}, {length})\n'
            cursor += length + 8
            target += length
        text += f'    return {target}\n'
    return text + POLICY[POLICY.index('\ndef copy_bytes('):]


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
