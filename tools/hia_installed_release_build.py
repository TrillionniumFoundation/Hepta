"""Opt-in ledger compilation, digesting and manifest generation with sealed HIA."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess

from hepta.hia_program_selfhost import _sealed_executable
from tools.build_hia_cli_native import _native_selection, _recheck_native_selection
from tools.hia_release_native_pack import _images
from tools.hia_runtime_manifest import RuntimeManifest, verify
from tools.hia_source_build_bootstrap import LIMIT
from tools.hia_source_envelope import form
from tools.qualify_hia_selfhost_cli import inspect_executable

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = 'examples/hia_bootstrap/installed_release_build.hepta'
COMMAND = '492042503cd52a285a85d557c6e3df3509909c235211dc1895d4316b7e5a68d1'
LEDGER = 'b8c912b75456ed0858f71c770cca7b4f1355d7f5236c7175080552602290d1c3'
NAME = b'installed_release_ledger.hepta'
IMAGE = 'installed-release-ledger.image.bin'


def digest(data):
    return sha256(data).hexdigest()


def _source(raw, source, count):
    if (type(raw) is not bytes or type(source) is not bytes or not 0 < len(source) <= LIMIT
            or not 48 <= len(raw) <= 64 << 20 or count not in (1, 2)
            or struct.unpack_from('<8s5Q', raw) != (b'HIAREL01', count, 0, len(NAME), 0o400, len(source))
            or not raw.startswith(NAME, 48) or not raw.startswith(source, 48 + len(NAME))):
        raise ValueError('ledger source framing or echo differs')
    pos = 48 + len(NAME) + len(source)
    if count == 1:
        if pos != len(raw):
            raise ValueError('trailing ledger source bytes')
        return
    name = NAME + b'.bin'
    size = len(raw) - pos - 24 - len(name)
    if (not 0 < size <= LIMIT or struct.unpack_from('<3Q', raw, pos) != (len(name), 0o400, size)
            or not raw.startswith(name, pos + 24)):
        raise ValueError('ledger image member differs')
    return raw[-size:]


def verify_manifest(raw, expected):
    """Check the integer row and use the v3 grammar for the remaining string fields."""
    if type(raw) is not bytes or not 0 < len(raw) <= 1024:
        raise ValueError('ledger runtime manifest extent differs')
    rows = raw.split(b'\n')
    size = expected['image_bytes']
    if (type(size) is not int or not 0 < size <= LIMIT or len(rows) != 9
            or rows[2] != b'  "image_bytes": ' + str(size).encode('ascii') + b','):
        raise ValueError('ledger runtime image size differs')
    verify(b'\n'.join(rows[:2] + rows[3:]), {k: v for k, v in expected.items() if k != 'image_bytes'})


class LedgerBuild:
    def __init__(self, manifest, pin, compiler, cold, sources):
        self.selection = _native_selection(manifest, pin, compiler, cold, sources)
        if 'runtime_manifest' not in self.selection or 'source_envelope' not in self.selection:
            raise ValueError('ledger requires a v3 source builder with native runtime manifests')
        self.program = (ROOT / PROGRAM).read_bytes()
        if digest(self.program) != sources.get(PROGRAM):
            raise ValueError('ledger build command outside the admitted cold contract')
        self.calls = []
        self.receipt = {
            'schema': 'hepta.hia.installed-release-ledger-native-build-commands.v1',
            'status': 'FAILED', 'compiler_sha256': digest(compiler), 'commands': self.calls,
            'source_builder_manifest_sha256': pin, 'source_builder_image_sha256': digest(self.selection['image']),
            'build_command_source_sha256': digest(self.program), 'build_command_sha256': COMMAND,
            'python_compile_or_manifest_fallback': False, 'hosted_checks_and_publication': True,
        }

    def _run(self, label, command, data, *, build=False):
        _recheck_native_selection(self.selection)
        limit = 64 << 20 if build else LIMIT
        if type(data) is not bytes or not 0 < len(data) <= limit:
            raise ValueError('ledger command input extent differs')
        directory = self.directory / label
        directory.mkdir(mode=0o700)
        row = {'label': label, 'operation': 'build' if build else 'standalone',
               'executable_sha256': digest(command), 'wall_limit_seconds': 20}
        self.calls.append(row)
        out = err = b''
        fd, row['kernel_seals'] = _sealed_executable(command)
        try:
            args = ['/proc/self/fd/' + str(fd)] + (['build'] if build else [])
            result = subprocess.run(args, input=data, timeout=20, cwd=directory, capture_output=True,
                                    env={'PATH': ''}, pass_fds=(fd,))
            out, err = result.stdout, result.stderr
            row['returncode'] = result.returncode
            if (type(result.returncode) is not int or result.returncode != 0 or err
                    or type(out) is not bytes or not 0 < len(out) <= limit):
                raise ValueError('ledger command failed at ' + label)
        except subprocess.TimeoutExpired as error:
            row['timed_out'] = True
            out, err = error.stdout or b'', error.stderr or b''
            raise
        finally:
            os.close(fd)
            for name, raw in (('stdin', data), ('stdout', out), ('stderr', err)):
                row[name] = {'bytes': len(raw), 'sha256': digest(raw)}
                with (directory / (name + '.bin')).open('xb') as stream:
                    stream.write(raw)
        _recheck_native_selection(self.selection)
        return out

    def compile(self, output, compiler, source):
        self.directory = output / 'native-source-builder'
        self.directory.mkdir(mode=0o700)
        try:
            builder = self.selection['image']
            inputs = {'cli': self.program}
            wire, self.receipt['source_envelope'] = form(self.selection, self.directory, 'P', inputs)
            front = _images(self._run('command', builder, wire, build=True), inputs)['cli']
            if digest(front) != COMMAND:
                raise ValueError('unreviewed native ledger build command')
            inspect_executable(front)
            package = self._run('source', front, b'W' + source)
            _source(package, source, 1)
            result = self._run('ledger', builder, package, build=True)
            image = _source(result, source, 2)
            if digest(image) != LEDGER:
                raise ValueError('native ledger differs from the reviewed compiler result')
            with RuntimeManifest(output, self.selection) as runtime:
                self.runtime = runtime
                request = (b'M' + runtime.digest('compiler', compiler) + runtime.digest('image', image)
                           + runtime.digest('source', source) + image)
                self.wire = self._run('manifest', front, request)
                self.manifest = {'schema': 'hepta.hia.installed-release-ledger-native.v1',
                                 'image_bytes': len(image), 'image_path': IMAGE, 'image_sha256': digest(image),
                                 'source_sha256': digest(source), 'compiler_sha256': digest(compiler)}
                verify_manifest(self.wire, self.manifest)
            self.receipt.update(status='VERIFIED_BEFORE_PUBLICATION', produced_sha256=digest(image),
                                input_sha256=digest(source), manifest_sha256=digest(self.wire),
                                runtime_digest_receipt=runtime.receipt)
            return image
        except BaseException as error:
            self.receipt['error_type'] = type(error).__name__
            raise
        finally:
            self.captured = (json.dumps(self.receipt, sort_keys=True, indent=2) + '\n').encode()
            with (self.directory / 'receipt.json').open('xb') as stream:
                stream.write(self.captured)

    def check(self):
        _recheck_native_selection(self.selection)
        self.runtime.recheck()
        if ((ROOT / PROGRAM).read_bytes() != self.program
                or (self.directory / 'receipt.json').read_bytes() != self.captured):
            raise ValueError('ledger command source or receipt changed')
        for row in self.calls:
            for name in ('stdin', 'stdout', 'stderr'):
                raw = (self.directory / row['label'] / (name + '.bin')).read_bytes()
                if row[name] != {'bytes': len(raw), 'sha256': digest(raw)}:
                    raise ValueError('ledger command evidence changed')
