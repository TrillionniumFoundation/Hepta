"""HIA command for continuation headers and source-bound transport manifests."""
import json
from pathlib import Path
import struct

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_agent_contract import CONTINUATION_BUILD_FILES
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_candidate_build import literals
from tools.generate_hia_runtime_manifest import source as runtime_source

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'examples/hia_bootstrap/continuation_build.hepta'
FAMILIES = ('execution-observation', 'core-lowering', 'core-emitter', 'byte-wrapper', 'machine-object')
RUNTIME = ('hepta/hia_native_continuation.py', 'hepta/hia_native_continuation_selection.py',
           'hepta/hia_native_continuation_inprocess.py', 'hepta/hia_native_helpers.py',
           'hepta/hia_core_lowering_native.py')


def header(index, kind):
    path = ROOT / ('docs/HIA_' + kind.replace('-', '_').upper() + '_ABI.json')
    abi = json.loads(path.read_bytes())
    modes = sorted(abi['modes'].values(), key=lambda mode: mode['number'])
    count = len(abi['units'])
    table = b''.join(struct.pack('<QQ', mode['number'], mode['arity']) for mode in modes)
    constants = struct.pack('<6Q', count, abi['workspace_bytes'], abi['output_bytes'], abi['pool_bytes'],
                            abi['literal_count'], len(modes))
    size = 72 + count * 8 + len(table)
    text = f'''
def command{index}(s:readbuf, o:mutbuf) -> u32:
    if length(s) != {1 + 8*(count + 2)}:
        return 4294967295
    i = 1
    while i < length(s):
        width = read_word(s, i)
        if width == 0 or width > 1048576:
            return 4294967295
        i = i + 8
    if length(o) < {size}:
        return 4294967294
    write(o, 0, {int.from_bytes(b'HIACTPK1', 'little')}, 8)
    write(o, 8, read_word(s, 1), 8)
'''
    text += literals('o', 16, constants)
    text += '''    j = 9
    while j < length(s):
        write(o, j + 55, read_word(s, j), 8)
        j = j + 8
'''
    text += literals('o', 72 + count * 8, table)
    return text + f'    return {size}\n'


def manifest(index, kind, process):
    # Only constant field names and string separators are encoded at authoring time.
    template = {'schema': 'hepta.hia.native-continuation' + ('' if process else '-inprocess') + '.v1',
                'compiler_sha256': '~', 'kind': kind, 'policy_bundle': 'policy/manifest.json',
                'policy_bundle_sha256': '~', 'image_sha256': '~',
                'image_path': 'continuation.native' if process else 'continuation.image.bin',
                'resource_sha256': dict.fromkeys(CONTINUATION_BUILD_FILES, '~'),
                'runtime_sha256': dict.fromkeys(RUNTIME, '~')}
    parts = (json.dumps(template, sort_keys=True, indent=2) + '\n').encode().split(b'~')
    if len(parts) != 13:
        raise ValueError('continuation digest inventory changed')
    size = sum(map(len, parts)) + 12*64
    text = f'''
def command{index}(s:readbuf, o:mutbuf) -> u32:
    if length(s) != 385:
        return 4294967295
    if length(o) < {size}:
        return 4294967294
'''
    at = 0
    for i, part in enumerate(parts):
        if i:
            text += f'    digest_hex(s, o, {1 + 32*(i-1)}, {at})\n'
            at += 64
        text += literals('o', at, part)
        at += len(part)
    return text + f'    return {size}\n'


def source():
    programs = [header(i, k) for i, k in enumerate(FAMILIES, 1)]
    programs += [manifest(i, k, False) for i, k in enumerate(FAMILIES, 6)]
    programs.append(manifest(11, FAMILIES[0], True))
    text = '''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) == 0:
        return 4294967295
    tag = byte(s, 0)
'''
    for i in range(1, len(programs) + 1):
        text += f'    if tag == {i}:\n        return command{i}(s, o)\n'
    text += '    return 4294967295\n' + ''.join(programs)
    text += '''
def read_word(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (8 * i))
        i = i + 1
    return value
'''
    helpers = runtime_source()
    return text + helpers[helpers.index('\ndef digest_hex('):]


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
