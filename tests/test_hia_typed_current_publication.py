"""Actual process/descriptor controls for pending typed source observation.

The process fixture uses the system byte copier; its output is not HIA code.
Synthetic packet/checkout data never constitutes a native contract, cold run,
or publication. The production entry must retain the real original producer.
"""
from copy import deepcopy
from contextlib import redirect_stdout
from hashlib import sha256
import ast
import io
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from tools import derive_hia_typed_current_publication as current
from tools import hia_native_prepare_process as adapter
from tools import hia_selfhost_process_owner as owner

ROOT = Path(__file__).resolve().parents[1]


class TypedPublicationStructureControls(unittest.TestCase):
    def test_original_nine_stage_source_and_complete_process_methods_are_retained(self):
        before = dict(vars(current.retained))
        chosen = current.retained_initializer()
        self.assertEqual(vars(current.retained), before)
        self.assertEqual(current.pin(current.checked_retained_source()), current.RETAINED_PIN)
        self.assertEqual(chosen.__globals__['SELF'], current.SELF)
        self.assertIs(chosen.__globals__['selected'], current.selected)
        self.assertIsNone(chosen.__globals__['NATIVE_MANIFEST_PIN'])
        self.assertIsNone(chosen.__globals__['NATIVE_CONTRACT_PIN'])
        self.assertEqual(chosen.__globals__['OUTER_STAGE_SECONDS'], 1800)
        for name in ('run', 'save', 'document', 'bind_delivery'):
            self.assertIs(getattr(current.Observation, name), getattr(current.retained.Observation, name))
        self.assertEqual(current.PREPARE_STAGES,
                         ('source-input', 'preseed', 'preparation', 'preparation-products'))

    def test_wrong_exact_head_retains_failed_scope_without_starting_a_stage(self):
        with tempfile.TemporaryDirectory() as name:
            output = Path(name) / 'observation'
            with self.assertRaisesRegex(ValueError, 'exact clean Git commit'):
                current.prepare(ROOT, '0' * 40, output, ROOT)
            failure = current.original.unique((output / 'startup-failure.json').read_bytes())
            self.assertFalse(failure['passed'])
            self.assertFalse(failure['whole_cold_qualified'])
            self.assertFalse(failure['whole_native_delivery_qualified'])
            self.assertEqual({p.name for p in output.iterdir()}, {'startup-failure.json'})

    def test_actual_1924_git_capture_and_contract_predecessor_bytes_are_retained(self):
        from tests.test_hia_native_source_manifest_scope import NativeSourceManifestScopeTests
        fixture = NativeSourceManifestScopeTests('test_original_default_domain_and_report_shape_are_retained')
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            authority = current.typed.compose_authority((ROOT / current.typed.AUTHORITY).read_bytes())
            source, head, _ = fixture.fixture(root, authority)
            observation = current.Observation.__new__(current.Observation)
            observation.source, observation.output = source, root / 'observation'
            observation.output.mkdir()
            observation.capture = current.original.Capture()
            observation.identity = current.original.git_identity(source)
            observation.inputs = current.original.Source(source, head, observation.capture)
            observation.report = {'passed': False}
            with redirect_stdout(io.StringIO()):
                current.selected.capture(source, head, observation.identity['tree'],
                    observation.output / 'source-input', authority_profile=current.typed.PROFILE)
            _, _, rows = observation.check_source_input()
            self.assertEqual(len(rows), 1924)
            observation.retain_contract_predecessor(rows)
            retained = observation.output / 'source-before-native-contract.json'
            self.assertEqual(retained.read_bytes(), (source / current.CONTRACT).read_bytes())
            self.assertEqual(observation.report['native_contract_predecessor_capture']['source_head'], head)
            self.assertNotIn(str(source / current.CONTRACT), observation.capture.rows)
            self.assertNotIn(current.CONTRACT, observation.inputs.inputs)
            observation.capture.verify()

    def packet(self):
        authority = current.typed.compose_authority((ROOT / current.typed.AUTHORITY).read_bytes())
        names = current.original.unique(authority)['paths']
        before = {name: current.pin(('synthetic source ' + name).encode()) for name in names}
        after = deepcopy(before)
        after[current.CONTRACT] = current.pin(b'fictional pending contract output')
        for name in current.original.DEVELOPMENT_PLANS:
            before[name], after[name] = None, current.pin(b'fictional development plan')
        metadata = b'synthetic metadata; not a native preparation receipt'
        records = [(name, before[name] if name == current.CONTRACT else after[name]) for name in names]
        inventory = b'HIASPI01' + struct.pack('<Q', len(records)) + b''.join(
            struct.pack('<Q', len(name)) + bytes.fromhex(row['sha256']) + name.encode()
            for name, row in records)
        packet = b'HIASCG01' + struct.pack('<3Q', len(metadata), len(inventory), 0) + metadata + inventory
        return packet, metadata, before, after

    def test_complete_input_identity_uses_actual_contract_predecessor(self):
        packet, metadata, before, after = self.packet()
        result = current.check_producer_input(packet, metadata, before, after)
        self.assertEqual(result['source_count'], 1924)
        self.assertEqual(result['sha256'], sha256(packet).hexdigest())
        self.assertTrue(result['contract_input_is_actual_preparation_predecessor'])
        wrong = deepcopy(before)
        wrong[current.CONTRACT] = after[current.CONTRACT]
        with self.assertRaisesRegex(ValueError, 'producer source bytes differ'):
            current.check_producer_input(packet, metadata, wrong, after)

    def test_producer_frame_metadata_and_complete_source_domain_cannot_drift(self):
        packet, metadata, before, after = self.packet()
        broken = [packet[:-1], packet + b'\0', packet[:24] + struct.pack('<Q', 1) + packet[32:],
                  packet[:8] + struct.pack('<Q', len(metadata) + 1) + packet[16:]]
        for raw in broken:
            with self.subTest(kind=current.pin(raw)), self.assertRaises(ValueError):
                current.check_producer_input(raw, metadata, before, after)
        with self.assertRaises(ValueError):
            current.check_producer_input(packet, metadata + b'changed', before, after)
        for target in (before, after):
            changed = dict(target)
            changed.pop(current.typed.ADDITIONS[0])
            with self.assertRaises(ValueError):
                current.check_producer_input(packet, metadata,
                    changed if target is before else before, changed if target is after else after)

    def test_producer_path_order_digest_and_record_extents_cannot_drift(self):
        packet, metadata, before, after = self.packet()
        start = 32 + len(metadata)
        variants = []
        raw = bytearray(packet)
        struct.pack_into('<Q', raw, start + 8, 1923)
        variants.append(bytes(raw))
        raw = bytearray(packet)
        struct.pack_into('<Q', raw, start + 16, 0)
        variants.append(bytes(raw))
        raw = bytearray(packet)
        raw[start + 24] ^= 1
        variants.append(bytes(raw))
        raw = bytearray(packet)
        raw[start + 56] = ord('/')
        variants.append(bytes(raw))
        for value in variants:
            with self.subTest(pin=current.pin(value)), self.assertRaises(ValueError):
                current.check_producer_input(value, metadata, before, after)


