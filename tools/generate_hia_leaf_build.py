"""Author exact HIA scalar leaf executable profiles and producer selection manifests."""
from pathlib import Path

from hepta import hia_scalar_leaf_native as first, hia_scalar_leaf_immediates_native as second
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_candidate_build import literals
from tools.generate_hia_filter_build import AFTER, profile
from tools.generate_hia_runtime_manifest import source as runtime_source
from tools.generate_hia_source_build import POLICY

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/leaf_build.hepta'
PROFILES = {1: (first, 'scalar_leaf_native', 'leaf-producer-exec.elf', 79384),
            2: (second, 'scalar_leaf_immediates_native', 'leaf-v2-producer-exec.elf', 90216)}


def chunks(version):
    owner, _, path, size = PROFILES[version]
    pieces = [b'{\n  "cold_report_sha256": "', b'",\n  "compiler_sha256": "',
              (f'",\n  "executable_bytes": {size},\n  "executable_path": "{path}",\n'
               '  "executable_sha256": "').encode(), b'",\n  "image_sha256": "',
              ('",\n  "output_profile": "elf-relocatable",\n'
               f'  "profile": "{owner.wire.PRODUCER_PROFILE}",\n'
               f'  "schema": "{owner.wire.MANIFEST_SCHEMA}",\n  "source_sha256": {{\n').encode()]
    for i, name in enumerate(sorted(owner.SOURCE_FILES)):
        prefix = b'",\n' if i else b''
        if i:
            pieces.append(prefix)
        pieces[-1] += f'    "{name}": "'.encode()
    pieces.append(f'"\n  }},\n  "target": "{owner.wire.TARGET}"\n}}\n'.encode())
    return pieces


def source():
    text = '''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576:
        return 4294967295
    op = byte(s, 0)
    version = byte(s, 1)
'''
    for version in PROFILES:
        text += f'''    if version == {version}:
        if op == 80:
            return profile{version}(s, o)
        if op == 77:
            return manifest{version}(s, o)
        return 4294967295
'''
    text += '    return 4294967295\n'
    for version, (_, module, _, _) in PROFILES.items():
        text += profile(str(version), module)
        parts = chunks(version)
        count = len(parts) - 1
        size = sum(map(len, parts)) + count*64
        text += f'''
def manifest{version}(s:readbuf, o:mutbuf) -> u32:
    if length(s) != {2 + 32*count}:
        return 4294967295
    if length(o) < {size}:
        return 4294967294
'''
        at = 0
        for i, piece in enumerate(parts):
            if i:
                text += f'    digest_hex(s, o, {2 + 32*(i-1)}, {at})\n'
                at += 64
            text += literals('o', at, piece)
            at += len(piece)
        text += f'    return {size}\n'
    text += f'''
def rename(s:readbuf, o:mutbuf, start:u64) -> u32:
    size = length(s) - start
    if size + {len(AFTER)} > length(o):
        return 4294967294
'''
    text += literals('o', 0, AFTER)
    text += f'''    copy_bytes(s, o, start, {len(AFTER)}, size)
    return size + {len(AFTER)}
'''
    common = runtime_source()
    text += common[common.index('\ndef digest_hex('):common.index('\ndef write(')]
    return text + POLICY[POLICY.index('\ndef copy_bytes('):]


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
