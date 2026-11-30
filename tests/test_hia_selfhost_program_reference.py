"""Physical custody for the explicit pre-B0 hosted coordinator oracle."""
from hashlib import sha256
from pathlib import Path
import os
import json
import tempfile
import sys
import unittest
from unittest.mock import patch

from hepta import hia_program_native as public
from hepta.hia_current_checker_sources import read_source_record
from tools import hia_selfhost_program_reference as reference


class HostedProgramReferenceTests(unittest.TestCase):
    def setUp(self):
        self.public = public.emit_program_machine, public._inspect_object, public.compile_program_machine
        self.assertIsNone(reference._ACTIVE.get())

    def tearDown(self):
        self.assertIsNone(reference._ACTIVE.get())
        self.assertIs(sys.modules.get('hepta.hia_program_native'), public)
        self.assertEqual((public.emit_program_machine, public._inspect_object, public.compile_program_machine), self.public)

    def test_complete_old_source_executes_from_its_real_private_path(self):
        from hepta.hia_agent_assembly import assemble_program
        from tools.hia_selfhost_exports_cases import allocated_document, assembly
        checked = assemble_program(assembly(allocated_document()))
        with reference.hosted_reference_scope() as owner:
            self.assertEqual(read_source_record(owner.path),
                             (read_source_record(reference.ROOT / reference.REFERENCE)[0], 0o400))
            self.assertEqual(owner.module.__file__, str(owner.path))
            self.assertNotEqual(owner.path.parent, Path(public.__file__).parent)
            machine = reference.emit_program_machine(checked)
            self.assertEqual(machine.sha256, sha256(machine.object_bytes).hexdigest())
            inventory = reference._inspect_object(machine.object_bytes, machine.exports)
            self.assertEqual(inventory['defined'], sorted(machine.exports))
            self.assertTrue(machine.object_bytes.startswith(b'\x7fELF'))
        self.assertNotIn(owner.name, sys.modules)
        self.assertFalse(owner.private.exists())

    def test_no_implicit_reference_fallback_or_closed_scope_call(self):
        with self.assertRaisesRegex(ValueError, 'explicit cold reference scope'):
            reference._inspect_object(b'', ())
        with reference.hosted_reference_scope() as owner:
            with self.assertRaisesRegex(ValueError, 'unknown hosted reference operation'):
                owner.invoke('_host')
        with self.assertRaisesRegex(ValueError, 'closed or incomplete'):
            owner.invoke('_inspect_object', b'', ())

    def test_changed_complete_fixture_is_rejected_before_import(self):
        path = reference.ROOT / reference.REFERENCE
        raw, mode = read_source_record(path)
        try:
            path.write_bytes(raw + b'\n')
            with self.assertRaisesRegex(ValueError, 'complete fixed coordinator'):
                with reference.hosted_reference_scope():
                    self.fail('changed reference entered')
        finally:
            path.write_bytes(raw);path.chmod(mode)

    def test_private_coordinator_mode_and_bytes_remain_bound(self):
        with reference.hosted_reference_scope() as owner:
            raw, mode = read_source_record(owner.path)
            try:
                owner.path.chmod(0o600)
                with self.assertRaises(ValueError):
                    owner.check()
                owner.path.write_bytes(raw + b'\n');owner.path.chmod(mode)
                with self.assertRaises(ValueError):
                    owner.check()
            finally:
                owner.path.chmod(0o600);owner.path.write_bytes(raw);owner.path.chmod(mode)

    def test_private_sibling_hash_input_is_reread(self):
        with reference.hosted_reference_scope() as owner:
            path = owner.private / 'hepta/hia_opcodes.py'
            raw, mode = read_source_record(path)
            try:
                path.chmod(0o600);path.write_bytes(raw + b'\n');path.chmod(mode)
                with self.assertRaisesRegex(ValueError, 'private hash input changed'):
                    owner.check()
            finally:
                path.chmod(0o600);path.write_bytes(raw);path.chmod(mode)

    def test_current_executing_dependency_is_reread(self):
        with reference.hosted_reference_scope() as owner:
            path = reference.ROOT / 'hepta/hia_opcodes.py'
            raw, mode = read_source_record(path)
            try:
                path.write_bytes(raw + b'\n')
                with self.assertRaises(ValueError):
                    owner.check()
            finally:
                path.write_bytes(raw);path.chmod(mode)

    def test_same_bytes_through_a_private_symlink_are_rejected(self):
        with reference.hosted_reference_scope() as owner:
            held = owner.private / 'held-reference.txt'
            owner.path.rename(held)
            try:
                owner.path.symlink_to(held)
                with self.assertRaises((ValueError, OSError)):
                    owner.check()
            finally:
                owner.path.unlink(missing_ok=True);held.rename(owner.path)

    def test_replaced_private_entry_is_rejected_without_changing_public(self):
        with reference.hosted_reference_scope() as owner:
            with patch.object(owner.module, '_inspect_object', lambda *a: {}):
                with self.assertRaisesRegex(ValueError, 'module or entry changed'):
                    owner.check()

    def test_native_manifest_cannot_change_the_reference_domain(self):
        with patch.dict(os.environ, {'HEPTA_HIA_NATIVE_BUILD_MANIFEST': '/nonexistent'}):
            with self.assertRaisesRegex(ValueError, 'native manifests'):
                with reference.hosted_reference_scope():
                    self.fail('selected native reference entered')
        with reference.hosted_reference_scope() as owner:
            with patch.dict(os.environ, {'HEPTA_HIA_NATIVE_BUILD_MANIFEST': '/nonexistent'}):
                with self.assertRaisesRegex(ValueError, 'native manifests'):
                    owner.check()

    def test_original_function_object_cannot_change_code_defaults_or_closure(self):
        with reference.hosted_reference_scope() as owner:
            function = owner.module._inspect_object
            code, defaults = function.__code__, function.__defaults__
            try:
                function.__code__ = (lambda data, exports: {}).__code__
                with self.assertRaisesRegex(ValueError, 'function code, defaults or closures'):
                    owner.check()
                function.__code__ = code
                function.__defaults__ = (b'', ())
                with self.assertRaisesRegex(ValueError, 'function code, defaults or closures'):
                    owner.check()
            finally:
                function.__code__, function.__defaults__ = code, defaults
            generated = owner.module.HIAProgramMachine.__setattr__
            self.assertTrue(generated.__closure__)
            cell = generated.__closure__[0]
            before = cell.cell_contents
            try:
                cell.cell_contents = object()
                with self.assertRaisesRegex(ValueError, 'function code, defaults or closures'):
                    owner.check()
            finally:
                cell.cell_contents = before

    def test_exception_and_nested_scope_restore_actual_context_and_origin(self):
        marker = RuntimeError('reference caller failed')
        with self.assertRaises(RuntimeError) as caught:
            with reference.hosted_reference_scope() as owner:
                with reference.hosted_reference_scope() as nested:
                    self.assertIs(owner, nested)
                    self.assertIs(reference._ACTIVE.get(), owner)
                raise marker
        self.assertIs(caught.exception, marker)
        self.assertNotIn(owner.name, sys.modules)
        self.assertFalse(owner.private.exists())


    def test_seed_compilation_requires_its_separate_explicit_purpose(self):
        with self.assertRaisesRegex(ValueError, 'explicit cold reference scope'):
            reference.compile_program_machine(None)
        with reference.hosted_reference_scope() as owner:
            with self.assertRaisesRegex(ValueError, 'unknown hosted reference operation'):
                reference.compile_program_machine(None)
            with self.assertRaisesRegex(ValueError, 'B0 reference scope'):
                reference.current_seed_reference()
            with self.assertRaisesRegex(ValueError, 'B0 reference scope'):
                owner.seed_source_evidence()
            with self.assertRaisesRegex(ValueError, 'mixed hosted reference purposes'):
                with reference.hosted_reference_scope('bootstrap-seed'):
                    self.fail('mixed source domain entered')
            self.assertIs(reference._ACTIVE.get(), owner)
        with self.assertRaisesRegex(ValueError, 'unknown hosted reference purpose'):
            with reference.hosted_reference_scope('unknown'):
                self.fail('unknown source domain entered')

    def test_actual_seed_uses_complete_private_coordinator_and_honest_receipt(self):
        from tools import qualify_hia_selfhost as qualifier
        with tempfile.TemporaryDirectory(prefix='hia-hosted-seed-test-') as temporary:
            output, receipt = qualifier.build_seed(temporary, qualifier.SAMPLE.read_bytes())
            self.assertTrue(output.read_bytes().startswith(b'\x7fELF'))
            self.assertEqual(receipt['artifact_sha256'], sha256(output.read_bytes()).hexdigest())
            self.assertTrue(receipt['seed_only'])
            self.assertEqual(receipt['foreign_buffer_exports'], [['f0', qualifier.CAPACITY]])
            evidence = receipt['hosted_coordinator_reference']
            self.assertEqual(evidence['scope'], 'EXPLICIT_HOSTED_B0_COORDINATOR_REFERENCE')
            self.assertEqual(evidence['source_fixture']['sha256'], reference.REFERENCE_SHA256)
            private = evidence['executing_module']
            self.assertEqual(private['sha256'], reference.REFERENCE_SHA256)
            self.assertFalse(Path(private['path']).exists())
            self.assertNotIn(private['name'], sys.modules)
            self.assertNotIn(private['path'], receipt['loaded_seed_modules'])
            self.assertNotEqual(evidence['private_hash_inputs']['hepta/hia_program_native.py']['sha256'],
                                evidence['current_sources']['hepta/hia_program_native.py']['sha256'])
            self.assertFalse(evidence['current_public_native_route_replaced'])
            self.assertFalse(evidence['whole_native_stack_qualified'])
            self.assertEqual(json.loads((Path(temporary) / 'B0.receipt.json').read_bytes()), receipt)

    def test_seed_receipt_late_private_dependency_change_is_rejected(self):
        with reference.hosted_reference_scope('bootstrap-seed') as owner:
            first = owner.seed_source_evidence()
            first['executing_module']['sha256'] = '0' * 64
            self.assertEqual(owner.seed_source_evidence()['executing_module']['sha256'],
                             reference.REFERENCE_SHA256)
            path = owner.private / 'hepta/hia_opcodes.py'
            raw, mode = read_source_record(path)
            try:
                path.chmod(0o600);path.write_bytes(raw + b'\n');path.chmod(mode)
                with self.assertRaisesRegex(ValueError, 'private hash input changed'):
                    owner.seed_source_evidence()
            finally:
                path.chmod(0o600);path.write_bytes(raw);path.chmod(mode)

    def test_seed_scope_error_and_purpose_tamper_restore_original_scope(self):
        with self.assertRaisesRegex(RuntimeError, 'seed marker'):
            with reference.hosted_reference_scope('bootstrap-seed') as owner:
                self.assertIs(reference.current_seed_reference(), owner)
                with reference.hosted_reference_scope('bootstrap-seed') as nested:
                    self.assertIs(nested, owner)
                original = owner.purpose
                try:
                    owner.purpose = 'scalar-exports'
                    with self.assertRaisesRegex(ValueError, 'custody fields changed'):
                        owner.check()
                finally:
                    owner.purpose = original
                raise RuntimeError('seed marker')
        self.assertNotIn(owner.name, sys.modules)


    def test_linked_reference_compiles_actual_object_without_granting_seed_scope(self):
        from hepta.hia_agent_assembly import assemble_program
        from tools.hia_selfhost_exports_cases import allocated_document, assembly
        checked = assemble_program(assembly(allocated_document()))
        with tempfile.TemporaryDirectory(prefix='hia-linked-reference-test-') as temporary:
            with reference.hosted_reference_scope('linked-reference') as owner:
                self.assertIs(reference.current_linked_reference(), owner)
                with self.assertRaisesRegex(ValueError, 'B0 reference scope'):
                    reference.current_seed_reference()
                with self.assertRaisesRegex(ValueError, 'unknown hosted reference operation'):
                    owner.invoke('_inspect_object', b'', ())
                image = reference.emit_program_machine(checked)
                output = Path(temporary) / 'reference.o'
                receipt = reference.compile_program_machine(image, program=checked, output=output, kind='object')
                self.assertEqual(output.read_bytes(), image.object_bytes)
                self.assertEqual(receipt['artifact_sha256'], image.sha256)
                evidence = owner.linked_source_evidence()
                self.assertEqual(evidence['scope'], 'EXPLICIT_HOSTED_LINKED_COORDINATOR_REFERENCE')
                self.assertEqual(evidence['executing_module']['path'], str(owner.path))
                self.assertFalse(evidence['whole_native_stack_qualified'])
        self.assertNotIn(owner.name, sys.modules)

    def test_linked_reference_rejects_mixed_scope_and_late_source_change(self):
        with reference.hosted_reference_scope('linked-reference') as owner:
            with self.assertRaisesRegex(ValueError, 'mixed hosted reference purposes'):
                with reference.hosted_reference_scope('scalar-exports'):
                    self.fail('mixed linked/scalar reference entered')
            path = owner.path
            raw, mode = read_source_record(path)
            try:
                path.chmod(0o600);path.write_bytes(raw + b'\n');path.chmod(mode)
                with self.assertRaises(ValueError):
                    owner.linked_source_evidence()
            finally:
                path.chmod(0o600);path.write_bytes(raw);path.chmod(mode)


if __name__ == '__main__':
    unittest.main()
