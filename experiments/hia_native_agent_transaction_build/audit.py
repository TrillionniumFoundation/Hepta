"""Independently observe the native Agent transaction builds and match all historical files."""
from contextlib import ExitStack, redirect_stdout
import fcntl
from hashlib import sha256
import io
import json
from pathlib import Path
import stat
import struct
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from tools import build_hia_agent_batch_commit as builder
from tools import qualify_hia_selfhost as ordinary
from tools.hia_controller_tools_native_build import COMMAND as FRAMER, EMITTER, OBSERVER, digest
from tools.hia_agent_transaction_native_build import COMMAND, PROFILES, check_wire
from tools.hia_source_build_bootstrap import BUILDER, FRAME
from tools.hia_source_envelope import IMAGE as ENVELOPE


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def read(path):
    return json.loads(path.read_bytes())


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


ORIGINAL = read(Path(__file__).with_name('original.json'))
def order(kind):
    count = len(PROFILES[kind][1])
    return ([ENVELOPE] * 3 + [BUILDER, FRAMER, ENVELOPE, ENVELOPE, BUILDER, EMITTER]
            + [OBSERVER] * (count+1) + [ENVELOPE, ENVELOPE, BUILDER] + [FRAME] * count + [COMMAND, OBSERVER])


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

    def exec(self, argv, *args, **kwargs):
        exe = Path(argv[0])
        if not str(exe).startswith('/proc/self/fd/'):
            raise AssertionError('unexpected host child ' + str(exe))
        else:
            file = int(exe.name)
            need(tuple(kwargs['pass_fds']) == (file,) and fcntl.fcntl(file, fcntl.F_GET_SEALS) & 15 == 15,
                 'unsealed child')
            value = pin(exe)
            need(value in order('batch'), 'unexpected command ' + value)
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
        stack.enter_context(patch.object(builder, 'compile_stage', side_effect=AssertionError('host compilation')))
        stack.enter_context(patch.object(subprocess, 'Popen', side_effect=self.exec))
        stack.enter_context(patch.object(subprocess, 'run', side_effect=self.execute))
        stack.enter_context(redirect_stdout(io.StringIO()))


def main(work):
    results = {}
    options = inputs(work)
    cold = options['cold_report']
    compiler = options['compiler'].read_bytes()
    for kind, (name, tag, packer, _, names) in builder.VARIANTS.items():
        observed = Observe()
        directory = work / ('api-' + kind)
        selected, other = work / ('selected-' + kind), work / ('ordinary-' + kind)
        with ExitStack() as stack:
            observed.block(stack)
            executable = builder.build(directory, kind=kind, **options)
        need(executable == directory / name and stat.S_IMODE(executable.stat().st_mode) == 0o500,
             'executable mode')
        for path, row in ORIGINAL[kind].items():
            target = directory / path
            need(pin(target) == row['sha256'] and target.stat().st_size == row['bytes']
                 and target.read_bytes() == (other / path).read_bytes() == (selected / path).read_bytes(),
                 'historical ' + path)
        info = read(directory / 'build.json')
        for key, value in read(other / 'build.json').items():
            if key not in ('compile_receipts', 'pack_receipt'):
                need(info[key] == read(selected / 'build.json')[key] == value, 'ordinary ' + key)
        proof = read(directory / 'native-pack/receipt.json')
        need(proof == info['native_build_receipt'] == read(selected / 'native-pack/receipt.json')
             and info['cold_report_sha256'] == pin(cold) and proof['fresh_abi_calls'] == [*names, 'packer', name]
             and proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
             and not info['agent_store_replaced'], 'selected identity')
        need([r[0] for r in observed.executed] == observed.starts == order(kind), 'wrong command order')
        roles = {label: Path(builder.PARTS[label]).read_bytes() for label in names}
        parts = tuple((directory / (label+'.image.bin')).read_bytes() for label in names)
        wire = observed.executed[-2][2]
        check_wire(wire, tag, parts)
        records = [row[2] for row in observed.executed if row[0] == FRAME]
        need(observed.executed[-2][1] == b'F' + PROFILES[kind][0] + b''.join(records), 'frame input')
        for record, part in zip(records, parts, strict=True):
            need(record == len(part).to_bytes(8, 'little') + part, 'length record')
        roles.update(packer=Path(packer).read_bytes())
        roles[name] = wire
        calls = [row for row in observed.executed if row[0] == OBSERVER]
        for (_, request, response), (label, source) in zip(calls, roles.items(), strict=True):
            parent = compiler if label != name else (directory / 'packer.image.bin').read_bytes()
            image = (directory / (label + ('.image.bin' if label != name else '.elf'))).read_bytes()
            need(request == b'HIAOBS02' + struct.pack('<6Q', len(parent), len(source), 1<<20, 1<<20, 0, (1<<64)-1)
                 + parent + source and len(response) == 24 + len(source) + (2 << 20)
                 and response[:16] == b'HIAOBR02' + len(image).to_bytes(8, 'little')
                 and response[24:24+len(source)+(1<<20)] == source + image + b'\xa5' * ((1<<20) - len(image)),
                 'ABI input or output tail')
        results[kind] = {'ordered_sealed_commands': observed.starts, 'files': ORIGINAL[kind],
                         'native_calls': len(calls), 'unchanged_source': True, 'unused_tail_intact': True}
    print(json.dumps({'schema': 'hepta.hia.native-agent-transaction-audit.v1', 'status': 'PASS',
                      'cold_report_sha256': pin(cold), 'compiler_sha256': digest(compiler),
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'results': results, 'hosted_frame_fallback': False, 'python_compiler_children': 0,
                      'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
