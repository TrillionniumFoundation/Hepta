import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import hia_pair_release as release


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.old = dict(release="a"*64, generation=1, folder="release-old", probe_object="b"*64)
        self.latest = dict(release="c"*64, generation=2, folder="release-new", probe_object="d"*64)
        self.active = self.root / "selected.json"
        self.active.write_text(json.dumps(self.latest))
        self.target = self.root / self.old["folder"] / "bin"
        self.target.mkdir(parents=True)

    def select(self, old, current=None):
        return release.activate(self.root, self.root, self.old["release"],
                                current or self.latest, restore=old)

    @patch.object(release, "check")
    @patch.object(release, "probe")
    def test_reselection_preserves_identity_and_increases_generation(self, probe, check):
        probe.return_value = self.old["probe_object"]
        result = self.select(self.old)
        self.assertEqual(result, dict(self.old, generation=3, prior_release=self.latest["release"]))
        self.assertEqual(result, json.loads(self.active.read_text()))
        probe.assert_called_once_with(self.target, self.old["release"])
        with self.assertRaisesRegex(ValueError, "stale"):
            self.select(self.old)

    @patch.object(release, "check")
    @patch.object(release, "probe")
    def test_failed_probe_retains_both_installations(self, probe, check):
        probe.return_value = "e"*64
        with self.assertRaisesRegex(ValueError, "probe differs"):
            self.select(self.old)
        self.assertTrue(self.target.is_dir())
        self.assertEqual(self.latest, json.loads(self.active.read_text()))

    @patch.object(release, "check")
    @patch.object(release, "probe")
    def test_wrong_record_does_not_select_or_probe(self, probe, check):
        for field, value in (("folder", "release-new"), ("folder", "release-absent"),
                             ("generation", 2), ("generation", True), ("release", "f"*64)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.select({**self.old, field: value})
        self.assertFalse(probe.called)
        self.assertEqual(self.latest, json.loads(self.active.read_text()))


class SessionTests(unittest.TestCase):
    def test_explicit_sessions_preserve_the_default_recovery_key(self):
        from tools.hia_pair_compile import request_prefix
        old = "partition/" + "a"*64
        self.assertEqual(request_prefix("a"*64, None), old)
        self.assertEqual(request_prefix("a"*64, "trial-2"), old + "/trial-2")
        for bad in ("x"*49, "", "two/paths", " bad", "n\n", "abc?"):
            with self.assertRaises(ValueError):
                request_prefix("a"*64, bad)
