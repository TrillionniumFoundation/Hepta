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
    'manifest': 'fca227b04fd83123d1ff3d93f026bdffc158bd23bd57e758a4355c7619ad4ae3',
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



def _same_typed(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is dict:
        return actual.keys() == expected.keys() and all(
            _same_typed(actual[key], value) for key, value in expected.items())
    if type(expected) is list:
        return len(actual) == len(expected) and all(
            _same_typed(a, b) for a, b in zip(actual, expected, strict=True))
    return actual == expected


def _modern_model():
    from hepta.hia_optimization import native_optimization_cli_profile
    profile = native_optimization_cli_profile()
    routes = profile['route_source_files']
    if (type(routes) is not list or not 0 < len(routes) <= 16
            or len(set(routes)) != len(routes)
            or any(type(name) is not str or not re.fullmatch(r'[a-z0-9_]+\.py', name)
                   for name in routes)):
        raise ValueError('modern CLI route declaration is not a finite unique file set')
    return {
        'schema': profile['bundle_schema'], 'profile': profile,
        'control_manifest': 'control/manifest.json',
        'control_manifest_sha256': '0' * 64,
        'format_manifest': 'format/manifest.json',
        'format_manifest_sha256': '0' * 64,
        'route_sources': {name: '0' * 64 for name in sorted(routes)},
    }


def _check_modern_expected(expected):
    model = _modern_model()
    if (type(expected) is not dict or expected.keys() != model.keys()
            or not _same_typed(expected.get('profile'), model['profile'])
            or type(expected.get('route_sources')) is not dict
            or expected['route_sources'].keys() != model['route_sources'].keys()):
        raise ValueError('modern CLI manifest profile or route set differs')
    for key in ('schema', 'control_manifest', 'format_manifest'):
        if type(expected[key]) is not str or expected[key] != model[key]:
            raise ValueError('modern CLI manifest static field differs')
    digests = [expected['control_manifest_sha256'], expected['format_manifest_sha256'],
               *expected['route_sources'].values()]
    if any(type(value) is not str or not re.fullmatch('[0-9a-f]{64}', value)
           for value in digests):
        raise ValueError('modern CLI manifest digest differs')
    return model


def _json_string(value):
    if type(value) is not str:
        raise ValueError('modern manifest string type differs')
    try:
        raw = value.encode('ascii')
    except UnicodeEncodeError as error:
        raise ValueError('modern manifest declaration is not ASCII') from error
    if any(byte < 32 or byte > 126 or byte in (34, 92) for byte in raw):
        raise ValueError('modern manifest declaration needs an unsupported escape')
    return b'"' + raw + b'"'


def _json_extent(value, depth=0):
    if type(value) is dict:
        if not value:
            return 2
        return (2 + sum(2 * (depth + 1) + len(_json_string(key)) + 2
                        + _json_extent(value[key], depth + 1) + 1
                        + (i + 1 < len(value))
                        for i, key in enumerate(sorted(value))) + 2 * depth + 1)
    if type(value) is list:
        if not value:
            return 2
        return (2 + sum(2 * (depth + 1) + _json_extent(item, depth + 1) + 1
                        + (i + 1 < len(value))
                        for i, item in enumerate(value)) + 2 * depth + 1)
    if type(value) is str:
        return len(_json_string(value))
    if type(value) is bool:
        return 4 if value else 5
    if type(value) is int and 0 <= value < 1 << 64:
        return len(str(value))
    raise ValueError('modern manifest declaration has an unsupported value')


def modern_manifest_output_limit():
    """The exact modern declaration extent; the four original operations keep 1024."""
    return _json_extent(_modern_model()) + 1


def verify_modern_bundle(raw, expected):
    """Read exact nested ASCII JSON tokens without constructing fallback output."""
    _check_modern_expected(expected)
    if type(raw) is not bytes or len(raw) != modern_manifest_output_limit():
        raise ValueError('modern CLI manifest extent differs')
    at = 0

    def take(token):
        nonlocal at
        if raw[at:at + len(token)] != token:
            raise ValueError('modern CLI manifest token differs')
        at += len(token)

    def visit(value, depth):
        if type(value) is dict:
            if not value:
                take(b'{}')
                return
            take(b'{\n')
            for i, key in enumerate(sorted(value)):
                take(b'  ' * (depth + 1))
                take(_json_string(key))
                take(b': ')
                visit(value[key], depth + 1)
                take(b',\n' if i + 1 < len(value) else b'\n')
            take(b'  ' * depth + b'}')
        elif type(value) is list:
            if not value:
                take(b'[]')
                return
            take(b'[\n')
            for i, item in enumerate(value):
                take(b'  ' * (depth + 1))
                visit(item, depth + 1)
                take(b',\n' if i + 1 < len(value) else b'\n')
            take(b'  ' * depth + b']')
        elif type(value) is str:
            take(_json_string(value))
        elif type(value) is bool:
            take(b'true' if value else b'false')
        elif type(value) is int and 0 <= value < 1 << 64:
            take(str(value).encode('ascii'))
        else:
            raise ValueError('modern CLI manifest expected value differs')

    visit(expected, 0)
    take(b'\n')
    if at != len(raw):
        raise ValueError('modern CLI manifest has trailing data')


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
        output_limit = (modern_manifest_output_limit()
                        if role == 'manifest' and data[:1] == b'b' else 1024)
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
                    or type(stdout) is not bytes or not 0 < len(stdout) <= output_limit):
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
        if request[:1] == b'b':
            verify_modern_bundle(raw, expected)
        else:
            verify(raw, expected)
        return raw

    def member(self, tag, name, compiler, source, image, expected):
        image_key = self.digest(name + '-image', image)
        source_key = self.digest(name + '-source', source)
        return self.render(name, tag + compiler + image_key + source_key, expected)

    def bundle(self, control, formatter, expected, *, route_sources=None):
        modern = type(expected) is dict and expected.get('schema') == _modern_model()['schema']
        if modern:
            model = _check_modern_expected(expected)
            if (type(route_sources) is not dict
                    or route_sources.keys() != model['route_sources'].keys()
                    or any(type(raw) is not bytes or not 0 < len(raw) <= LIMIT
                           for raw in route_sources.values())):
                raise ValueError('modern CLI manifests require all original route source bytes')
        elif route_sources is not None:
            raise ValueError('original CLI manifests do not accept modern route sources')
        first = self.digest('control-manifest', control)
        second = self.digest('format-manifest', formatter)
        if not modern:
            return self.render('bundle', b'B' + first + second, expected)
        route_keys = []
        for name in sorted(model['route_sources']):
            key = self.digest('route-' + name, route_sources[name])
            if key.hex() != expected['route_sources'][name]:
                raise ValueError('native route source digest differs: ' + name)
            route_keys.append(key)
        return self.render('bundle', b'b' + first + second + b''.join(route_keys), expected)

    def recheck(self):
        if (self.directory / 'receipt.json').read_bytes() != self.capture:
            raise ValueError('runtime manifest execution receipt changed')
        for command in self.commands:
            for label in ('stdout', 'stderr'):
                data = (self.directory / command['label'] / (label + '.bin')).read_bytes()
                if command[label] != {'bytes': len(data), 'sha256': _sha(data)}:
                    raise ValueError('runtime manifest command evidence changed')
