"""Observe the fresh sealed construction of each profile and compare the original byte streams."""
from contextlib import ExitStack
import fcntl
from hashlib import sha256
import json
from pathlib import Path
import stat
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from importlib import import_module
from tools.build_hia_json_preflight import CANDIDATES
from tools.hia_candidate_native_build import COMMAND as CANDIDATE
from tools.hia_filter_native_build import COMMAND, PROFILES
from tools.hia_runtime_manifest import PROGRAMS
from tools.hia_source_build_bootstrap import BUILDER, FRAME
from tools.hia_source_envelope import IMAGE as ENVELOPE

def need(condition, name):
    if not condition:
        raise ValueError(name)


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def pin(path):
    return digest(path.read_bytes())


def inputs(work):
    cold = work / 'cold1.json'
    gate = read(cold)
    need(gate['status'] == 'COLD_SELFHOST_REPLAY_PASS' and gate['qualification_wall_limit_seconds'] == 180
         and len(gate['checks']) == 11 and all(gate['checks'].values()), 'cold qualification')
    compiler = Path(read(Path(gate['nested_report']))['generations'][-1]['produced_image'])
    record = work / 'builder/build.json'
    return compiler, cold, {'source_builder_manifest': record, 'source_builder_manifest_sha256': pin(record)}


class Observe:
    def __init__(self):
        self.live = False
        self.runs = []
        self.starts = []
        sys.addaudithook(self.start)
        self.real = subprocess.run
        self.encoder = json.dumps

    def start(self, event, args):
        if event != 'subprocess.Popen' or not self.live:
            return
        path, argv, _, env = args
        need(path.startswith('/proc/self/fd/') and env == {'PATH': ''}
             and argv in ([path], [path, 'build']), 'hosted child')
        fd = int(path.rsplit('/', 1)[1])
        need(fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034)) & 15 == 15, 'unsealed executable')
        self.starts.append((pin(Path(path)), len(argv) == 2))

    def run(self, *args, **kwargs):
        n = len(self.starts)
        result = self.real(*args, **kwargs)
        need(len(self.starts) == n + 1 and kwargs['timeout'] == 20 and not result.returncode
             and not result.stderr, 'unobserved command, child failure or changed deadline')
        self.runs.append((kwargs['input'], result.stdout))
        return result

    def encode(self, value, *args, **kwargs):
        if type(value) is dict and 'image_path' in value and 'source_sha256' in value:
            raise AssertionError('host manifest rendering')
        return self.encoder(value, *args, **kwargs)

    def block(self, context, builder):
        self.live = True
        context.callback(setattr, self, 'live', False)
        for name in ('compile_stage', 'invoke'):
            context.enter_context(patch('tools.qualify_hia_selfhost.' + name, side_effect=AssertionError('host compile')))
        for name in ('compile_stage', 'invoke'):
            if hasattr(builder, name):
                context.enter_context(patch.object(builder, name, side_effect=AssertionError('host packer')))
        context.enter_context(patch.object(json, 'dumps', side_effect=self.encode))
        context.enter_context(patch.object(subprocess, 'run', side_effect=self.run))



def layout(row):
    if row['key'] == 'agent-slice':
        return [('agent-slice', ''), ('native-filter', 'filter/')]
    if row['key'] == 'elf-linker':
        return [('elf-linker', 'elf-linker/'), ('native-filter', 'native-filter/')]
    return [(row['key'], 'kernel/')]


def names(row):
    files = []
    for role, prefix in layout(row):
        files.extend([prefix + CANDIDATES[role][1] + '.image.bin', prefix + 'build.json', prefix + 'manifest.json'])
    if row['compiled_file']:
        files.append(row['compiled_file'])
    files.append(row['name'])
    if row['key'] == 'agent-slice':
        files.remove('manifest.json')
        files.extend(['filter-build.json', 'manifest.json'])
    else:
        files.append('build.json')
    return files


def compare(path, selected):
    for field, value in read(path).items():
        if field not in ('native_compile_receipt', 'native_packer_compile_receipt', 'native_pack_receipt'):
            need(value == selected[field], 'changed field ' + field)


