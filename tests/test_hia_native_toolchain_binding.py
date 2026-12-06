"""Keep current toolchain bindings separate from frozen business assertions."""
from pathlib import Path
import tempfile
import unittest

from tools import hia_native_toolchain_binding as binding


ROOT = Path(__file__).resolve().parents[1]


def predecessor(current, record):
    published, nodes = binding.parse_graph(current)
    for edit in record["edits"]:
        index = edit["node"]
        op, handle, args, payload = nodes[index]
        if (op, handle) != (edit["operation"], edit["handle"]):
            raise ValueError("recorded binding no longer identifies its exact node")
        if edit["field"] == "args":
            if list(args) != edit["after_args"]:
                raise ValueError("recorded current kit slice differs")
            args = tuple(edit["before_args"])
        else:
            if payload.hex() != edit["after_hex"]:
                raise ValueError("recorded current identity literal differs")
            payload = bytes.fromhex(edit["before_hex"])
        nodes[index] = (op, handle, args, payload)
    original = binding.encode_graph(published, nodes)
    if binding.pin(original) != record["predecessor"]:
        raise ValueError("inverse does not reproduce the complete frozen predecessor")
    return original


class NativeToolchainBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = binding.load_profile(ROOT)

    def current_graph(self, stage):
        return (ROOT / binding.BOOT / ("release_stage_" + stage + ".hiastd")).read_bytes()

    def test_all_exact_predecessors_reproduce_current_graphs(self):
        total = 0
        for stage in binding.STAGES:
            with self.subTest(stage=stage):
                current = self.current_graph(stage)
                record = self.profile["graphs"][stage]
                self.assertEqual(binding.pin(current), record["current"])
                original = predecessor(current, record)
                rebuilt = binding.bind_graph(original, stage, profile=self.profile)
                self.assertEqual(rebuilt, current)
                self.assertEqual(binding.bind_graph(current, stage, profile=self.profile), current)
                _, before = binding.parse_graph(original)
                _, after = binding.parse_graph(current)
                self.assertEqual(len(before), len(after))
                edits = {entry["node"] for entry in record["edits"]}
                for index, (old, new) in enumerate(zip(before, after, strict=True)):
                    self.assertEqual(old[:2], new[:2])
                    if index not in edits or old[0] not in (12, 15):
                        self.assertEqual(old, new)
                total += len(edits)
        self.assertEqual(total, 138)

    def test_changes_to_original_comparisons_are_refused(self):
        for stage in binding.STAGES:
            with self.subTest(stage=stage):
                current = self.current_graph(stage)
                original = predecessor(current, self.profile["graphs"][stage])
                published, nodes = binding.parse_graph(original)
                index = next(i for i, row in enumerate(nodes) if row[0] == 8)
                op, handle, args, payload = nodes[index]
                nodes[index] = (op, handle, tuple(reversed(args)), payload)
                changed = binding.encode_graph(published, nodes)
                self.assertNotEqual(changed, original)
                with self.assertRaises(ValueError):
                    binding.bind_graph(changed, stage, profile=self.profile)

    def test_a_toolchain_literal_cannot_be_used_as_business_data(self):
        stage = "value"
        original = predecessor(self.current_graph(stage), self.profile["graphs"][stage])
        published, nodes = binding.parse_graph(original)
        literal = next(row[1] for row in nodes if row[0] == 12 and row[3] == bytes.fromhex(
            self.profile["previous"]["selfhost_source"]["sha256"]))
        index = next(i for i, row in enumerate(nodes) if row[0] == 6)
        op, handle, args, payload = nodes[index]
        nodes[index] = (op, handle, (args[0], args[1], literal), payload)
        with self.assertRaisesRegex(ValueError, "non-comparison consumer"):
            binding.rewrite_predecessor(binding.encode_graph(published, nodes),
                                        self.profile["previous"], self.profile["current"])

    def test_profile_bytes_and_stage_domains_are_fixed(self):
        with self.assertRaises(ValueError):
            binding.bind_graph(self.current_graph("value"), "unregistered", profile=self.profile)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / binding.PROFILE_PATH
            path.parent.mkdir(parents=True)
            path.write_bytes((ROOT / binding.PROFILE_PATH).read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "unqualified native toolchain"):
                binding.load_profile(directory)


if __name__ == "__main__":
    unittest.main()
