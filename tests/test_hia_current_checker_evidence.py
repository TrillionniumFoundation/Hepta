"""Deferred evidence preserves every captured byte and every physical check."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from hepta import hia_current_checker_sources as source
from hepta.hia_current_checker_identity import checker_scope


def original_document(snapshot):
    return {'profile': source.PROFILE,
            'build_roles': {name: list(paths) for name, paths in snapshot.roles.items()},
            'sources': {name: {'sha256': sha256(raw).hexdigest(), 'bytes': len(raw),
                               'mode': snapshot.modes[name]}
                        for name, raw in sorted(snapshot.raw.items())},
            'whole_native_stack_qualified': False}


class CurrentCheckerEvidenceTests(unittest.TestCase):
    def test_custody_only_keeps_every_named_read_without_materializing_a_report(self):
        snapshot = source.SourceSnapshot(())
        self.assertIsNone(snapshot._identity_document)
        actual = source.read_source_record
        for _ in range(3):
            with patch.object(source, 'read_source_record', wraps=actual) as reads:
                snapshot.check()
            names = Counter(str(call.args[0]) for call in reads.call_args_list)
            self.assertTrue(set(snapshot.physical) <= set(names))
            self.assertIsNone(snapshot._identity_document)

    def test_requested_document_and_digest_are_identical_to_the_original_projection(self):
        snapshot = source.SourceSnapshot(())
        expected = original_document(snapshot)
        raw = json.dumps(expected, sort_keys=True, separators=(',', ':')).encode()
        self.assertEqual(snapshot.identity(), sha256(raw).hexdigest())
        self.assertEqual(snapshot._identity, expected)
        self.assertEqual(json.dumps(snapshot._identity, sort_keys=True, separators=(',', ':')).encode(), raw)
        self.assertIs(snapshot._identity_document, snapshot._identity)

    def test_projection_uses_the_immutable_capture_and_cannot_authorize_changed_data(self):
        snapshot = source.SourceSnapshot(())
        expected = original_document(snapshot)
        name = next(iter(snapshot.raw));raw = snapshot.raw[name]
        try:
            snapshot.raw[name] = raw + b'\n'
            self.assertEqual(snapshot._identity, expected)
            with self.assertRaises(ValueError):
                snapshot.identity()
        finally:
            snapshot.raw[name] = raw
        snapshot.check()

    def test_first_evidence_request_rejects_late_source_bytes_before_creating_report(self):
        snapshot = source.SourceSnapshot(())
        name = next(name for name in snapshot.raw if name.endswith('.hepta'))
        path = source._physical(name);raw, mode = source.read_source_record(path)
        try:
            path.write_bytes(raw + b'\n')
            with self.assertRaises(ValueError):
                snapshot.identity()
            self.assertIsNone(snapshot._identity_document)
        finally:
            path.write_bytes(raw);path.chmod(mode)
        self.assertEqual(snapshot._identity, original_document(snapshot))

    def test_materialized_evidence_never_replaces_mode_or_byte_verification(self):
        snapshot = source.SourceSnapshot(())
        snapshot.identity();document = snapshot._identity
        name = next(name for name in snapshot.raw if name.endswith('.hepta'))
        path = source._physical(name);raw, mode = source.read_source_record(path)
        try:
            path.chmod(mode ^ 0o100)
            with self.assertRaises(ValueError):
                snapshot.identity()
            path.chmod(mode);path.write_bytes(raw + b'\n')
            with self.assertRaises(ValueError):
                snapshot.identity()
            self.assertIs(snapshot._identity, document)
        finally:
            path.write_bytes(raw);path.chmod(mode)
        snapshot.identity()

    def test_separate_captures_compute_separate_evidence_and_finish_keeps_the_full_schema(self):
        first, second = source.SourceSnapshot(()), source.SourceSnapshot(())
        self.assertIsNone(first._identity_document);self.assertIsNone(second._identity_document)
        actual = source.sha256
        with patch.object(source, 'sha256', wraps=actual) as hashed:
            a = first._identity;b = second._identity
        self.assertEqual(a, b);self.assertIsNot(a, b)
        self.assertEqual(Counter(call.args[0] for call in hashed.call_args_list),
                         Counter(raw for _, raw, _ in (*first._evidence_records, *second._evidence_records)))
        with checker_scope(()) as capture:
            expected = original_document(capture.sources)
            report = capture.finish()
        self.assertEqual(report['sources'], expected)
        self.assertFalse(report['whole_native_stack_qualified'])
        self.assertFalse(report['serialized_evidence_is_authority'])
        report['sources']['sources'].clear()
        self.assertEqual(capture.sources._identity, expected)


if __name__ == '__main__':
    unittest.main()
