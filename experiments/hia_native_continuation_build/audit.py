"""Observe real selected HIA work, including the two original bounded packer transports."""
from contextlib import ExitStack
import json
from pathlib import Path
import stat
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from experiments.hia_native_filters.audit import (
    Observe as Base, inputs, need, read, digest, pin, BUILDER, ENVELOPE, PROGRAMS)
from hepta.hia_agent_contract import CONTINUATION_BUILD_FILES
from hepta.hia_sha256_stream_native import NativeSha256Stream
from tools import build_hia_native_continuation as builder
from tools.hia_continuation_native_build import (
    COMMAND, PROGRAM, KERNELS, RUNTIME, TAGS, STREAM, STREAM_IMAGE, ROOT, verify_manifest)
from tools.hia_machine_native_build import BACKEND_COMMAND, COMMAND as CONTROL
from tools.hia_release_native_pack import _images

ORIGINAL = read(Path(__file__).with_name('original.json'))
GUARD = (pin(ROOT / 'tools/hia_continuation_pack_child.py'), False)
CHILD = str(ROOT / 'tools/hia_continuation_pack_child.py')
UNITS = {'core-lowering': 33, 'core-emitter': 9, 'byte-wrapper': 9, 'machine-object': 13,
         'execution-observation': 8}


class Observe(Base):
    def __init__(self):
        super().__init__()
        self.streams = []
        self.sha = NativeSha256Stream.digest

    def start(self, event, args):
        if event == 'subprocess.Popen' and self.live and args[0] == sys.executable:
            _, argv, _, env = args
            need(env == {'PATH': ''} and len(argv) == 6
                 and argv[:5] == [sys.executable, '-B', '-E', '-s', CHILD]
                 and Path(argv[5]).name in ('inprocess.pack.request.json', 'subprocess.pack.request.json'),
                 'unexpected hosted child')
            self.starts.append(GUARD)
            return
        super().start(event, args)

    def run(self, *args, **kwargs):
        if args[0][0] != sys.executable:
            return super().run(*args, **kwargs)
        n = len(self.starts)
        result = self.real(*args, **kwargs)
        need(len(self.starts) == n+1 and self.starts[-1] == GUARD and kwargs['timeout'] == 20
             and result.returncode == 0, 'bounded HIA packer execution')
        self.runs.append((Path(args[0][-1]).read_bytes(), None))
        return result

    def encode(self, value, *args, **kwargs):
        if type(value) is dict and ('unit_manifests' in value or 'policy_bundle' in value):
            raise AssertionError('host-rendered runtime bundle')
        return super().encode(value, *args, **kwargs)

    def hash(self, state, raw):
        result = self.sha(state, raw)
        need(result.hex() == digest(raw), 'native digest output')
        self.streams.append((raw, result))
        return result

    def block(self, context, module):
        super().block(context, module)
        context.enter_context(patch.object(module, 'pack_input', side_effect=AssertionError('host header')))
        context.enter_context(patch.object(NativeSha256Stream, 'digest', autospec=True, side_effect=self.hash))


def compare(folder, kind):
    for name, reference in ORIGINAL[kind].items():
        path = folder / name
        need(pin(path) == reference['sha256'] and path.stat().st_size == reference['bytes'], 'changed ' + name)
        if name in ('continuation.native', 'continuation.image.bin'):
            need(stat.S_IMODE(path.stat().st_mode) == (0o500 if name.endswith('native') else 0o400), 'mode')
    return {k: row['sha256'] for k, row in ORIGINAL[kind].items() if '/' not in k}


