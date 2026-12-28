"""Admit the optional manifest producers and verify their outputs independently."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

from hepta.hia_program_selfhost import _sealed_executable
from tools.hia_source_build_bootstrap import LIMIT, NATIVE_COMPILER
from tools.qualify_hia_selfhost_cli import inspect_executable

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'examples/hia_bootstrap/runtime_'
ORIGINAL = 'examples/hia_bootstrap/sha256.hepta'
PROGRAMS = {
    'digest': '689d39e74566f2bf369f71120f26639c8988674c96c890b9ece894fcd0fc340b',
    'manifest': '0b1cd0c5ad00ce11a5abce25ae848ca5b58485926e6994cbffa6ecfb5bf482ac',
}
LABELS = tuple('runtime-' + name for name in PROGRAMS)


def _sha(raw):
    return sha256(raw).hexdigest()


def _source(name, admitted):
    path = SOURCE + name + '.hepta'
    data = (ROOT / path).read_bytes()
    if _sha(data) != admitted.get(path):
        raise ValueError('runtime manifest program is outside the cold contract')
    if name == 'digest':
        original = (ROOT / ORIGINAL).read_bytes()
        if (_sha(original) != admitted.get(ORIGINAL)
                or data.split(b'\n', 1)[1] != original.split(b'\n', 1)[1]):
            raise ValueError('runtime digest body differs from original HIA SHA256')
    return data


def issue(native, output, admitted):
    result = {}
    for name, expected in PROGRAMS.items():
        source = _source(name, admitted)
        raw = native.run(output, 'runtime-' + name, native.seed.raw, source, expected)
        inspect_executable(raw)
        result[name] = {'image_hex': raw.hex(), 'image_sha256': expected, 'source_sha256': _sha(source)}
    return result


def admit(record, sources):
    # The shared source-envelope gate also requires every original bootstrap
    # command and these two exact trailing operations, with original seals.
    from tools.hia_source_envelope import admit as admit_envelope
    envelope = admit_envelope(record, sources, extra_labels=LABELS)
    helpers = record.get('runtime_manifest')
    if type(helpers) is not dict or helpers.keys() != PROGRAMS.keys():
        raise ValueError('runtime manifest programs missing or unexpected')
    programs = {}
    for name, command in zip(PROGRAMS, record['native_bootstrap']['commands'][-2:], strict=True):
        data = helpers[name]
        source = _source(name, sources)
        expected = PROGRAMS[name]
        if (type(data) is not dict or set(data) != {'source_sha256', 'image_sha256', 'image_hex'}
                or data['source_sha256'] != _sha(source) or data['image_sha256'] != expected
                or type(data['image_hex']) is not str or not 0 < len(data['image_hex']) <= 2 * LIMIT):
            raise ValueError('runtime manifest source or executable identity differs')
        raw = bytes.fromhex(data['image_hex'])
        if (raw.hex() != data['image_hex'] or _sha(raw) != expected
                or command['label'] != 'runtime-' + name
                or command.get('artifact_sha256') != NATIVE_COMPILER
                or command.get('input_sha256') != _sha(source) or command.get('produced_sha256') != expected
                or type(command.get('input_bytes')) is not int or command['input_bytes'] != len(source)
                or type(command.get('produced_bytes')) is not int or command['produced_bytes'] != len(raw)):
            raise ValueError('runtime manifest executable or compilation receipt differs')
        inspect_executable(raw)
        programs[name] = raw
    return envelope, programs


def verify(raw, expected):
    """Read the exact restricted ASCII JSON grammar without rendering a host copy."""
    if type(raw) is not bytes or not 0 < len(raw) <= 1024:
        raise ValueError('runtime manifest extent differs')
    lines = raw.split(b'\n')
    if len(lines) != len(expected) + 3 or lines[0] != b'{' or lines[-2:] != [b'}', b'']:
        raise ValueError('runtime manifest framing differs')
    for i, key in enumerate(sorted(expected), 1):
        match = re.fullmatch(rb'  "([a-z0-9_]+)": "([A-Za-z0-9._/-]+)"(,?)', lines[i])
        if (not match or match[1] != key.encode('ascii') or match[2] != expected[key].encode('ascii')
                or bool(match[3]) != (i < len(expected))):
            raise ValueError('runtime manifest field differs: ' + key)


class RuntimeManifest:
    """Generate all selected manifests in memory before any consumable path exists."""
    def __init__(self, output, selection):
        self.selection = selection
        self.directory = output / 'native-runtime-manifest'
        self.directory.mkdir(mode=0o700)
        self.commands = []
        self.receipt = {'schema': 'hepta.hia.runtime-manifest-execution.v1',
                        'commands': self.commands, 'status': 'FAILED',
                        'source_builder_manifest_sha256': _sha(selection['manifest']),
                        'hosted_manifest_fallback': False, 'host_verification_and_publication': True}

    def __enter__(self):
        return self

    def __exit__(self, kind, error, traceback):
        if kind is None:
            self.receipt['status'] = 'VERIFIED_BEFORE_PUBLICATION'
        else:
            self.receipt['error_type'] = kind.__name__
        self.capture = (json.dumps(self.receipt, indent=2, sort_keys=True) + '\n').encode()
        with (self.directory / 'receipt.json').open('xb') as target:
            target.write(self.capture)

    def _run(self, label, role, data):
        from tools.build_hia_cli_native import _recheck_native_selection
        _recheck_native_selection(self.selection)
        executable = self.selection['runtime_manifest'][role]
        if _sha(executable) != PROGRAMS[role] or type(data) is not bytes or not 0 < len(data) <= LIMIT:
            raise ValueError('invalid runtime manifest executable or input')
        folder = self.directory / label
        folder.mkdir(mode=0o700)
        row = {'label': label, 'role': role, 'image_sha256': PROGRAMS[role],
               'wall_limit_seconds': 20, 'input_sha256': _sha(data), 'input_bytes': len(data)}
        self.commands.append(row)
        stdout = stderr = b''
        fd, row['kernel_seals'] = _sealed_executable(executable)
        try:
            p = subprocess.run(['/proc/self/fd/' + str(fd)], cwd=folder, input=data, capture_output=True,
                               timeout=20, env={'PATH': ''}, pass_fds=(fd,))
            stdout, stderr = p.stdout, p.stderr
            row['returncode'] = p.returncode
            if (type(p.returncode) is not int or p.returncode != 0 or stderr
                    or type(stdout) is not bytes or not 0 < len(stdout) <= 1024):
                raise ValueError('runtime manifest command failed at ' + label)
        except subprocess.TimeoutExpired as error:
            row['timed_out'] = True
            stdout, stderr = error.stdout or b'', error.stderr or b''
            raise
        finally:
            os.close(fd)
            for name, raw in (('stdout', stdout), ('stderr', stderr)):
                row[name] = {'bytes': len(raw), 'sha256': _sha(raw)}
                with (folder / (name + '.bin')).open('xb') as stream:
                    stream.write(raw)
        _recheck_native_selection(self.selection)
        return stdout

    def digest(self, label, data):
        raw = self._run(label, 'digest', data)
        if raw != sha256(data).digest():
            raise ValueError('HIA runtime digest differs at ' + label)
        return raw

    def render(self, label, request, expected):
        raw = self._run(label, 'manifest', request)
        verify(raw, expected)
        return raw

    def member(self, tag, name, compiler, source, image, expected):
        image_key = self.digest(name + '-image', image)
        source_key = self.digest(name + '-source', source)
        return self.render(name, tag + compiler + image_key + source_key, expected)

    def bundle(self, control, formatter, expected):
        first = self.digest('control-manifest', control)
        second = self.digest('format-manifest', formatter)
        return self.render('bundle', b'B' + first + second, expected)

    def recheck(self):
        if (self.directory / 'receipt.json').read_bytes() != self.capture:
            raise ValueError('runtime manifest execution receipt changed')
        for command in self.commands:
            for label in ('stdout', 'stderr'):
                data = (self.directory / command['label'] / (label + '.bin')).read_bytes()
                if command[label] != {'bytes': len(data), 'sha256': _sha(data)}:
                    raise ValueError('runtime manifest command evidence changed')
