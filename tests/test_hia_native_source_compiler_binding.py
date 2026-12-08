"""Exact predecessor/successor controls for native release compiler binding v2."""
from copy import deepcopy
from hashlib import sha256
import importlib
import json
from pathlib import Path
import struct
import unittest

from tools.generate_hia_native_controller_release import (
    SOURCE_COMPILER_BINDING_PROFILE, current_source_compiler,
)
from tools.hia_native_release_dependencies import (
    check_authorities, read_recipe, release_dependencies,
)

ROOT = Path(__file__).resolve().parents[1]
AUTHORITY = "docs/HIA_NATIVE_SOURCE_COMPILER_BINDING_V2.json"


def nodes(raw):
    read_recipe(raw)
    count = struct.unpack_from("<Q", raw, 8)[0]
    cursor = 24
    result = []
    for _ in range(count):
        op, identity, argc, size = struct.unpack_from("<4Q", raw, cursor)
        start = cursor
        cursor += 32
        args = struct.unpack_from("<" + "Q" * argc, raw, cursor)
        cursor += argc * 8
        payload_start = cursor
        payload = raw[cursor:cursor + size]
        cursor += size
        result.append((op, identity, args, payload, start, payload_start, cursor))
    assert cursor == len(raw)
    return result


def compiler_binding_v2_input(relative, current):
    """Read the exact v2 graph through the separately frozen v3 binding."""
    from tools import hia_native_toolchain_binding as toolchain
    from tests.test_hia_native_toolchain_binding import predecessor

    prefix = "examples/hia_bootstrap/release_stage_"
    stages = ("value", "llvm_engine", "llvm_budget", "llvm_public", "proof")
    names = {prefix + stage + ".hiastd": stage for stage in stages}
    if relative not in names:
        raise ValueError("recipe is outside the original source-compiler binding domain")
    profile = toolchain.load_profile(ROOT)
    stage = names[relative]
    record = profile["graphs"][stage]
    if toolchain.pin(current) != record["current"]:
        raise ValueError("current recipe differs from the exact toolchain successor")
    original = predecessor(current, record)
    if toolchain.bind_graph(original, stage, profile=profile) != current:
        raise ValueError("source-compiler predecessor does not reproduce the complete current graph")
    return original


class NativeSourceCompilerBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.authority = json.loads((ROOT / AUTHORITY).read_bytes())

    def test_explicit_v2_profile_retains_construction_only_scope(self):
        value = self.authority
        self.assertEqual(value["schema"], "hepta.hia.native-source-compiler-binding.v2")
        self.assertEqual(SOURCE_COMPILER_BINDING_PROFILE, value["profile"])
        self.assertEqual(value["current_executing_tool"], {
            "bytes": 818691,
            "sha256": "affc4abc4b4ce0415406bce1268169bbed0f619b99d276e7b3e5713b4f95c8cb",
        })
        self.assertEqual(value["producer"]["source_head"],
                         "7cefea36b70420a8e9d69b0c36a6f013335c6f12")
        self.assertFalse(value["whole_release_qualified"])
        self.assertFalse(value["installed_qualified"])
        self.assertFalse(value["all_input_equivalence_proved"])

    def test_original_complete_recipes_and_frozen_receipts_remain(self):
        for item in self.authority["recipes"]:
            with self.subTest(recipe=item["path"]):
                old = (ROOT / item["predecessor_fixture"]).read_bytes()
                self.assertEqual({"bytes": len(old), "sha256": sha256(old).hexdigest()},
                                 item["predecessor"])
                frozen = (ROOT / item["frozen_receipt"]["path"]).read_bytes()
                self.assertEqual({"bytes": len(frozen), "sha256": sha256(frozen).hexdigest()},
                                 {k: item["frozen_receipt"][k] for k in ("bytes", "sha256")})
                self.assertEqual(
                    {k: json.loads(frozen)["compiler"][k] for k in ("bytes", "sha256")},
                    self.authority["frozen_construction_tool"])

    def test_all_five_authors_reproduce_complete_retained_successors(self):
        self.assertEqual(len(self.authority["recipes"]), 5)
        for item in self.authority["recipes"]:
            with self.subTest(recipe=item["path"]):
                module = importlib.import_module(item["author_module"])
                recipe, unused_paths, unused_resources = module.build_recipe()
                raw = (ROOT / item["path"]).read_bytes()
                self.assertEqual(recipe.binary(), raw)
                self.assertEqual(read_recipe(raw)["nodes"], item["nodes"])

    def test_only_both_executing_compiler_literals_change(self):
        previous = self.authority["superseded_executing_tool"]
        current = self.authority["current_executing_tool"]
        permitted = {
            bytes.fromhex(previous["sha256"]): bytes.fromhex(current["sha256"]),
            struct.pack("<Q", previous["bytes"]): struct.pack("<Q", current["bytes"]),
        }
        for item in self.authority["recipes"]:
            with self.subTest(recipe=item["path"]):
                before = (ROOT / item["predecessor_fixture"]).read_bytes()
                after = (ROOT / item["path"]).read_bytes()
                after = compiler_binding_v2_input(item["path"], after)
                old_nodes, new_nodes = nodes(before), nodes(after)
                self.assertEqual(len(old_nodes), len(new_nodes))
                restored, changed = bytearray(after), []
                for old, new in zip(old_nodes, new_nodes, strict=True):
                    if old == new:
                        continue
                    self.assertEqual(old[:3] + old[4:], new[:3] + new[4:])
                    self.assertEqual(old[0], 12)
                    self.assertIn(old[3], permitted)
                    self.assertEqual(new[3], permitted[old[3]])
                    restored[new[5]:new[6]] = old[3]
                    changed.append((old, new))
                self.assertEqual(len(changed), 2)
                self.assertEqual({old[3] for old, new in changed}, set(permitted))
                self.assertEqual(bytes(restored), before)

                imported = [row[1] for row in old_nodes
                            if row[0] == 11 and row[3] == b"hia-source-build"]
                self.assertEqual(len(imported), 1)
                for operation, payload in (
                    (13, bytes.fromhex(previous["sha256"])),
                    (17, struct.pack("<Q", previous["bytes"])),
                ):
                    derived = [row[1] for row in old_nodes
                               if row[0] == operation and row[2] == (imported[0],)]
                    constant = [row[1] for row in old_nodes
                                if row[0] == 12 and row[3] == payload]
                    self.assertEqual(len(derived), 1)
                    self.assertEqual(len(constant), 1)
                    self.assertEqual(sum(row[0] == 8 and row[2] == (derived[0], constant[0])
                                         for row in old_nodes), 1)

    def test_source_publication_domains_and_required_authorities_are_preserved(self):
        for item in self.authority["recipes"]:
            old = read_recipe((ROOT / item["predecessor_fixture"]).read_bytes())
            new = read_recipe((ROOT / item["path"]).read_bytes())
            for key in ("nodes", "publications", "sources", "bytes"):
                with self.subTest(recipe=item["path"], field=key):
                    self.assertEqual(old[key], new[key])
        required = release_dependencies(ROOT)["required_sources"]
        check_authorities(ROOT, required)

    def test_unknown_historical_construction_identity_is_refused(self):
        original = self.authority["frozen_construction_tool"]
        self.assertEqual(current_source_compiler(original),
                         self.authority["current_executing_tool"])
        cases = [
            {},
            dict(original, bytes=original["bytes"] + 1),
            dict(original, sha256="0" * 64),
            dict(original, sha256=original["sha256"].upper()),
            self.authority["superseded_executing_tool"],
            self.authority["current_executing_tool"],
        ]
        for value in cases:
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "construction identity"):
                    current_source_compiler(value)

    def test_actual_producer_inputs_are_exact_and_rebuild_is_not_relabelled(self):
        producer = self.authority["producer"]
        self.assertEqual(producer["retained_compiler"]["bytes"], 645560)
        self.assertEqual(producer["retained_compiler"]["sha256"],
                         "0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2")
        self.assertEqual(len(producer["source_sha256"]), 7)
        for name, digest in producer["source_sha256"].items():
            with self.subTest(path=name):
                self.assertEqual(sha256((ROOT / name).read_bytes()).hexdigest(), digest)
        self.assertTrue(producer["native_self_repack_equal"])
        self.assertTrue(producer["native_compiler_self_rebuild_equal"])
        self.assertFalse(producer["runtime_python_or_libc_or_child_required"])
        self.assertFalse(producer["whole_native_delivery_qualified"])

    def test_binding_does_not_mutate_the_historical_argument(self):
        original = deepcopy(self.authority["frozen_construction_tool"])
        retained = deepcopy(original)
        current_source_compiler(original)
        self.assertEqual(original, retained)


