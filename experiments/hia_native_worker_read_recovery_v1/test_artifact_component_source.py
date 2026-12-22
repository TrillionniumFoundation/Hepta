"""Source and complete-byte relation controls; no native image is executed."""
import ast
import copy
import struct
import unittest

from experiments.hia_native_worker_read_recovery_v1 import build_artifact as m
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document, packer_source, template


class CurrentArtifactSourceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline, _ = m.current.load_manifest()
        cls.prefix, cls.holes = template()

    def test_current_author_reproduces_complete_policy_and_packer(self):
        expected = (render_assembly(document()).encode(),
                    render_assembly(document(packer_source(), "artifact_publication_packer")).encode())
        for path, raw in zip(m.HIA[:2], expected):
            self.assertEqual(m.admission.capture(m.ROOT, path, self.baseline["core_files"][path]), raw)
        for path in (*m.HIA, m.GENERATOR, m.ADAPTER, m.CONTROL, m.STORE_CONTROL):
            self.assertIn(path, self.baseline["core_files"])

    def test_full_adapter_and_each_component_are_preserved(self):
        policy, stream = bytes(range(256)) * 2, b"stream-digest-body\x00\xff"
        packet, image = m.packed_relation(self.prefix, self.holes, policy, stream)
        self.assertEqual(struct.unpack("<3Q", packet[:24]), (m.MAGIC, len(policy), len(stream)))
        self.assertEqual(packet[24:], policy + stream)
        self.assertEqual(image[len(self.prefix):], policy + stream)
        expected = bytearray(self.prefix)
        struct.pack_into("<2Q", expected, 96, len(image), len(image))
        for name, at in self.holes.items():
            target = len(self.prefix) + (len(policy) if name == "sha_hole" else 0)
            self.assertEqual(at + 4 + struct.unpack_from("<i", image, at)[0], target)
            struct.pack_into("<i", expected, at, target - at - 4)
        self.assertEqual(image[:len(self.prefix)], expected)

    def test_invalid_adapter_component_and_original_capacity_are_refused(self):
        corrupt = bytearray(self.prefix)
        corrupt[self.holes["policy_hole"] - 1] = 0xe9
        entries = [dict(self.holes, sha_hole=True), dict(self.holes, sha_hole=len(self.prefix) - 3),
                   dict(self.holes, sha_hole=self.holes["policy_hole"])]
        for prefix, holes, policy, stream in [
                (bytes(corrupt), self.holes, b"p", b"s"),
                (b"not an ELF", self.holes, b"p", b"s"),
                (self.prefix, self.holes, b"", b"s"),
                (self.prefix, self.holes, b"p", b""),
                (self.prefix, self.holes, bytes(1 << 20), b"s"),
                *[(self.prefix, holes, b"p", b"s") for holes in entries]]:
            with self.subTest(holes=holes), self.assertRaises(ValueError):
                m.packed_relation(prefix, holes, policy, stream)

    def test_all_original_kernel_methods_and_budgets_remain_present(self):
        raw = m.admission.capture(m.ROOT, m.CONTROL, self.baseline["core_files"][m.CONTROL])
        inventory = m.kernel_inventory(raw)
        self.assertEqual({name for name in inventory if name.startswith("test_")}, set(m.KERNEL_TESTS))
        self.assertEqual(len(m.KERNEL_TESTS), 10)
        self.assertTrue({"setUp", "race", "run_app"} <= inventory.keys())
        tree = ast.parse(raw)
        cls = next(node for node in tree.body if isinstance(node, ast.ClassDef)
                   and node.name == "ArtifactPublicationKernelTests")
        altered = copy.deepcopy(tree)
        other = next(node for node in altered.body if isinstance(node, ast.ClassDef) and node.name == cls.name)
        other.body = [node for node in other.body if not (isinstance(node, ast.FunctionDef)
                      and node.name == m.KERNEL_TESTS[0])]
        with self.assertRaises(ValueError):
            m.kernel_inventory(ast.unparse(altered))
        self.assertIn("timeout=30", ast.unparse(next(node for node in cls.body
                      if isinstance(node, ast.FunctionDef) and node.name == "run_app")))
        self.assertEqual(m.OPERATIONS, ("publish", "verify", "withdraw", "store-put", "store-get", "store-hash"))
        self.assertEqual(len(m.current.FALSE_BOUNDARIES), 7)

    def test_all_original_store_methods_including_64MiB_and_fsync_are_retained(self):
        raw = m.admission.capture(m.ROOT, m.STORE_CONTROL, self.baseline["core_files"][m.STORE_CONTROL])
        inventory = m.kernel_inventory(raw, "store")
        self.assertEqual({name for name in inventory if name.startswith("test_")}, set(m.STORE_KERNEL_TESTS))
        self.assertEqual(len(m.STORE_KERNEL_TESTS), 9)
        self.assertTrue({"setUp", "run_store", "delayed_link_race"} <= inventory.keys())
        tree = ast.parse(raw)
        cls = next(node for node in tree.body if isinstance(node, ast.ClassDef)
                   and node.name == "AgentArtifactStoreKernelTests")
        self.assertIn("timeout=60", ast.unparse(next(node for node in cls.body
                      if isinstance(node, ast.FunctionDef) and node.name == "run_store")))
        for family in ("unknown", "publication"):
            with self.assertRaises(ValueError):
                m.kernel_inventory(raw, family)


if __name__ == "__main__":
    unittest.main()
