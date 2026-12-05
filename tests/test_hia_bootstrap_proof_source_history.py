"""Strict complete-source bootstrap proof-history admission and rejection controls."""
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_current_source_generation as generation
from tools import hia_frozen_component_sources as engine
from tools import hia_agent_proof_source_history as proof

ROOT = Path(__file__).resolve().parents[1]
Q = generation.BOOTSTRAP_QUALIFIER
R = generation.BOOTSTRAP_QUALIFIER_READER
H = generation.PROOF_CALLER_HISTORY
E = generation.ENGINE
CURRENT = {
    Q: {"bytes": 29337, "sha256": "02fde5240bbb9c4905e2a284d406733c2d7e93f68428ba74db76d13fb10bac36"},
    R: {"bytes": 134716, "sha256": "4789a2208277664d9e3cbe568a991c1fb214881d015548aa53c5e307f802de36"},
}
PRIOR = {
    Q: {"bytes": 27399, "sha256": "7efa777ad565bc9c61b84fcc9d3e4ed93880497bf3a4fe1bb790fd34fec99767"},
    R: {"bytes": 132905, "sha256": "67f3a2eb75b5aab3af7b19cc532cb64bdffa08070e0911de7861773b52e8fc17"},
}
ORIGINAL = {"bytes": 24447, "sha256": "2516bfb54ea1d2117489189e97cc327ef215be082309104fb2d2110823123599"}


class BootstrapProofSourceHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = {name: (ROOT / name).read_bytes() for name in (Q, R, H, E)}
        for name, expected in CURRENT.items():
            if generation.pin(cls.current[name]) != expected:
                raise ValueError("control physical bootstrap source differs: " + name)
        cls.prior = {
            name: engine.history_inverse(cls.current[name],
                generation.BOOTSTRAP_PROOF_SOURCE_RELATIONS[name], PRIOR[name])
            for name in (Q, R)}
        cls.original = engine.history_inverse(cls.prior[Q],
            generation.BOOTSTRAP_QUALIFIER_SOURCE_RELATION, ORIGINAL)

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="hia-bootstrap-proof-history-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve(strict=True)
        for name, raw in self.current.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)

    def history(self):
        return generation.PhysicalHistory(self.root, Path.read_bytes)

    def invoke(self, names=(Q, R)):
        history = self.history()
        sources, report = generation._bootstrap_source_predecessor(history, names)
        return sources, report, history

    def physical(self):
        return {name: ((self.root / name).read_bytes(),
                      tuple(getattr((self.root / name).lstat(), field)
                            for field in ("st_dev", "st_ino", "st_mode", "st_uid",
                                          "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")))
                for name in self.current}

    def test_current_pair_restores_both_complete_predecessors_without_physical_writes(self):
        before = self.physical()
        sources, report, history = self.invoke()
        self.assertEqual(set(sources), {Q, R})
        self.assertEqual(generation.pin(sources[Q]), ORIGINAL)
        self.assertEqual(generation.pin(sources[R]), PRIOR[R])
        self.assertEqual(report["physical_current"], CURRENT[Q])
        self.assertEqual(report["physical_independent_reader"], CURRENT[R])
        relation = report["additive_proof_caller_source_history"]
        self.assertEqual(relation["complete_physical_sources"], CURRENT)
        self.assertEqual(relation["complete_predecessor_sources"], PRIOR)
        self.assertEqual(relation["proof_caller_history"],
                         {"path": H, **generation.pin(self.current[H])})
        for row in (report, relation):
            self.assertTrue(row["complete_inverse_and_forward_replay_verified"])
            for key in ("physical_capture_rewritten", "current_product_execution_qualified",
                        "whole_native_stack_qualified"):
                self.assertIs(row[key], False)
        self.assertIs(relation["prior_projection_is_physical_source"], False)
        self.assertEqual(history.captures, self.current)
        self.assertEqual(self.physical(), before)

    def test_preproof_pair_keeps_the_existing_complete_relation_and_review(self):
        for name in (Q, R):
            (self.root / name).write_bytes(self.prior[name])
        before = self.physical()
        sources, report, history = self.invoke()
        self.assertEqual(sources, {Q: self.original})
        self.assertEqual(report, {
            "scope": "EXPLICIT_ORIGINAL393_BOOTSTRAP_SOURCE_DATA_ONLY",
            "physical_current": PRIOR[Q], "retained_current": ORIGINAL,
            "physical_independent_reader": PRIOR[R],
            "complete_inverse_and_forward_replay_verified": True,
            "physical_capture_rewritten": False,
            "current_product_execution_qualified": False,
            "whole_native_stack_qualified": False,
        })
        self.assertNotIn(H, history.captures)
        self.assertEqual(self.physical(), before)

    def test_mixed_current_and_preproof_pairs_are_refused(self):
        for changed in (Q, R):
            with self.subTest(changed=changed):
                (self.root / changed).write_bytes(self.prior[changed])
                try:
                    with self.assertRaisesRegex(ValueError, "independent reader differs"):
                        self.invoke()
                finally:
                    (self.root / changed).write_bytes(self.current[changed])

    def test_each_physical_source_dependency_must_be_complete_and_present(self):
        for name in (Q, R, H, E):
            for missing in (False, True):
                with self.subTest(name=name, missing=missing):
                    path = self.root / name
                    if missing:
                        path.unlink()
                    else:
                        path.write_bytes(self.current[name] + b"\n")
                    try:
                        with self.assertRaises((ValueError, OSError)):
                            self.invoke()
                    finally:
                        path.write_bytes(self.current[name])
                        path.chmod(0o644)

    def test_source_symlinks_and_multiple_links_are_refused(self):
        for name in (Q, R, H, E):
            for linked in ("symlink", "hardlink"):
                with self.subTest(name=name, linked=linked):
                    path = self.root / name
                    other = self.root / ("private-" + path.name)
                    if linked == "symlink":
                        path.rename(other)
                        path.symlink_to(other)
                    else:
                        os.link(path, other)
                    try:
                        with self.assertRaises(ValueError):
                            self.invoke()
                    finally:
                        if linked == "symlink":
                            path.unlink()
                            other.rename(path)
                        else:
                            other.unlink()

    def test_each_inverse_requires_exact_coordinates_hashes_and_inserted_bytes(self):
        original = generation.BOOTSTRAP_PROOF_SOURCE_RELATIONS
        for name in (Q, R):
            for corruption in ("offset", "added_bytes", "prior_hash", "current_hash"):
                with self.subTest(name=name, corruption=corruption):
                    changed = deepcopy(original)
                    row = changed[name]
                    if corruption == "offset":
                        row["hunks"][0]["new_offset"] += 1
                    elif corruption == "added_bytes":
                        row["hunks"][0]["new_hex"] = "00" + row["hunks"][0]["new_hex"][2:]
                    elif corruption == "prior_hash":
                        row["old_sha256"] = "0" * 64
                    else:
                        row["new_sha256"] = "0" * 64
                    with patch.object(generation, "BOOTSTRAP_PROOF_SOURCE_RELATIONS", changed):
                        with self.assertRaises(ValueError):
                            self.invoke()

    def test_original_target_borrows_no_new_reader_or_helper_authority(self):
        (self.root / Q).write_bytes(self.original)
        for name in (R, H, E):
            (self.root / name).unlink()
        sources, report, history = self.invoke()
        self.assertEqual((sources, report), ({}, None))
        self.assertEqual(history.captures, {Q: self.original})

    def test_an_unselected_bootstrap_domain_captures_nothing(self):
        history = self.history()
        self.assertEqual(generation._bootstrap_source_predecessor(history, (R,)), ({}, None))
        self.assertEqual(history.captures, {})

    def test_imported_proof_helper_and_inverse_engine_must_match_captured_bytes(self):
        with patch.object(proof, "_EXECUTED_SOURCE", proof._EXECUTED_SOURCE + b"\n"):
            with self.assertRaisesRegex(ValueError, "imported another"):
                self.invoke()
        changed = self.root / "changed-engine.py"
        changed.write_bytes(self.current[E] + b"\n")
        with patch.object(engine, "__file__", str(changed)):
            with self.assertRaisesRegex(ValueError, "imported another inverse engine"):
                self.invoke()

    def test_later_physical_bytes_or_mode_changes_are_detected_on_reread(self):
        for name in (Q, R, H, E):
            for kind in ("bytes", "mode"):
                with self.subTest(name=name, kind=kind):
                    _, _, history = self.invoke()
                    path = self.root / name
                    if kind == "bytes":
                        path.write_bytes(self.current[name] + b"\n")
                    else:
                        path.chmod(0o600)
                    try:
                        with self.assertRaises(ValueError):
                            history.capture(path)
                    finally:
                        path.write_bytes(self.current[name])
                        path.chmod(0o644)


class RetainedProofCallerSourceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="hia-retained-proof-caller-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve(strict=True)
        self.name = generation.PROOF_CALLER_SOURCE
        self.current = {name: (ROOT / name).read_bytes() for name in (self.name, H)}
        for name, raw in self.current.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        self.prior, _ = proof.predecessor(self.current[self.name])

    def invoke(self):
        history = generation.PhysicalHistory(self.root, Path.read_bytes)
        sources, report = generation._retained_proof_caller_source(history, (self.name,))
        return sources, report, history

    def test_complete_current_proof_tests_remain_physical_while_prior_bytes_are_separate(self):
        before = {name: ((self.root / name).read_bytes(), (self.root / name).stat().st_ctime_ns)
                  for name in self.current}
        sources, report, history = self.invoke()
        self.assertEqual(sources, {self.name: self.prior})
        self.assertEqual(generation.pin(self.prior), {
            "bytes": 24953, "sha256": "cb958dfdac9ae83b421a55c34109247dbda64af85171525969da55ad3a6d1f03"})
        self.assertEqual(report["physical_current"], {
            "bytes": 25975, "sha256": "b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb"})
        self.assertEqual(history.captures, self.current)
        self.assertEqual(history.prior_sources, {})
        self.assertTrue(report["complete_inverse_and_forward_replay_verified"])
        for key in ("physical_capture_rewritten", "prior_projection_is_physical_source",
                    "current_product_execution_qualified", "whole_native_stack_qualified"):
            self.assertIs(report[key], False)
        self.assertEqual({name: ((self.root / name).read_bytes(), (self.root / name).stat().st_ctime_ns)
                          for name in self.current}, before)

    def test_the_already_retained_proof_source_borrows_no_new_helper(self):
        (self.root / self.name).write_bytes(self.prior)
        (self.root / H).unlink()
        sources, report, history = self.invoke()
        self.assertEqual((sources, report), ({}, None))
        self.assertEqual(history.captures, {self.name: self.prior})

    def test_missing_or_unknown_proof_source_is_refused(self):
        path = self.root / self.name
        for raw in (None, self.current[self.name] + b"\n", self.prior + b"\n"):
            with self.subTest(missing=raw is None):
                if raw is None:
                    path.unlink()
                else:
                    path.write_bytes(raw)
                try:
                    with self.assertRaises((OSError, ValueError)):
                        self.invoke()
                finally:
                    path.write_bytes(self.current[self.name])
                    path.chmod(0o644)

    def test_current_proof_source_requires_complete_physical_helper(self):
        path = self.root / H
        for missing in (False, True):
            with self.subTest(missing=missing):
                if missing:
                    path.unlink()
                else:
                    path.write_bytes(self.current[H] + b"\n")
                try:
                    with self.assertRaises((OSError, ValueError)):
                        self.invoke()
                finally:
                    path.write_bytes(self.current[H])
                    path.chmod(0o644)

    def test_unselected_proof_source_cannot_acquire_an_authority(self):
        def forbidden(path):
            self.fail("an unrelated source domain captured proof data: " + str(path))
        history = generation.PhysicalHistory(self.root, forbidden)
        self.assertEqual(generation._retained_proof_caller_source(history, (Q, R)), ({}, None))
        self.assertEqual(history.captures, {})

    def test_late_current_proof_or_helper_changes_are_refused(self):
        for name in self.current:
            with self.subTest(name=name):
                _, _, history = self.invoke()
                path = self.root / name
                path.write_bytes(self.current[name] + b"\n")
                try:
                    with self.assertRaisesRegex(ValueError, "physical input changed"):
                        history.capture(path)
                finally:
                    path.write_bytes(self.current[name])


class RetainedReleaseInstallFixtureSourceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="hia-retained-release-install-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve(strict=True)
        self.name = generation.RELEASE_INSTALL_SOURCE
        self.raw = (ROOT / self.name).read_bytes()
        self.path = self.root / self.name
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(self.raw)
        self.path.chmod(0o644)

    def invoke(self):
        history = generation.PhysicalHistory(self.root, Path.read_bytes)
        sources, review = generation._retained_release_install_source(history, (self.name,))
        return sources, review, history

    def test_complete_current_fixture_maps_to_the_original_131_source_pin(self):
        before = self.path.read_bytes(), self.path.stat().st_ctime_ns
        sources, review, history = self.invoke()
        self.assertEqual(generation.pin(self.raw), {
            "bytes": 35712, "sha256": "d0b8ab7ad1b63837a9fa26956a0a9848f06422c45ebed66c89af19e0e56159cc"})
        self.assertEqual(generation.pin(sources[self.name]), {
            "bytes": 35511, "sha256": "e9066cee6b34ebdf59e68f12a1493c45c57a611860b09c7d18a507b78811a240"})
        self.assertEqual(history.captures, {self.name: self.raw})
        self.assertEqual(history.prior_sources, {})
        self.assertTrue(review["complete_inverse_and_forward_replay_verified"])
        self.assertIs(review["physical_capture_rewritten"], False)
        self.assertIs(review["current_product_execution_qualified"], False)
        self.assertIs(review["whole_native_stack_qualified"], False)
        self.assertEqual((self.path.read_bytes(), self.path.stat().st_ctime_ns), before)

    def test_complete_prior_fixture_remains_a_legacy_source_without_new_authorities(self):
        prior = generation.release_install_source_predecessor(self.raw)
        self.path.write_bytes(prior)
        sources, review, history = self.invoke()
        self.assertEqual((sources, review), ({}, None))
        self.assertEqual(history.captures, {self.name: prior})

    def test_missing_changed_and_partially_reverted_fixture_sources_refuse(self):
        values = (None, self.raw + b"\n",
                  self.raw.replace(b"'source_manifest': sources,", b"'source_manifest': {},", 1))
        for raw in values:
            with self.subTest(missing=raw is None):
                if raw is None:
                    self.path.unlink()
                else:
                    self.path.write_bytes(raw)
                try:
                    with self.assertRaises((OSError, ValueError)):
                        self.invoke()
                finally:
                    self.path.write_bytes(self.raw)
                    self.path.chmod(0o644)

    def test_unselected_fixture_source_captures_nothing(self):
        def forbidden(path):
            self.fail("unselected fixture source was captured: " + str(path))
        history = generation.PhysicalHistory(self.root, forbidden)
        self.assertEqual(generation._retained_release_install_source(history, (Q, R)), ({}, None))
        self.assertEqual(history.captures, {})


