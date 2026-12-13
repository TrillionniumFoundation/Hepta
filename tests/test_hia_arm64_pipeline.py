"""Source and actual-process controls for the complete HIA ARM64 object caller."""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import sys
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tests.test_hia_arm64_scalar import scalar_document
from tests.test_hia_arm64_object_container_native import hosted_object
from tools import generate_hia_arm64_pipeline as author

ROOT = Path(__file__).resolve().parents[1]
TARGETS = ('aarch64-linux-android', 'arm64-apple-macos13')


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


class Arm64PipelineSourceTests(unittest.TestCase):
    def test_all_sources_regenerate_and_carrier_has_five_distinct_native_calls(self):
        for kind, name in (('input', author.INPUT), ('join', author.JOIN), ('packer', author.PACKER)):
            raw = (ROOT / name).read_bytes()
            self.assertEqual(render_assembly(author.document(kind)).encode(), raw)
            self.assertEqual(render_assembly(assemble_program(raw).as_dict()).encode(), raw)
        template, holes = author.template()
        self.assertEqual(set(holes), set(author.ROLES))
        self.assertEqual(len(set(holes.values())), 5)
        self.assertLessEqual(len(template), 4096)
        self.assertEqual(template[:4], b'\x7fELF')
        for at in holes.values():
            self.assertEqual(template[at - 1:at + 4], b'\xe8' + bytes(4))

    def test_container_input_has_complete_refusal_before_output_effects(self):
        program = assemble_program((ROOT / author.JOIN).read_bytes())
        fn = program.as_dict()['functions'][0]
        original = bytearray(2736)
        struct.pack_into('<8Q', original, 0, author.INPUT_MAGIC, 624, 5, 1, 0, 0, 0, 0)
        original[64:69] = b'entry'
        struct.pack_into('<2Q', original, 256, 4, 16)
        original[272:276] = b'\xc0\x03\x5f\xd6'
        original[276:] = b'\xa5' * (2464 - 4)

        def call(raw, out_size=2720, work_size=8):
            owners = [_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(b'\xcc' * out_size)),
                      _Owner(-3, bytearray(b'\x55' * work_size))]
            machine = _Machine(program, 4_000_000, 16 << 20, None, 128)
            status = machine.invoke(fn, [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])[0]
            self.assertEqual(bytes(owners[0].data), raw)
            self.assertEqual(machine.resources()['live_owners'], 0)
            self.assertEqual(machine.resources()['live_local_loans'], 0)
            return status, bytes(owners[1].data), bytes(owners[2].data)

        count, out, work = call(bytes(original))
        expected = struct.pack('<8Q', author.OBJECT_MAGIC, 1, 5, 4, 0, 0, 0, 0) + b'entry\xc0\x03\x5f\xd6'
        self.assertEqual(count, len(expected))
        self.assertEqual(out, expected + b'\xcc' * (2720 - len(expected)))
        self.assertEqual(work, b'\x55' * 8)
        bad = []
        for offset, value in ((0, 0), (8, 623), (8, 625), (8, 30433), (16, 0),
                              (16, 129), (24, 0), (24, 3), (24, (1 << 32) + 1),
                              (32, 1), (40, 1), (48, 1), (56, 1),
                              (256, 0), (256, 3), (256, 2468), (264, 0), (264, 17), (264, 576)):
            raw = bytearray(original); struct.pack_into('<Q', raw, offset, value); bad.append(bytes(raw))
        for offset, value in ((64, 48), (66, 255), (69, 1), (255, 1), (2735, 0)):
            raw = bytearray(original); raw[offset] = value; bad.append(bytes(raw))
        bad += [bytes(original[:-1]), bytes(original) + b'\0']
        for raw in bad:
            with self.subTest(bytes=len(raw), digest=sha256(raw).hexdigest()):
                status, out, work = call(raw)
                self.assertEqual(status, 0xfffffffd)
                self.assertEqual(out, b'\xcc' * 2720)
                self.assertEqual(work, b'\x55' * 8)
        for out_size, work_size in ((2719, 8), (2721, 8), (2720, 7), (2720, 9)):
            status, out, work = call(bytes(original), out_size, work_size)
            self.assertEqual(status, 0xfffffffd)
            self.assertEqual(out, b'\xcc' * out_size)
            self.assertEqual(work, b'\x55' * work_size)


