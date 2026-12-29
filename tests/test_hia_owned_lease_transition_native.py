"""Original transaction rollback controls and selected native owner decisions."""
from __future__ import annotations

import ctypes
import os
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from hepta.hia_agent_store import AgentRejected
from hepta import hia_owned_lease_transition_native as native
from tests.test_hia_owned_leases import (
    ARTIFACT, BINDING, FixtureService, NATIVE_TRANSITION_MANIFEST,
    OwnedSlotLeaseTestBase, acquire, count, setup,
)


def _frame(owners=(), leases=(), calls=(), official=(), schema=1):
    groups = (official, owners, leases, calls)
    header = bytearray(struct.pack('<5Q', schema, *(len(group) for group in groups)))
    body = bytearray()
    for group in groups:
        for state, parent, link, immutable, result in group:
            header.extend(struct.pack('<5Q', state, parent, link, len(immutable), len(result)))
            body.extend(immutable + result)
    return bytes(header + body)


def _pair(old, new):
    return native.MAGIC + struct.pack('<Q', 16 + len(old)) + old + new


def _chain():
    owner = (1, 0, 0, b'owner:binding', b'')
    official = (1, 0, 0, b'ordinary-lease', b'')
    lease = (1, 1, 1, b'lease:request', b'')
    pending = (1, 1, 0, b'call:request', b'')
    complete = (2, 1, 0, pending[3], b'confirmed')
    released = (2, 1, 1, lease[3], b'released')
    return (
        _frame(schema=0), _frame((owner,)),
        _frame((owner,), (lease,), official=(official,)),
        _frame((owner,), (lease,), (pending,), (official,)),
        _frame((owner,), (lease,), (complete,), (official,)),
        _frame((owner,), (released,), (complete,), (official,)),
        _frame(((2, *owner[1:]),), (released,), (complete,), (official,)),
        _frame(((3, *owner[1:]),), (released,), (complete,), (official,)),
    )


class TransitionSourceTests(OwnedSlotLeaseTestBase):
    """Nonexecutable protocol fixtures; native cases are in the class below."""
    def setUp(self):
        super().setUp()
        os.environ.pop(native.SELECTOR, None)

    def image(self, entry):
        image = native.NativeOwnedLeaseTransition.__new__(native.NativeOwnedLeaseTransition)
        image._entry = entry
        return image

    def test_unselected_does_not_read_or_map_code(self):
        with patch.object(native, '_installed_json_image', side_effect=AssertionError('mapping')):
            self.assertIsNone(native.selected_owned_lease_transition())

    def test_empty_selection_fails_before_mapping(self):
        with patch.dict(os.environ, {native.SELECTOR: ''}), patch.object(
                native, '_installed_json_image', side_effect=AssertionError('mapping')):
            with self.assertRaisesRegex(ValueError, 'must not be empty'):
                native.selected_owned_lease_transition()

    def test_return_value_is_not_truncated(self):
        for returned in (True, -1, (1 << 32) + 8, 0xffffffff, 9):
            with self.subTest(returned=returned), self.assertRaises(AgentRejected):
                self.image(lambda *args: returned).decide(b'packet')

    def test_executable_container_is_refused_before_mapping(self):
        with patch.object(native.NativeHiaJsonImage, '__init__', side_effect=AssertionError('mapping')):
            with self.assertRaisesRegex(ValueError, 'flat code'):
                native.NativeOwnedLeaseTransition(b'\x7fELFcontainer', '0' * 64)

    def test_buffer_custody_is_checked_before_a_result(self):
        for target in ('source', 'output', 'scratch'):
            def entry(source, size, output, capacity, scratch, extent):
                buffer, offset = {'source': (source, 0), 'output': (output, capacity),
                                  'scratch': (scratch, extent)}[target]
                ctypes.memset(ctypes.addressof(buffer) + offset, 255, 1)
                return 8
            with self.subTest(target=target), self.assertRaisesRegex(AgentRejected, 'buffer extent'):
                self.image(entry).decide(b'packet')

    def test_unknown_native_operation_is_refused(self):
        for opcode in (0, 10, (1 << 64) - 1):
            def entry(source, size, output, capacity, scratch, extent):
                ctypes.memmove(output, struct.pack('<Q', opcode), 8)
                return 8
            with self.subTest(opcode=opcode), self.assertRaisesRegex(AgentRejected, 'unknown operation'):
                self.image(entry).decide(b'packet')

    def test_projection_requires_the_original_transaction(self):
        service = FixtureService(self.root / 'state')
        self.addCleanup(service.close)
        with self.assertRaisesRegex(AgentRejected, 'original transaction'):
            native.snapshot(service.store.db)

    def test_partial_schema_rolls_back(self):
        service = FixtureService(self.root / 'state')
        self.addCleanup(service.close)
        with self.assertRaisesRegex(AgentRejected, 'partial schema'):
            with service.store.transaction():
                service.store.db.execute('CREATE TABLE hia_owned_lease_owners_v1(owner TEXT)')
                native.snapshot(service.store.db)
        self.assertIsNone(service.store.db.execute(
            "SELECT name FROM sqlite_master WHERE name='hia_owned_lease_owners_v1'").fetchone())

    def test_native_failure_rolls_back_initial_schema(self):
        class Refusing:
            def _observation_identity(self):
                return {'manifest_sha256': '1' * 64, 'source_sha256': '2' * 64, 'image_sha256': '3' * 64}
            def verify(self, *args):
                raise RuntimeError('native policy failed')
        service = FixtureService(self.root / 'state')
        self.addCleanup(service.close)
        with patch.object(native, 'selected_owned_lease_transition', return_value=Refusing()):
            with self.assertRaisesRegex(RuntimeError, 'native policy failed'):
                service.owned_slot_leases('owner', BINDING)
        self.assertEqual(service.store.db.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE name IN (?,?,?)", native.TABLES).fetchone()[0], 0)

    def test_new_selection_before_commit_rolls_back_original_acquisition(self):
        class SelectedIdentity:
            def _observation_identity(self):
                return {'manifest_sha256': '1' * 64, 'source_sha256': '2' * 64,
                        'image_sha256': '3' * 64}
        service, owner = setup(self.root / 'state')
        self.addCleanup(service.close)
        # Inject the identity change *after* the selected implementation
        # actually inserts the official row, inside the same transaction.
        ledger = service._slot_ledger
        target, method = ((ledger, "acquire") if ledger is not None
                          else (service, "_reference_slot_acquire"))
        original_acquire = getattr(target, method)
        selected = [None]

        def acquire_then_select(*args, **kwargs):
            lease = original_acquire(*args, **kwargs)
            self.assertEqual(service.store.db.execute("SELECT COUNT(*) FROM leases").fetchone()[0], 1)
            selected[0] = SelectedIdentity()
            return lease

        with patch.object(native, 'selected_owned_lease_transition',
                          side_effect=lambda: selected[0]), patch.object(
                target, method, side_effect=acquire_then_select) as called:
            with self.assertRaisesRegex(AgentRejected, 'selection changed'):
                acquire(owner)
            called.assert_called_once()
        rows = count(service)
        self.assertEqual((rows['official'], rows['owned'], rows['active']), (0, 0, 0))
        lease = acquire(owner)
        self.assertEqual(owner.lookup('a')['lease'], lease)
        rows = count(service)
        self.assertEqual((rows['official'], rows['owned'], rows['active']), (1, 1, 1))

    def test_builder_rejects_unqualified_seed_before_output(self):
        from tools.build_hia_owned_lease_transition import build
        seed, cold, output = self.root / 'seed', self.root / 'cold', self.root / 'output'
        seed.write_bytes(b'not executable')
        cold.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'completed matching native cold'):
            build(output, seed, cold)
        self.assertFalse(output.exists())


