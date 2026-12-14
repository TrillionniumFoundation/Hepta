"""Exercise the current selection while keeping the original generation body."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch
from tools import qualify_hia_current_verified_record_bootstrap as selected

ROOT = Path(__file__).resolve().parents[1]


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


class CurrentVerifiedRecordBootstrapSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / selected.compiler.SOURCE).read_bytes()
        cls.binding = selected.current_compiler_binding(cls.source)

    def test_current_image_has_no_transferred_qualification(self):
        self.assertEqual(pin(self.source), selected.CURRENT_SOURCE)
        self.assertEqual(self.binding['source_profile'], selected.PROFILE)
        self.assertEqual(self.binding['expected_compiler'], selected.CURRENT_COMPILER)
        self.assertEqual(self.binding['retained_record_source'], selected.original.CURRENT_SOURCE)
        self.assertEqual(self.binding['retained_record_compiler'], selected.original.CURRENT_COMPILER)
        self.assertNotEqual(selected.CURRENT_COMPILER, selected.original.CURRENT_COMPILER)
        for key in ('historical_qualification_reused', 'full_cold_qualification', 'whole_program_retirement'):
            self.assertIs(self.binding[key], False)
        relation = self.binding['source_relation']
        self.assertTrue(relation['source_inverse_verified'])
        for key in ('physical_capture_rewritten', 'whole_cold_qualified', 'whole_native_delivery_qualified'):
            self.assertIs(relation[key], False)
        self.assertEqual(relation['retained_readers'], 7)

    def test_complete_source_inverse_changes_only_four_reviewed_call_targets(self):
        previous = selected.compiler.source_predecessor(self.source)
        self.assertEqual(pin(previous), selected.original.CURRENT_SOURCE)
        changed = [i for i, (old, new) in enumerate(zip(previous, self.source, strict=True)) if old != new]
        self.assertEqual(changed, list(selected.compiler.CALL_TARGET_OFFSETS))
        self.assertTrue(all(previous[i - 2:i + 2] == b'f37"'
                            and self.source[i - 2:i + 2] == b'f39"' for i in changed))

    def test_unreviewed_and_mutable_sources_are_refused(self):
        previous = selected.compiler.source_predecessor(self.source)
        changed = self.source[:100] + bytes([self.source[100] ^ 1]) + self.source[101:]
        for raw in (previous, self.source[:-1], self.source + b'\n', changed,
                    bytearray(self.source), self.source.decode()):
            with self.subTest(kind=type(raw).__name__), self.assertRaises(ValueError):
                selected.current_compiler_binding(raw)

    def test_original_generation_body_and_other_globals_are_identical(self):
        retained = dict(vars(selected.original))
        function = selected.selected_bootstrap()
        self.assertIs(function.__code__, selected.original.bootstrap.__code__)
        self.assertIsNot(function.__globals__, vars(selected.original))
        self.assertEqual(set(function.__globals__), set(retained))
        self.assertEqual({name for name in retained if function.__globals__[name] is not retained[name]},
                         {'manifest', 'current_compiler_binding'})
        self.assertTrue(all(vars(selected.original)[name] is value for name, value in retained.items()))
        self.assertEqual(pin((ROOT / selected.ORIGINAL).read_bytes()), selected.ORIGINAL_PIN)

    def test_loaded_native_generation_replacement_is_refused(self):
        for name in ('bootstrap', 'build_seed', 'compile_stage', 'source_manifest'):
            with self.subTest(name=name), patch.object(selected.original, name, lambda *a, **kw: None), \
                    self.assertRaises(ValueError):
                selected.checked_loaded_sources()
        selected.checked_loaded_sources()

    def test_mutated_loaded_original_literal_is_refused(self):
        before = deepcopy(selected.original.CURRENT_COMPILER)
        try:
            selected.original.CURRENT_COMPILER['sha256'] = '0' * 64
            with self.assertRaisesRegex(ValueError, 'loaded literal binding'):
                selected.checked_loaded_sources()
        finally:
            selected.original.CURRENT_COMPILER.clear()
            selected.original.CURRENT_COMPILER.update(before)
        selected.checked_loaded_sources()

    def test_changed_executing_and_retained_source_is_refused(self):
        read = Path.read_bytes
        for name in (selected.SELF, selected.ORIGINAL, 'tools/qualify_hia_selfhost.py'):
            path = ROOT / name
            def changed(candidate):
                raw = read(candidate)
                return raw + b'\n' if candidate == path else raw
            with self.subTest(path=name), patch.object(Path, 'read_bytes', changed), \
                    self.assertRaises(ValueError):
                selected.checked_loaded_sources()

    def test_all_current_inputs_are_in_generation_terminal_manifest(self):
        actual = selected.manifest()
        held = selected.compiler.Capture(ROOT)
        try:
            for name, expected in held.record()['inputs'].items():
                self.assertEqual(actual[name], expected['sha256'])
            self.assertEqual(actual[selected.SELF], pin((ROOT / selected.SELF).read_bytes())['sha256'])
            self.assertEqual(actual[selected.compiler.SOURCE], selected.CURRENT_SOURCE['sha256'])
            self.assertEqual(actual[selected.compiler.CONSTRUCTION], self.binding['construction']['sha256'])
        finally:
            held.verify()

    def test_explicit_profile_is_required_before_output_creation(self):
        for profile in (None, '', 'default', 'borrowed-u64', bytearray(selected.PROFILE.encode())):
            with self.subTest(profile=repr(profile)), self.assertRaisesRegex(ValueError, 'explicit word32'):
                selected.bootstrap(ROOT / 'must-not-create-current-record-output', source_profile=profile)
        self.assertFalse((ROOT / 'must-not-create-current-record-output').exists())

    def test_six_consumers_have_complete_inverse_and_forward_replay(self):
        for row in CONSUMERS:
            with self.subTest(path=row['path']):
                raw = (ROOT / row['path']).read_bytes()
                self.assertEqual(pin(raw), row['after'])
                restored = raw
                for old, current in reversed(row['edits']):
                    self.assertEqual(restored.count(current.encode()), 1)
                    restored = restored.replace(current.encode(), old.encode())
                self.assertEqual(pin(restored), row['before'])
                replay = restored
                for old, current in row['edits']:
                    self.assertEqual(replay.count(old.encode()), 1)
                    replay = replay.replace(old.encode(), current.encode())
                self.assertEqual(replay, raw)


CONSUMERS = [{'after': {'bytes': 6634, 'sha256': 'dba844acc61a0e3d4c28862da59a79fbb88c51efe820f88353f601811c8019b2'},
  'before': {'bytes': 6554,
             'sha256': '0a5bbba9823165794e341a4d4dcd81eb7b49a27612dba7259d37fe46acaab0af'},
  'edits': [['    from tools.qualify_hia_verified_record_bootstrap import bootstrap\n',
             '    from tools.qualify_hia_current_verified_record_bootstrap import bootstrap, PROFILE as '
             'RECORD_SOURCE_PROFILE\n'],
            ['        compiler = bootstrap(output / "compiler")\n',
             '        compiler = bootstrap(output / "compiler", '
             'source_profile=RECORD_SOURCE_PROFILE)\n']],
  'path': 'tools/qualify_hia_mcp_selfhost_profile.py'},
 {'after': {'bytes': 10406,
            'sha256': '16894aac965fbb9abdd2ab04d868716dda09d998cb13b320e93f17eeb15d8b92'},
  'before': {'bytes': 10326,
             'sha256': 'b323a794ef585372ea616163faaa8e2f86d8837221f3f8e7c615dd4c7831cc82'},
  'edits': [['    from tools.qualify_hia_verified_record_bootstrap import bootstrap\n',
             '    from tools.qualify_hia_current_verified_record_bootstrap import bootstrap, PROFILE as '
             'RECORD_SOURCE_PROFILE\n'],
            ["        compiler = bootstrap(output / 'compiler')\n",
             "        compiler = bootstrap(output / 'compiler', "
             'source_profile=RECORD_SOURCE_PROFILE)\n']],
  'path': 'tools/qualify_hia_current_arm64_components.py'},
 {'after': {'bytes': 7428, 'sha256': 'f829d8392cc7558d87f38a194e4346c5ca1b3315730726f040f53a721e3a128d'},
  'before': {'bytes': 7348,
             'sha256': 'c2345b6b1ec096dd0bdd97d44096ff07cf0eae8fda511ce08367ae76cbc850de'},
  'edits': [['    from tools.qualify_hia_verified_record_bootstrap import bootstrap\n',
             '    from tools.qualify_hia_current_verified_record_bootstrap import bootstrap, PROFILE as '
             'RECORD_SOURCE_PROFILE\n'],
            ["        compiler = bootstrap(output / 'compiler')\n",
             "        compiler = bootstrap(output / 'compiler', "
             'source_profile=RECORD_SOURCE_PROFILE)\n']],
  'path': 'tools/qualify_hia_arm64_pipeline.py'},
 {'after': {'bytes': 11472,
            'sha256': '39bfae5437eb209e12b87c4e789b2470d5827ee0e38fa201455fffd7ef4f64f1'},
  'before': {'bytes': 11392,
             'sha256': 'd195b2873e1b923d620423e528a7933a425d5092124f71a4f321c05bc0567acb'},
  'edits': [['    from tools.qualify_hia_verified_record_bootstrap import bootstrap\n',
             '    from tools.qualify_hia_current_verified_record_bootstrap import bootstrap, PROFILE as '
             'RECORD_SOURCE_PROFILE\n'],
            ['        compiler = bootstrap(output / "compiler")\n',
             '        compiler = bootstrap(output / "compiler", '
             'source_profile=RECORD_SOURCE_PROFILE)\n']],
  'path': 'tools/qualify_hia_worker_compiler_product.py'},
 {'after': {'bytes': 5796, 'sha256': 'a99ec04c909db0e25d5c36f989af8eddc888d8c2e87adb91fb8055eca4eb5a9b'},
  'before': {'bytes': 5716,
             'sha256': '217c5df019bd5ed7f3c30183c37c2e6061a96f9163cc0879bc5090fe85d15490'},
  'edits': [['    from tools.qualify_hia_verified_record_bootstrap import bootstrap\n',
             '    from tools.qualify_hia_current_verified_record_bootstrap import bootstrap, PROFILE as '
             'RECORD_SOURCE_PROFILE\n'],
            ['        compiler = bootstrap(output / "compiler")\n',
             '        compiler = bootstrap(output / "compiler", '
             'source_profile=RECORD_SOURCE_PROFILE)\n']],
  'path': 'tools/qualify_hia_worker_compiler_selection.py'},
 {'after': {'bytes': 9954, 'sha256': '10f8a00e7d0b22ce51683e04bb5083893cc2ae26dfa414aebb7f604660287119'},
  'before': {'bytes': 8312,
             'sha256': '9e007a8f49974c76f4f86b09a45166843201e8c2a83000d6fc7b40624e4d169b'},
  'edits': [['    from tools.qualify_hia_verified_record_bootstrap import bootstrap, CURRENT_COMPILER\n',
             '    from tools.qualify_hia_current_verified_record_bootstrap import bootstrap, '
             'CURRENT_COMPILER, PROFILE as RECORD_SOURCE_PROFILE\n'],
            ['        compiler = bootstrap(output / "compiler")\n',
             '        compiler = bootstrap(output / "compiler", '
             'source_profile=RECORD_SOURCE_PROFILE)\n'],
            ['PARTS = {\n',
             'VERSIONED_BASE = "f22f2c5b5552c1bc8b56062ef4668ef4a6d4e39d"\n'
             'VERSIONED_SOURCE = "examples/hia_bootstrap/mcp_jobs_v1_bridge_process.hepta"\n'
             'VERSIONED_BASELINE = {"bytes": 249916,\n'
             '    "sha256": "326811706c4fe5cdcc79913103c8c276dc60de8109a55973baec12013692c4f7"}\n'
             'PARTS = {\n'],
            ['    "tests/fixtures/hia_mcp_missing_owner_observation.json",\n)',
             '    "tests/fixtures/hia_mcp_missing_owner_observation.json",\n'
             '    VERSIONED_SOURCE,\n'
             '    "examples/hia_bootstrap/mcp_jobs_v1_bridge_result.hepta",\n'
             ')'],
            ['        (output / "parts.json").write_text(json.dumps(records, indent=2, sort_keys=True) '
             '+ "\\n")\n'
             '        body = (output / "worker-prepare.flat").read_bytes()\n',
             '        (output / "parts.json").write_text(json.dumps(records, indent=2, sort_keys=True) '
             '+ "\\n")\n'
             '        versioned = output / "v1-process"\n'
             '        versioned.mkdir(mode=0o700)\n'
             '        original = subprocess.check_output([\n'
             '            "git", "--no-replace-objects", "show", VERSIONED_BASE + ":" + '
             'VERSIONED_SOURCE],\n'
             '            cwd=ROOT, timeout=60)\n'
             '        assert pin(original) == VERSIONED_BASELINE\n'
             '        (versioned / "original.hepta").write_bytes(original)\n'
             '        versioned_records = {}\n'
             '        report["versioned_parts"] = versioned_records\n'
             '        report["versioned_baseline_commit"] = VERSIONED_BASE\n'
             '        for label, raw in (\n'
             '                ("original", original),\n'
             '                ("regenerated", (ROOT / VERSIONED_SOURCE).read_bytes()),\n'
             '                ("result", (ROOT / '
             '"examples/hia_bootstrap/mcp_jobs_v1_bridge_result.hepta").read_bytes())):\n'
             '            image, receipt = compile_stage(versioned, label, compiler, raw, '
             'output_extension=".flat")\n'
             '            versioned_records[label] = {"source_sha256": pin(raw)["sha256"],\n'
             '                "flat_bytes": image.stat().st_size, "flat_sha256": '
             'receipt["produced_sha256"]}\n'
             '            save()\n'
             '        (versioned / "parts.json").write_text(json.dumps(versioned_records, indent=2, '
             'sort_keys=True) + "\\n")\n'
             '        body = (output / "worker-prepare.flat").read_bytes()\n'],
            ['            HIA_TEST_MCP_STATUS_NATIVE=str(output), '
             'HIA_TEST_WORKER_PREPARE_EXE=str(worker))',
             '            HIA_TEST_MCP_STATUS_NATIVE=str(output), '
             'HIA_TEST_WORKER_PREPARE_EXE=str(worker),\n'
             '            HIA_TEST_MCP_V1_PROCESS_NATIVE=str(versioned))']],
  'path': 'tools/qualify_hia_mcp_job_bridge_current.py'}]


if __name__ == '__main__':
    unittest.main()
