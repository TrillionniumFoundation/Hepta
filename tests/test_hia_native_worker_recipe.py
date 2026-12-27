"""Finite current-native recipe controls.

The small synthetic pin maps in parser tests are shape fixtures only. The
separate context control captures the actual current Core and all native
member bytes; no test fixture is an installation or execution receipt.
"""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import struct
import tempfile
import unittest

from tools import hia_native_worker_recipe as recipe
from tools.hia_native_worker_capsule_roles import KINDS, checked_roles
from tools.generate_hia_current_worker_capsule_recipes import (
    Capture, CONTEXT_SCHEMA, context_inputs, json_bytes, object_pairs,
)

CONTEXT = None


def configure(context):
    global CONTEXT
    CONTEXT = Path(context)


def encode(nodes, publications=2):
    raw = bytearray(struct.pack("<8s2Q", b"HIASTD01", len(nodes), publications))
    for operation, identity, args, payload in nodes:
        raw += struct.pack("<4Q", operation, identity, len(args), len(payload))
        raw += struct.pack("<" + "Q" * len(args), *args) + payload
    return bytes(raw)


class CurrentNativeRecipeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if CONTEXT is None:
            raise ValueError("an explicit actual current recipe context is required")
        cls.capture = Capture()
        cls.context = json_bytes(cls.capture.read(CONTEXT))
        cls.actual = context_inputs(cls.capture, cls.context)
        cls.raw = recipe.generate_recipe("evaluate-full")
        cls.plan = recipe.decode_recipe(cls.raw)

    @classmethod
    def tearDownClass(cls):
        cls.capture.close()

    def _fixture_pins(self):
        required = recipe.recipe_requirements("evaluate-full")
        pin = {"bytes": 1, "sha256": sha256(b"x").hexdigest()}
        return ({p: dict(pin) for p in required["source_paths"]},
                {p: dict(pin) for p in required["product_names"]})

    def _reject_node(self, index, node):
        nodes = list(self.plan["nodes"])
        nodes[index] = node
        with self.assertRaises(ValueError):
            recipe.decode_recipe(encode(nodes))

    def test_all_six_real_recipe_graphs_are_deterministic(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                raw = recipe.generate_recipe(kind)
                self.assertEqual(raw, recipe.generate_recipe(kind))
                plan = recipe.decode_recipe(raw)
                self.assertGreater(len(plan["nodes"]), 100)
                self.assertEqual(plan["outputs"], (kind + "-worker-capsule.bin", kind + "-worker.json"))
                self.assertIn(6, [row[0] for row in plan["nodes"]])
                self.assertEqual(plan["remaining_handles"], ())

    def test_actual_complete_207_native_members_are_bound(self):
        rows = recipe.parse_member_plan(self.actual["member_plan"])
        self.assertEqual(len(rows), 207)
        self.assertEqual(len(self.actual["member_pins"]), 207)
        self.assertEqual([row["index"] for row in rows], list(range(207)))
        self.assertEqual({row["name"] for row in rows}, set(self.actual["member_pins"]))

    def test_actual_current_declarations_are_read_without_v2_substitution(self):
        declarations = self.actual["declarations"]
        self.assertFalse(declarations["legacy_v2_lowering_interface_present"])
        self.assertEqual(declarations["lowering_abi"], "docs/HIA_CORE_LOWERING_ABI.json")
        self.assertEqual(declarations["lowering_schema"], "hepta.hia.core-lowering-native.v1")
        self.assertIn("machine-plan", declarations["json_candidates"])
        self.assertIn("HEPTA_HIA_WORKER_REQUEST_MANIFEST", declarations["native_helpers"])
        self.assertGreater(len(declarations["lowering_units"]), 0)

    def test_full_recipe_preserves_ordered_native_descriptor_domain(self):
        roles = checked_roles("evaluate-full")
        self.assertEqual(len(roles), len(set(roles)))
        self.assertGreater(len(roles), len(checked_roles("read")))
        for name in ("hia-agent-evaluate-run-worker-carrier", "hia-agent-store",
                     "hia-agent-evaluate-replay-worker-carrier", "hia-agent-evaluate-full-launcher"):
            self.assertIn(name, self.plan["imports"])

    def test_full_recipe_keeps_current_source_captures(self):
        paths = {path for _, path in self.plan["captures"]}
        self.assertIn("examples/hia_bootstrap/selfhost.hepta", paths)
        self.assertIn("examples/hia_bootstrap/source_worker_capsule_check_evaluate_full.hepta", paths)
        self.assertIn("examples/hia_bootstrap/source_worker_install_bind.hepta", paths)
        self.assertIn("docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json", paths)

    def test_member_relation_reports_unbuilt_dependencies(self):
        relation = recipe.member_relation("evaluate-full", self.actual["member_plan"])
        self.assertEqual(relation["declared_members"], 207)
        self.assertIn("hia-agent-store", relation["required_other_products"])
        self.assertIn("hia-agent-evaluate-run-worker-carrier", relation["ordered_native_members"])
        self.assertFalse(relation["full_worker_ready"])

    def test_generated_data_never_claims_execution_or_release(self):
        for kind in KINDS:
            report = recipe.recipe_requirements(kind)
            self.assertFalse(report["native_execution_observed"])
            self.assertFalse(report["worker_release_qualified"])

    def test_complete_binding_stays_only_authoring_admission(self):
        sources, products = self._fixture_pins()
        result = recipe.admit_recipe(self.raw, "evaluate-full",
                                     source_pins=sources, product_pins=products)
        self.assertTrue(result["complete_recipe_inputs"])
        self.assertFalse(result["native_execution_observed"])
        self.assertFalse(result["worker_release_qualified"])

    def test_missing_source_binding_refuses(self):
        sources, products = self._fixture_pins()
        sources.pop(next(iter(sources)))
        with self.assertRaises(ValueError):
            recipe.admit_recipe(self.raw, "evaluate-full", source_pins=sources, product_pins=products)

    def test_extra_source_binding_refuses(self):
        sources, products = self._fixture_pins()
        sources["examples/hia_bootstrap/unselected.hepta"] = next(iter(sources.values()))
        with self.assertRaises(ValueError):
            recipe.admit_recipe(self.raw, "evaluate-full", source_pins=sources, product_pins=products)

    def test_missing_product_binding_refuses(self):
        sources, products = self._fixture_pins()
        products.pop("hia-agent-store")
        with self.assertRaises(ValueError):
            recipe.admit_recipe(self.raw, "evaluate-full", source_pins=sources, product_pins=products)

    def test_extra_product_binding_refuses(self):
        sources, products = self._fixture_pins()
        products["hia-unselected"] = next(iter(products.values()))
        with self.assertRaises(ValueError):
            recipe.admit_recipe(self.raw, "evaluate-full", source_pins=sources, product_pins=products)

    def test_boolean_extent_is_not_an_integer_pin(self):
        sources, products = self._fixture_pins()
        sources[next(iter(sources))]["bytes"] = True
        with self.assertRaises(ValueError):
            recipe.admit_recipe(self.raw, "evaluate-full", source_pins=sources, product_pins=products)

    def test_invalid_pin_digest_refuses(self):
        sources, products = self._fixture_pins()
        products[next(iter(products))]["sha256"] = "g" * 64
        with self.assertRaises(ValueError):
            recipe.admit_recipe(self.raw, "evaluate-full", source_pins=sources, product_pins=products)

    def test_altered_recipe_never_admits_on_matching_input_names(self):
        sources, products = self._fixture_pins()
        changed = bytearray(self.raw)
        changed[-1] ^= 1
        with self.assertRaises(ValueError):
            recipe.admit_recipe(bytes(changed), "evaluate-full",
                                source_pins=sources, product_pins=products)

    def test_unknown_kind_refuses(self):
        for kind in ("", "hosted", "evaluate_full", 1, True, None):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                recipe.generate_recipe(kind)

    def test_recipe_requires_exact_bytes(self):
        for raw in (bytearray(self.raw), memoryview(self.raw), "", None):
            with self.subTest(kind=type(raw).__name__), self.assertRaises(ValueError):
                recipe.decode_recipe(raw)

    def test_truncated_header_refuses(self):
        with self.assertRaises(ValueError):
            recipe.decode_recipe(self.raw[:23])

    def test_wrong_magic_refuses(self):
        with self.assertRaises(ValueError):
            recipe.decode_recipe(b"HIASET01" + self.raw[8:])

    def test_trailing_recipe_data_refuses(self):
        with self.assertRaises(ValueError):
            recipe.decode_recipe(self.raw + b"\0")

    def test_truncated_recipe_payload_refuses(self):
        with self.assertRaises(ValueError):
            recipe.decode_recipe(self.raw[:-1])

    def test_declared_publication_count_refuses(self):
        with self.assertRaises(ValueError):
            recipe.decode_recipe(self.raw[:16] + struct.pack("<Q", 3) + self.raw[24:])

    def test_forward_handle_refuses(self):
        index = next(i for i, node in enumerate(self.plan["nodes"]) if node[0] == 13)
        op, identity, _, data = self.plan["nodes"][index]
        self._reject_node(index, (op, identity, (2048,), data))

    def test_nonsequential_handle_refuses(self):
        op, identity, args, data = self.plan["nodes"][0]
        self._reject_node(0, (op, identity + 1, args, data))

    def test_unsupported_operation_refuses(self):
        op, identity, args, data = self.plan["nodes"][0]
        self._reject_node(0, (99, identity, args, data))

    def test_writable_publication_refuses(self):
        index = next(i for i, node in enumerate(self.plan["nodes"]) if node[0] == 20)
        op, identity, args, data = self.plan["nodes"][index]
        self._reject_node(index, (op, identity, (args[0], 0o600, args[2]), data))

    def test_publication_path_traversal_refuses(self):
        index = next(i for i, node in enumerate(self.plan["nodes"]) if node[0] == 20)
        op, identity, args, _ = self.plan["nodes"][index]
        self._reject_node(index, (op, identity, args, b"../worker.json"))

    def test_duplicate_release_handle_refuses(self):
        index = next(i for i, node in enumerate(self.plan["nodes"]) if node[0] == 22)
        op, identity, args, data = self.plan["nodes"][index]
        self._reject_node(index, (op, identity, (args[0], args[0]), data))

    def test_unknown_capture_tag_refuses(self):
        index = next(i for i, node in enumerate(self.plan["nodes"]) if node[0] == 1)
        op, identity, _, data = self.plan["nodes"][index]
        self._reject_node(index, (op, identity, (0,), data))

    def test_member_count_mismatch_refuses(self):
        raw = self.actual["member_plan"].replace(b"members\t207", b"members\t206", 1)
        with self.assertRaises(ValueError):
            recipe.parse_member_plan(raw)

    def test_duplicate_member_name_refuses(self):
        lines = self.actual["member_plan"].decode("ascii").splitlines()
        first = lines[1].split("\t")[0]
        fields = lines[2].split("\t")
        lines[2] = "\t".join([first, *fields[1:]])
        with self.assertRaises(ValueError):
            recipe.parse_member_plan(("\n".join(lines) + "\n").encode("ascii"))

    def test_member_packer_escape_refuses(self):
        with self.assertRaises(ValueError):
            recipe.parse_member_plan(b"members\t1\nhia-a\t../escape.hepta\n")

    def test_duplicate_json_keys_refuse(self):
        with self.assertRaises(ValueError):
            json_bytes(b'{"schema":"a","schema":"b"}')

    def test_capture_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            target = root / "target"
            target.write_bytes(b"native input")
            alias = root / "alias"
            alias.symlink_to(target)
            with self.assertRaises(ValueError):
                Capture().read(alias)

    def test_capture_rejects_existing_hardlink(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            target = root / "target"
            target.write_bytes(b"native input")
            os.link(target, root / "second")
            with self.assertRaises(ValueError):
                Capture().read(target)

    def test_same_byte_path_replacement_refuses(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            target = root / "target"
            target.write_bytes(b"native input")
            held = Capture()
            self.assertEqual(held.read(target), b"native input")
            replacement = root / "replacement"
            replacement.write_bytes(b"native input")
            os.replace(replacement, target)
            with self.assertRaises(ValueError):
                held.close()

    def test_changed_input_bytes_refuse(self):
        with tempfile.TemporaryDirectory() as name:
            target = Path(name) / "target"
            target.write_bytes(b"native input")
            held = Capture()
            held.read(target)
            target.write_bytes(b"native alter")
            with self.assertRaises(ValueError):
                held.close()

    def test_context_cannot_select_historical_recipe_binary(self):
        value = dict(self.context)
        value["historical_binary"] = {"path": "/not/an/input"}
        with self.assertRaises(ValueError):
            context_inputs(Capture(), value)

    def test_raw_current_commit_is_rechecked(self):
        value = dict(self.context)
        value["core"] = {**value["core"], "head": "0" * 40}
        with self.assertRaises(ValueError):
            context_inputs(Capture(), value)

    def test_unknown_context_schema_refuses(self):
        value = dict(self.context)
        value["schema"] = CONTEXT_SCHEMA + ".unqualified"
        with self.assertRaises(ValueError):
            context_inputs(Capture(), value)


if __name__ == "__main__":
    raise SystemExit("Use the original bounded component owner with an explicit current context.")