@unittest.skipUnless(NATIVE_TRANSITION_MANIFEST is not None,
                     'requires an explicit source-matched native transition manifest')
class TransitionNativeTests(OwnedSlotLeaseTestBase):
    def test_native_sequence_and_every_strict_terminal_prefix(self):
        image = native.selected_owned_lease_transition()
        chain = _chain()
        for opcode, old, new in zip((1, 4, 5, 6, 7, 8, 9), chain, chain[1:]):
            with self.subTest(opcode=opcode):
                self.assertEqual(image.decide(_pair(old, new)), opcode)
                with self.assertRaises(AgentRejected):
                    image.decide(_pair(new, old))
                with self.assertRaises(AgentRejected):
                    image.decide(_pair(new, new))
        terminal = _pair(chain[3], chain[4])
        for length in range(len(terminal)):
            with self.subTest(prefix=length), self.assertRaises(AgentRejected):
                image.decide(terminal[:length])
        for offset in (0, 1, 15, 55, len(terminal), (1 << 64) - 1):
            with self.subTest(offset=offset), self.assertRaises(AgentRejected):
                image.decide(terminal[:8] + struct.pack('<Q', offset) + terminal[16:])

    def test_terminal_rewrite_is_rejected_inside_original_transaction(self):
        service, owner = setup(self.root / 'state')
        self.addCleanup(service.close)
        acquire(owner)
        first = owner.invoke('a', 'call', 'fixture', [])
        with self.assertRaises(AgentRejected):
            with owner._transaction((6,)):
                service.store.db.execute(
                    "UPDATE hia_owned_lease_calls_v1 SET result=replace(result,'17','18') WHERE request_id='call'")
        self.assertEqual(owner.invoke('a', 'call', 'fixture', []), first)
        self.assertEqual(count(service)['native_fixture_calls'], 1)

    def test_selection_is_required_on_reopen_and_recovery(self):
        service, owner = setup(self.root / 'state')
        self.addCleanup(service.close)
        acquire(owner)
        with patch.dict(os.environ):
            os.environ.pop(native.SELECTOR)
            with self.assertRaisesRegex(AgentRejected, 'selection changed'):
                owner.lookup('a')
            with self.assertRaisesRegex(AgentRejected, 'immutable session'):
                service.owned_slot_leases('runtime-session', BINDING)
        self.assertEqual(owner.lookup('a')['state'], 'active')

    def test_refusal_restores_both_ordinary_and_managed_rows(self):
        service, owner = setup(self.root / 'state')
        self.addCleanup(service.close)
        lease = acquire(owner)
        with self.assertRaises(AgentRejected):
            with owner._transaction((7,)):
                service.store.db.execute('UPDATE leases SET active=0 WHERE id=?', (lease['id'],))
                service.store.db.execute(
                    "UPDATE hia_owned_leases_v1 SET state='released',release_result=?,released_ns='1'",
                    ('{"released":true,"generation":"1"}',))
                service.store.db.execute("UPDATE hia_owned_lease_owners_v1 SET state='closing'")
        self.assertEqual(count(service)['active'], 1)
        self.assertEqual(owner.lookup('a')['state'], 'active')


if __name__ == '__main__':
    unittest.main()
