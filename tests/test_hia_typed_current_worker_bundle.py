"""Current profile custody controls; fixture ELF/images never execute.

The real v24 Store, typed and helper constructors and their original image
association checks run. Only executable mapping is replaced by data retention.
These tests establish host metadata/object custody, not cold or native results.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
from hashlib import sha256
import importlib
import unittest
from unittest.mock import patch

from hepta import hia_native_helpers as authority
from hepta import hia_typed_current_worker_bundle as current
from hepta import hia_typed_workspace_worker_bundle as legacy
from hepta import hia_typed_program_worker_bundle as program
from hepta.hia_worker_store_profile import NativeWorkerStoreBinding, profile_images
from tests.test_hia_typed_workspace_worker_bundle import fixture, put, wire


@contextmanager
def current_fixture():
    with fixture() as data, ExitStack() as stack:
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        from hepta.hia_worker_request_native import ADMISSION_INPUT_MAGIC, ADMISSION_OUTPUT_MAGIC

        def retain_only(image, raw, expected):
            if sha256(raw).hexdigest() != expected:
                raise AssertionError('fixture image identity')
            image.image_sha256 = expected
            image._admitted_source_sha256 = None
            image._mapping = raw
            image._image_address = 0
            image._image_size = len(raw)

        stack.enter_context(patch.object(NativeHiaJsonImage, '__init__', retain_only))
        images = {}
        for stem in ('SCALAR_REFERENCE', 'ELF_SHARED_LINKER', 'AGENT_READ_PAGE',
                     'AGENT_STORE_TRANSPORT', 'AGENT_JOURNAL', 'WORKER_REQUEST'):
            selector = 'HEPTA_HIA_' + stem + '_MANIFEST'
            module_name, _ = authority.HELPERS[selector]
            module = importlib.import_module('hepta.' + module_name)
            source = data.root / 'helper-sources' / selector
            source_pin = put(source, ('fixture source ' + selector).encode())
            stack.enter_context(patch.object(module, 'SOURCE', source))
            images[stem] = ('fixture current image ' + selector).encode()
            image_name = selector + '.flat'
            image_pin = put(data.root / image_name, images[stem])
            value = {'schema': module.SCHEMA, 'compiler_sha256': 'c' * 64,
                     'source_sha256': source_pin, 'image_path': image_name,
                     'image_sha256': image_pin}
            name = selector + '.json'
            data.entries.append({'selector': selector, 'manifest_path': name,
                                 'manifest_sha256': put(data.root / name, wire(value))})

        release = data.root / 'release'
        release.chmod(0o700)
        nominal = (release / 'hia-nominal-constructor').read_bytes()
        transport = b'fixture current journal transport'
        terminal = nominal + ADMISSION_INPUT_MAGIC + ADMISSION_OUTPUT_MAGIC + images['WORKER_REQUEST']
        fields = {}
        for field, (name, _) in profile_images(current.STORE_SCHEMA).items():
            body = (nominal if field == 'json_admission_sha256' else terminal
                    if field == 'terminal_sha256' else terminal + b'data'
                    if field == 'worker_data_sha256' else nominal + field.encode())
            fields[field] = put(release / name, body)
        standalone = {
            'reference': nominal + images['SCALAR_REFERENCE'],
            'owned_reference': nominal + b'owned reference',
            'direct_call': nominal + b'direct call',
            'read_page': nominal + images['AGENT_READ_PAGE'],
            'store_unique': nominal + images['AGENT_STORE_TRANSPORT'],
            'journal': nominal + images['AGENT_JOURNAL'] + transport,
            'journal_cost': nominal + b'cost' + transport,
        }
        for name, raw in standalone.items():
            fields[name + '_path'] = 'release/' + name
            fields[name + '_sha256'] = put(release / name, raw)
        release.chmod(0o500)
        data.worker.update(fields, schema=current.STORE_SCHEMA,
                           base_bundle_sha256=put(data.root / 'helpers.json', wire(data.helpers)))
        data.profile.update(schema=current.WORKSPACE_SCHEMA,
                            worker_bundle_sha256=put(data.root / 'worker.json', wire(data.worker)))
        data.profile_pin = put(data.root / 'typed-worker.json', wire(data.profile))
        yield data


def rewrite(data):
    data.profile['worker_bundle_sha256'] = put(data.root / 'worker.json', wire(data.worker))
    return put(data.root / 'typed-worker.json', wire(data.profile))


class CurrentTypedWorkerControls(unittest.TestCase):
    def test_real_current_constructor_preserves_all_eighteen_original_roles(self):
        with current_fixture() as data:
            with authority.native_helpers_scope(str(data.root / 'typed-worker.json'), data.profile_pin) as active:
                self.assertIs(type(active), current.NativeCurrentTypedWorkspaceWorkerBinding)
                original = active.ordinary_binding()
                self.assertIs(type(original), NativeWorkerStoreBinding)
                names = {key for key in vars(original) if key.startswith('native_')}
                self.assertEqual(names, set(current.STORE_ATTRIBUTES))
                self.assertEqual(len(names), 18)
                for name in current.STORE_ATTRIBUTES:
                    with self.subTest(role=name):
                        self.assertIs(getattr(active, name), getattr(original, name))
                        self.assertIsNotNone(getattr(active, name))
                self.assertIs(authority._ordinary_active_binding(), original)
                self.assertIs(authority.pinned_evaluate_authority_executable(),
                              original.native_evaluate_authority_executable)
                self.assertIs(authority.pinned_reference_executable(), original.native_reference_executable)
                self.assertEqual(authority.pinned_direct_call_protocol(), 5)
                self.assertIs(authority.pinned_store_initializer(active.native_store),
                              original.native_store_initializer)
                self.assertIs(authority.pinned_worker_journal_cost_executable(active.native_store),
                              original.native_worker_journal_cost_executable)
                self.assertIs(legacy.require_nominal_program(active.nominal_program()), active._program)
                active.check()

    def test_legacy_profile_does_not_silently_accept_current_base(self):
        with current_fixture() as data:
            data.profile['schema'] = legacy.SCHEMA
            with self.assertRaisesRegex(ValueError, 'original native import profile'):
                with authority.native_helpers_scope(str(data.root / 'typed-worker.json'), rewrite(data)):
                    pass

    def test_current_profile_does_not_downgrade_to_legacy_base(self):
        with fixture() as data:
            data.profile['schema'] = current.WORKSPACE_SCHEMA
            with self.assertRaisesRegex(ValueError, 'original native import profile'):
                with authority.native_helpers_scope(str(data.root / 'typed-worker.json'), rewrite(data)):
                    pass

    def test_current_store_still_rejects_every_missing_current_field(self):
        with current_fixture() as data:
            required = ('reference_path', 'owned_reference_sha256', 'direct_call_path',
                        'read_page_sha256', 'journal_path', 'store_unique_sha256',
                        'journal_cost_path', 'terminal_sha256', 'worker_data_sha256',
                        'evaluate_case_sha256', 'evaluate_request_sha256', 'initializer_sha256')
            original = dict(data.worker)
            for field in required:
                with self.subTest(field=field):
                    data.worker.clear()
                    data.worker.update(original)
                    del data.worker[field]
                    with self.assertRaisesRegex(ValueError, 'unsupported pinned native Store profile'):
                        with authority.native_helpers_scope(str(data.root / 'typed-worker.json'), rewrite(data)):
                            pass

    def test_evaluate_request_still_cannot_alias_authority(self):
        with current_fixture() as data:
            release = data.root / 'release'
            release.chmod(0o700)
            raw = (release / 'hia-agent-worker-evaluate-case').read_bytes()
            data.worker['evaluate_request_sha256'] = put(release / 'hia-agent-worker-evaluate-request', raw)
            release.chmod(0o500)
            with self.assertRaisesRegex(ValueError, 'request and case roles must be distinct'):
                with authority.native_helpers_scope(str(data.root / 'typed-worker.json'), rewrite(data)):
                    pass

    def test_pinned_standalone_still_requires_its_exact_helper_image(self):
        with current_fixture() as data:
            release = data.root / 'release'
            release.chmod(0o700)
            raw = (release / 'reference').read_bytes() + b'wrong tail'
            data.worker['reference_sha256'] = put(release / 'reference', raw)
            release.chmod(0o500)
            with self.assertRaisesRegex(ValueError, 'reference omits its exact pinned HIA image'):
                with authority.native_helpers_scope(str(data.root / 'typed-worker.json'), rewrite(data)):
                    pass

    def test_each_forwarded_role_rebinding_is_rejected_and_original_restores(self):
        with current_fixture() as data:
            with authority.native_helpers_scope(str(data.root / 'typed-worker.json'), data.profile_pin) as active:
                for name in current.STORE_ATTRIBUTES:
                    with self.subTest(role=name):
                        original = getattr(active, name)
                        setattr(active, name, object())
                        with self.assertRaises(ValueError):
                            active.check_files()
                        setattr(active, name, original)
                        active.check_files()

    def test_unknown_or_missing_native_role_refuses(self):
        with current_fixture() as data:
            with authority.native_helpers_scope(str(data.root / 'typed-worker.json'), data.profile_pin) as active:
                active.native_unregistered = object()
                with self.assertRaisesRegex(ValueError, 'custody shape changed'):
                    active.check_files()
                del active.native_unregistered
                original = active.native_evaluate_authority_executable
                del active.native_evaluate_authority_executable
                with self.assertRaisesRegex(ValueError, 'custody shape changed'):
                    active.check_files()
                active.native_evaluate_authority_executable = original
                active.check_files()

    def test_closed_type_selectors_reject_unregistered_subclasses(self):
        for cls in (current.NativeCurrentTypedWorkspaceWorkerBinding,
                    current.NativeCurrentTypedProgramWorkerBinding):
            with self.subTest(kind=cls.__name__):
                value = object.__new__(cls)
                self.assertTrue(legacy.is_typed_worker_binding(value))
                self.assertEqual(program.is_typed_program_worker_binding(value),
                                 cls is current.NativeCurrentTypedProgramWorkerBinding)
                subclass = type('Unregistered', (cls,), {'__module__': current.__name__})
                value = object.__new__(subclass)
                self.assertFalse(legacy.is_typed_worker_binding(value))
                self.assertFalse(program.is_typed_program_worker_binding(value))
                with patch.object(authority, '_ACTIVE', value), self.assertRaisesRegex(ValueError, 'unknown current typed'):
                    authority._ordinary_active_binding()

    def test_both_typed_receipts_capture_current_custody_and_store_constructor(self):
        from hepta import hia_agent_typed_workspace, hia_agent_typed_program
        from hepta.hia_loaded_source import loaded_source_identity
        for module in (hia_agent_typed_workspace, hia_agent_typed_program):
            identities = loaded_source_identity(module.__name__, module.PYTHON_OWNERS)
            self.assertIn('hia_typed_current_worker_bundle.py', identities)
            self.assertIn('hia_worker_store_profile.py', identities)

    def test_current_program_requires_current_workspace_before_product_admission(self):
        with fixture() as data:
            selected = {name: 'a' * 64 for name in program.BUILD_FIELDS}
            selected['manifest_path'] = 'missing-product.json'
            value = {'schema': current.PROGRAM_SCHEMA, 'target': authority.TARGET,
                     'abi': authority.ABI, 'base_bundle': 'typed-worker.json',
                     'base_bundle_sha256': data.profile_pin, 'typed_program': selected}
            pin = put(data.root / 'typed-program.json', wire(value))
            with self.assertRaisesRegex(ValueError, 'explicit original typed-v3 base'):
                with authority.native_helpers_scope(str(data.root / 'typed-program.json'), pin):
                    pass


if __name__ == '__main__':
    unittest.main()
