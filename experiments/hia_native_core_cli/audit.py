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
from tools import build_hia_core_json_cli as builder
from tools.hia_candidate_native_build import COMMAND as CANDIDATE
from tools.hia_core_json_native_build import COMMAND, PACK_COMMAND, PACK_IMAGE, PROFILES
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
        if type(value) is dict and value.get('schema') in (
                'hepta.hia.program-selfhost-compiler.v1', 'hepta.hia.core-json-frontend-native.v1'):
            raise AssertionError('host manifest rendering')
        return self.encoder(value, *args, **kwargs)

    def block(self, context):
        self.live = True
        context.callback(setattr, self, 'live', False)
        for name in ('compile_stage', 'invoke'):
            context.enter_context(patch('tools.qualify_hia_selfhost.' + name, side_effect=AssertionError('host compile')))
        for name in ('compile_stage', 'invoke'):
            context.enter_context(patch.object(builder, name, side_effect=AssertionError('host packer')))
        context.enter_context(patch.object(json, 'dumps', side_effect=self.encode))
        context.enter_context(patch.object(subprocess, 'run', side_effect=self.run))



def main(work):
    compiler, cold, options = inputs(work)
    original = read(Path(__file__).with_name('original.json'))
    observer = Observe()
    result = {}
    for profile, (tag, product) in PROFILES.items():
        folder = work / ('observed-' + profile)
        other = work / ('ordinary-' + profile)
        supplied = work / ('selected-' + profile)
        observer.runs.clear()
        observer.starts.clear()
        with ExitStack() as stack:
            observer.block(stack)
            executable = builder.build(folder, compiler, cold, output_profile=profile, **options)
        expected = [(ENVELOPE, False)] * 2 + [(BUILDER, True), (CANDIDATE, False), (BUILDER, True)]
        digest_call = (PROGRAMS['digest'], False)
        expected += [digest_call] * 3 + [(CANDIDATE, False)]
        expected += [(ENVELOPE, False)] * 2 + [(BUILDER, True)]
        expected += [(ENVELOPE, False)] * 3 + [(BUILDER, True), (COMMAND, False)]
        expected += [(ENVELOPE, False)] * 2 + [(BUILDER, True), (FRAME, False), (FRAME, False)]
        expected += [(COMMAND, False), (PACK_COMMAND, False)]
        names = ['hia-core-json', 'frontend/core-json-frontend.image.bin', 'frontend/manifest.json',
                 'native-packer.image.bin']
        if profile == 'elf':
            expected += [digest_call] * 9 + [(COMMAND, False)]
            names.append('compiler-manifest.json')
        else:
            need(not any((d / 'compiler-manifest.json').exists() for d in (other, supplied, folder)),
                 'unexpected compiler selection')
        calls = observer.runs
        need(len(calls) == len(expected) and observer.starts == expected, 'unexpected invocation order')
        for name in names:
            need((other / name).read_bytes() == (supplied / name).read_bytes() == (folder / name).read_bytes(), name)
        proof = read(folder / 'build.json')
        need((supplied / 'build.json').read_bytes() == (folder / 'build.json').read_bytes()
             and proof['python_compile_or_pack_fallback'] is False and not proof['production_activated']
             and proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
             and proof['source_builder_image_sha256'] == BUILDER and pin(executable) == product
             and stat.S_IMODE(executable.stat().st_mode) == 0o700, 'selected identity')
        for field, value in read(other / 'build.json').items():
            if field not in ('native_compile_receipt', 'native_pack_receipt'):
                need(value == proof[field], 'changed field ' + field)
        candidate = read(folder / 'frontend/native-source-builder/receipt.json')
        observed = candidate['commands'][:-1] + candidate['runtime_digest_receipt']['commands']
        observed.extend(candidate['commands'][-1:])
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
        if profile == 'elf':
            observed.extend(proof['native_selection_digests']['commands'])
            observed.append(proof['native_selection_command'])
        for row, (stdin, stdout) in zip(observed, calls, strict=True):
            need(row['kernel_seals'] & 15 == 15 and row['wall_limit_seconds'] == 20
                 and row['returncode'] == 0, 'unsealed or failed receipt')
            left = row['stdin']['sha256'] if 'stdin' in row else row['input_sha256']
            right = row['stdout']['sha256'] if 'stdout' in row else row['output_sha256']
            need(left == digest(stdin) and right == digest(stdout), 'command bytes')
        front = (folder / names[1]).read_bytes()
        pack = (folder / names[3]).read_bytes()
        frame = (other / 'native-pack.input.bin').read_bytes()
        code = executable.read_bytes()
        source = builder.SOURCE.read_bytes()
        need(calls[8][1] == (folder / names[2]).read_bytes()
             and calls[9][0] == b'L' + source and calls[11][1].endswith(pack)
             and calls[16][0] == b'P' + source and calls[16][1].split(b'\n', 1)[1] == source.split(b'\n', 1)[1]
             and calls[17][0] == b'L' + calls[16][1] and calls[20][0] == b'L' + front
             and calls[21][0] == b'L' + compiler.read_bytes()
             and calls[22][0] == b'F' + bytes([tag]) + calls[20][1] + calls[21][1]
             and calls[22][1] == calls[23][0] == frame and calls[23][1] == code
             and packet['executable_sha256'] == digest(code), 'compile and pack handoff')
        if profile == 'elf':
            rows = [cold.read_bytes(), compiler.read_bytes(), code, front, pack]
            from hepta.hia_program_selfhost import SOURCE_FILES
            rows.extend(Path(name).read_bytes() for name in sorted(SOURCE_FILES))
            need(calls[24:33] == [(r, sha256(r).digest()) for r in rows]
                 and calls[33][0] == b'M' + b''.join(sha256(r).digest() for r in rows) + code
                 and calls[33][1] == (folder / 'compiler-manifest.json').read_bytes()
                 and proof['compiler_manifest_sha256'] == digest(calls[33][1]), 'native selection handoff')
        row = {'image_bytes': len(code), 'image_sha256': digest(code), 'frame_sha256': digest(frame),
               'compiler_sha256': pin(compiler), 'frontend_sha256': digest(front), 'packer_sha256': digest(pack)}
        need(row == original[profile] and digest(pack) == PACK_IMAGE, 'reference drift')
        result[profile] = {**row, 'native_children': len(calls),
                           'published_compiler_selection': profile == 'elf'}
    print(json.dumps({'schema': 'hepta.hia.native-core-json-comparison.v1', 'status': 'PASS',
                      'profiles': result, 'cold_elapsed_ns': read(cold)['wall_elapsed_ns'],
                      'cold_report_sha256': pin(cold), 'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'classic_selection_sha256': pin(work / 'selected-elf/compiler-manifest.json'),
                      'framer_sha256': COMMAND, 'packer_command_sha256': PACK_COMMAND,
                      'compile_pack_or_selection_fallback': False, 'host_validation_and_publication': True,
                      'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
