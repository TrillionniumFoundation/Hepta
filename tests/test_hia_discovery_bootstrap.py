"""Run the actual HIA discovery receipt owner with issued Store references.

These are source-policy regressions, not installed Worker or cold qualification.
The receipts come from a real private Store; the policy itself is executed by
the Core interpreter so identity refusal is checked before any native build.
"""
import ast
import json
from pathlib import Path
import struct
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_agent_discovery_native import PROFILE_NAMES, RESOURCE_ROLES, VERIFICATION_PROFILE_ROLE
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import wire
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.generate_hia_discovery_bootstrap_assemble import RESOURCES, MANIFEST_SLOT, VERIFICATION_SLOT
from tools.generate_hia_discovery_bootstrap_plan import BOOTSTRAP_FILES, FIRST_FILE, MACRO

ROOT = Path(__file__).resolve().parents[1]
BAD = 0xfffffffd


class DiscoveryPlanTests(unittest.TestCase):
    native_image = None

    @classmethod
    def setUpClass(cls):
        cls.checked = assemble_program((ROOT / 'examples/hia_bootstrap/discovery_bootstrap_plan.hepta').read_bytes())

    def invoke(self, slot):
        raw = (struct.pack('<8s5Q', b'HIADBQ01', slot, 2, 1, 0, 0)
               + b'a' * 64 + b'b' * 64 + b'{}0')
        if self.native_image is not None:
            import ctypes
            source = ctypes.create_string_buffer(raw)
            output = ctypes.create_string_buffer(8192)
            workspace = ctypes.create_string_buffer(8)
            count = self.native_image._entry(source, len(raw), output, len(output), workspace, len(workspace))
            self.assertEqual(source.raw[:len(raw)], raw)
            return count, output.raw[:count] if count != BAD else b''
        owners = (_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(8192)), _Owner(-3, bytearray(8)))
        machine = _Machine(self.checked, 10000000, 16 << 20, None, 128)
        count = machine.invoke(self.checked.as_dict()['functions'][0], [
            _View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])[0]
        self.assertEqual(bytes(owners[0].data), raw)
        return count, bytes(owners[1].data[:count]) if count != BAD else b''

    def test_every_document_slot_resolves_exact_pack_filename(self):
        for slot, (_, name) in enumerate(BOOTSTRAP_FILES, FIRST_FILE):
            with self.subTest(name=name):
                count, packet = self.invoke(slot)
                self.assertEqual(count, 32 + len(name))
                self.assertEqual(struct.unpack_from('<8s3Q', packet), (b'HIADBP01', 2, 0, len(name)))
                self.assertEqual(packet[32:], name.encode('ascii'))

    def test_templates_cannot_be_prerendered_before_retained_references(self):
        count, packet = self.invoke(MACRO)
        self.assertNotEqual(count, BAD)
        self.assertEqual(struct.unpack_from('<8sQ', packet, 32), (b'HIADISPF', 9))
        self.assertEqual(MACRO + 1, VERIFICATION_SLOT)
        self.assertEqual(self.invoke(VERIFICATION_SLOT)[0], BAD)
        self.assertEqual(self.invoke(MANIFEST_SLOT)[0], BAD)


