"""Author the candidate-indexed HIA compilation envelope and runtime JSON command."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.build_hia_json_preflight import CANDIDATES, CANDIDATE_ROLES, protocol_version
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_runtime_manifest import source as runtime_source
from tools.generate_hia_source_build import BUNDLE_MAGIC
from tools.generate_hia_source_build_bootstrap import words

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/candidate_build.hepta'
PREFIX = b'hia-asm.v1 hepta.hia.program.v8 '
PIECES = (b'{\n  "compiler_sha256": "', b'",\n  "image_path": "', b'.image.bin",\n  "image_sha256": "',
          b'",\n  "schema": "hepta.hia.', b'-native.v', b'",\n  "source_sha256": "', b'"\n}\n')


def literals(name, offset, raw, indent=4):
    return ''.join(' ' * indent + f'write({name}, {offset} + {at}, {word}, {width})\n'
                   for at, word, width in words(raw))


def roles():
    # Fixed workspace offsets hold the module, protocol and their lengths.
    text = '\ndef select_role(role:u64, w:mutbuf) -> u64:\n'
    # Keep each table function below the existing per-function SSA bound.
    for key, tag in sorted(CANDIDATE_ROLES.items(), key=lambda item: item[1]):
        name, protocol = CANDIDATES[key]
        if not 0 < len(name) <= 40 or not 0 < len(protocol) <= 40 or tag > 255:
            raise ValueError('candidate exceeds the HIA role table bounds')
        if tag > 1 and (tag - 1) % 18 == 0:
            text += f'    return role{tag}(role, w)\n\ndef role{tag}(role:u64, w:mutbuf) -> u64:\n'
        text += f'    if role == {tag}:\n'
        text += literals('w', 0, name.encode(), 8)
        text += literals('w', 40, protocol.encode(), 8)
        text += f'''        store(w, 80, {len(name)})
        store(w, 81, {len(protocol)})
        store(w, 82, {ord(protocol_version(key))})
        store(w, 83, {int(key in ('scalar-module-object', 'scalar-helper-module-object'))})
        store(w, 84, {57 if key == 'assembly-core' else 56})
        return 1
'''
    return text + '    return 0\n'


def source():
    text = '''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576:
        return 4294967295
    if length(w) < 85:
        return 4294967294
    if select_role(byte(s, 1), w) == 0:
        return 4294967295
    if byte(s, 0) == 87:
        return envelope(s, o, w)
    if byte(s, 0) == 77:
        return manifest(s, o, w)
    return 4294967295
'''
    text += roles()
    text += f'''
def envelope(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    name = byte(w, 80)
    module = name
    if byte(w, 83) == 1:
        module = 8
    if length(s) <= {3 + len(PREFIX)} + module:
        return 4294967295
'''
    for at, word, width in words(PREFIX[:-2]):
        text += f'''    if read(s, {at + 2}, {width}) != {word}:
        return 4294967295
'''
    pos = 2 + len(PREFIX)
    text += f'''    if byte(s, {pos - 2}) != byte(w, 84) or byte(s, {pos - 1}) != 32:
        return 4294967295
    if byte(s, {pos} + module) != 10:
        return 4294967295
    if byte(w, 83) == 1:
        if read(s, {pos}, 8) != {int.from_bytes(b"selfhost", "little")}:
            return 4294967295
    else:
        i = 0
        while i < name:
            if byte(s, {pos} + i) != byte(w, i):
                return 4294967295
            i = i + 1
    n = length(s) - 2
    total = 54 + name + n
    if total > length(o) or total > 1048576:
        return 4294967294
    write(o, 0, {BUNDLE_MAGIC}, 8)
    write(o, 8, 1, 8)
    write(o, 16, 0, 8)
    write(o, 24, name + 6, 8)
    write(o, 32, 256, 8)
    write(o, 40, n, 8)
    emit(w, o, 0, 48, name)
'''
    text += literals('o', '48 + name', b'.hepta')
    text += '''    j = 0
    while j < n:
        store(o, 54 + name + j, byte(s, 2 + j))
        j = j + 1
    return total

def read(s:readbuf, at:u64, n:u64) -> u64:
    i = 0
    value = 0
    while i < n:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def emit(w:mutbuf, o:mutbuf, at:u64, pos:u64, n:u64) -> u64:
    i = 0
    while i < n:
        store(o, pos + i, byte(w, at + i))
        i = i + 1
    return 0

def manifest(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 98:
        return 4294967295
    n = byte(w, 81)
'''
    text += f'''    if length(o) < {sum(map(len, PIECES)) + 193} + n * 2:
        return 4294967294
    pos = 0
'''
    for i, piece in enumerate(PIECES):
        text += literals('o', 'pos', piece)
        text += f'    pos = pos + {len(piece)}\n'
        if i in (0, 2, 5):
            text += f'    digest_hex(s, o, {(2, 0, 34, 0, 0, 66)[i]}, pos)\n    pos = pos + 64\n'
        if i in (1, 3):
            text += '    emit(w, o, 40, pos, n)\n    pos = pos + n\n'
        if i == 4:
            text += '    store(o, pos, byte(w, 82))\n    pos = pos + 1\n'
    common = runtime_source()
    return text + '    return pos\n' + common[common.index('\ndef digest_hex('):]


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