class TypedPublicationOwnerControls(unittest.TestCase):
    def fixture(self, root, *, label='native-contract-producer', timeout=30):
        raw = bytes(range(256)) * 256 + b'\0complete captured stdin\xff'
        command = ['/usr/bin/cat']
        process, ownership = adapter.capture(command, cwd=root, env={'PATH': ''},
            output=root, label=label, raw=raw, timeout=timeout)
        self.assertTrue(ownership['preparation_completed'], process.stderr)
        self.assertEqual(process.stdout, raw)
        row = {'label': label, 'argv': command, 'returncode': process.returncode,
               'input': current.pin(raw), 'stdout': current.pin(process.stdout),
               'stderr': current.pin(process.stderr), 'process_ownership': ownership}
        return row

    def check(self, root, row, *, parent_pid=None, read=None):
        capture = current.original.Capture()
        result = current.capture_owner_call(root, row, capture,
            (lambda name: (ROOT / name).read_bytes()) if read is None else read,
            parent_pid=os.getpid() if parent_pid is None else parent_pid, source_root=root)
        capture.verify()
        return result, capture

    def test_actual_owner_request_stdin_and_terminal_streams_are_read_back(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            row = self.fixture(root)
            source_reads = []
            def read(source_name):
                source_reads.append(source_name)
                return (ROOT / source_name).read_bytes()
            result, capture = self.check(root, row, read=read)
            self.assertTrue(result['complete'])
            self.assertEqual(source_reads, ['tools/hia_native_prepare_process.py',
                                             'tools/hia_selfhost_process_owner.py'])
            self.assertEqual(result['stdout'], row['input'])
            self.assertEqual(len(capture.rows), 7)
            request = current.original.unique((root / 'native-contract-producer.owner.json.request.json').read_bytes())
            self.assertEqual(request['qualification_seconds'], 30)
            self.assertEqual(request['cleanup_seconds'], 3)
            self.assertEqual(request['env'], {'PATH': ''})
            self.assertEqual(request['command'], adapter._stdin_command(row['argv'],
                root / 'native-contract-producer.input', (root / 'native-contract-producer.input').read_bytes(),
                {'PATH': ''}))

    def test_actual_author_keeps_original_120_second_work_budget(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            row = self.fixture(root, label='source-author-fixture', timeout=120)
            self.assertTrue(self.check(root, row)[0]['complete'])

    def test_another_parent_source_or_nonoriginal_budget_is_refused(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            row = self.fixture(root)
            with self.assertRaisesRegex(ValueError, 'source/deadline/parent'):
                self.check(root, row, parent_pid=os.getpid() + 100000)
            with self.assertRaisesRegex(ValueError, 'exact admitted Git source'):
                self.check(root, row, read=lambda name: (ROOT / name).read_bytes() + b'\n')
            with self.assertRaisesRegex(ValueError, 'source/deadline/parent'):
                self.check(root, row, read=lambda name: (ROOT / name).read_bytes() +
                           (b'\n' if name.endswith('hia_selfhost_process_owner.py') else b''))
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            row = self.fixture(root, timeout=31)
            with self.assertRaisesRegex(ValueError, 'source/deadline/parent'):
                self.check(root, row)

    def test_report_cannot_relabel_actual_owner_or_swap_its_stdin_argv(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            row = self.fixture(root)
            for field, value in (('preparation_completed', False), ('supervisor_returncode', 1),
                                  ('receipt_sha256', '0' * 64), ('status', 'OWNER_UNCONFIRMED_HOLD')):
                changed = deepcopy(row)
                changed['process_ownership'][field] = value
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'actual owner receipt'):
                    self.check(root, changed)
            changed = deepcopy(row)
            changed['argv'] = ['/usr/bin/true']
            with self.assertRaisesRegex(ValueError, 'sealing command'):
                self.check(root, changed)

    def test_failed_terminal_custody_refuses_even_with_matching_report_hashes(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            row = self.fixture(root)
            path = root / 'native-contract-producer.owner.json'
            raw = path.read_bytes()
            receipt = current.original.unique(raw)
            for mutate in (lambda r: r.update(timed_out=True),
                           lambda r: r['cleanup'].update(observed_echild=False),
                           lambda r: r['cleanup'].update(elapsed_ns=3000000001),
                           lambda r: r['events'].append({'kind': 'owned_child_sigkill'})):
                actual = deepcopy(receipt)
                mutate(actual)
                altered = owner.wire(actual)
                path.write_bytes(altered)
                changed = deepcopy(row)
                changed['process_ownership'].update(actual, receipt_sha256=sha256(altered).hexdigest())
                with self.assertRaisesRegex(ValueError, 'complete original child ownership'):
                    self.check(root, changed)
            path.write_bytes(raw)


class TypedPublicationPreparedSourceControls(unittest.TestCase):
    def fixture(self, root):
        source = root / 'source'
        source.mkdir()
        for name, raw in (('native.hepta', b'committed native fixture'),
                          ('observer.py', b'committed observation fixture')):
            (source / name).write_bytes(raw)
        def git(*args):
            return subprocess.check_output(['/usr/bin/git', '-C', str(source),
                '-c', 'user.name=Custody Fixture', '-c', 'user.email=custody@example.invalid',
                '-c', 'commit.gpgsign=false', *args], stderr=subprocess.PIPE, timeout=30)
        git('init', '--quiet')
        git('add', '--all')
        git('commit', '--quiet', '-m', 'independent source fixture')
        head = git('rev-parse', 'HEAD').decode().strip()
        capture = current.original.Capture()
        return source, current.original.Source(source, head, capture), capture

    def test_pending_view_keeps_actual_git_inputs_separate_from_actual_derived_bytes(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            source, committed, capture = self.fixture(root)
            committed.read('observer.py')
            retained = deepcopy(committed.inputs)
            raw = b'actual changed fixture source'
            (source / 'native.hepta').write_bytes(raw)
            view = current.PreparedInputs(committed, {'native.hepta': current.pin(raw)}, capture)
            self.assertEqual(view.read('native.hepta'), raw)
            self.assertEqual(view.read('observer.py'), b'committed observation fixture')
            self.assertEqual(committed.inputs, retained)
            self.assertEqual(view.prepared_inputs, {'native.hepta': current.pin(raw)})
            with self.assertRaisesRegex(ValueError, 'exact Git object'):
                committed.read('native.hepta')
            self.assertEqual(committed.inputs, retained)
            capture.verify()

    def test_pending_view_cannot_overwrite_a_previously_captured_physical_row(self):
        with tempfile.TemporaryDirectory() as name:
            source, committed, capture = self.fixture(Path(name))
            committed.read('native.hepta')
            frozen = deepcopy(capture.rows)
            raw = b'changed after actual descriptor capture'
            (source / 'native.hepta').write_bytes(raw)
            view = current.PreparedInputs(committed, {'native.hepta': current.pin(raw)}, capture)
            with self.assertRaisesRegex(ValueError, 'previously captured input changed'):
                view.read('native.hepta')
            self.assertEqual(capture.rows, frozen)
            self.assertEqual(view.prepared_inputs, {})

    def test_pending_view_rejects_wrong_declared_pin_or_same_byte_path_replacement(self):
        with tempfile.TemporaryDirectory() as name:
            source, committed, capture = self.fixture(Path(name))
            raw = (source / 'native.hepta').read_bytes()
            view = current.PreparedInputs(committed, {'native.hepta': current.pin(raw)}, capture)
            with self.assertRaisesRegex(ValueError, 'after-source inventory'):
                view.read('native.hepta', current.pin(b'another fixture'))
            view.read('native.hepta')
            replacement = source / 'replacement'
            replacement.write_bytes(raw)
            os.replace(replacement, source / 'native.hepta')
            with self.assertRaisesRegex(ValueError, 'previously captured input changed'):
                capture.verify()


class TypedCommittedPublicationControls(unittest.TestCase):
    manifest_pin = {'bytes': 192903, 'sha256': '1' * 64}
    contract_pin = {'bytes': 377000, 'sha256': '2' * 64}

    def test_entire_original_preparation_reader_body_is_retained(self):
        # Compile both whole bodies in the same private-module context. Python
        # can otherwise choose different call opcodes for imports known while
        # compiling the enclosing original module; that is not a source edit.
        cls, = [node for node in ast.parse(current.checked_retained_source()).body
                 if isinstance(node, ast.ClassDef) and node.name == 'Observation']
        node, = [node for node in cls.body if isinstance(node, ast.FunctionDef)
                  and node.name == 'check_preparation']
        scope = dict(vars(current.retained))
        exec(compile(ast.Module(body=[node], type_ignores=[]), '<original-isolated-reader>', 'exec'), scope)
        original = scope['check_preparation']
        actual = current.retained_preparation_reader(self.manifest_pin, self.contract_pin)
        for key in ('co_code', 'co_names', 'co_varnames', 'co_freevars', 'co_cellvars'):
            self.assertEqual(getattr(original.__code__, key), getattr(actual.__code__, key))
        old_message = 'complete prepared 1912-source manifest differs'
        new_message = 'complete prepared 1924-source manifest differs'
        self.assertEqual(tuple(new_message if value == old_message else value
                               for value in original.__code__.co_consts), actual.__code__.co_consts)
        self.assertIs(actual.__globals__['selected'], current.selected)
        self.assertEqual(actual.__globals__['NATIVE_MANIFEST_PIN'], self.manifest_pin)
        self.assertEqual(actual.__globals__['NATIVE_CONTRACT_PIN'], self.contract_pin)

    def test_full_nine_stage_main_recovers_the_complete_original_ast(self):
        selected = current.derivation_program()
        calls = [node for node in ast.walk(selected) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == 'run']
        self.assertEqual([node.args[0].value for node in calls], list(current.DERIVE_STAGES))
        restored = deepcopy(selected)
        reversed_constants = {
            current.selected.SELF: 'tools/hia_current_source_derivation.py',
            current.selected.preparation.SELF: 'tools/hia_background_bridge_native_prepare.py',
            'tools/author_hia_typed_native_distribution_frontend.py': 'tools/author_hia_native_distribution_frontend.py',
            'TYPED_CURRENT_THIRTEEN_PRODUCTS_PASS': 'CURRENT_BRIDGE_THIRTEEN_PRODUCTS_PASS'}
        counts = {name: 0 for name in reversed_constants}
        for node in ast.walk(restored):
            if isinstance(node, ast.Constant) and type(node.value) is str and node.value in reversed_constants:
                counts[node.value] += 1
                node.value = reversed_constants[node.value]
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == 'run'):
                continue
            if node.args[0].value == 'preparation':
                self.assertEqual(ast.unparse(node.args[2].elts[-1]), 'selected.preparation.bridge.PROFILE')
                node.args[2].elts[-1] = ast.parse('selected.PROFILE', mode='eval').body
            elif node.args[0].value == 'preparation-products':
                self.assertEqual(node.args[2].elts[1].value, '--authority-profile')
                node.args[2].elts[1].value = '--background-bridge-profile'
        self.assertEqual(set(counts.values()), {1})
        original = ast.Module(body=[node for node in ast.parse(current.checked_retained_source()).body
            if isinstance(node, ast.FunctionDef) and node.name == 'main'], type_ignores=[])
        self.assertEqual(ast.dump(restored, include_attributes=False),
                         ast.dump(original, include_attributes=False))

    def test_fresh_pin_namespace_cannot_mutate_original_1912_or_reuse_caller_mutation(self):
        before = dict(vars(current.retained))
        manifest_pin, contract_pin = dict(self.manifest_pin), dict(self.contract_pin)
        actual = current.derivation_function(manifest_pin, contract_pin)
        manifest_pin['sha256'], contract_pin['bytes'] = '3' * 64, 1
        self.assertEqual(actual.__globals__['NATIVE_MANIFEST_PIN'], self.manifest_pin)
        self.assertEqual(actual.__globals__['NATIVE_CONTRACT_PIN'], self.contract_pin)
        self.assertEqual(actual.__globals__['AUTHORITY_PROFILE'], current.typed.PROFILE)
        self.assertEqual(actual.__globals__['OUTER_STAGE_SECONDS'], 1800)
        self.assertIs(actual.__globals__['capture_portable_delivery'], current.retained.capture_portable_delivery)
        self.assertEqual(vars(current.retained), before)

    def test_missing_malformed_or_nonexact_native_product_pins_are_refused(self):
        for value in (None, {}, {'bytes': 1}, dict(self.manifest_pin, extra=True),
                      dict(self.manifest_pin, bytes=True), dict(self.manifest_pin, bytes=0),
                      dict(self.manifest_pin, bytes=67108865), dict(self.manifest_pin, sha256='latest'),
                      dict(self.manifest_pin, sha256='A' * 64)):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'explicit complete native'):
                current.derivation_function(value, self.contract_pin)
            with self.subTest(contract=value), self.assertRaisesRegex(ValueError, 'explicit complete native'):
                current.derivation_function(self.manifest_pin, value)

    def test_actual_cli_cannot_start_derive_without_both_new_native_pins(self):
        head = current.original.git(ROOT, 'rev-parse', 'HEAD').decode().strip()
        with tempfile.TemporaryDirectory() as name:
            output = Path(name) / 'refused'
            for extra in ([], ['--native-manifest-bytes', '192903', '--native-manifest-sha256', '1' * 64]):
                process = subprocess.run([sys.executable, '-I', '-B', str(ROOT / current.SELF), 'derive',
                    '--source', str(ROOT), '--expected-head', head, '--output', str(output), *extra],
                    capture_output=True, timeout=30)
                self.assertNotEqual(process.returncode, 0)
                self.assertIn(b'explicit complete native', process.stderr)
                self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