class NativeSourceCompilerBindingCompositionTests(unittest.TestCase):
    """The retained two-literal domain accepts only the exact later profile."""

    def test_current_stage_cannot_be_substituted_or_named_outside_the_original_domain(self):
        value = (ROOT / "examples/hia_bootstrap/release_stage_value.hiastd").read_bytes()
        engine = "examples/hia_bootstrap/release_stage_llvm_engine.hiastd"
        with self.assertRaisesRegex(ValueError, "exact toolchain successor"):
            compiler_binding_v2_input(engine, value)
        for name in ("examples/hia_bootstrap/release_stage_value_extension.hiastd",
                     "../examples/hia_bootstrap/release_stage_value.hiastd"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "original source-compiler"):
                compiler_binding_v2_input(name, value)

    def test_changed_business_literal_cannot_be_hidden_by_the_inverse(self):
        from tools import hia_native_toolchain_binding as toolchain
        name = "examples/hia_bootstrap/release_stage_value.hiastd"
        current = (ROOT / name).read_bytes()
        profile = toolchain.load_profile(ROOT)
        published, graph = toolchain.parse_graph(current)
        edited = {entry["node"] for entry in profile["graphs"]["value"]["edits"]}
        index = next(i for i, row in enumerate(graph)
                     if i not in edited and row[0] == 12 and row[3])
        op, handle, args, payload = graph[index]
        graph[index] = (op, handle, args, bytes([payload[0] ^ 1]) + payload[1:])
        changed = toolchain.encode_graph(published, graph)
        with self.assertRaisesRegex(ValueError, "exact toolchain successor"):
            compiler_binding_v2_input(name, changed)

    def test_current_caller_requires_the_complete_frozen_profile(self):
        import tempfile
        from unittest.mock import patch
        from tools import hia_native_toolchain_binding as toolchain

        name = "examples/hia_bootstrap/release_stage_value.hiastd"
        current = (ROOT / name).read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / toolchain.PROFILE_PATH
            path.parent.mkdir(parents=True)
            path.write_bytes((ROOT / toolchain.PROFILE_PATH).read_bytes() + b" ")
            with patch(__name__ + ".ROOT", root):
                with self.assertRaisesRegex(ValueError, "unqualified native toolchain"):
                    compiler_binding_v2_input(name, current)



if __name__ == "__main__":
    unittest.main()
