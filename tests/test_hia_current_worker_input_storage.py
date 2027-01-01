"""Storage sharing never substitutes for an original complete input read."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import FrozenInstanceError
import gc
import hashlib
import multiprocessing
import os
from pathlib import Path
import pickle
import stat
import tempfile
import unittest
from unittest.mock import patch
import weakref

from tools import hia_current_worker_products as products
from tools import hia_current_worker_controller_products as controller


def captured_in_child(path):
    capture = controller.Capture()
    raw = capture.read(path)
    capture.close()
    return capture, products._INPUT_BYTES._pid, os.getpid(), len(raw)


class InputStorageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.path = self.root / "input.bin"
        self.raw = bytes(range(251)) * 4097
        self.path.write_bytes(self.raw)
        self.path.chmod(0o600)

    def pin(self, raw=None):
        raw = self.raw if raw is None else raw
        return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

    def test_complete_equal_bytes_share_only_immutable_storage(self):
        first, second = products.Inputs(), products.Inputs()
        a = first.read(self.path, expected=self.pin())
        b = second.read(self.path, expected=self.pin())
        self.assertIs(type(a), bytes)
        self.assertIs(a, b)
        self.assertIsNot(first.held, second.held)
        self.assertIsNot(first.held[str(self.path)][1], second.held[str(self.path)][1])
        self.assertEqual(a, self.raw)
        first.close()
        second.close()

    def test_every_read_and_each_close_reads_all_bytes_again(self):
        first, second = products.Inputs(), products.Inputs()
        actual_read = os.read
        observed = []

        def counted(fd, count):
            raw = actual_read(fd, count)
            observed.append(len(raw))
            return raw

        with patch.object(products.os, "read", side_effect=counted):
            first.read(self.path, expected=self.pin())
            second.read(self.path, expected=self.pin())
            first.close()
            second.close()
        self.assertEqual(sum(observed), 4 * len(self.raw))
        self.assertEqual(observed.count(0), 4)

    def test_wrong_pin_is_rejected_even_when_bytes_are_retained(self):
        capture = products.Inputs()
        capture.read(self.path)
        with self.assertRaisesRegex(ValueError, "explicit pin"):
            products.Inputs().read(self.path, expected={"bytes": len(self.raw), "sha256": "0" * 64})

    def test_smaller_original_limit_is_not_bypassed(self):
        capture = products.Inputs()
        capture.read(self.path)
        with self.assertRaisesRegex(ValueError, "bounded canonical"):
            products.Inputs().read(self.path, limit=len(self.raw) - 1)

    def test_same_length_content_change_does_not_reuse_old_bytes(self):
        first = products.Inputs()
        old = first.read(self.path)
        changed = self.raw[:-1] + bytes([self.raw[-1] ^ 1])
        self.path.write_bytes(changed)
        new = products.Inputs().read(self.path)
        self.assertEqual(old, self.raw)
        self.assertEqual(new, changed)
        with self.assertRaisesRegex(ValueError, "input_closure"):
            first.close()

    def test_mode_change_preserves_original_physical_rejection(self):
        first = products.Inputs()
        first.read(self.path)
        self.path.chmod(0o400)
        products.Inputs().read(self.path)
        with self.assertRaisesRegex(ValueError, "input_closure"):
            first.close()

    def test_equal_file_replacement_preserves_original_identity_rejection(self):
        first = products.Inputs()
        old = first.read(self.path)
        replacement = self.root / "replacement"
        replacement.write_bytes(self.raw)
        replacement.chmod(0o600)
        replacement.replace(self.path)
        new = products.Inputs().read(self.path)
        self.assertEqual(old, new)
        self.assertIsNot(old, new)
        with self.assertRaisesRegex(ValueError, "input_closure"):
            first.close()

    def test_hard_link_still_rejected(self):
        capture = products.Inputs()
        capture.read(self.path)
        os.link(self.path, self.root / "alias")
        with self.assertRaisesRegex(ValueError, "bounded canonical"):
            products.Inputs().read(self.path)

    def test_symlink_still_rejected(self):
        alias = self.root / "alias"
        alias.symlink_to(self.path)
        with self.assertRaisesRegex(ValueError, "bounded canonical"):
            products.Inputs().read(alias)

    def test_truncation_rejected_by_retained_capture(self):
        capture = products.Inputs()
        capture.read(self.path)
        self.path.write_bytes(self.raw[:-1])
        with self.assertRaisesRegex(ValueError, "input_closure"):
            capture.close()

    def test_equal_identity_different_bytes_never_reuses_witness(self):
        store = products._InputByteStore()
        metadata = products.physical(self.path.lstat())
        first = store.remember(str(self.path), b"first", metadata)
        second = store.remember(str(self.path), b"other", metadata)
        self.assertIsNot(first, second)
        self.assertEqual(first.raw, b"first")
        self.assertEqual(second.raw, b"other")

    def test_every_native_identity_field_participates(self):
        store = products._InputByteStore()
        metadata = products.physical(self.path.lstat())
        first = store.remember(str(self.path), self.raw, metadata)
        for name in products._INPUT_IDENTITY_FIELDS:
            with self.subTest(field=name):
                changed = {**metadata, name: metadata[name] + 1}
                second = store.remember(str(self.path), memoryview(self.raw).tobytes(), changed)
                self.assertIsNot(first, second)

    def test_path_is_part_of_storage_identity(self):
        store = products._InputByteStore()
        metadata = products.physical(self.path.lstat())
        first = store.remember(str(self.path), self.raw, metadata)
        second = store.remember(str(self.root / "other"), self.raw, metadata)
        self.assertIsNot(first, second)

    def test_witness_is_frozen_and_only_exact_bytes_are_accepted(self):
        store = products._InputByteStore()
        metadata = products.physical(self.path.lstat())
        witness = store.remember(str(self.path), self.raw, metadata)
        with self.assertRaises(FrozenInstanceError):
            witness.raw = b"changed"
        with self.assertRaisesRegex(ValueError, "immutable"):
            store.remember(str(self.path), bytearray(self.raw), metadata)

    def test_storage_index_does_not_extend_capture_lifetime(self):
        capture = products.Inputs()
        raw = capture.read(self.path)
        retained = weakref.ref(capture._byte_witnesses[str(self.path)])
        del capture
        gc.collect()
        self.assertIsNone(retained())
        self.assertEqual(raw, self.raw)

    def test_pickle_transfers_complete_bytes_and_separate_custody(self):
        first = products.Inputs()
        raw = first.read(self.path)
        encoded = pickle.dumps(first, protocol=5)
        self.assertIn(self.raw, encoded)
        self.assertNotIn(b"_byte_witnesses", encoded)
        second = pickle.loads(encoded)
        self.assertIs(second.held[str(self.path)][0], raw)
        self.assertIsNot(second.held, first.held)
        self.assertIsNot(second.held[str(self.path)][1], first.held[str(self.path)][1])
        self.assertEqual(second.held, first.held)
        first.close()
        second.close()

    def test_independent_pickle_messages_share_equal_immutable_bytes(self):
        original = products.Inputs()
        original.read(self.path)
        encoded = pickle.dumps(original, protocol=5)
        copies = [pickle.loads(encoded) for _ in range(5)]
        self.assertEqual(len({id(item.held[str(self.path)][0]) for item in copies}), 1)
        self.assertEqual(len({id(item.held) for item in copies}), 5)
        for item in copies:
            item.close()

    def test_unpickled_capture_still_rejects_file_change(self):
        original = products.Inputs()
        original.read(self.path)
        restored = pickle.loads(pickle.dumps(original, protocol=5))
        self.path.write_bytes(self.raw + b"x")
        with self.assertRaisesRegex(ValueError, "input_closure"):
            restored.close()

    def test_controller_read_limit_survives_complete_pickle(self):
        original = controller.Capture()
        original.read(self.path, limit=8 << 20)
        restored = pickle.loads(pickle.dumps(original, protocol=5))
        self.assertEqual(restored.limits, original.limits)
        self.assertIsNot(restored.limits, original.limits)
        restored.close()
        with self.assertRaisesRegex(ValueError, "read bound changed"):
            restored.read(self.path, limit=4 << 20)

    def test_all_changed_inputs_remain_in_original_closure(self):
        other = self.root / "second.bin"
        other.write_bytes(b"second")
        original = products.Inputs()
        original.read(self.path)
        original.read(other)
        self.path.write_bytes(b"changed")
        other.write_bytes(b"changed")
        with self.assertRaises(ValueError) as observed:
            original.close()
        failures = observed.exception.args[0]["input_closure"]
        self.assertEqual({item["path"] for item in failures}, {str(self.path), str(other)})

    def test_threaded_fresh_reads_share_storage_after_each_read(self):
        def read_one(_index):
            capture = products.Inputs()
            capture.read(self.path, expected=self.pin())
            return capture

        with ThreadPoolExecutor(max_workers=4) as pool:
            captures = list(pool.map(read_one, range(8)))
        self.assertEqual(len({id(c.held[str(self.path)][0]) for c in captures}), 1)
        for capture in captures:
            capture.close()

    @unittest.skipUnless("fork" in multiprocessing.get_all_start_methods(), "fork is not available")
    def test_child_uses_fresh_local_index_and_complete_result_transfer(self):
        parent = controller.Capture()
        raw = parent.read(self.path)
        with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("fork")) as pool:
            child, store_pid, child_pid, size = pool.submit(captured_in_child, self.path).result(timeout=15)
        self.assertEqual(store_pid, child_pid)
        self.assertNotEqual(child_pid, os.getpid())
        self.assertEqual(size, len(self.raw))
        self.assertIs(child.held[str(self.path)][0], raw)
        child.close()
        parent.close()


if __name__ == "__main__":
    unittest.main()
