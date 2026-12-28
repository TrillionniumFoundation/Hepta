"""Author closed packer profiles and source-bound single-image CLI frames."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_source_build import POLICY
from tools.generate_hia_source_build_bootstrap import words

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/filter_build.hepta'
AFTER = b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n'
# Separate roles even when the frame magic or the installed command name is shared.
ROLES = {
    'S': ('native_filter_packer', b'HIAFLT01', 99985),
    'L': ('native_filter_packer', b'HIAFLT01', 149476),
    'J': ('agent_snapshot_json_packer', b'HIAJSN01', 154170),
    'A': ('core_admission_cli_packer', b'HIACV001', 516444),
    'F': ('core_workspace_facts_packer', b'HIAWJS01', 239307),
    'W': ('core_workspace_json_packer', b'HIAWJS01', 358526),
}


def profile(tag, module):
    header = f'hia-asm.v1 hepta.hia.program.v8 {module}\n'.encode()
    text = f'''
def profile{tag}(s:readbuf, o:mutbuf) -> u32:
    if length(s) <= {len(header) + 2}:
        return 4294967295
'''
    for at, word, n in words(header):
        text += f'''    if uint(s, {2 + at}, {n}) != {word}:
        return 4294967295
'''
    text += f'''    return rename(s, o, {len(header) + 2})
'''
    return text


def source(roles=ROLES):
    text = '''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576:
        return 4294967295
    op = byte(s, 0)
    tag = byte(s, 1)
'''
    headers = {}
    for tag, (module, magic, expected) in roles.items():
        owner = headers.setdefault(module, tag)
        text += f'''    if tag == {ord(tag)}:
        if op == 80:
            return profile{owner}(s, o)
        if op == 70:
            return frame(s, o, {int.from_bytes(magic, "little")}, {expected})
        return 4294967295
'''
    text += '    return 4294967295\n'
    for module, tag in headers.items():
        text += profile(tag, module)
    text += f'''
def rename(s:readbuf, o:mutbuf, start:u64) -> u32:
    size = length(s) - start
    if size + {len(AFTER)} > length(o):
        return 4294967294
'''
    for at, word, n in words(AFTER):
        text += f'    write(o, {at}, {word}, {n})\n'
    text += f'''    copy_bytes(s, o, start, {len(AFTER)}, size)
    return size + {len(AFTER)}

def frame(s:readbuf, o:mutbuf, magic:u64, expected:u64) -> u32:
    if length(s) != 10 + expected:
        return 4294967295
    if uint(s, 2, 8) != expected:
        return 4294967295
    if expected + 16 > length(o) or expected + 16 > 1048576:
        return 4294967294
    write(o, 0, magic, 8)
    write(o, 8, expected, 8)
    copy_bytes(s, o, 10, 16, expected)
    return expected + 16
'''
    return text + POLICY[POLICY.index('\ndef copy_bytes('):]


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
