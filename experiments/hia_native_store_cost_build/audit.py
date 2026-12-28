"""Independently observe the native Store cost build and match all historical files."""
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
from tools import build_hia_agent_store_cost_sequence as builder
from tools import qualify_hia_selfhost as ordinary
from tools.hia_controller_tools_native_build import COMMAND as FRAMER, EMITTER, OBSERVER, digest
from tools import hia_store_cost_native_build as native
from tools.hia_store_cost_native_build import COMMAND, EXECUTABLE, IMAGES, PROGRAM, UNIT, check_embed, check_link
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


def order():
    return ([ENVELOPE] * 3 + [BUILDER, FRAMER, ENVELOPE, ENVELOPE, BUILDER, EMITTER]
            + [OBSERVER] * 4 + [ENVELOPE, ENVELOPE, BUILDER, COMMAND, COMMAND, FRAME, COMMAND]
            + [FRAME] * 3 + [COMMAND])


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
            need(value in order(), 'unexpected command ' + value)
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
        for name in ('compile_stage', 'build_executables', 'compiled_images', 'embed', 'link', 'load_static_object'):
            stack.enter_context(patch.object(builder, name, side_effect=AssertionError('host fallback ' + name)))
        stack.enter_context(patch.object(subprocess, 'Popen', side_effect=self.exec))
        stack.enter_context(patch.object(subprocess, 'run', side_effect=self.execute))
        stack.enter_context(redirect_stdout(io.StringIO()))


def main(work):
    results = {}
    options = inputs(work)
    cold = options['cold_report']
    compiler = options['compiler'].read_bytes()
    directory, selected, ordinary = [work / key for key in ('api', 'selected', 'ordinary')]
    observed = Observe()
    packet_calls = []
    original = native.checked_entry

    def invoke(image, packet, capacity, workspace, bound):
        result, receipt = original(image, packet, capacity, workspace, bound)
        packet_calls.append([packet, capacity, workspace, bound, result, receipt])
        return result, receipt

    with ExitStack() as stack:
        observed.block(stack)
        stack.enter_context(patch.object(native, 'checked_entry', side_effect=invoke))
        executable = builder.build(directory, **options)
    need(executable == directory / EXECUTABLE and stat.S_IMODE(executable.stat().st_mode) == 0o500,
         'executable or mode')
    need(len(ORIGINAL) == 8, 'inventory')
    for path, row in ORIGINAL.items():
        target = directory / path
        need(pin(target) == row['sha256'] and target.stat().st_size == row['bytes']
             and target.read_bytes() == (ordinary / path).read_bytes() == (selected / path).read_bytes(),
             'historical ' + path)
    link = UNIT + '/link.json'
    need((directory/link).read_bytes() == (ordinary/link).read_bytes() == (selected/link).read_bytes(),
         'link receipt drift')
    info = read(directory / 'build.json')
    for key, value in read(ordinary / 'build.json').items():
        if key == 'source_sha256':
            value[PROGRAM] = pin(Path(PROGRAM))
        need(info[key] == read(selected / 'build.json')[key] == value, 'ordinary ' + key)
    proof = read(directory / 'native-pack/receipt.json')
    need(proof == info['native_build_receipt'] == read(selected / 'native-pack/receipt.json')
         and info['cold_report_sha256'] == pin(cold) and proof['fresh_abi_calls'] == list(IMAGES)
         and proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
         and not info['agent_store_replaced'], 'selected identity')
    need([r[0] for r in observed.executed] == observed.starts == order(), 'wrong command order')
    roles = dict(zip(IMAGES, (builder.STATIC_LINKER, builder.EMBED_SOURCE, builder.COMPONENT_TEMPLATES,
                              'examples/hia_bootstrap/sqlite_agent_cost_sequence.hepta'), strict=True))
    calls = [row for row in observed.executed if row[0] == OBSERVER]
    for (_, request, response), (label, path) in zip(calls, roles.items(), strict=True):
        source = Path(path).read_bytes()
        folder = directory / UNIT if label == UNIT else directory
        image = (folder / (label + '.image.bin')).read_bytes()
        need(request == b'HIAOBS02' + struct.pack('<6Q', len(compiler), len(source), 1<<20, 1<<20, 0, (1<<64)-1)
             + compiler + source and len(response) == 24 + len(source) + (2 << 20)
             and response[:16] == b'HIAOBR02' + len(image).to_bytes(8, 'little')
             and response[24:24+len(source)+(1<<20)] == source + image + b'\xa5' * ((1<<20) - len(image)),
             'ABI input or output tail')
    records = [r[2] for r in observed.executed if r[0] == FRAME]
    commands = [r[1:] for r in observed.executed if r[0] == COMMAND]
    need([row[0] for row in commands] == [b'A\x00', b'A\x01', b'E'+records[0], b'L'+b''.join(records[1:])],
         'frame inputs')
    need([p[0] for p in packet_calls] == [r[1] for r in commands], 'framer output must reach actual HIA image')
    need([p[1:4] for p in packet_calls] == [[65608, 0, 65608]] * 2 + [[1<<20, 0, 1<<20], [8<<20,16<<20,4<<20]],
         'original capacities')
    objects = [p[4][72:] for p in packet_calls[:2]] + [packet_calls[2][4]]
    for record, part in zip(records, [image, *objects], strict=True):
        need(record == struct.pack('<Q', len(part)) + part, 'length record')
    check_embed(commands[-2][1], image)
    check_link(commands[-1][1], objects)
    need(packet_calls[-1][4] == executable.read_bytes() and packet_calls[-1][5] == read(directory/link), 'link')
    results = {'ordered_sealed_commands': observed.starts, 'files': ORIGINAL, 'native_calls': len(calls),
               'guarded_component_calls': [p[5] for p in packet_calls], 'link_receipt_sha256': pin(directory/link),
               'unchanged_source': True, 'unused_tail_intact': True, 'native_packets_consumed': True}
    print(json.dumps({'schema': 'hepta.hia.native-store-cost-audit.v1', 'status': 'PASS',
                      'cold_report_sha256': pin(cold), 'compiler_sha256': digest(compiler),
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'results': results, 'hosted_frame_fallback': False, 'python_compiler_children': 0,
                      'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