class DiscoveryBootstrapTests(unittest.TestCase):
    native_image = None
    @classmethod
    def setUpClass(cls):
        cls.checked = assemble_program((ROOT / 'examples/hia_bootstrap/discovery_bootstrap_assemble.hepta').read_bytes())
        cls.temporary = tempfile.TemporaryDirectory(prefix='hia-discovery-receipts-')
        cls.service = HIAAgentService(Path(cls.temporary.name) / 'state')
        cls.identities = wire(cls.service.identities)
        cls.receipts = []
        for slot, name in enumerate((*PROFILE_NAMES, *RESOURCES, 'manifest')):
            if slot < len(PROFILE_NAMES):
                ref = cls.service.profile_artifacts[name]
                profile = wire(cls.service.profiles[name])
            else:
                ref = cls.service.manifest if name == 'manifest' else cls.service.resources[name]
                profile = b''
            raw_ref = wire(ref)
            assert len(raw_ref) == 176
            cls.receipts.append(struct.pack('<Q', slot) + ref['sha256'].encode('ascii')
                + struct.pack('<8s2Q', b'HIADOC01', len(raw_ref), len(profile)) + raw_ref + profile)

    @classmethod
    def tearDownClass(cls):
        cls.service.close()
        cls.temporary.cleanup()

    def frame(self, operation, count, *, catalog=None, receipts=None):
        return (struct.pack('<8s2Q', operation, len(self.identities), 0)
                + (catalog or self.service.catalog_sha256).encode('ascii') + self.identities
                + b''.join((receipts or self.receipts)[:count]))

    def invoke(self, raw):
        if self.native_image is not None:
            import ctypes
            source = ctypes.create_string_buffer(raw)
            output = ctypes.create_string_buffer(32768)
            workspace = ctypes.create_string_buffer((MANIFEST_SLOT + 1) * 24)
            count = self.native_image._entry(source, len(raw), output, len(output), workspace, len(workspace))
            self.assertEqual(source.raw[:len(raw)], raw)
            return count, output.raw[:count] if count != BAD else b''
        owners = (_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(32768)),
                  _Owner(-3, bytearray((MANIFEST_SLOT + 1) * 24)))
        machine = _Machine(self.checked, 10000000, 16 << 20, None, 128)
        count = machine.invoke(self.checked.as_dict()['functions'][0], [
            _View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])[0]
        self.assertEqual(bytes(owners[0].data), raw)
        return count, bytes(owners[1].data[:count]) if count != BAD else b''

    def fields(self, raw, count, *, offset=8):
        sizes = struct.unpack_from('<' + 'Q' * count, raw, offset)
        at = offset + count * 8
        parts = []
        for size in sizes:
            parts.append(raw[at:at + size])
            at += size
        self.assertEqual(at, len(raw))
        return parts

    def test_templates_are_bound_after_exact_catalog_and_profile_receipts(self):
        count, packet = self.invoke(self.frame(b'HIADBV01', VERIFICATION_SLOT))
        self.assertNotEqual(count, BAD)
        self.assertEqual(struct.unpack_from('<8sQ', packet), (b'HIADISPF', VERIFICATION_PROFILE_ROLE))
        fields = self.fields(packet, 7, offset=16)
        self.assertEqual(fields, [wire(self.service.resources['tool_catalog']),
            self.service.catalog_sha256.encode('ascii'), wire(self.service.profiles['validation']),
            wire(self.service.profiles['backend']), wire(self.service.profiles['lowering']), b'', b''])

    def test_catalog_mismatch_is_refused_at_every_publication_stage(self):
        for operation, count in ((b'HIADBV01', VERIFICATION_SLOT),
                                 (b'HIADBM01', MANIFEST_SLOT),
                                 (b'HIADBT01', MANIFEST_SLOT + 1)):
            with self.subTest(operation=operation):
                self.assertEqual(self.invoke(self.frame(operation, count, catalog='0' * 64))[0], BAD)
                self.assertEqual(self.invoke(self.frame(operation, count - 1))[0], BAD)

    def test_manifest_and_worker_metadata_publish_both_retained_resources(self):
        count, packet = self.invoke(self.frame(b'HIADBM01', MANIFEST_SLOT))
        self.assertNotEqual(count, BAD)
        fields = self.fields(packet, 7, offset=16)
        self.assertEqual(json.loads(fields[6]), self.service.resources)
        count, packet = self.invoke(self.frame(b'HIADBT01', MANIFEST_SLOT + 1))
        self.assertNotEqual(count, BAD)
        self.assertEqual(packet[:8], b'HIADMT01')
        fields = self.fields(packet, len(RESOURCE_ROLES) + 5)
        for name in ('tool_catalog', 'verification_examples'):
            ordinal = RESOURCE_ROLES.index(('resources', name)) + 5
            self.assertEqual(json.loads(fields[ordinal]), self.service.resources[name])

    def test_context_consumer_accepts_current_discovery_metadata(self):
        count, metadata = self.invoke(self.frame(b'HIADBT01', MANIFEST_SLOT + 1))
        self.assertNotEqual(count, BAD)
        checked = assemble_program(
            (ROOT / 'examples/hia_bootstrap/worker_artifact_authority.hepta').read_bytes())
        raw = b'HIARFM01' + metadata
        owners = (_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(512)),
                  _Owner(-3, bytearray(8)))
        machine = _Machine(checked, 10000000, 16 << 20, None, 128)
        size = machine.invoke(checked.as_dict()['functions'][0], [
            _View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])[0]
        expected = wire(self.service.manifest)
        self.assertEqual(size, len(expected))
        self.assertEqual(bytes(owners[1].data[:size]), expected)
        self.assertEqual(bytes(owners[0].data), raw)

    def test_receipt_digest_substitution_and_unissued_references_are_refused(self):
        slot = len(PROFILE_NAMES) + RESOURCES.index('tool_catalog')
        rows = list(self.receipts)
        forged = bytearray(rows[slot])
        forged[8] = ord('0') if forged[8] != ord('0') else ord('1')
        rows[slot] = bytes(forged)
        self.assertEqual(self.invoke(self.frame(b'HIADBV01', VERIFICATION_SLOT, receipts=rows))[0], BAD)
        rows = list(self.receipts)
        forged = bytearray(rows[slot])
        forged[96 + 7] = ord('u')
        rows[slot] = bytes(forged)
        self.assertEqual(self.invoke(self.frame(b'HIADBV01', VERIFICATION_SLOT, receipts=rows))[0], BAD)


