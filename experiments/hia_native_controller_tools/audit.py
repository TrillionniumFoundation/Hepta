"""Independently observe the native Controller build and match all historical files."""
from contextlib import ExitStack, redirect_stdout
import fcntl
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from tools import build_hia_controller_install_tools as builder, qualify_hia_selfhost as ordinary
from tools.hia_controller_tools_native_build import (COMMAND, EMITTER, IMAGES, OBSERVER, PRODUCTS,
                                                     PROGRAM, COMPILER, digest, observer)
from tools.hia_release_native_pack import _images
from tools.hia_source_build_bootstrap import FRAME, BUILDER
from tools.hia_source_envelope import IMAGE as ENVELOPE


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def read(path):
    return json.loads(path.read_bytes())


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


ORIGINAL = read(Path(__file__).with_name('original.json'))
LABELS = ['B1', 'B2', *IMAGES, *('pack-' + role for role in PRODUCTS)]


def inputs(work):
    cold = work / 'cold1.json'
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
        self.adapters = []

    def exec(self, argv, *args, **kwargs):
        exe = Path(argv[0])
        if str(exe) == '/usr/bin/prlimit':
            pos = argv.index('--')
            need(argv[pos+1:pos+3] == ['/usr/bin/as', '--64'], 'unexpected prlimit payload')
            self.adapters.append('prlimit + as')
        elif not str(exe).startswith('/proc/self/fd/'):
            need(exe.name in ('as', 'objcopy', 'nm', 'readelf', 'objdump'), 'unexpected host child ' + str(exe))
            self.adapters.append(exe.name)
        else:
            file = int(exe.name)
            need(tuple(kwargs['pass_fds']) == (file,) and fcntl.fcntl(file, fcntl.F_GET_SEALS) & 15 == 15,
                 'unsealed child')
            value = pin(exe)
            need(value in (COMMAND, EMITTER, OBSERVER, FRAME, BUILDER, ENVELOPE), 'unexpected command ' + value)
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
        pack = struct.pack

        def no_host_frame(fmt, *args):
            if args and args[0] in (int.from_bytes(b'HIASUPK1', 'little'), int.from_bytes(b'HIAINS01', 'little')):
                raise AssertionError('host controller frame')
            return pack(fmt, *args)

        for name in ('build_seed', 'compile_stage', 'invoke'):
            stack.enter_context(patch.object(ordinary, name, side_effect=AssertionError(name + ' fell back')))
        stack.enter_context(patch.object(struct, 'pack', side_effect=no_host_frame))
        stack.enter_context(patch.object(subprocess, 'Popen', side_effect=self.exec))
        stack.enter_context(patch.object(subprocess, 'run', side_effect=self.execute))
        stack.enter_context(redirect_stdout(io.StringIO()))


def inspect_abi(directory, rows):
    observations = {}
    need(len(rows) == len(LABELS), 'native ABI count')
    for name, (_, request, response) in zip(LABELS, rows, strict=True):
        header, count, size, cap, work, fill, fd = struct.unpack_from('<8s6Q', request)
        need(header == b'HIAOBS02' and cap == 1 << 20 and fill == 0 and fd == (1 << 64) - 1
             and work == (0 if name.startswith('pack-') else 1 << 20)
             and len(request) == 56 + count + size, 'input ' + name)
        image, source = request[56:56+count], request[56+count:]
        if name.startswith('pack-'):
            role = name[5:]
            destination = 'packed/' + role
            target = read(directory / 'REPORT.json')['products'][role]['packer_source']
            need(image == (directory / 'compiled' / (target + '.image.bin')).read_bytes()
                 and source == (directory / 'native-pack' / (role + '-frame/stdout.bin')).read_bytes(),
                 'packer handoff')
        else:
            destination = 'compiled/' + name + '.image.bin'
            base = 'selfhost' if name in ('B1', 'B2') else name
            need(digest(image) == COMPILER and source == Path('examples/hia_bootstrap', base + '.hepta').read_bytes(),
                 'compiler handoff')
        expected = (directory / destination).read_bytes()
        prefix, returned, elapsed = struct.unpack_from('<8s2Q', response)
        need(len(response) == 24 + size + cap + work and prefix == b'HIAOBR02' and returned == len(expected)
             and response[24:24+size] == source
             and response[24+size:24+size+cap] == expected + b'\xa5' * (cap - len(expected)),
             'returned status, image or canary ' + name)
        observations[name] = dict(image_sha256=digest(image), source_sha256=digest(source),
                                  output_sha256=digest(expected), bytes=returned,
                                  workspace_bytes=work, unused_tail_intact=True)
    return observations


def main(work):
    options = inputs(work)
    cold = options['cold_report']
    observed = Observe()
    directory = work / 'api-verified'
    with ExitStack() as stack:
        observed.block(stack)
        report = builder.build(directory, **options)
    selected, other = work / 'selected', work / 'ordinary'
    need(report == read(directory / 'REPORT.json'), 'report publication')
    for path, expected in ORIGINAL.items():
        target = directory / path
        need(pin(target) == expected['sha256'] and target.stat().st_size == expected['bytes']
             and target.read_bytes() == (other / path).read_bytes() == (selected / path).read_bytes(),
             'historical ' + path)
        if path.startswith('packed/'):
            need(stat.S_IMODE(target.stat().st_mode) == 0o500, 'executable mode')
    for key in ('author_source_join', 'source_inputs', 'source_counts', 'budgets', 'ordinary_release_contract'):
        need(report[key] == read(selected / 'REPORT.json')[key] == read(other / 'REPORT.json')[key], key)
    for field in ('installer_positive_gate_run', 'installer_refusal_gate_run', 'production_activated',
                  'whole_controller_qualified', 'full_cold_chain_qualified', 'legacy_removal_allowed'):
        need(report[field] is False, 'authority ' + field)
    proof = read(directory / 'native-pack/receipt.json')
    need(proof == report['native_build'] == read(selected / 'native-pack/receipt.json')
         and proof['fresh_controller_abi_calls'] == LABELS and proof['cold_report_sha256'] == pin(cold)
         and proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256'],
         'native report')
    need([r[0] for r in observed.executed] == observed.starts, 'unaccounted child')
    commands = [row for row in observed.executed if row[0] not in (ENVELOPE, OBSERVER)]
    envelopes = [row for row in observed.executed if row[0] == ENVELOPE]
    abi = [row for row in observed.executed if row[0] == OBSERVER]
    expected = [BUILDER, COMMAND, BUILDER, EMITTER, FRAME, COMMAND, FRAME, FRAME, COMMAND, FRAME, FRAME, COMMAND]
    need([row[0] for row in commands] == expected and len(envelopes) == 5 and len(observed.starts) == 29,
         'command count or order')
    for row, (binary, data, output) in zip(proof['commands'], commands, strict=True):
        need(row['input_sha256'] == digest(data) and row['output_sha256'] == digest(output)
             and row['executable_sha256'] == binary and row['kernel_seals'] & 15 == 15, row['label'])
    need(commands[3][1] == b'' and digest(commands[3][2]) == OBSERVER, 'observer emission')
    info = inspect_abi(directory, abi)
    print(json.dumps({'schema': 'hepta.hia.native-controller-tools-audit.v1', 'status': 'PASS',
                      'cold_report_sha256': pin(cold), 'compiler_sha256': pin(options['compiler']),
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'files': ORIGINAL, 'abi': info, 'sealed_commands': observed.starts,
                      'retained_adapter_replay': observed.adapters, 'python_compiler_or_abi_children': 0,
                      'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
