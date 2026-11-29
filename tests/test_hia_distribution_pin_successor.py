"""Check the explicit 19/20-field distribution-fixture successor.

Synthetic ZIP inputs below test only pin reconstruction. They confer no native,
cold, distribution or installed qualification. The complete real wheel and
MachineObject gates are independent.
"""
from __future__ import annotations

from hashlib import sha256
import io
import json
from pathlib import Path
import types
import unittest
import zipfile

from hepta import hia_default_native as native
from tests import hia_distribution_fixture as current
from tools.build_hia_default_release import PACKAGE_DIRECTORY, PIN_FILE, source_identity

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = 'tests/fixtures/hia_distribution_fixture_a13b.py.txt'
ORIGINAL_SHA = '107daaaccbf865687b89ca5615c828e0401ea26be382c799a5b4cc02588b7f3f'
INSERTED = "    # These images extend the existing package pin after assembly ingress.\n    # Reconstruct their full identities; the existing exact pin comparison\n    # below continues to reject omitted, reordered or changed values.\n    from hepta.hia_default_native import ASSEMBLY_CANONICAL_RESOURCE, ASSEMBLY_CORE_JSON_RESOURCE\n    canonical = 'hepta/' + ASSEMBLY_CANONICAL_RESOURCE\n    core_json = 'hepta/' + ASSEMBLY_CORE_JSON_RESOURCE\n    if canonical in archive.namelist():\n        if not all(resource in archive.namelist() for resource in (syntax, diagnostic)):\n            raise ValueError('the installed assembly canonicalizer requires both ingress owners')\n        values += (digest(canonical),)\n    if core_json in archive.namelist():\n        if canonical not in archive.namelist():\n            raise ValueError('the installed assembly Core JSON owner has no canonical predecessor')\n        values += (digest(core_json),)\n"
OPTIONAL = (
    native.INTEGER_BUNDLE_RESOURCE, native.LEDGER_BUNDLE_RESOURCE,
    native.GRAPH_BUNDLE_RESOURCE, native.OWNED_VM_RESOURCE,
    native.ADMISSION_BUNDLE_RESOURCE, native.ASSEMBLY_RENDER_RESOURCE,
    native.ASSEMBLY_SYNTAX_RESOURCE, native.ASSEMBLY_DIAGNOSTIC_RESOURCE,
    native.ASSEMBLY_CANONICAL_RESOURCE, native.ASSEMBLY_CORE_JSON_RESOURCE,
)
PROVENANCE = PACKAGE_DIRECTORY + '/provenance.json'
PIN = PACKAGE_DIRECTORY + '/pin.json'


def encoded(value):
    return (json.dumps(value, ensure_ascii=True, separators=(',', ':')) + '\n').encode('ascii')


def reference():
    raw = (ROOT / ORIGINAL).read_bytes()
    if sha256(raw).hexdigest() != ORIGINAL_SHA:
        raise AssertionError('complete original fixture changed')
    module = types.ModuleType('hia_distribution_fixture_a13b_reference')
    module.__file__ = str(ROOT / 'tests/hia_distribution_fixture.py')
    exec(compile(raw, module.__file__, 'exec'), module.__dict__)
    return module


def members(count, *, data=True):
    if count not in (10, 11, 12, 14, 15, 16, 18, 19, 20):
        raise AssertionError('unknown test profile')
    result = {}
    def add(name):
        key = 'hepta/' + name
        result[key] = b'UNQUALIFIED_PIN_RECONSTRUCTION_FIXTURE:' + key.encode()
        return sha256(result[key]).hexdigest()
    bundle = add(native.BUNDLE_RESOURCE)
    result[PACKAGE_DIRECTORY + '/cold-report.json'] = b'UNQUALIFIED_COLD_FIXTURE'
    source_manifest = {'fixture/owner.hepta': sha256(b'fixture only').hexdigest()}
    values = [
        native.PIN_SCHEMA, native.TARGET, native.BUNDLE_RESOURCE, bundle, native.SCOPES[0],
        sha256(result[PACKAGE_DIRECTORY + '/cold-report.json']).hexdigest(),
        source_identity(source_manifest),
        add(native.PROOF_BUNDLE_RESOURCE), add(native.CLI_BUNDLE_RESOURCE), add(native.BINDER_RESOURCE),
    ]
    values.extend(add(name) for name in OPTIONAL[:count - 10])
    source_pin = native.render_pin(None)
    pin_raw = encoded(values) if data else native.render_pin(tuple(values))
    result[PIN_FILE] = source_pin if data else pin_raw
    if data:
        result[PIN] = pin_raw
    provenance = {
        'source_manifest': source_manifest,
        'derived_pin_resource': PIN if data else None,
        'derived_pin_sha256': sha256(pin_raw).hexdigest(),
        'runtime_source_transformations': {},
        'pin_template_sha256': sha256(source_pin).hexdigest(),
    }
    result[PROVENANCE] = encoded(provenance)
    return result


def call(which, values):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        for name, raw in sorted(values.items()):
            archive.writestr(name, raw)
    with zipfile.ZipFile(io.BytesIO(buffer.getvalue())) as archive:
        return which.derived_python_pin(archive)


class DistributionPinSuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = reference()

    def test_whole_original_inverse_and_all_other_bytes_are_exact(self):
        raw = (ROOT / 'tests/hia_distribution_fixture.py').read_bytes()
        from tests.hia_reference_profile_native_history import predecessor
        raw = predecessor(ROOT, 'tests/hia_distribution_fixture.py', raw)
        inserted = INSERTED.encode()
        self.assertEqual(raw.count(inserted), 1)
        inverse = raw.replace(inserted, b'', 1)
        self.assertEqual(inverse, (ROOT / ORIGINAL).read_bytes())
        self.assertEqual(sha256(inverse).hexdigest(), ORIGINAL_SHA)

    def test_all_original_data_and_module_profiles_still_match(self):
        for count in (10, 11, 12, 14, 15, 16, 18):
            for data in (False, True):
                with self.subTest(count=count, data=data):
                    archive = members(count, data=data)
                    self.assertEqual(call(current, archive), call(self.original, archive))

    def test_explicit_19_and_20_profiles_bind_complete_original_bytes(self):
        for count in (19, 20):
            for data in (False, True):
                with self.subTest(count=count, data=data):
                    archive = members(count, data=data)
                    expected = sha256(archive[PIN_FILE]).hexdigest()
                    self.assertEqual(call(current, archive), expected)
                    with self.assertRaisesRegex(ValueError, 'differs from its actual cold wheel inputs'):
                        call(self.original, archive)

    def test_every_original_and_new_resource_tamper_is_still_rejected(self):
        original = members(20)
        resources = [name for name in original if name not in (PROVENANCE, PIN, PIN_FILE)]
        self.assertEqual(len(resources), 15)
        for name in resources:
            with self.subTest(name=name):
                changed = dict(original)
                changed[name] += b'\n'
                with self.assertRaises(ValueError):
                    call(current, changed)

    def test_missing_new_members_cannot_leave_a_valid_twenty_field_pin(self):
        for name in (native.ASSEMBLY_CANONICAL_RESOURCE, native.ASSEMBLY_CORE_JSON_RESOURCE):
            changed = members(20)
            del changed['hepta/' + name]
            with self.subTest(name=name), self.assertRaises(ValueError):
                call(current, changed)
        changed = members(20)
        for name in (native.ASSEMBLY_CANONICAL_RESOURCE, native.ASSEMBLY_CORE_JSON_RESOURCE):
            del changed['hepta/' + name]
        with self.assertRaises(ValueError):
            call(current, changed)

    def test_canonical_requires_each_ingress_predecessor(self):
        for missing in (
            (native.ASSEMBLY_SYNTAX_RESOURCE,),
            (native.ASSEMBLY_DIAGNOSTIC_RESOURCE,),
            (native.ASSEMBLY_SYNTAX_RESOURCE, native.ASSEMBLY_DIAGNOSTIC_RESOURCE),
        ):
            changed = members(20)
            for name in missing:
                del changed['hepta/' + name]
            with self.subTest(missing=missing), self.assertRaisesRegex(ValueError, 'ingress'):
                call(current, changed)

    def test_core_json_requires_the_canonical_predecessor(self):
        changed = members(20)
        del changed['hepta/' + native.ASSEMBLY_CANONICAL_RESOURCE]
        with self.assertRaisesRegex(ValueError, 'no canonical predecessor'):
            call(current, changed)

    def test_new_pin_order_is_not_rebound_by_its_self_declared_digest(self):
        changed = members(20)
        pin = json.loads(changed[PIN])
        pin[-2], pin[-1] = pin[-1], pin[-2]
        changed[PIN] = encoded(pin)
        provenance = json.loads(changed[PROVENANCE])
        provenance['derived_pin_sha256'] = sha256(changed[PIN]).hexdigest()
        changed[PROVENANCE] = encoded(provenance)
        with self.assertRaisesRegex(ValueError, 'pin data differs'):
            call(current, changed)

    def test_extra_pin_fields_and_shortened_values_are_refused(self):
        for count in (18, 19, 21):
            changed = members(20)
            values = json.loads(changed[PIN])
            values = values[:count] if count < 20 else values + ['0' * 64]
            changed[PIN] = encoded(values)
            provenance = json.loads(changed[PROVENANCE])
            provenance['derived_pin_sha256'] = sha256(changed[PIN]).hexdigest()
            changed[PROVENANCE] = encoded(provenance)
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, 'pin data differs'):
                call(current, changed)

    def test_changed_pin_declaration_and_runtime_transformations_are_refused(self):
        changes = (
            ('derived_pin_resource', PIN + '.other'),
            ('derived_pin_sha256', '0' * 64),
            ('runtime_source_transformations', {'hepta/other.py': '0' * 64}),
            ('pin_template_sha256', '0' * 64),
        )
        for key, value in changes:
            changed = members(20)
            provenance = json.loads(changed[PROVENANCE])
            provenance[key] = value
            changed[PROVENANCE] = encoded(provenance)
            with self.subTest(key=key), self.assertRaises(ValueError):
                call(current, changed)

    def test_portable_python_pin_bytes_remain_exact(self):
        changed = members(20)
        changed[PIN_FILE] += b'\n'
        with self.assertRaisesRegex(ValueError, 'Python pin differs'):
            call(current, changed)


if __name__ == '__main__':
    unittest.main()
