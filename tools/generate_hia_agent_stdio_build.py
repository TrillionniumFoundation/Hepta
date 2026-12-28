"""Author the exact four-image Agent HIAAGNT2 bundle and its packer profile."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_agent_stdio import MAGIC
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_source_build import POLICY
from tools.generate_hia_source_build_bootstrap import words

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/agent_stdio_build.hepta'
BEFORE = b'hia-asm.v1 hepta.hia.program.v8 agent_stdio_packer\n'
AFTER = b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n'
EXTENTS = (39489, 225392, 136038, 628108)


def source():
    text = f'''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576:
        return 4294967295
    if byte(s, 0) == 80:
        return profile(s, o)
    if byte(s, 0) == 70:
        return frame(s, o)
    return 4294967295

def profile(s:readbuf, o:mutbuf) -> u32:
    if length(s) <= {1 + len(BEFORE)}:
        return 4294967295
'''
    for at, value, width in words(BEFORE):
        text += f'''    if uint(s, {1 + at}, {width}) != {value}:
        return 4294967295
'''
    text += f'''    n = length(s) - {1 + len(BEFORE)}
    if n + {len(AFTER)} > length(o):
        return 4294967294
'''
    for at, value, width in words(AFTER):
        text += f'    write(o, {at}, {value}, {width})\n'
    text += f'''    copy_bytes(s, o, {1 + len(BEFORE)}, {len(AFTER)}, n)
    return n + {len(AFTER)}

def frame(s:readbuf, o:mutbuf) -> u32:
    if length(s) != {34 + sum(EXTENTS)} or byte(s, 1) > 2:
        return 4294967295
'''
    cursor = 2
    for size in EXTENTS:
        text += f'''    if uint(s, {cursor}, 8) != {size}:
        return 4294967295
'''
        cursor += size + 8
    text += f'''    if length(o) < {48 + sum(EXTENTS)}:
        return 4294967294
'''
    for i, value in enumerate((MAGIC, *EXTENTS)):
        text += f'    write(o, {i*8}, {value}, 8)\n'
    text += '    write(o, 40, byte(s, 1), 8)\n'
    cursor, target = 2, 48
    for size in EXTENTS:
        text += f'    copy_bytes(s, o, {cursor + 8}, {target}, {size})\n'
        cursor += size + 8
        target += size
    return text + f'    return {target}\n' + POLICY[POLICY.index('\ndef copy_bytes('):]


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