class DiscoveryDocumentPackTests(unittest.TestCase):
    def test_artifact_authority_source_matches_current_generator(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_artifact_publication import document
        from tools.generate_hia_worker_artifact_authority import SOURCE, source_program
        # Discovery resources change the shared header width. Check the exact
        # consumed source so an updated authoring policy cannot hide stale HIA.
        expected = render_assembly(document(source_program(), 'worker_artifact_authority'))
        self.assertEqual((ROOT / SOURCE).read_bytes(), expected.encode('utf-8'))

    def test_worker_and_service_document_owners_admit_the_same_exact_inventory(self):
        from tools.generate_hia_discovery_bootstrap_plan import BOOTSTRAP_FILES
        from tools.generate_hia_worker_install_bind import policy_source
        current_names = [node.name for node in ast.parse(policy_source()).body]
        prior_names = [node.name for node in ast.parse(policy_source('01')).body]
        owners = [('source_worker_install_bind', current_names),
                  ('source_worker_install_bind_v1', prior_names),
                  ('service_slot_lease_install_bind', None)]
        for source, names in owners:
            with self.subTest(source=source):
                checked = assemble_program((ROOT / 'examples/hia_bootstrap' / (source + '.hepta')).read_bytes())
                functions = {f['name']: f for f in checked.as_dict()['functions']}
                constants = 'f38' if names is None else 'f' + str(names.index('constants'))
                documents = 'f26' if names is None else 'f' + str(names.index('documents'))
                workspace = _Owner(-2, bytearray(2097152))
                machine = _Machine(checked, 10000000, 16 << 20, None, 128)
                machine.invoke(functions[constants], [_View(workspace, True)])

                def admit(files, *, declared=None, trailing=b''):
                    count = len(files) if declared is None else declared
                    raw = struct.pack('<8sQ', b'HIADBF01', count) + b''.join(
                        struct.pack('<2Q', len(name), 1) + name.encode('ascii') + b'x'
                        for _, name in files) + trailing
                    # The real frame parser's fourth part is a descriptor slice.
                    struct.pack_into('<2Q', workspace.data, 8192 + 4 * 16, 0, len(raw))
                    source_owner = _Owner(-1, bytearray(raw))
                    return machine.invoke(functions[documents],
                        [_View(source_owner, False), _View(workspace, True)])[0]

                self.assertEqual(admit(BOOTSTRAP_FILES), 1)
                self.assertEqual(admit(BOOTSTRAP_FILES[:-1]), 0)
                self.assertEqual(admit(BOOTSTRAP_FILES, declared=10), 0)
                self.assertEqual(admit(BOOTSTRAP_FILES, trailing=b'x'), 0)
                forged = (*BOOTSTRAP_FILES[:-1], ('tool_catalog', 'UNISSUED_CATALOG.json'))
                self.assertEqual(admit(forged), 0)


class WorkerBootstrapPublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checked = assemble_program((ROOT / 'examples/hia_bootstrap/worker_bootstrap_flow.hepta').read_bytes())

    def policy(self, ordinal):
        from tests.test_hia_worker_bootstrap_root import Policy
        policy = Policy(self.checked, state=22, operation=11)  # Accumulated durable receipts.
        struct.pack_into('<Q', policy.state, 168, 2)  # Identity JSON bytes.
        struct.pack_into('<Q', policy.state, 176, ordinal)
        struct.pack_into('<Q', policy.state, 256, 200)  # Expected retained byte extent.
        return policy

    def command(self, result, operation, role):
        count, output = result
        self.assertGreaterEqual(count, 512)
        self.assertLessEqual(count, 2048)
        self.assertEqual(output[:8], b'HIADFC01')
        self.assertEqual(struct.unpack_from('<2Q', output, 16), (operation, role))
        return output

    def assemble_request(self, result, magic):
        output = self.command(result, 1, 2)
        self.assertEqual(struct.unpack_from('<8s2Q', output, 512), (magic, 2, 0))

    def render_and_retain(self, policy, body):
        # Simulated child observations drive the real HIA policy; no filesystem
        # effect or artifact issuance is claimed by this state-machine fixture.
        plan = b'HIADISPF' + struct.pack('<8Q', 10, 0, 0, 0, 0, 0, 0, 0)
        self.command(policy.call(descriptor=42, payload=struct.pack('<Q', len(plan)) + plan), 1, 1)
        rendered = struct.pack('<Q8s3Q', 32 + len(body), b'HIADISPF', 0, 0, len(body)) + body
        self.command(policy.call(descriptor=43, payload=rendered), 1, 8)
        digest = b'{"sha256":"' + b'a' * 64 + b'","bytes":' + str(len(body)).encode('ascii') + b'}\n'
        self.command(policy.call(descriptor=44, payload=digest), 2, 0)
        self.command(policy.call(descriptor=44, payload=digest), 1, 3)
        receipt = struct.pack('<8s2Q', b'HIADOC01', 176, 0) + b'x' * 176
        self.command(policy.call(descriptor=45, payload=receipt), 11, 0)
        extent = struct.unpack_from('<Q', policy.state, 256)[0]
        return policy.call(descriptor=46, payload=b'x' * extent)

    def test_templates_then_manifest_then_metadata_require_each_retention(self):
        policy = self.policy(MACRO)
        self.assemble_request(policy.call(descriptor=41, payload=b'x' * 200), b'HIADBV01')
        self.assertEqual(struct.unpack_from('<Q', policy.state, 176)[0], VERIFICATION_SLOT)
        self.assemble_request(self.render_and_retain(policy, b'{"example_references_issued":false}'), b'HIADBM01')
        self.assertEqual(struct.unpack_from('<Q', policy.state, 176)[0], MANIFEST_SLOT)
        self.assemble_request(self.render_and_retain(policy, b'{"resources":{}}'), b'HIADBT01')
        self.assertEqual(struct.unpack_from('<Q', policy.state)[0], 25)  # Metadata before root recheck/publication.

    def test_mismatched_or_failed_retention_does_not_advance_publication(self):
        for ordinal in (MACRO, VERIFICATION_SLOT, MANIFEST_SLOT):
            for error, size in ((0, 199), (0, 201), (13, 200)):
                with self.subTest(ordinal=ordinal, error=error, size=size):
                    policy = self.policy(ordinal)
                    before = bytes(policy.state)
                    self.assertEqual(policy.call(error, descriptor=41, payload=b'x' * size)[0], BAD)
                    self.assertEqual(bytes(policy.state), before)


if __name__ == '__main__':
    unittest.main()
