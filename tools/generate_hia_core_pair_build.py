"""Author the checked two-image Core transport and its four runtime manifests."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_candidate_build import literals
from tools.generate_hia_core_patch_cli import MAGIC as PATCH
from tools.generate_hia_core_patch_result_cli import MAGIC as RESULT
from tools.generate_hia_core_workspace_cli import MAGIC as WORKSPACE
from tools.generate_hia_filter_build import source as filter_source
from tools.generate_hia_runtime_manifest import source as runtime_source
from tools.generate_hia_source_build import POLICY

DIRECTORY = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap'
FRAMER = DIRECTORY / 'core_pair_build.hepta'
BRIDGE = DIRECTORY / 'core_pair_bridge.hepta'
EXTENTS = {'P': (PATCH, 328366, 516444), 'R': (RESULT, 328366, 516444),
           'W': (WORKSPACE, 465926, 628108, 1)}
MANIFESTS = {'p': ('core-patch-patch', 'core-patch'),
             'a': ('core-patch-admission', 'core-admission'),
             'r': ('core-patch-result-patch', 'core-patch'),
             'b': ('core-patch-result-admission', 'core-admission')}
# Each flat program is wrapped by the existing native HIA filter transport.
ROLES = {tag: ('native_filter_packer', b'HIAFLT01', n)
         for tag, n in (('F', 34390), ('P', 21779), ('R', 22143), ('W', 16844))}


def source():
    text = '''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) == 0:
        return 4294967295
    tag = byte(s, 0)
'''
    for tag in EXTENTS:
        text += f'''    if tag == {ord(tag)}:
        return frame{tag}(s, o)
'''
    for tag in MANIFESTS:
        text += f'''    if tag == {ord(tag)}:
        return manifest{tag}(s, o)
'''
    text += '    return 4294967295\n'
    for tag, header in EXTENTS.items():
        left, right = header[1:3]
        start = 8 * len(header)
        text += f'''
def frame{tag}(s:readbuf, o:mutbuf) -> u32:
    if length(s) != {17 + left + right}:
        return 4294967295
    if uint(s, 1, 8) != {left} or uint(s, {9 + left}, 8) != {right}:
        return 4294967295
    if length(o) < {start + left + right}:
        return 4294967294
'''
        for i, value in enumerate(header):
            text += f'    write(o, {8*i}, {value}, 8)\n'
        text += f'''    copy_bytes(s, o, 9, {start}, {left})
    copy_bytes(s, o, {17 + left}, {start + left}, {right})
    return {start + left + right}
'''
    for tag, (name, schema) in MANIFESTS.items():
        parts = (b'{\n  "compiler_sha256": "',
                 f'",\n  "image_path": "{name}.image.bin",\n  "image_sha256": "'.encode(),
                 f'",\n  "schema": "hepta.hia.{schema}-native.v1",\n  "source_sha256": "'.encode(),
                 b'"\n}\n')
        text += f'''
def manifest{tag}(s:readbuf, o:mutbuf) -> u32:
    if length(s) != 97:
        return 4294967295
    if length(o) < {sum(map(len, parts)) + 192}:
        return 4294967294
'''
        pos = 0
        for i, part in enumerate(parts):
            if i:
                text += f'    digest_hex(s, o, {1 + 32*(i-1)}, {pos})\n'
                pos += 64
            text += literals('o', pos, part)
            pos += len(part)
        text += f'    return {pos}\n'
    runtime = runtime_source()
    text += runtime[runtime.index('\ndef digest_hex('):runtime.index('\ndef write(')]
    return text + POLICY[POLICY.index('\ndef copy_bytes('):]


def generate():
    return (render_assembly(document(source(), 'core_pair_build')).encode(),
            render_assembly(document(filter_source(ROLES), 'selfhost_exec')).encode())


if __name__ == '__main__':
    framer, bridge = generate()
    FRAMER.write_bytes(framer)
    BRIDGE.write_bytes(bridge)
