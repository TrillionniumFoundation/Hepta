"""Location-adapter controls; synthetic compiler bytes are never executed.

The complete admission function is explicitly stubbed for storage controls;
one negative control also enters that unchanged real gate. These tests prove
neither a cold replay nor native compiler qualification.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import index_hia_native_cold_generations as indexer
from tools.hia_cold_compiler import read_cold_build_inputs


class NativeColdGenerationIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source_temp = tempfile.TemporaryDirectory(prefix="hia-index-source-")
        cls.addClassCleanup(cls.source_temp.cleanup)
        cls.source = Path(cls.source_temp.name).resolve()
        cls.git("init", "-q")
        cls.git("config", "user.name", "HIA location fixture")
        cls.git("config", "user.email", "hia-location-fixture@example.invalid")
        (cls.source / "source.txt").write_text("first immutable fixture\n")
        cls.git("add", "source.txt")
        cls.git("commit", "-qm", "first fixture")
        cls.head = cls.git("rev-parse", "HEAD").decode().strip()
        (cls.source / "source.txt").write_text("second immutable fixture\n")
        cls.git("commit", "-qam", "second fixture")
        cls.other_head = cls.git("rev-parse", "HEAD").decode().strip()
        cls.git("checkout", "-q", cls.head)

    @classmethod
    def git(cls, *args):
        result = subprocess.run(["git", "-c", "core.fsmonitor=false", *args],
                                cwd=cls.source, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=10, check=True)
        return result.stdout

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-index-output-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name).resolve()
        self.chain_path = self.base / "qualification.json"
        self.cold = self.base / "cold/final-cold.json"
        self.generations = self.cold.parent / "qualification/base"
        self.generations.mkdir(parents=True)
        self.image = b"synthetic nonexecutable location fixture\n"
        self.cold_raw = json.dumps({
            "schema": "hepta.hia.selfhost-cold-replay.v2",
            "generation_sha256": [sha256(self.image).hexdigest()] * 3,
        }).encode()
        self.cold.write_bytes(self.cold_raw)
        self.paths = []
        for name in ("B1", "B2", "B3"):
            path = self.generations / (name + ".flat")
            path.write_bytes(self.image)
            self.paths.append(path)
        self.chain = {
            "schema": "hepta.hia.current-native-production-chain.v1",
            "passed": True, "whole_cold_qualified": True,
            "whole_native_delivery_qualified": False,
            "qualification_scope": "NATIVE_COLD_COMPILER_ONLY",
            "source_head": self.head, "source": str(self.source),
            "qualification_wall_limit_seconds": 180, "cleanup_wall_limit_seconds": 3,
            "cold_storage": str(self.base),
            "cold": {"path": str(self.cold), **indexer._pin(self.cold_raw)},
            "generations": {name: indexer._pin(self.image)
                            for name in ("B0", "B1", "B2", "B3", "M1", "M2", "M3")},
        }
        self.write_chain()
        self.index = self.cold.with_suffix(".generations.json")
        self.source_patch = patch.object(indexer, "ROOT", self.source)
        self.source_patch.start()
        self.addCleanup(self.source_patch.stop)
        self.addCleanup(self.git, "checkout", "-q", "--force", self.head)
        self.sources = {"examples/nonexecuted.hepta": "1" * 64}

    def write_chain(self):
        self.chain_path.write_text(json.dumps(self.chain))

    def stub_gate(self, **options):
        return patch("tools.build_hia_json_preflight.admit_cold_build",
                     **({"return_value": self.sources} if not options else options))

    def invoke(self, **options):
        return indexer.index_generations(self.chain_path, head=options.get("head", self.head))

    def test_only_standard_locations_are_created_and_public_admission_runs_twice(self):
        original = {path: path.read_bytes() for path in (self.chain_path, self.cold, *self.paths)}
        with self.stub_gate() as gate:
            self.assertEqual(self.invoke(), self.index)
            self.assertEqual(gate.call_count, 2)
            for call in gate.call_args_list:
                self.assertEqual(call.args, (self.image, self.cold_raw))
            admitted = read_cold_build_inputs(self.cold)
        value = json.loads(self.index.read_bytes())
        self.assertEqual(set(value), {"schema", "source_head", "native_report", "generations",
                                     "location_index_only", "hosted_qualification_claimed"})
        self.assertIs(value["location_index_only"], True)
        self.assertIs(value["hosted_qualification_claimed"], False)
        self.assertNotIn("passed", value)
        self.assertNotIn("checks", value)
        self.assertEqual(admitted.compiler, self.paths[-1])
        self.assertEqual(admitted.report_bytes, self.cold_raw)
        self.assertEqual(admitted.source_head, self.head)
        self.assertEqual({path: path.read_bytes() for path in original}, original)
        self.assertEqual(self.index.stat().st_mode & 0o777, 0o400)

    def test_incomplete_chain_and_changed_source_or_limits_cannot_be_indexed(self):
        original = deepcopy(self.chain)
        for key, value in (("passed", False), ("passed", 1), ("whole_cold_qualified", False),
                           ("whole_cold_qualified", 1), ("schema", "other"),
                           ("source_head", self.other_head), ("source", str(self.base)),
                           ("qualification_wall_limit_seconds", 181),
                           ("qualification_wall_limit_seconds", 180.0),
                           ("cleanup_wall_limit_seconds", 4)):
            with self.subTest(field=key, value=value), self.stub_gate() as gate:
                self.chain = {**original, key: value}
                self.write_chain()
                with self.assertRaises(ValueError):
                    self.invoke()
                gate.assert_not_called()
                self.assertFalse(self.index.exists())

    def test_wrong_current_commit_and_dirty_tree_are_rejected(self):
        with self.stub_gate() as gate:
            with self.assertRaisesRegex(ValueError, "source commit differs"):
                self.invoke(head=self.other_head)
            source = self.source / "source.txt"
            raw = source.read_bytes()
            try:
                source.write_bytes(raw + b"dirty\n")
                with self.assertRaisesRegex(ValueError, "source tree must be clean"):
                    self.invoke()
            finally:
                source.write_bytes(raw)
            extra = self.source / "untracked.txt"
            try:
                extra.write_bytes(b"unexpected authoring input")
                with self.assertRaisesRegex(ValueError, "source tree must be clean"):
                    self.invoke()
            finally:
                extra.unlink()
            gate.assert_not_called()

    def test_real_complete_cold_admission_does_not_accept_synthetic_fixture(self):
        with self.assertRaises(ValueError):
            self.invoke()
        self.assertFalse(self.index.exists())

    def test_original_complete_admission_failure_prevents_publication(self):
        with self.stub_gate(side_effect=ValueError("unchanged complete gate refused")) as gate:
            with self.assertRaisesRegex(ValueError, "unchanged complete gate refused"):
                self.invoke()
            gate.assert_called_once_with(self.image, self.cold_raw)
        self.assertFalse(self.index.exists())

    def test_all_original_report_and_generation_bindings_are_required(self):
        original = deepcopy(self.chain)
        mutations = (("cold", "path", str(self.base / "other.json")),
                     ("cold", "bytes", len(self.cold_raw) + 1),
                     ("cold", "bytes", float(len(self.cold_raw))),
                     ("cold", "sha256", "0" * 64),
                     ("B1", "bytes", float(len(self.image))),
                     ("B2", "sha256", "0" * 64), ("B3", "extra", False))
        for name, field, value in mutations:
            with self.subTest(name=name, field=field), self.stub_gate() as gate:
                self.chain = deepcopy(original)
                target = self.chain["cold"] if name == "cold" else self.chain["generations"][name]
                target[field] = value
                self.write_chain()
                with self.assertRaises(ValueError):
                    self.invoke()
                gate.assert_not_called()
                self.assertFalse(self.index.exists())
        self.chain = deepcopy(original)
        del self.chain["generations"]["B2"]
        self.write_chain()
        with self.stub_gate() as gate, self.assertRaises(ValueError):
            self.invoke()
        gate.assert_not_called()

    def test_every_physical_generation_and_original_report_are_read(self):
        for path in (self.cold, *self.paths):
            raw = path.read_bytes()
            try:
                path.write_bytes(raw + b"drift")
                with self.subTest(path=path.name), self.stub_gate() as gate, self.assertRaises(ValueError):
                    self.invoke()
                gate.assert_not_called()
                self.assertFalse(self.index.exists())
            finally:
                path.write_bytes(raw)

    def test_leaf_parent_and_hardlink_aliases_are_rejected(self):
        second = self.paths[1]
        second.unlink()
        second.symlink_to(self.paths[0])
        with self.stub_gate(), self.assertRaises(ValueError):
            self.invoke()
        second.unlink()
        os.link(self.paths[0], second)
        with self.stub_gate(), self.assertRaises(ValueError):
            self.invoke()
        second.unlink()
        second.write_bytes(self.image)
        actual = self.base / "physical-cold"
        self.cold.parent.rename(actual)
        self.cold.parent.symlink_to(actual, target_is_directory=True)
        with self.stub_gate(), self.assertRaises(ValueError):
            self.invoke()
        self.assertFalse(os.path.lexists(self.index))

    def test_existing_index_and_dangling_symlink_are_never_replaced(self):
        prior = b"prior evidence"
        self.index.write_bytes(prior)
        with self.stub_gate() as gate, self.assertRaisesRegex(ValueError, "already exists"):
            self.invoke()
        gate.assert_not_called()
        self.assertEqual(self.index.read_bytes(), prior)
        self.index.unlink()
        self.index.symlink_to("missing-index")
        with self.stub_gate() as gate, self.assertRaisesRegex(ValueError, "already exists"):
            self.invoke()
        gate.assert_not_called()
        self.assertEqual(os.readlink(self.index), "missing-index")

    def test_duplicate_chain_fields_are_refused_before_admission(self):
        self.chain_path.write_bytes(self.chain_path.read_bytes()[:-1] + b', "passed": false}')
        with self.stub_gate() as gate, self.assertRaisesRegex(ValueError, "duplicate native cold field"):
            self.invoke()
        gate.assert_not_called()
        self.assertFalse(self.index.exists())

    def test_every_captured_input_is_rechecked_before_publication(self):
        for path in (self.chain_path, self.cold, *self.paths):
            original = path.read_bytes()
            def mutate(*_):
                path.write_bytes(original + b" ")
                return self.sources
            try:
                with self.subTest(path=path.name), self.stub_gate(side_effect=mutate), \
                        self.assertRaisesRegex(ValueError, "input changed"):
                    self.invoke()
                self.assertFalse(self.index.exists())
            finally:
                path.write_bytes(original)

    def test_equal_bytes_with_replaced_original_file_are_not_the_same_capture(self):
        def replace(*_):
            path = self.paths[1]
            path.unlink()
            path.write_bytes(self.image)
            return self.sources
        with self.stub_gate(side_effect=replace), self.assertRaisesRegex(ValueError, "input changed"):
            self.invoke()
        self.assertFalse(self.index.exists())

    def test_source_commit_is_rechecked_before_publication(self):
        def checkout(*_):
            self.git("checkout", "-q", self.other_head)
            return self.sources
        with self.stub_gate(side_effect=checkout), self.assertRaisesRegex(ValueError, "source commit differs"):
            self.invoke()
        self.assertFalse(self.index.exists())

    def test_post_publication_drift_cannot_return_success_or_authorize_a_caller(self):
        calls = []
        def mutate_on_second_gate(*_):
            calls.append(None)
            if len(calls) == 2:
                self.paths[1].write_bytes(self.image + b"changed after publication")
            return self.sources
        with self.stub_gate(side_effect=mutate_on_second_gate), \
                self.assertRaisesRegex(ValueError, "inputs changed"):
            self.invoke()
        self.assertEqual(len(calls), 2)
        self.assertTrue(self.index.exists())  # actual failed-attempt bytes stay reviewable
        with self.stub_gate() as gate, self.assertRaises(ValueError):
            read_cold_build_inputs(self.cold)
        gate.assert_not_called()
        self.assertNotIn("passed", json.loads(self.index.read_bytes()))


if __name__ == "__main__":
    unittest.main()