class PackagingSourceHistoryTests(unittest.TestCase):
    """Metadata extensions must not loosen original393 physical admission."""

    BASE = {"bytes": 104564,
            "sha256": "4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df"}
    ENDS = {
        'complete_worker_root_and_cast_support': {'bytes': 109693, 'sha256': '77af319eaef5b9f86abae37ba2f0d208a289e68860928ec1ecb17a9973b46ae3'},
        'complete_direct_support': {'bytes': 108159, 'sha256': 'bb959629c5b86b419223740c763d6cfe5dee09a6a1b1d014e773d7c5b8747418'},
        'complete_register_and_transport_support': {'bytes': 108455, 'sha256': '4238f35b1d2f8302b4968baea55d6505382091f77b4d9cf5e42666b0c8fd3c39'},
        "complete_current_support": {'bytes': 106534, 'sha256': 'ca5b0e0667f9fe8313758779a74e10eb96e452cadd8fd95cd60147cfb999502a'},
        "compiler_fixtures": {"bytes": 104894,
            "sha256": "de65604bc35ae568e183a51cd330908e24bbf0c70fcc12384e56addf5b5071ae"},
        "complete_qa_closure": {"bytes": 105397,
            "sha256": "a1b015452ae375830df1295cfa26390e52e9972aeae849c4862570d46678e0a2"},
    }

    @classmethod
    def setUpClass(cls):
        cls.name = generation.RESOURCE_CALLER
        physical = (ROOT / cls.name).read_bytes()
        if generation.pin(physical) == cls.BASE:
            cls.baseline = physical
        else:
            candidates = [key for key, value in cls.ENDS.items()
                          if generation.pin(physical) == value]
            if len(candidates) != 1:
                raise ValueError("unreviewed physical packaging control source")
            cls.baseline = engine.history_inverse(physical,
                generation.RESOURCE_PACKAGING_SOURCE_RELATIONS[candidates[0]], cls.BASE)
        cls.variants = {name: generation._forward_source_relation(cls.baseline,
            generation.RESOURCE_PACKAGING_SOURCE_RELATIONS[name], engine)
            for name in cls.ENDS}
        if {name: generation.pin(raw) for name, raw in cls.variants.items()} != cls.ENDS:
            raise ValueError("packaging control complete endpoints differ")
        cls.engine = (ROOT / E).read_bytes()

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="hia-packaging-source-history-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve(strict=True)
        self.write(self.name, self.variants["complete_qa_closure"])
        self.write(E, self.engine)

    def write(self, name, raw):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        path.chmod(0o644)

    def physical(self):
        return {name: ((self.root / name).read_bytes(),
                       tuple(getattr((self.root / name).lstat(), field)
                             for field in ("st_dev", "st_ino", "st_mode", "st_uid",
                                           "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")))
                for name in (self.name, E)}

    def invoke(self, raw=None):
        history = generation.PhysicalHistory(self.root, Path.read_bytes)
        if raw is None:
            raw = (self.root / self.name).read_bytes()
        prior, review = generation._resource_packaging_source_predecessor(history, raw)
        return prior, review, history

    def test_both_complete_metadata_extensions_keep_physical_capture_and_all_test_bodies(self):
        import ast
        def definitions(raw):
            return [ast.dump(node, include_attributes=False)
                    for node in ast.walk(ast.parse(raw))
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
        baseline_methods = definitions(self.baseline)
        for profile, raw in self.variants.items():
            with self.subTest(profile=profile):
                self.write(self.name, raw)
                before = self.physical()
                prior, review, history = self.invoke()
                self.assertEqual(prior, self.baseline)
                self.assertEqual(definitions(raw), baseline_methods)
                self.assertEqual(history.captures, {self.name: raw, E: self.engine})
                self.assertEqual(history.prior_sources, {})
                self.assertEqual(review["profile"], profile)
                self.assertEqual(review["complete_physical_current"], self.ENDS[profile])
                self.assertEqual(review["complete_reference_current"], self.BASE)
                self.assertTrue(review["complete_inverse_and_forward_replay_verified"])
                for flag in ("physical_capture_rewritten", "original_test_methods_changed",
                             "original_fixed_authorities_changed",
                             "current_product_execution_qualified", "whole_native_stack_qualified"):
                    self.assertIs(review[flag], False)
                self.assertEqual(self.physical(), before)

    def test_old_complete_caller_has_no_added_source_authority(self):
        self.write(self.name, self.baseline)
        prior, review, history = self.invoke()
        self.assertEqual((prior, review), (self.baseline, None))
        self.assertEqual(history.captures, {self.name: self.baseline})

    def test_unreviewed_metadata_or_test_body_changes_are_refused(self):
        raw = self.variants["complete_qa_closure"]
        variants = (raw + b"\n",
                    raw.replace(b"'tools/hia_core_reference_source.py'",
                                b"'tools/unreviewed.py'", 1),
                    raw.replace(b"def ", b"def  ", 1))
        for changed in variants:
            with self.subTest(pin=generation.pin(changed)):
                self.assertNotEqual(changed, raw)
                self.write(self.name, changed)
                with self.assertRaisesRegex(ValueError, "mixed or unreviewed"):
                    self.invoke()

    def test_caller_argument_cannot_replace_its_physical_capture(self):
        with self.assertRaisesRegex(ValueError, "differs from its physical source"):
            self.invoke(self.baseline)

    def test_missing_or_changed_complete_inverse_engine_is_refused(self):
        for raw in (None, self.engine + b"\n"):
            with self.subTest(missing=raw is None):
                if raw is None:
                    (self.root / E).unlink()
                else:
                    self.write(E, raw)
                try:
                    with self.assertRaises((OSError, ValueError)):
                        self.invoke()
                finally:
                    self.write(E, self.engine)

    def test_another_imported_engine_is_refused(self):
        replacement = self.root / "another_engine.py"
        replacement.write_bytes(self.engine + b"\n")
        with patch.object(engine, "__file__", str(replacement)):
            with self.assertRaisesRegex(ValueError, "imported another inverse engine"):
                self.invoke()

    def test_late_physical_caller_or_engine_changes_are_refused(self):
        for name in (self.name, E):
            with self.subTest(name=name):
                raw = (self.root / name).read_bytes()
                _, _, history = self.invoke()
                self.write(name, raw + b"\n")
                try:
                    with self.assertRaisesRegex(ValueError, "physical input changed"):
                        generation._resource_packaging_source_predecessor(
                            history, (self.root / self.name).read_bytes())
                finally:
                    self.write(name, raw)

    def group(self, raw, take=Path.read_bytes):
        from tools import hia_native_cold_caller_history as cold
        names = (set(generation.UNIFIED393_CURRENT)
                 | set(generation.UNIFIED393_AUTHORITIES)
                 | set(generation.CURRENT_RESOURCE_INPUTS)
                 | {generation.UNIFIED393_FIXTURE, E, cold.HISTORY_SOURCE})
        for name in names:
            self.write(name, (ROOT / name).read_bytes())
        self.write(self.name, raw)
        history = generation.PhysicalHistory(self.root, take)
        history.capture(self.root / E)
        history.capture(self.root / cold.HISTORY_SOURCE)
        return history

    def test_complete_original_131_group_uses_exact_reference_and_retains_actual_new_capture(self):
        for profile, raw in self.variants.items():
            with self.subTest(profile=profile):
                history = self.group(raw)
                before = self.physical()
                sources, review = generation._unified393_sources(
                    history, tuple(generation.UNIFIED393_CURRENT))
                self.assertEqual({name: generation.pin(data) for name, data in sources.items()},
                                 generation.UNIFIED393_PRIOR)
                self.assertEqual(review["physical_profile"], "current")
                self.assertEqual(review["complete_current_sources"][self.name], self.ENDS[profile])
                self.assertEqual(review["complete_reference_current_sources"],
                                 generation.UNIFIED393_CURRENT)
                self.assertEqual(review["additive_packaging_source_history"]["profile"], profile)
                self.assertEqual(history.captures[self.name], raw)
                self.assertEqual(history.prior_sources, {})
                self.assertEqual(self.physical(), before)

    def test_packaging_extension_does_not_admit_a_mixed_companion_group(self):
        history = self.group(self.variants["complete_qa_closure"])
        other = next(name for name in generation.UNIFIED393_CURRENT if name != self.name)
        self.write(other, (self.root / other).read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "physical source group is mixed or unreviewed"):
            generation._unified393_sources(history, tuple(generation.UNIFIED393_CURRENT))

    def test_reference_callback_rereads_physical_source_at_terminal_consumption(self):
        reads = []
        def take(path):
            if path == self.root / self.name:
                reads.append(str(path))
                if len(reads) == 3:
                    path.write_bytes(path.read_bytes() + b"\n")
            return path.read_bytes()
        history = self.group(self.variants["complete_qa_closure"], take=take)
        with self.assertRaisesRegex(ValueError, "capture differs from physical input|physical input changed"):
            generation._unified393_sources(history, tuple(generation.UNIFIED393_CURRENT))
        self.assertEqual(len(reads), 3)


if __name__ == "__main__":
    unittest.main()
