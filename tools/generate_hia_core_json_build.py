"""Author the Core JSON CLI packer profile, frame and classic ELF selection command."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_core_json_cli import MAGIC
from tools.generate_hia_runtime_manifest import source as runtime_source
from tools.generate_hia_source_build import POLICY
from tools.generate_hia_source_build_bootstrap import words

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/core_json_build.hepta'
BEFORE = b'hia-asm.v1 hepta.hia.program.v8 core_json_cli_packer\n'
AFTER = b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n'
PIECES = (
    b'{\n  "cold_report_sha256": "',
    b'",\n  "compiler_sha256": "',
    b'",\n  "executable_bytes": ',
    b',\n  "executable_path": "hia-core-json",\n  "executable_sha256": "',
    b'",\n  "frontend_sha256": "',
    b'",\n  "output_profile": "elf",\n  "packer_sha256": "',
    b'",\n  "profile": "hepta.hia.program.selfhost-elf-linux-x86_64.v1",\n'
    b'  "schema": "hepta.hia.program-selfhost-compiler.v1",\n  "source_sha256": {\n'
    b'    "docs/HIA_SELFHOST_CORE_SUPPORT.json": "',
    b'",\n    "examples/hia_bootstrap/core_json_cli_packer.hepta": "',
    b'",\n    "examples/hia_bootstrap/core_json_frontend.hepta": "',
    b'",\n    "examples/hia_bootstrap/selfhost.hepta": "',
    b'"\n  },\n  "target": "x86_64-unknown-linux-gnu"\n}\n',
)


def source():
    text = f'''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576:
        return 4294967295
    if byte(s, 0) == 80:
        return profile(s, o)
    if byte(s, 0) == 70:
        return frame(s, o)
    if byte(s, 0) == 77:
        return manifest(s, o)
    return 4294967295

def profile(s:readbuf, o:mutbuf) -> u32:
    if length(s) <= {1 + len(BEFORE)}:
        return 4294967295
'''
    for at, value, n in words(BEFORE):
        text += f'''    if uint(s, {1 + at}, {n}) != {value}:
        return 4294967295
'''
    text += f'''    n = length(s) - {1 + len(BEFORE)}
    if n + {len(AFTER)} > length(o):
        return 4294967294
'''
    for at, value, n in words(AFTER):
        text += f'    write(o, {at}, {value}, {n})\n'
    text += f'''    copy_bytes(s, o, {1 + len(BEFORE)}, {len(AFTER)}, n)
    return n + {len(AFTER)}

def frame(s:readbuf, o:mutbuf) -> u32:
    if length(s) < 20 or byte(s, 1) > 2:
        return 4294967295
    frontend = uint(s, 2, 8)
    if frontend == 0 or frontend > length(s) - 19:
        return 4294967295
    compiler = uint(s, 10 + frontend, 8)
    if compiler == 0 or compiler != length(s) - 18 - frontend:
        return 4294967295
    total = 32 + frontend + compiler
    if total > length(o) or total > 1048576:
        return 4294967294
    write(o, 0, {MAGIC}, 8)
    write(o, 8, frontend, 8)
    write(o, 16, compiler, 8)
    write(o, 24, byte(s, 1), 8)
    copy_bytes(s, o, 10, 32, frontend)
    copy_bytes(s, o, 18 + frontend, 32 + frontend, compiler)
    return total

def manifest(s:readbuf, o:mutbuf) -> u32:
    if length(s) <= 289:
        return 4294967295
    size = length(s) - 289
    digits = 1
'''
    for places in range(1, 7):
        text += f'''    if size >= {10 ** places}:
        digits = {places + 1}
'''
    text += f'''    if length(o) < {sum(map(len, PIECES)) + 9 * 64} + digits:
        return 4294967294
    pos = 0
'''
    index = 0
    for i, piece in enumerate(PIECES):
        for at, value, n in words(piece):
            text += f'    write(o, pos + {at}, {value}, {n})\n'
        text += f'    pos = pos + {len(piece)}\n'
        if i == 2:
            for places in range(6, -1, -1):
                text += f'''    if digits > {places}:
        value = 0
        while size >= {10 ** places}:
            size = size - {10 ** places}
            value = value + 1
        store(o, pos, value + 48)
        pos = pos + 1
'''
        elif i < len(PIECES) - 1:
            text += f'    digest_hex(s, o, {1 + index * 32}, pos)\n    pos = pos + 64\n'
            index += 1
    common = runtime_source()
    return (text + '    return pos\n'
            + common[common.index('\ndef digest_hex('):common.index('\ndef write(')]
            + POLICY[POLICY.index('\ndef copy_bytes('):])


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
