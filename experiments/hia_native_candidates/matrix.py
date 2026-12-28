"""Build and independently compare all 54 original candidates through the formal function."""
from contextlib import ExitStack
import fcntl
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from tools import build_hia_json_preflight as builder
from tools.hia_candidate_native_build import COMMAND, PROGRAM, IMAGES
from tools.hia_runtime_manifest import PROGRAMS
from tools.hia_source_build_bootstrap import BUILDER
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
        if type(value) is dict and value.keys() == {'compiler_sha256', 'image_sha256', 'source_sha256',
                                                    'image_path', 'schema'}:
            raise AssertionError('host manifest rendering')
        return self.encoder(value, *args, **kwargs)

    def block(self, context):
        self.live = True
        context.callback(setattr, self, 'live', False)
        for name in ('compile_stage', 'invoke'):
            context.enter_context(patch('tools.qualify_hia_selfhost.' + name, side_effect=AssertionError('host compile')))
        context.enter_context(patch.object(json, 'dumps', side_effect=self.encode))
        context.enter_context(patch.object(subprocess, 'run', side_effect=self.run))


def main(work):
    compiler, cold, options = inputs(work)
    original = Path(__file__).with_name('original.json')
    need(pin(original) == 'cbe0ed848f87d2104d11d93a9acb8edac2849e13f7fd2e48210d7879cd5fc9ea',
         'changed historical reference')
    expected = read(original)
    delta = Path(__file__).with_name('bswap_reference.json')
    expected['machine-encoding'] = read(delta)
    keys = sorted(builder.CANDIDATES)
    need(len(keys) == 54 and set(keys) == set(expected) == set(IMAGES), 'candidate coverage')
    observation = Observe()
    rows = {}
    for kind in ('ordinary', 'selected'):
        (work / kind).mkdir(mode=0o700)
    for i, key in enumerate(keys, 1):
        name, protocol = builder.CANDIDATES[key]
        regular = work / 'ordinary' / key
        native = work / 'selected' / key
        a = builder.build(regular, compiler, cold, candidate=key)
        old = read(regular / 'build.json')
        observation.starts.clear()
        observation.runs.clear()
        with ExitStack() as stack:
            observation.block(stack)
            b = builder.build(native, compiler, cold, candidate=key, **options)
        report = read(native / 'build.json')
        assembly = Path('examples/hia_bootstrap/' + name + '.hepta').read_bytes()
        image = native / (protocol + '.image.bin')
        need(a.read_bytes() == b.read_bytes() and read(b) == report['manifest']
             and (regular / image.name).read_bytes() == image.read_bytes()
             and (regular / (protocol + '.input.bin')).read_bytes() == assembly, 'different original ' + key)
        for field, value in old.items():
            if field != 'native_compile_receipt':
                need(report[field] == value, 'different product property ' + field)
        summary = {'source': name, 'protocol': protocol, 'version': read(b)['schema'][-1],
                   'image_sha256': pin(image), 'image_bytes': image.stat().st_size, 'manifest_sha256': pin(b)}
        need(summary == expected[key], 'reference tree changed ' + key)
        cli = work / ('cli-' + key)
        if cli.exists():
            need((cli / 'manifest.json').read_bytes() == b.read_bytes()
                 and (cli / image.name).read_bytes() == image.read_bytes(), 'CLI differs ' + key)
        commands = native / 'native-source-builder'
        runtime = native / 'native-runtime-manifest'
        proof = report['native_compile_receipt']
        need(proof == read(commands / 'receipt.json') and proof['role'] == i and proof['candidate'] == key
             and proof['status'] == 'VERIFIED_BEFORE_PUBLICATION' and proof['manifest_sha256'] == pin(b)
             and proof['runtime_digest_receipt'] == read(runtime / 'receipt.json')
             and report['python_compile_or_manifest_fallback'] is False
             and report['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
             and report['source_builder_image_sha256'] == BUILDER, 'native receipt ' + key)
        calls = observation.runs
        sha = PROGRAMS['digest']
        route = [(ENVELOPE, False)] * 2 + [(BUILDER, True), (COMMAND, False), (BUILDER, True)]
        need(observation.starts == route + [(sha, False)] * 3 + [(COMMAND, False)] and len(calls) == 9,
             'native process sequence ' + key)
        ordered = proof['commands'][:-1] + proof['runtime_digest_receipt']['commands'] + proof['commands'][-1:]
        need([row['label'] for row in ordered] ==
             ['length', 'envelope', 'command', 'source', 'candidate', 'compiler', 'image', 'source', 'manifest'],
             'receipt operation sequence')
        for index, (row, (stdin, stdout)) in enumerate(zip(ordered, calls, strict=True)):
            r = 5 <= index < 8
            folder = (runtime if r else commands) / row['label']
            need((folder / 'stdout.bin').read_bytes() == stdout and (folder / 'stderr.bin').read_bytes() == b''
                 and row['stdout']['sha256'] == digest(stdout) and row['returncode'] == 0
                 and row['kernel_seals'] & 15 == 15 and row['wall_limit_seconds'] == 20,
                 'captured output ' + key)
            if r:
                need(row['input_sha256'] == digest(stdin) and row['image_sha256'] == sha
                     and stdout == sha256(stdin).digest(), 'native digest ' + key)
            else:
                need(row['stdin']['sha256'] == digest(stdin) and (folder / 'stdin.bin').read_bytes() == stdin
                     and row['executable_sha256'] == observation.starts[index][0], 'captured input ' + key)
        tag = bytes([i])
        need(calls[0][0] == b'L' + Path(PROGRAM).read_bytes() and calls[1][0] == b'P' + calls[0][1]
             and calls[2][0] == calls[1][1] and calls[3][0] == b'W' + tag + assembly
             and calls[4][0] == calls[3][1] and calls[4][1].endswith(image.read_bytes())
             and [data for data, _ in calls[5:8]] == [compiler.read_bytes(), image.read_bytes(), assembly]
             and calls[8][0] == b'M' + tag + b''.join(out for _, out in calls[5:8])
             and calls[8][1] == b.read_bytes(), 'HIA build handoff ' + key)
        rows[key] = {'source_sha256': digest(assembly), 'wire_sha256': digest(calls[3][1]),
                     'manifest_sha256': pin(b), 'image_sha256': pin(image), 'native_commands': len(calls)}
        print(i, key, file=sys.stderr, flush=True)
    gate = read(cold)
    print(json.dumps({'schema': 'hepta.hia.native-candidate-comparison.v1', 'status': 'PASS',
                      'reference_sha256': pin(original), 'encoder_reference_sha256': pin(delta),
                      'cold_elapsed_ns': gate['wall_elapsed_ns'], 'cold_report_sha256': pin(cold),
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'cold_checks': 11, 'roles': rows, 'verified_native_commands': 9 * len(rows),
                      'compile_or_manifest_fallback': False, 'command_sha256': COMMAND,
                      'source_builder_sha256': BUILDER, 'compiler_sha256': pin(compiler),
                      'hosted_verification_and_publication': True, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