def observed(original, observer, options, work, results):
    def build(*args, **kwargs):
        if len(args) < 3 or args[2] != work / 'cold1.json':
            return original(*args, **kwargs)
        kind = kwargs.get('kind', 'execution-observation')
        folder = args[0]
        selected = work / ('selected-' + kind)
        observer.starts.clear()
        observer.runs.clear()
        observer.streams.clear()
        with ExitStack() as stack:
            observer.block(stack, builder)
            path = original(*args, **kwargs, **options)
        expected = 'inprocess-manifest.json' if kwargs.get('in_process') else 'manifest.json'
        need(path == folder / expected and kind not in results, 'transport choice or repeated family')
        identities = compare(folder, kind)
        need(identities == compare(selected, kind), 'CLI and API outputs')
        report = read(folder / 'build.json')
        proof = read(folder / 'native-pack/receipt.json')
        need(proof == report['native_manifest_receipt'] and proof['kind'] == kind
             and not proof['hosted_pack_input_fallback'] and not proof['hosted_manifest_fallback']
             and proof['python_compiler_children_started'] == 0
             and proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
             and proof['stream_image_sha256'] == STREAM_IMAGE
             and not report['whole_native_delivery_qualified'] and not report['production_activated'], 'provenance')
        envelope = [(ENVELOPE, False)]*2 + [(BUILDER, True)]
        sha = (PROGRAMS['digest'], False)
        unit = (BACKEND_COMMAND if kind in ('core-lowering', 'core-emitter', 'byte-wrapper') else CONTROL, False)
        sequence = envelope + [sha] + (envelope + [sha, sha, unit])*UNITS[kind] + [sha, unit]
        policy_count = len(sequence)
        count = 2 if kind == 'execution-observation' else 1
        sequence += envelope*5 + [(COMMAND, False)] + [GUARD, (COMMAND, False)]*count
        need(observer.starts == sequence and len(observer.runs) == len(sequence)
             and proof['hosted_guard_children'] == count, 'incomplete native process coverage')
        calls = observer.runs[policy_count:]
        flat = [('cli', PROGRAM, COMMAND), ('stream', STREAM, STREAM_IMAGE)]
        flat.extend((name, 'examples/hia_bootstrap/'+name+'.hepta', value) for name, value in KERNELS.items())
        for i, (name, source, image) in enumerate(flat):
            raw = Path(source).read_bytes()
            a, b, c = calls[3*i:3*i+3]
            need(a[0] == b'L'+raw and b[0] == b'P'+a[1] and c[0] == b[1]
                 and digest(_images(c[1], {'cli': raw})['cli']) == image, 'flat source or compiler handoff')
            row = proof['source_envelopes'][name]
            need(row['wire_sha256'] == digest(c[0]) and not row['hosted_wire_fallback'], 'wire identity')
        for row, (stdin, stdout) in zip(proof['commands'], calls[2:15:3] + calls[15::2], strict=True):
            need(row['kernel_seals'] & 15 == 15 and row['wall_limit_seconds'] == 20 and row['returncode'] == 0
                 and row['input_sha256'] == digest(stdin) and row['output_sha256'] == digest(stdout), 'child custody')
        files = folder / 'policy'
        base = files / 'manifest.json'
        members = [folder / 'continuation_policy/continuation_policy.image.bin']
        units = read(base)['unit_manifests']
        for name in sorted(units, key=lambda x: (not x.endswith('_pool'), x)):
            member = files / units[name]
            members.append(member.parent / read(member)['image_path'])
        lengths = b''.join(p.stat().st_size.to_bytes(8, 'little') for p in members)
        need(calls[15][0] == bytes([TAGS[kind]])+lengths
             and calls[15][1]+b''.join(p.read_bytes() for p in members) == (folder / 'pack.input').read_bytes(),
             'packet bytes')
        resources = sorted(CONTINUATION_BUILD_FILES) + sorted(RUNTIME)
        expected_data = [args[1].read_bytes(), base.read_bytes(), *(Path(p).read_bytes() for p in resources)]
        for i, row in enumerate(report['native_pack_receipts']):
            transport, guard = row['transport'], row['receipt']
            process = transport == 'subprocess'
            request = json.loads(calls[16+2*i][0])
            raw = (folder / ('continuation.native' if process else 'continuation.image.bin')).read_bytes()
            expected_data.append(raw)
            need(request['capacity'] == 64 << 20 and guard['input_bytes'] == (folder / 'pack.input').stat().st_size
                 and guard['limits']['input_bytes'] == guard['limits']['output_bytes'] == 64 << 20
                 and guard['limits']['cpu_seconds'] == 10 and guard['limits']['address_bytes'] == 512 << 20
                 and guard['forbidden_compiler_modules_loaded'] == [] and guard['core_u32'] == len(raw)
                 and all(guard[key] is True for key in ('source_unchanged', 'input_pages_read_only',
                                                       'output_tail_unchanged', 'buffer_redzones_unchanged')), 'guard')
            wire = (folder / ('manifest.json' if process else 'inprocess-manifest.json')).read_bytes()
            verify_manifest(wire, json.loads(wire))
            keys = b''.join(bytes.fromhex(digest(blob)) for blob in [expected_data[0], raw, *expected_data[1:11]])
            need(calls[17+2*i] == (bytes([11 if process else TAGS[kind]+5])+keys, wire), 'manifest handoff')
        need(len(report['native_pack_receipts']) == count
             and [raw for raw, _ in observer.streams] == expected_data, 'stream inputs')
        results[kind] = {'identities': identities, 'sealed_children': len(sequence)-count, 'guard_children': count,
                         'native_stream_calls': len(observer.streams)}
        return path
    return build