def main(work):
    compiler, cold, options = inputs(work)
    original = read(Path(__file__).with_name('original.json'))
    observer = Observe()
    result = {}
    for row in original:
        profile = row['key']
        role = PROFILES[profile]
        builder = import_module('tools.build_hia_' + row['module'])
        folder = work / ('observed-' + row['module'])
        other = work / ('ordinary-' + row['module'])
        supplied = work / ('selected-' + row['module'])
        observer.runs.clear()
        observer.starts.clear()
        with ExitStack() as stack:
            observer.block(stack, builder)
            returned = builder.build(folder, compiler, cold, **options)
        executable = folder / row['name']
        need(returned == (folder / 'manifest.json' if profile == 'agent-slice' else executable), 'API return')
        candidate = [(ENVELOPE, False)] * 2 + [(BUILDER, True), (CANDIDATE, False), (BUILDER, True)]
        candidate += [(PROGRAMS['digest'], False)] * 3 + [(CANDIDATE, False)]
        expected = candidate * len(layout(row))
        if row['compiled_file']:
            expected += [(ENVELOPE, False)] * 2 + [(BUILDER, True)]
        expected += [(ENVELOPE, False)] * 3 + [(BUILDER, True), (COMMAND, False)]
        expected += [(ENVELOPE, False)] * 2 + [(BUILDER, True), (FRAME, False)]
        expected += [(COMMAND, False), (role.command, False)]
        calls = observer.runs
        need(len(calls) == len(expected) and observer.starts == expected, 'unexpected invocation order')
        for name in names(row):
            data = (folder / name).read_bytes()
            need(data == (supplied / name).read_bytes(), 'selected ' + name)
            if name.endswith('build.json'):
                compare(other / name, read(folder / name))
            else:
                need(data == (other / name).read_bytes(), 'ordinary ' + name)
        report = 'filter-build.json' if profile == 'agent-slice' else 'build.json'
        proof = read(folder / report)
        need(proof['python_compile_or_pack_fallback'] is False
             and proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
             and proof['source_builder_image_sha256'] == BUILDER and pin(executable) == row['image']
             and stat.S_IMODE(executable.stat().st_mode) == 0o700, 'selected identity')
        observed = []
        manifests = {}
        for i, (candidate_name, prefix) in enumerate(layout(row)):
            root = folder / prefix
            rec = read(root / 'native-source-builder/receipt.json')
            observed.extend(rec['commands'][:-1] + rec['runtime_digest_receipt']['commands'] + rec['commands'][-1:])
            manifest = root / 'manifest.json'
            need(rec['candidate'] == candidate_name and rec['python_compile_or_manifest_fallback'] is False
                 and calls[9*i+8][1] == manifest.read_bytes(), 'manifest selection')
            manifests[candidate_name] = pin(manifest)
            if i == 0:
                kernel = (root / read(manifest)['image_path']).read_bytes()
            else:
                pack = (root / read(manifest)['image_path']).read_bytes()
        if row['compiled_file']:
            pack = (folder / row['compiled_file']).read_bytes()
        packet = read(folder / 'native-pack/receipt.json')
        need(packet == proof['native_pack_receipt'] and packet['kind'] == profile
             and packet['host_pack_child_retained'] is False and packet['python_compiler_children_started'] == 0,
             'pack receipt')
        for command in packet['commands']:
            label = command['label']
            if command['operation'] == 'build':
                envelope = packet['source_envelopes'][label]
                need(envelope['profile'] == {'packer': 'P', 'helpers': 'H', 'cli': 'P'}[label]
                     and envelope['wire_sha256'] == command['input_sha256']
                     and envelope['hosted_wire_fallback'] is False, 'envelope profile')
                observed.extend(envelope['commands'])
            observed.append(command)
        for command, (stdin, stdout) in zip(observed, calls, strict=True):
            need(command['kernel_seals'] & 15 == 15 and command['wall_limit_seconds'] == 20
                 and command['returncode'] == 0, 'unsealed or failed receipt')
            left = command['stdin']['sha256'] if 'stdin' in command else command['input_sha256']
            right = command['stdout']['sha256'] if 'stdout' in command else command['output_sha256']
            need(left == digest(stdin) and right == digest(stdout), 'command bytes')
        frame = (other / row['frame_file']).read_bytes()
        code = executable.read_bytes()
        source = (Path('examples/hia_bootstrap') / (row['packer'] + '.hepta')).read_bytes()
        need(calls[-7][0] == b'P' + row['tag'].encode() + source
             and calls[-7][1].split(b'\n', 1)[1] == source.split(b'\n', 1)[1]
             and calls[-6][0] == b'L' + calls[-7][1] and calls[-3][0] == b'L' + kernel
             and calls[-2][0] == b'F' + row['tag'].encode() + calls[-3][1]
             and calls[-2][1] == calls[-1][0] == frame and calls[-1][1] == code
             and packet['executable_sha256'] == digest(code), 'compile and pack handoff')
        need(digest(pack) == row['compiled'] and digest(frame) == row['frame']
             and len(code) == row['size'] and len(kernel) == row['extent']
             and role.command == row['cli'], 'reference drift')
        result[profile] = {'image_bytes': len(code), 'image_sha256': digest(code), 'frame_sha256': digest(frame),
                           'kernel_sha256': digest(kernel), 'packer_sha256': digest(pack),
                           'native_children': len(calls), 'manifests': manifests}
    need(set(PROFILES) == set(result) and len(original) == len(result), 'profile coverage')
    print(json.dumps({'schema': 'hepta.hia.native-filter-comparison.v1', 'status': 'PASS',
                      'profiles': result, 'cold_elapsed_ns': read(cold)['wall_elapsed_ns'],
                      'cold_report_sha256': pin(cold), 'compiler_sha256': pin(compiler),
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'framer_sha256': COMMAND, 'compile_pack_or_manifest_fallback': False,
                      'host_validation_and_publication': True, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
