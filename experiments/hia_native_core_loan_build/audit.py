"""Independently observe the native Core loan builds and match all historical files."""
from contextlib import ExitStack, redirect_stdout
import fcntl
from hashlib import sha256
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from tools import build_hia_core_loan_module_object as producer, build_hia_core_loan_module_linker as linker
from tools import qualify_hia_selfhost as ordinary
from tools.hia_controller_tools_native_build import COMMAND as FRAMER, EMITTER, OBSERVER, digest
from tools.hia_core_loan_module_native_build import COMMAND, ROLES
from tools.hia_runtime_manifest import PROGRAMS
from tools.hia_source_build_bootstrap import BUILDER
from tools.hia_source_envelope import IMAGE as ENVELOPE


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def read(path):
    return json.loads(path.read_bytes())


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


ORIGINAL = read(Path(__file__).with_name('original.json'))
BUILD = {'object': producer.build, 'linker': linker.build}
DIGEST = PROGRAMS['digest']
ORDER = [ENVELOPE] * 3 + [BUILDER, FRAMER, ENVELOPE, ENVELOPE, BUILDER, EMITTER, OBSERVER,
                            ENVELOPE, ENVELOPE, BUILDER, DIGEST, DIGEST, DIGEST, COMMAND]


def inputs(work):
    cold = work / 'cold2.json'
    compiler = Path(read(Path(read(cold)['nested_report']))['generations'][-1]['produced_image'])
    manifest = work / 'builder/build.json'
    return dict(compiler=compiler, cold_report=cold, source_builder_manifest=manifest,
                source_builder_manifest_sha256=pin(manifest))


class Observe:
    def __init__(self):
        self.run = subprocess.run
        self.popen = subprocess.Popen
        self.starts = []
        self.executed = []

    def exec(self, argv, *args, **kwargs):
        exe = Path(argv[0])
        if not str(exe).startswith('/proc/self/fd/'):
            raise AssertionError('unexpected host child ' + str(exe))
        else:
            file = int(exe.name)
            need(tuple(kwargs['pass_fds']) == (file,) and fcntl.fcntl(file, fcntl.F_GET_SEALS) & 15 == 15,
                 'unsealed child')
            value = pin(exe)
            need(value in ORDER, 'unexpected command ' + value)
            need(not args and list(argv[1:]) == (['build'] if value == BUILDER else []), 'arguments')
            self.starts.append(value)
        return self.popen(argv, *args, **kwargs)

    def execute(self, argv, *args, **kwargs):
        result = self.run(argv, *args, **kwargs)
        if str(argv[0]).startswith('/proc/self/fd/'):
            data = kwargs['input']
            need(kwargs['timeout'] == 20 and result.returncode == 0 and not result.stderr, 'command failed')
            self.executed.append((pin(Path(argv[0])), data, result.stdout))
        return result

    def block(self, stack):
        for name in ('build_seed', 'compile_stage', 'invoke'):
            stack.enter_context(patch.object(ordinary, name, side_effect=AssertionError(name + ' fell back')))
        stack.enter_context(patch.object(subprocess, 'Popen', side_effect=self.exec))
        stack.enter_context(patch.object(subprocess, 'run', side_effect=self.execute))
        stack.enter_context(redirect_stdout(io.StringIO()))


def main(work):
    results = {}
    options = inputs(work)
    cold = options['cold_report']
    compiler = options['compiler'].read_bytes()
    for role, entry in BUILD.items():
        observed = Observe()
        directory = work / ('api-' + role)
        selected, other = work / ('selected-' + role), work / ('ordinary-' + role)
        with ExitStack() as stack:
            observed.block(stack)
            manifest = entry(directory, **options)
        name = 'core-loan-module-' + role
        tag, expected = ROLES[name]
        source = Path('examples/hia_bootstrap/core_loan_module_' + role + '.hepta').read_bytes()
        image = (directory / (name + '.image.bin')).read_bytes()
        need(manifest == directory / 'manifest.json' and digest(image) == expected, 'producer output')
        for path, row in ORIGINAL[role].items():
            target = directory / path
            need(pin(target) == row['sha256'] and target.stat().st_size == row['bytes']
                 and target.read_bytes() == (other / path).read_bytes() == (selected / path).read_bytes(),
                 'historical ' + path)
        info = read(directory / 'build.json')
        for key, value in read(other / 'build.json').items():
            if key != 'native_compile_receipt':
                need(info[key] == read(selected / 'build.json')[key] == value, 'ordinary ' + key)
        proof = read(directory / 'native-pack/receipt.json')
        need(proof == info['native_build_receipt'] == read(selected / 'native-pack/receipt.json')
             and proof['admitted_seed']['cold_report_sha256'] == pin(cold)
             and proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256'],
             'selected identity')
        need([r[0] for r in observed.executed] == observed.starts == ORDER, 'wrong command order')
        _, request, response = observed.executed[9]
        need(request == b'HIAOBS02' + struct.pack('<6Q', len(compiler), len(source), 1<<20, 1<<20, 0, (1<<64)-1)
             + compiler + source and len(response) == 24 + len(source) + (2 << 20)
             and response[:16] == b'HIAOBR02' + len(image).to_bytes(8, 'little')
             and response[24:24+len(source)+(1<<20)] == source + image + b'\xa5' * ((1<<20) - len(image)),
             'ABI input or output tail')
        for (_, raw, out), expected_input in zip(observed.executed[13:16], (compiler, image, source), strict=True):
            need(raw == expected_input and out == sha256(raw).digest(), 'digest role')
        need(observed.executed[-1][1] == tag + b''.join(row[2] for row in observed.executed[13:16])
             and observed.executed[-1][2] == manifest.read_bytes(), 'host-generated manifest')
        results[role] = {'ordered_sealed_commands': observed.starts, 'files': ORIGINAL[role],
                         'observer_return_bytes': len(image), 'unchanged_source': True, 'unused_tail_intact': True}
    print(json.dumps({'schema': 'hepta.hia.native-core-loan-audit.v1', 'status': 'PASS',
                      'cold_report_sha256': pin(cold), 'compiler_sha256': digest(compiler),
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'results': results, 'hosted_manifest_fallback': False, 'python_compiler_children': 0,
                      'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
