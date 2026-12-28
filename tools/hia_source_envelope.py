"""Pinned HIA source envelopes for the current CLI, encoder and release builders.

The host forwards records and independently validates every emitted name,
mode and payload. It never forms a replacement wire after native selection.
"""
from hashlib import sha256
import os
from pathlib import Path
import struct
import subprocess

from hepta.hia_program_selfhost import _sealed_executable
from tools.hia_source_build_bootstrap import BUILDER, HELPER, KIT, LIMIT, NATIVE_COMPILER
from tools.qualify_hia_selfhost_cli import inspect_executable

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'examples/hia_bootstrap/source_envelope.hepta'
IMAGE = '339ab72aedb605fc3c6aa8a7980aa8d10db43283848a124c1768af97de33a81d'
SCHEMA = 'hepta.hia.source-envelope-command.v1'
PROFILES = {
    'C': (('control', 'format'), 'cli-'),
    'E': (('machine_encoding',), ''),
    'I': (('policy', 'packer', 'sha256'), 'release-'),
    'H': (('frame', 'release'), ''),
    'P': (('cli',), ''),
    'S': (('policy', 'sha256', 'selection', 'packer'), ''),
}


def digest(raw):
    return sha256(raw).hexdigest()


def issue(native, output, admitted):
    """Include the exact helper in the original descriptor-published receipt."""
    src = (ROOT / SOURCE).read_bytes()
    if digest(src) != admitted.get(SOURCE):
        raise ValueError('source envelope is outside the cold contract')
    raw = native.run(output, 'source-envelope', native.seed.raw, src, IMAGE)
    inspect_executable(raw)
    return {'schema': SCHEMA, 'source_sha256': digest(src),
            'image_sha256': digest(raw), 'image_hex': raw.hex()}


def _bootstrap_commands(commands, extra_labels):
    labels = (
        'frame', 'compiler-source', 'compiler-successor', 'packer-source', 'packer-command',
        'policy', 'policy-source-record', 'policy-image-record',
        'compiler', 'compiler-source-record', 'compiler-image-record',
        'packer', 'packer-source-record', 'packer-image-record',
        'source-bundle', 'pack-frame', 'pack', 'source-envelope', *extra_labels,
    )
    if type(commands) is not list or len(commands) != len(labels):
        return False
    for label, command in zip(labels, commands, strict=True):
        if (type(command) is not dict or command.get('label') != label
                or command.get('schema') != 'hepta.hia.source-build-native-command.v1'
                or command.get('transport') != 'sealed-standalone-hia'
                or any(type(command.get(k)) is not int or command[k] != v for k, v in (
                    ('returncode', 0), ('stderr_bytes', 0), ('wall_limit_seconds', 20)))
                or type(command.get('kernel_seals')) is not int or command['kernel_seals'] < 15
                or command['kernel_seals'] & 15 != 15):
            return False
    return True


def admit(record, sources, *, extra_labels=()):
    owner = record.get('native_bootstrap')
    helper = record.get('source_envelope')
    source = (ROOT / SOURCE).read_bytes()
    if (type(owner) is not dict or owner.get('schema') != 'hepta.hia.source-build-native-bootstrap.v1'
            or owner.get('compiler_executable_sha256') != NATIVE_COMPILER
            or owner.get('compiler_executable_reproduced') is not True
            or owner.get('cold_compiler_reproduced') is not True
            or owner.get('uses_prior_source_builder') is not False
            or owner.get('bootstrap_source_sha256') != sources.get(HELPER)
            or type(owner.get('python_compile_or_pack_children_started')) is not int
            or owner['python_compile_or_pack_children_started'] != 0
            or record.get('sourcekit_sha256') != KIT or record.get('executable_sha256') != BUILDER
            or not _bootstrap_commands(owner.get('commands'), extra_labels)
            or type(helper) is not dict or set(helper) != {'schema', 'source_sha256', 'image_sha256', 'image_hex'}
            or helper['schema'] != SCHEMA or helper['source_sha256'] != digest(source)
            or helper['source_sha256'] != sources.get(SOURCE) or helper['image_sha256'] != IMAGE
            or type(helper['image_hex']) is not str or not 0 < len(helper['image_hex']) <= 2 * LIMIT):
        raise ValueError('source-envelope owner or source identity differs')
    raw = bytes.fromhex(helper['image_hex'])
    command = owner['commands'][17]
    if (raw.hex() != helper['image_hex'] or digest(raw) != IMAGE
            or owner['commands'][2].get('produced_sha256') != NATIVE_COMPILER
            or owner['commands'][8].get('produced_sha256') != record.get('compiler_sha256')
            or owner['commands'][16].get('produced_sha256') != BUILDER
            or command.get('artifact_sha256') != NATIVE_COMPILER
            or command.get('input_sha256') != digest(source) or command.get('produced_sha256') != IMAGE
            or any(type(command.get(k)) is not int or command[k] != v for k, v in (
                ('input_bytes', len(source)), ('produced_bytes', len(raw))))):
        raise ValueError('source-envelope image or compilation receipt differs')
    inspect_executable(raw)
    return raw


