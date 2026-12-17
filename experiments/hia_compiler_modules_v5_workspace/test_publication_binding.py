"""Pure publication controls with synthetic calls/objects; no native execution.

The fake transport deliberately performs no ELF or ABI validation. These tests
exercise the independent byte binding that must hold even when child summaries
and a structural transport check agree. They issue no compilation qualification.
"""
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from hepta.hia_module_import_scope import select_repository_namespaces, check_repository_imports
select_repository_namespaces()
from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer, owner_selection
from experiments.hia_compiler_modules_v5_workspace.pipeline import expected_packet
from experiments.hia_compiler_modules_v5_workspace.test_workspace_protocol import declared_workspace, synthetic_result
from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import capture_workspace, bind_graph_result, wire
from hepta.hia_native_helpers import native_helpers_scope_active


class SyntheticTransport:
    MAGIC = 123
    LINK_MAGIC = 456

    @staticmethod
    def public_entry_symbol(entry):
        return entry.encode('ascii')

    @staticmethod
    def unpack_linked(payload, objects, symbol):
        # Only a structural-check stand-in; none of these bytes is executable.
        return payload[:-8], payload[-8:], {'synthetic_entry': symbol.decode('ascii')}


class PublicationBindingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-publication-control-')
        self.addCleanup(self.temporary.cleanup)
        self.output = Path(self.temporary.name).resolve()
        workspace = declared_workspace()
        self.workspace = wire(workspace)
        graph = synthetic_result(workspace, [2, 1, 3, 0])
        capture = capture_workspace(self.workspace, entry='begin')
        plan = bind_graph_result(capture, graph)
        self.calls, modules, objects = [], [], []
        self.save('graph.facts.bin', capture.facts)
        self.save('graph.result.bin', graph)
        self.save('complete-core.json', plan.canonical_core)
        self.save('workspace-binding.json', plan.binding_json)
        self.add_call('graph', capture.facts, graph)
        for ordinal, module in enumerate(plan.modules):
            stem = 'module-' + str(ordinal).zfill(3)
            packet = expected_packet(module.wire, SyntheticTransport.MAGIC)
            obj = b'synthetic object, never executable:' + str(ordinal).encode('ascii')
            self.save(stem + '.wire.json', module.wire)
            self.save(stem + '.packet', packet)
            self.save(stem + '.o', obj)
            frontend_sequence = self.add_call('frontend', module.wire, packet)
            object_sequence = self.add_call('object', packet, obj)
            modules.append({
                'source_index': module.source_index, 'module': module.module, 'public': module.public,
                'declared_budget': json.loads(module.budget_json), 'wire_bytes': len(module.wire),
                'wire_sha256': observer.digest(module.wire), 'frontend_sequence': frontend_sequence,
                'packet_bytes': len(packet), 'packet_sha256': observer.digest(packet),
                'frontend_equals_independent_frame': True, 'object_sequence': object_sequence,
                'object_bytes': len(obj), 'object_sha256': observer.digest(obj)})
            objects.append(obj)
        symbol = SyntheticTransport.public_entry_symbol('begin')
        frame = (struct.pack('<4Q', SyntheticTransport.LINK_MAGIC, len(objects), len(symbol), 3) + symbol
                 + b''.join(struct.pack('<Q', len(obj)) + obj for obj in objects))
        payload = b'synthetic body, not ELF or machine code' + b'fake ABI'
        image, descriptor, abi = SyntheticTransport.unpack_linked(payload, objects, symbol)
        self.save('linker.input.bin', frame)
        self.save('compiled.linked', payload)
        self.save('compiled.elf', image)
        self.save('compiled.abi', descriptor)
        linker_sequence = self.add_call('linker', frame, payload)
        self.result = {
            'status': 'NATIVE_WORKSPACE_COMPILED_UNEXECUTED',
            'workspace_sha256': observer.digest(self.workspace), 'graph_sequence': 0,
            'graph': json.loads(plan.binding_json), 'modules': modules, 'linker_sequence': linker_sequence,
            'entry': abi, 'linked_payload_bytes': len(payload), 'linked_payload_sha256': observer.digest(payload),
            'linked_image_bytes': len(image), 'linked_image_sha256': observer.digest(image),
            'descriptor_sha256': observer.digest(descriptor),
            'target_image_loaded': False, 'target_image_executed': False}
        self.observed = {'observations': self.calls, 'completed_native_calls': len(self.calls), 'result': self.result}

    def save(self, name, raw):
        path = self.output / name
        path.write_bytes(raw)
        path.chmod(0o600)

    def add_call(self, role, source, product):
        index = len(self.calls)
        self.save('call-' + str(index).zfill(3) + '.input.bin', source)
        name = 'owned-workspace-' + str(index).zfill(3) + '-output.bin'
        body = product + (b'\xa5' * 11 if role in ('object', 'linker') else b'')
        self.save(name, b'\xa7' * 16 + body + b'\x7a' * 16)
        info = (self.output / name).stat()
        self.calls.append({
            'sequence': index, 'role': role, 'core_u32': len(product),
            'source_bytes': len(source), 'source_sha256': observer.digest(source),
            'output_storage': name, 'output_bytes': len(body), 'output_sha256': observer.digest(body),
            'output_identity': {'dev': info.st_dev, 'ino': info.st_ino, 'mode': info.st_mode,
                                'uid': info.st_uid, 'gid': info.st_gid, 'nlink': info.st_nlink, 'size': info.st_size}})
        return index

    def reconcile(self):
        return observer.reconcile_compiled_result(
            self.output, self.observed, owner_selection, SyntheticTransport, 'begin', self.workspace)

    def test_matching_synthetic_products_bind_all_calls(self):
        self.assertEqual(self.reconcile(), 10)

    def test_changed_target_and_matching_summary_still_refused(self):
        payload = bytearray((self.output / 'compiled.linked').read_bytes())
        payload[10] ^= 1
        payload = bytes(payload)
        image = payload[:-8]
        self.save('compiled.linked', payload)
        self.save('compiled.elf', image)
        self.result['linked_payload_sha256'] = observer.digest(payload)
        self.result['linked_image_sha256'] = observer.digest(image)
        with self.assertRaisesRegex(ValueError, 'differs from actual native output bytes'):
            self.reconcile()

    def test_changed_object_and_matching_summary_still_refused(self):
        name = 'module-000.o'
        changed = (self.output / name).read_bytes()[:-1] + b'X'
        self.save(name, changed)
        self.result['modules'][0]['object_sha256'] = observer.digest(changed)
        with self.assertRaisesRegex(ValueError, 'differs from actual native output bytes'):
            self.reconcile()

    def test_changed_frontend_output_and_matching_hash_still_refused(self):
        row = self.calls[1]
        raw = bytearray((self.output / row['output_storage']).read_bytes())
        raw[32] ^= 1
        self.save(row['output_storage'], bytes(raw))
        row['output_sha256'] = observer.digest(raw[16:-16])
        with self.assertRaisesRegex(ValueError, 'differs from actual native output bytes'):
            self.reconcile()

    def test_changed_graph_result_refused_before_plan_use(self):
        raw = bytearray((self.output / 'graph.result.bin').read_bytes())
        raw[56] ^= 1
        self.save('graph.result.bin', bytes(raw))
        with self.assertRaisesRegex(ValueError, 'differs from actual native output bytes'):
            self.reconcile()

    def test_changed_linker_input_and_matching_call_summary_refused(self):
        raw = bytearray((self.output / 'linker.input.bin').read_bytes())
        raw[-1] ^= 1
        raw = bytes(raw)
        self.save('linker.input.bin', raw)
        self.save('call-009.input.bin', raw)
        self.calls[-1]['source_sha256'] = observer.digest(raw)
        with self.assertRaisesRegex(ValueError, 'linker input differs from actual native objects'):
            self.reconcile()

    def test_reused_native_sequence_refused(self):
        self.result['modules'][1]['object_sequence'] = self.result['modules'][0]['object_sequence']
        with self.assertRaisesRegex(ValueError, 'retained module differs'):
            self.reconcile()

    def test_changed_unwritten_tail_with_matching_output_hash_refused(self):
        row = self.calls[-1]
        raw = bytearray((self.output / row['output_storage']).read_bytes())
        raw[-17] ^= 1
        self.save(row['output_storage'], bytes(raw))
        row['output_sha256'] = observer.digest(raw[16:-16])
        with self.assertRaisesRegex(ValueError, 'untouched output tail differs'):
            self.reconcile()


if __name__ == '__main__':
    if native_helpers_scope_active() or any(key.startswith('HEPTA_HIA_') for key in os.environ):
        raise ValueError('pure controls refuse ambient native scopes')
    check_repository_imports()
    unittest.main(verbosity=2)
