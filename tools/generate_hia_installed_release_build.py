"""Author the sealed ledger source envelope and runtime manifest command."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_runtime_manifest import source as runtime_source
from tools.generate_hia_source_build import BUNDLE_MAGIC
from tools.generate_hia_source_build_bootstrap import words

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/installed_release_build.hepta'
HEADER = b'hia-asm.v1 hepta.hia.program.v8 installed_release_ledger\n'
NAME = b'installed_release_ledger.hepta'
PIECES = (
    b'{\n  "compiler_sha256": "',
    b'",\n  "image_bytes": ',
    b',\n  "image_path": "installed-release-ledger.image.bin",\n  "image_sha256": "',
    b'",\n  "schema": "hepta.hia.installed-release-ledger-native.v1",\n  "source_sha256": "',
    b'"\n}\n',
)


def source():
    text = f'''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576:
        return 4294967295
    if byte(s, 0) == 87:
        return envelope(s, o)
    if byte(s, 0) == 77:
        return manifest(s, o)
    return 4294967295

def envelope(s:readbuf, o:mutbuf) -> u32:
    if length(s) <= {len(HEADER) + 1}:
        return 4294967295
'''
    for at, word, width in words(HEADER):
        text += f'''    if read(s, {1 + at}, {width}) != {word}:
        return 4294967295
'''
    text += f'''    n = length(s) - 1
    if length(o) < n + {48 + len(NAME)}:
        return 4294967294
    write(o, 0, {BUNDLE_MAGIC}, 8)
    write(o, 8, 1, 8)
    write(o, 16, 0, 8)
    write(o, 24, {len(NAME)}, 8)
    write(o, 32, 256, 8)
    write(o, 40, n, 8)
'''
    for at, word, width in words(NAME):
        text += f'    write(o, {48 + at}, {word}, {width})\n'
    text += f'''    i = 0
    while i < n:
        store(o, {48 + len(NAME)} + i, byte(s, 1 + i))
        i = i + 1
    return {48 + len(NAME)} + n

def read(s:readbuf, at:u64, width:u64) -> u64:
    i = 0
    result = 0
    while i < width:
        result = result | (byte(s, at + i) << (i * 8))
        i = i + 1
    return result

def manifest(s:readbuf, o:mutbuf) -> u32:
    if length(s) <= 97:
        return 4294967295
    n = length(s) - 97
    digits = 1
'''
    for places in range(1, 7):
        text += f'''    if n >= {10 ** places}:
        digits = {places + 1}
'''
    text += f'''    if length(o) < {sum(map(len, PIECES)) + 192} + digits:
        return 4294967294
    pos = 0
'''
    for index, piece in enumerate(PIECES):
        for at, word, width in words(piece):
            text += f'    write(o, pos + {at}, {word}, {width})\n'
        text += f'    pos = pos + {len(piece)}\n'
        if index == 1:
            for places in range(6, -1, -1):
                text += f'''    if digits > {places}:
        digit_value = 0
        while n >= {10 ** places}:
            n = n - {10 ** places}
            digit_value = digit_value + 1
        store(o, pos, 48 + digit_value)
        pos = pos + 1
'''
        elif index < 4:
            where = {0: 1, 2: 33, 3: 65}[index]
            text += f'    digest_hex(s, o, {where}, pos)\n    pos = pos + 64\n'
    common = runtime_source()
    return text + '    return pos\n' + common[common.index('\ndef digest_hex('):]


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
