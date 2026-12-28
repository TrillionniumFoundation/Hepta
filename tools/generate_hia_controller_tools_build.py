"""Author the HIA programs that frame all three Controller install tools."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_release_install import MAGIC
from tools.generate_hia_source_build import POLICY
from tools.generate_hia_source_build_bootstrap import words
from tools.generate_hia_subprocess import PACKER_MAGIC

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/controller_tools_build.hepta'
HEAD = b'hia-asm.v1 hepta.hia.program.v8 '
AFTER = HEAD + b'selfhost_exec\n'
ROLES = {
    'S': ('subprocess_packer', PACKER_MAGIC, (182822,)),
    'I': ('release_install_packer', MAGIC, (113952, 33059)),
    'D': ('release_directory_packer', MAGIC, (76364, 33059)),
}


BEFORE = HEAD + b'native_observer_packer\n'


def source():
    text = '''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 3 or length(s) > 1048576:
        return 4294967295
    if byte(s, 0) == 80:
        return profile(s, o)
'''
    for tag in ROLES:
        text += f'''    if byte(s, 0) == 70 and byte(s, 1) == {ord(tag)}:
            return frame_{tag}(s, o)
'''
    text += f'''    return 4294967295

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
'''
    for tag, (_, magic, extents) in ROLES.items():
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
