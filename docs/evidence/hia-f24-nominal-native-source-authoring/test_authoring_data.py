"""Data transport and original-author inverse controls; never call native main."""
import base64
import copy
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
PACKET = ROOT / "review-final"
DRIVER_RAW = (PACKET / "native_source_author.py").read_bytes()
SCOPE = {"__name__": "data_only_author_reader"}
exec(compile(DRIVER_RAW, "native_source_author.py", "exec"), SCOPE)
CARRIER_RAW = (PACKET / "payload-carrier.json").read_bytes()
PAYLOAD_RAW = (PACKET / "payload.json").read_bytes()


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


class AuthoringDataTests(unittest.TestCase):
    def envelope(self, compressed, payload_pin=None, encoded_data=None):
        value = json.loads(CARRIER_RAW)
        value["compressed"] = SCOPE["pin"](compressed)
        value["base64"] = base64.b64encode(compressed).decode() if encoded_data is None else encoded_data
        if payload_pin is not None:
            value["payload"] = payload_pin
        raw = encoded(value)
        changes = {"CARRIER_PIN": SCOPE["pin"](raw), "COMPRESSED_PIN": value["compressed"]}
        if payload_pin is not None:
            changes["PAYLOAD_PIN"] = payload_pin
        return raw, changes

    def test_exact_complete_carrier_and_decoded_payload(self):
        raw, payload = SCOPE["decode_payload"](CARRIER_RAW)
        self.assertEqual(raw, PAYLOAD_RAW)
        self.assertEqual(len(payload["overlays"]), 8)
        self.assertNotIn(SCOPE["CONTRACT"], {r["path"] for r in payload["overlays"]})
        self.assertFalse(payload["expected_contract_comparison_only"]["write_to_source_permitted"])
        self.assertLess(len(CARRIER_RAW), 1024 * 1024)

    def test_exact_outer_identity_rejects_a_changed_byte(self):
        with self.assertRaises(AssertionError):
            SCOPE["decode_payload"](CARRIER_RAW + b" ")

    def test_truncated_single_gzip_refused_after_envelope_identity(self):
        compressed = base64.b64decode(json.loads(CARRIER_RAW)["base64"])
        raw, changes = self.envelope(compressed[:-1])
        with patch.dict(SCOPE, changes), self.assertRaises(AssertionError):
            SCOPE["decode_payload"](raw)

    def test_concatenated_gzip_refused_after_envelope_identity(self):
        compressed = base64.b64decode(json.loads(CARRIER_RAW)["base64"])
        raw, changes = self.envelope(compressed + gzip.compress(b"second member", mtime=0))
        with patch.dict(SCOPE, changes), self.assertRaises(AssertionError):
            SCOPE["decode_payload"](raw)

    def test_decoded_oversize_refused_at_original_bound(self):
        raw, changes = self.envelope(gzip.compress(PAYLOAD_RAW + b" " * 65536, mtime=0))
        with patch.dict(SCOPE, changes), self.assertRaises(AssertionError):
            SCOPE["decode_payload"](raw)

    def test_changed_decoded_bytes_refused(self):
        altered = PAYLOAD_RAW.replace(b"hepta.f24-nominal-source-authoring.payload.v1", b"hepta.f24-nominal-source-authoring.payload.v2", 1)
        self.assertEqual(len(altered), len(PAYLOAD_RAW))
        raw, changes = self.envelope(gzip.compress(altered, mtime=0))
        with patch.dict(SCOPE, changes), self.assertRaises(AssertionError):
            SCOPE["decode_payload"](raw)

    def test_base64_non_alphabet_refused(self):
        compressed = base64.b64decode(json.loads(CARRIER_RAW)["base64"])
        raw, changes = self.envelope(compressed, encoded_data="!" + base64.b64encode(compressed).decode())
        with patch.dict(SCOPE, changes), self.assertRaises(ValueError):
            SCOPE["decode_payload"](raw)

    def test_duplicate_json_names_and_non_json_number_refused(self):
        with self.assertRaises(AssertionError):
            SCOPE["data_json"](b'{"a":1,"a":2}')
        with self.assertRaises(ValueError):
            SCOPE["data_json"](b'{"a":NaN}')

    def test_contract_cannot_be_applied_as_an_overlay(self):
        payload = json.loads(PAYLOAD_RAW)
        payload["overlays"][0] = copy.deepcopy(payload["expected_contract_comparison_only"])
        decoded = encoded(payload)
        raw, changes = self.envelope(gzip.compress(decoded, mtime=0), SCOPE["pin"](decoded))
        with patch.dict(SCOPE, changes), self.assertRaises(AssertionError):
            SCOPE["decode_payload"](raw)

    def test_expected_contract_is_comparison_only(self):
        payload = json.loads(PAYLOAD_RAW)
        payload["expected_contract_comparison_only"]["write_to_source_permitted"] = True
        decoded = encoded(payload)
        raw, changes = self.envelope(gzip.compress(decoded, mtime=0), SCOPE["pin"](decoded))
        with patch.dict(SCOPE, changes), self.assertRaises(AssertionError):
            SCOPE["decode_payload"](raw)

    def test_full_original_author_forward_and_inverse_actual_patch(self):
        parent = ROOT / "control-tmp"
        parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as directory:
            path = Path(directory) / "native_source_author.py"
            original = (ROOT / "reference_archive_author.py").read_bytes()
            path.write_bytes(original)
            for diff, expected in (("author-forward.diff", DRIVER_RAW), ("author-inverse.diff", original)):
                result = subprocess.run(["/usr/bin/patch", "--batch", "--silent", "--posix", "-p1", "-i", str(PACKET / diff)],
                                        cwd=directory, capture_output=True, timeout=30)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))
                self.assertEqual(path.read_bytes(), expected)
        self.assertEqual((PACKET / "native_source_author.py").read_bytes(), DRIVER_RAW)


if __name__ == "__main__":
    unittest.main(verbosity=2)
