"""Author exact CLI and encoder runtime manifests for the executable HIA ABI."""
from pathlib import Path
import json

from hepta.hia_optimization import native_optimization_cli_profile

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_sha256 import source_program
from tools.generate_hia_source_build_bootstrap import words

ROOT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap'
DIGEST = ROOT / 'runtime_digest.hepta'
OUTPUT = ROOT / 'runtime_manifest.hepta'
ROLES = {
    'C': ('cli-control.image.bin', 'hepta.hia.cli-control-native.v1'),
    'F': ('cli-format.image.bin', 'hepta.hia.cli-format-native.v1'),
    'E': ('machine-encoding.image.bin', 'hepta.hia.machine-encoding-native.v2'),
}


def fields():
    for tag, (filename, schema) in ROLES.items():
        yield tag, (
            b'{\n  "compiler_sha256": "',
            f'",\n  "image_path": "{filename}",\n  "image_sha256": "'.encode(),
            f'",\n  "schema": "{schema}",\n  "source_sha256": "'.encode(),
            b'"\n}\n',
        )
    yield 'B', (
        b'{\n  "control_manifest": "control/manifest.json",\n  "control_manifest_sha256": "',
        b'",\n  "format_manifest": "format/manifest.json",\n  "format_manifest_sha256": "',
        b'",\n  "schema": "hepta.hia.cli-native-bundle.v1"\n}\n',
    )


def modern_fields():
    """Extend the original four wire operations from the one CLI declaration."""
    profile = native_optimization_cli_profile()
    for tag, name in (('c', 'control'), ('f', 'format')):
        yield tag, (
            b'{\n  "compiler_sha256": "',
            f'",\n  "image_path": "cli-{name}.image.bin",\n  "image_sha256": "'.encode(),
            f'",\n  "schema": "{profile[name + "_schema"]}",\n  "source_sha256": "'.encode(),
            b'"\n}\n',
        )
    routes = sorted(profile['route_source_files'])
    markers = [f'__native_digest_{i:02d}__' for i in range(2 + len(routes))]
    model = {
        'schema': profile['bundle_schema'], 'profile': profile,
        'control_manifest': 'control/manifest.json',
        'control_manifest_sha256': markers[0],
        'format_manifest': 'format/manifest.json',
        'format_manifest_sha256': markers[1],
        'route_sources': dict(zip(routes, markers[2:], strict=True)),
    }
    wire = (json.dumps(model, sort_keys=True, indent=2) + '\n').encode('ascii')
    pieces = []
    for marker in markers:
        token = marker.encode('ascii')
        if wire.count(token) != 1:
            raise ValueError('modern CLI manifest digest placement is not unique')
        before, wire = wire.split(token, 1)
        pieces.append(before)
    pieces.append(wire)
    yield 'b', tuple(pieces)


def source():
    text = '''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) == 0:
        return 4294967295
    tag = byte(s, 0)
'''
    for tag, pieces in (*fields(), *modern_fields()):
        count = len(pieces) - 1
        size = sum(map(len, pieces)) + count * 64
        text += f'''    if tag == {ord(tag)}:
        if length(s) != {1 + count * 32}:
            return 4294967295
        if length(o) < {size}:
            return 4294967294
'''
        pos = 0
        for index, chunk in enumerate(pieces):
            if index:
                text += f'        digest_hex(s, o, {1 + (index - 1) * 32}, {pos})\n'
                pos += 64
            for offset, value, width in words(chunk):
                text += f'        write(o, {pos + offset}, {value}, {width})\n'
            pos += len(chunk)
        text += f'        return {size}\n'
    text += '''    return 4294967295

def digest_hex(s:readbuf, o:mutbuf, at:u64, out:u64) -> u64:
    i = 0
    while i < 32:
        v = byte(s, at + i)
        store(o, out + i * 2, digit(v >> 4))
        store(o, out + i * 2 + 1, digit(v & 15))
        i = i + 1
    return 0

def digit(v:u64) -> u64:
    if v < 10:
        return v + 48
    return v + 87

def write(o:mutbuf, at:u64, value:u64, width:u64) -> u64:
    i = 0
    while i < width:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0
'''
    return text


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


def generate_digest():
    return render_assembly(document(source_program(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
    DIGEST.write_bytes(generate_digest())