@unittest.skipUnless(os.environ.get('HIA_CURRENT_ARM64_PIPELINE'), 'requires a freshly built native ARM64 pipeline')
class Arm64PipelineNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output = Path(os.environ['HIA_CURRENT_ARM64_PIPELINE']).resolve(strict=True)
        cls.report = json.loads((cls.output / 'pipeline.json').read_bytes())
        if (cls.report['schema'] != 'hepta.hia.current-arm64-pipeline.v1'
                or cls.report['whole_cold_qualified'] is not False
                or cls.report['target_native_execution_qualified'] is not False):
            raise AssertionError('current ARM64 pipeline qualification scope differs')
        cls.executable = cls.output / 'hia-arm64-scalar-object'
        cls.raw = cls.executable.read_bytes()
        if sha256(cls.raw).hexdigest() != cls.report['executable']['sha256']:
            raise AssertionError('actual ARM64 pipeline image differs')
        for name, row in cls.report['inputs'].items():
            raw = (ROOT / name).read_bytes()
            if len(raw) != row['bytes'] or sha256(raw).hexdigest() != row['sha256']:
                raise AssertionError('actual ARM64 pipeline input changed: ' + name)
        cls.calls = 0
        cls.observed = []

    def invoke(self, raw, args, expected):
        from tools.hia_native_prepare_process import capture
        type(self).calls += 1
        label = 'native-' + str(self.calls)
        trace = self.output / (label + '.exec.trace')
        command = ['/usr/bin/strace', '-f', '-qq', '-s', '512', '-e', 'trace=execve,execveat',
                   '-o', str(trace), '--', str(self.executable), *args]
        environment = {'PATH': '', 'LANG': 'C', 'LC_ALL': 'C'}
        # The existing owner requires nonempty request words. An observation-
        # side exec wrapper transports the one empty-argv control without
        # changing that owner. The target's entire process tree is still traced.
        empty_argument_observer = any(arg == '' for arg in args)
        if empty_argument_observer:
            code = 'import os; os.execve(' + repr(command[0]) + ', ' + repr(command) + ', ' + repr(environment) + ')'
            command = [sys.executable, '-I', '-S', '-B', '-c', code]
        process, receipt = capture(command, cwd=self.output, env=environment,
                                   output=self.output, label=label, raw=raw, timeout=30)
        self.assertEqual(process.returncode, expected)
        self.assertEqual(process.stderr, b'')
        self.assertTrue(receipt['cleanup']['complete'])
        self.assertTrue(receipt['cleanup']['observed_echild'])
        self.assertEqual(receipt.get('terminated_descendants'), 0)
        if expected == 0:
            self.assertTrue(receipt['preparation_completed'])
        else:
            self.assertEqual(process.stdout, b'')
        executions = re.findall(r'execve\("([^"\n]+)"', trace.read_text())
        self.assertEqual(executions, [str(self.executable)])
        self.assertNotIn('execveat(', trace.read_text())
        self.assertEqual(self.executable.read_bytes(), self.raw)
        self.observed.append({'argv': args, 'stdin_sha256': sha256(raw).hexdigest(), 'returncode': expected,
            'empty_argument_observer': empty_argument_observer,
            'stdout': {'bytes': len(process.stdout), 'sha256': sha256(process.stdout).hexdigest()},
            'owner_receipt_sha256': receipt['receipt_sha256'], 'exec_trace_sha256': sha256(trace.read_bytes()).hexdigest()})
        (self.output / 'native-observations.json').write_text(json.dumps(self.observed, indent=2, sort_keys=True) + '\n')
        return process.stdout

    def test_all_scalar_widths_and_boundaries_match_both_independent_object_formats(self):
        rows = [scalar_document(typ, count=count, operations=ops)
                for typ, count, ops in (('u8', 1, 6), ('u32', 2, 4), ('u64', 2, 4),
                                       ('u8', 0, 1), ('u32', 6, 64), ('u64', 6, 64))]
        rows += [scalar_document('u64', name='a' * 128), scalar_document('u8', name='_entry')]
        for document in rows:
            checked = verify_program(document)
            for target in TARGETS:
                wanted = hosted_object(checked, target).object_bytes
                with self.subTest(target=target, document=sha256(wire(document)).hexdigest()):
                    self.assertEqual(self.invoke(wire(document), [target], 0), wanted)

    def test_raw_json_unicode_spelling_and_whitespace_preserve_exact_objects(self):
        document = scalar_document('u64', name='entry')
        raw = wire(document)
        escaped = raw.replace(b'"entry"', b'"\\u0065ntry"')
        formatted = json.dumps(document, indent=3).encode()
        for target in TARGETS:
            expected = hosted_object(verify_program(document), target).object_bytes
            for spelling in (raw, escaped, formatted):
                self.assertEqual(self.invoke(spelling, [target], 0), expected)

    def test_invalid_core_and_outside_scalar_domain_publish_no_object(self):
        rows = [b'', b'{', b'{}', b'null', b'[]', b'{"schema":1,"schema":2}',
                wire(scalar_document(count=7)), wire(scalar_document(operations=65))]
        for mutate in ('undefined-value', 'wrong-return', 'wrong-entry', 'effects', 'second-function', 'v9'):
            document = scalar_document(); fn = document['functions'][0]; block = fn['blocks'][0]
            if mutate == 'undefined-value': block['ops'][1]['args'][0] = 'missing'
            elif mutate == 'wrong-return': block['term']['values'] = ['missing']
            elif mutate == 'wrong-entry': fn['entry'] = 'missing'
            elif mutate == 'effects': fn['effects'] = ['read']
            elif mutate == 'second-function': document['functions'].append(deepcopy(fn))
            else: document['schema'] = 'hepta.hia.program.v9'
            rows.append(wire(document))
        for raw in rows:
            with self.subTest(source=sha256(raw).hexdigest()):
                self.invoke(raw, [TARGETS[0]], 2)

    def test_closed_argv_and_original_input_limit_precede_publication(self):
        raw = wire(scalar_document())
        for args in ([], ['android'], ['aarch64-linux-android21'], ['arm64-apple-ios16'],
                     [TARGETS[0], 'extra'], [''], [TARGETS[0] + 'x']):
            self.invoke(raw, args, 64)
        self.invoke(b' ' * (author.WIRE_LIMIT + 1), [TARGETS[0]], 3)
