"""Both fixed SQLite cold parser domains retain all original rejection controls."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from hepta import hia_sqlite_cold_admission as admission
from tests import test_hia_sqlite_default_cold_admission as original

ROOT = Path(__file__).resolve().parents[1]


class RetainedSqliteColdAdmissionTests(original.SqliteDefaultColdAdmissionTests):
    """Execute every original method with its complete historical parser vector."""
    @classmethod
    def setUpClass(cls):
        selected = ROOT / admission.METADATA_SOURCE
        retained = admission.retained_metadata_bytes(selected.read_bytes())
        if sha256(retained).hexdigest() != admission.METADATA_SHA256:
            raise ValueError('complete retained SQLite metadata is absent')
        physical_read = Path.read_bytes
        def parser_fixture(path):
            return retained if path == selected else physical_read(path)
        # This is an explicit data-only setup input. Runtime, source reads and
        # every original assertion execute without this fixture afterwards.
        with patch.object(Path, 'read_bytes', parser_fixture):
            super().setUpClass()


class SqliteColdMetadataSuccessorTests(unittest.TestCase):
    def test_complete_actual_git_predecessor_and_current_metadata_are_bijective(self):
        current = (ROOT / admission.METADATA_SOURCE).read_bytes()
        retained = admission.retained_metadata_bytes(current)
        self.assertEqual(sha256(current).hexdigest(), admission.CURRENT_METADATA_SHA256)
        self.assertEqual(sha256(retained).hexdigest(), admission.METADATA_SHA256)
        self.assertEqual(sha1(b'blob '+str(len(retained)).encode()+b'\0'+retained).hexdigest(),
                         '8ac8cb06da978720e72bab5517159e95f23d7678')
        self.assertEqual(admission.retained_metadata_bytes(retained), retained)
        before, after = json.loads(retained), json.loads(current)
        old_plan = before['native_cold_qualification']['phase_plan_catalog']
        new_plan = after['native_cold_qualification']['phase_plan_catalog']
        self.assertEqual(len(old_plan), 60)
        self.assertEqual(len(new_plan), 60)
        changed = [a['id'] for a, b in zip(old_plan, new_plan) if a != b]
        self.assertEqual(len(changed), 3)
        for a, b in zip(old_plan, new_plan):
            self.assertEqual({k:v for k,v in a.items() if k not in ('node_count','plan_sha256')},
                             {k:v for k,v in b.items() if k not in ('node_count','plan_sha256')})
        before['native_cold_qualification']['phase_plan_catalog'] = new_plan
        self.assertEqual(before, after)
        self.assertEqual(sum(row['node_count'] for row in new_plan)
                         - sum(row['node_count'] for row in old_plan), 8)

    def test_neither_partial_successor_nor_whitespace_can_select_a_profile(self):
        current = (ROOT / admission.METADATA_SOURCE).read_bytes()
        for previous, successor in admission._METADATA_SUCCESSOR:
            with self.subTest(successor=successor[:40]), self.assertRaises(ValueError):
                admission.retained_metadata_bytes(current.replace(successor, previous, 1))
        for raw in (current+b'\n', current[:-1], bytearray(current)):
            with self.subTest(kind=type(raw).__name__, size=len(raw)), self.assertRaises(ValueError):
                admission.retained_metadata_bytes(raw)

    def test_declared_inverse_and_forward_changes_cannot_be_mutated(self):
        current = (ROOT / admission.METADATA_SOURCE).read_bytes()
        changes = list(admission._METADATA_SUCCESSOR)
        old, new = changes[0]
        for first in ((old+b' ',new), (old,new+b' '), (old,new+new)):
            with self.subTest(first=first[0][:40]), patch.object(
                    admission, '_METADATA_SUCCESSOR', (first,*changes[1:])):
                with self.assertRaises(ValueError):
                    admission.retained_metadata_bytes(current)


if __name__ == '__main__':
    unittest.main()
