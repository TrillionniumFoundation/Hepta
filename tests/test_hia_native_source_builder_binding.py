"""Exact source-builder successor plus all four unchanged original V3 controls.

The original V3 suite runs against a private, complete byte-for-byte inverse of
its original fourteen graphs. New tests exercise the seven actual successor
graphs. Neither test domain is relabeled as native release qualification.
"""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import types
import unittest

from tools import hia_native_source_builder_binding as binding


ROOT = Path(__file__).resolve().parents[1]


def graph(stage, root=ROOT):
    return (root / binding.prior.BOOT / ("release_stage_" + stage + ".hiastd")).read_bytes()


def profile_inputs(destination):
    for relative in ("tools/hia_native_toolchain_binding.py", binding.prior.PROFILE_PATH,
                     binding.PROFILE_PATH):
        path = destination / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / relative).read_bytes())


class SourceBuilderBindingTests(unittest.TestCase):
    def test_isolated_script_reads_exact_current_domain(self):
        result = subprocess.run([sys.executable, "-I", "-B",
            ROOT / "tools/hia_native_source_builder_binding.py", "--root", ROOT],
            capture_output=True, timeout=5, check=True)
        self.assertEqual(result.stderr, b"")
        observed = json.loads(result.stdout)
        self.assertEqual(observed, binding.prepare(ROOT))

    def test_complete_forward_inverse_preserves_all_other_nodes(self):
        profile = binding.load_profile(ROOT)
        edits = 0
        for stage in binding.STAGES:
            with self.subTest(stage=stage):
                current = graph(stage)
                previous = binding.inverse_graph(current, stage, root=ROOT)
                self.assertEqual(binding.bind_graph(previous, stage, root=ROOT), current)
                self.assertEqual(binding.bind_graph(current, stage, root=ROOT), current)
                record = profile["graphs"][stage]
                self.assertEqual(binding.pin(previous), record["previous"])
                self.assertEqual(binding.pin(current), record["current"])
                before_publications, before = binding.prior.parse_graph(previous)
                after_publications, after = binding.prior.parse_graph(current)
                self.assertEqual(before_publications, after_publications)
                self.assertEqual(len(previous), len(current))
                self.assertEqual(len(before), len(after))
                changed = {row["node"] for row in record["edits"]}
                self.assertEqual(len(changed), 2)
                for index, (old, new) in enumerate(zip(before, after, strict=True)):
                    self.assertEqual(old[:3], new[:3])
                    if index in changed:
                        self.assertEqual(old[0], 12)
                        self.assertNotEqual(old[3], new[3])
                    else:
                        self.assertEqual(old, new)
                edits += len(changed)
        self.assertEqual(edits, 14)
        self.assertIs(profile["whole_release_qualified"], False)

    def test_complete_graphs_refuse_mutation_partial_or_wrong_stage(self):
        for stage in binding.STAGES:
            current = graph(stage)
            previous = binding.inverse_graph(current, stage, root=ROOT)
            for raw in (current + b" ", current[:-1], previous + b"\0",
                        bytes([current[0] ^ 1]) + current[1:]):
                with self.subTest(stage=stage, size=len(raw)), self.assertRaises(ValueError):
                    binding.bind_graph(raw, stage, root=ROOT)
            other = next(value for value in binding.STAGES if value != stage)
            with self.assertRaises(ValueError):
                binding.bind_graph(current, other, root=ROOT)
        with self.assertRaisesRegex(ValueError, "unregistered"):
            binding.bind_graph(graph(binding.STAGES[0]), "future", root=ROOT)

    def test_original_v3_reader_still_refuses_new_domain(self):
        profile = binding.prior.load_profile(ROOT)
        for stage in binding.STAGES:
            current = graph(stage)
            with self.subTest(stage=stage), self.assertRaises(ValueError):
                binding.prior.bind_graph(current, stage, profile=profile)
            previous = binding.inverse_graph(current, stage, root=ROOT)
            self.assertEqual(binding.prior.bind_graph(previous, stage, profile=profile), previous)

    def test_literal_alias_to_business_input_is_rejected(self):
        stage = "value_extension"
        previous = binding.inverse_graph(graph(stage), stage, root=ROOT)
        published, nodes = binding.prior.parse_graph(previous)
        record = binding.load_profile(ROOT)["graphs"][stage]
        for edit in record["edits"]:
            changed = list(nodes)
            index = next(i for i, row in enumerate(changed) if row[0] == 6)
            op, handle, args, payload = changed[index]
            changed[index] = (op, handle, (args[0], args[1], edit["handle"]), payload)
            with self.subTest(field=edit["field"]), self.assertRaisesRegex(ValueError, "consumer"):
                binding.rewrite(binding.prior.encode_graph(published, changed),
                                binding.PREVIOUS, binding.CURRENT)

    def test_missing_extra_import_and_comparison_are_rejected(self):
        stage = "value_extension"
        previous = binding.inverse_graph(graph(stage), stage, root=ROOT)
        published, nodes = binding.prior.parse_graph(previous)
        record = binding.load_profile(ROOT)["graphs"][stage]
        compare = record["edits"][0]["comparison_node"]
        for changed in (nodes[:compare] + nodes[compare + 1:],
                        nodes + [nodes[compare]],
                        nodes + [(11, 2048, (), b"hia-source-build")]):
            with self.assertRaises(ValueError):
                binding.rewrite(binding.prior.encode_graph(published, changed),
                                binding.PREVIOUS, binding.CURRENT)
        changed = list(nodes)
        index = next(i for i, row in enumerate(nodes) if row[0] == 11
                     and row[3] == b"hia-source-build")
        op, handle, args, _ = changed[index]
        changed[index] = (op, handle, args, b"business-input")
        with self.assertRaises(ValueError):
            binding.rewrite(binding.prior.encode_graph(published, changed),
                            binding.PREVIOUS, binding.CURRENT)

    def test_complete_profile_and_previous_author_are_bound(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            profile_inputs(root)
            original = (root / binding.PROFILE_PATH).read_bytes()
            (root / binding.PROFILE_PATH).write_bytes(original + b" ")
            with self.assertRaisesRegex(ValueError, "complete source-builder binding profile"):
                binding.load_profile(root)
            (root / binding.PROFILE_PATH).write_bytes(original)
            path = root / "tools/hia_native_toolchain_binding.py"
            path.write_bytes(path.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "original V3 author changed"):
                binding.load_profile(root)
        with self.assertRaisesRegex(ValueError, "identity transition"):
            binding.rewrite(graph("value_extension"), binding.CURRENT,
                            {**binding.PREVIOUS, "bytes": 814476})

    def test_preparation_admits_all_before_writing_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            profile_inputs(root)
            for stage in binding.STAGES:
                path = root / binding.prior.BOOT / ("release_stage_" + stage + ".hiastd")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(binding.inverse_graph(graph(stage), stage, root=ROOT))
            with self.assertRaisesRegex(ValueError, "require explicit"):
                binding.prepare(root)
            last = root / binding.prior.BOOT / ("release_stage_" + binding.STAGES[-1] + ".hiastd")
            original = last.read_bytes()
            last.write_bytes(original + b" ")
            with self.assertRaises(ValueError):
                binding.prepare(root, write=True)
            first = binding.STAGES[0]
            self.assertEqual(graph(first, root), binding.inverse_graph(graph(first), first, root=ROOT))
            last.write_bytes(original)
            result = binding.prepare(root, write=True)
            self.assertIs(result["native_execution_claimed"], False)
            self.assertEqual(binding.prepare(root), result)
            for stage in binding.STAGES:
                self.assertEqual(graph(stage, root), graph(stage))


class OriginalV3Suite(unittest.TestSuite):
    """Execute all unchanged original tests against their exact old domain."""
    def countTestCases(self):
        return 4

    def run(self, result, debug=False):
        original_path = ROOT / "tests/test_hia_native_toolchain_binding.py"
        original_raw = original_path.read_bytes()
        binding.require(binding.pin(original_raw) == binding.PRIOR_TEST_PIN,
                        "complete original V3 test source changed")
        binding.load_profile(ROOT)
        with tempfile.TemporaryDirectory(prefix="hia-source-builder-v3-inverse-") as temporary:
            root = Path(temporary)
            profile_inputs(root)
            for stage in binding.prior.STAGES:
                raw = graph(stage)
                if stage in binding.STAGES:
                    raw = binding.inverse_graph(raw, stage, root=ROOT)
                old_profile = binding.prior.load_profile(ROOT)
                binding.require(binding.pin(raw) == old_profile["graphs"][stage]["current"],
                                "private legacy graph is not its complete original current input")
                path = root / binding.prior.BOOT / ("release_stage_" + stage + ".hiastd")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            module = types.ModuleType("original_v3_source_builder_tests")
            module.__file__ = str(original_path)
            exec(compile(original_raw, str(original_path), "exec"), module.__dict__)
            # Only the explicit fixture root changes; test and author bytes do not.
            module.ROOT = root
            suite = unittest.defaultTestLoader.loadTestsFromModule(module)
            binding.require(suite.countTestCases() == 4, "original V3 test inventory changed")
            suite.run(result, debug=debug)
        return result


def load_tests(loader, tests, pattern):
    tests.addTest(OriginalV3Suite())
    return tests


if __name__ == "__main__":
    unittest.main()