def _verify(wire, profile, inputs):
    names, prefix = PROFILES[profile]
    if (tuple(inputs) != names or type(wire) is not bytes or not 24 <= len(wire) <= LIMIT
            or struct.unpack_from('<8s2Q', wire) != (b'HIAREL01', len(inputs), 0)):
        raise ValueError('HIA source-envelope header differs')
    at = 24
    for key, raw in inputs.items():
        label = (prefix + key + '.hepta').encode()
        if (type(raw) is not bytes or not 0 < len(raw) <= LIMIT or len(wire) - at < 24
                or struct.unpack_from('<3Q', wire, at) != (len(label), 0o400, len(raw))):
            raise ValueError('HIA source-envelope member differs')
        at += 24
        if not wire.startswith(label, at) or not wire.startswith(raw, at + len(label)):
            raise ValueError('HIA source-envelope name or assembly differs')
        at += len(label) + len(raw)
    if at != len(wire):
        raise ValueError('HIA source-envelope trailing bytes')


def form(selection, directory, profile, inputs):
    from tools.build_hia_cli_native import _recheck_native_selection
    executable = selection['source_envelope']
    if (digest(executable) != IMAGE or profile not in PROFILES or tuple(inputs) != PROFILES[profile][0]
            or any(type(raw) is not bytes or not 0 < len(raw) <= LIMIT for raw in inputs.values())):
        raise ValueError('unexpected source-envelope selection or input')
    _recheck_native_selection(selection)
    commands = []

    def run(data):
        if len(data) > LIMIT:
            raise ValueError('HIA source-envelope input exceeds standalone command limit')
        fd, seals = _sealed_executable(executable)
        try:
            p = subprocess.run(['/proc/self/fd/' + str(fd)], input=data, cwd=directory,
                               capture_output=True, timeout=20, env={'PATH': ''}, pass_fds=(fd,))
        finally:
            os.close(fd)
        if (type(p.returncode) is not int or p.returncode != 0 or p.stderr
                or type(p.stdout) is not bytes or not 0 < len(p.stdout) <= LIMIT):
            raise ValueError('HIA source-envelope command failed')
        commands.append({'kernel_seals': seals, 'wall_limit_seconds': 20, 'returncode': p.returncode,
                         'input_sha256': digest(data), 'output_sha256': digest(p.stdout),
                         'input_bytes': len(data), 'output_bytes': len(p.stdout)})
        return p.stdout

    records = []
    for raw in inputs.values():
        row = run(b'L' + raw)
        if len(row) != len(raw) + 8 or int.from_bytes(row[:8], 'little') != len(raw) or row[8:] != raw:
            raise ValueError('HIA source-envelope record differs')
        records.append(row)
    wire = run(profile.encode() + b''.join(records))
    _verify(wire, profile, inputs)
    _recheck_native_selection(selection)
    return wire, {'schema': 'hepta.hia.source-envelope-execution.v1',
                  'profile': profile, 'image_sha256': IMAGE, 'commands': commands,
                  'wire_sha256': digest(wire), 'verified_members': list(inputs),
                  'hosted_wire_fallback': False}
