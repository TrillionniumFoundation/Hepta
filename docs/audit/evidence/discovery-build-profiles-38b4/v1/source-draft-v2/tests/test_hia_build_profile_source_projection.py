"""Fixed-source capability projection and full-width JSON integer controls."""
from __future__ import annotations

from contextlib import contextmanager
import ast
import copy
import json
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
from unittest import mock

from hepta import cli, hia_core_api
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_cli_discovery_json as author
from tools.hia_build_profiles_source import DATA_SOURCES, build_profiles_from_source

ROOT = Path(__file__).resolve().parents[1]
DATA_FILES = (*DATA_SOURCES, "hepta/hia_core_api.py", "hepta/hia_schema.py",
              "hepta/hia_opcodes.py", "hepta/hia_agent_assembly.py")


@contextmanager
def data_copy():
    with tempfile.TemporaryDirectory(prefix="hia-build-profile-data-") as directory:
        root = Path(directory)
        for name in DATA_FILES:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        yield root


def projected(root):
    return build_profiles_from_source(root, author._check_capability_module_bindings)


class BuildProfileSourceTests(unittest.TestCase):
    def test_complete_actual_api_values_without_executing_policy(self):
        profiles = hia_core_api.build_profiles()
        capabilities = cli.agent_capabilities()
        with mock.patch.object(hia_core_api, "build_profiles", side_effect=AssertionError("policy call")), \
                mock.patch.object(cli, "agent_capabilities", side_effect=AssertionError("CLI call")):
            self.assertEqual(projected(ROOT), profiles)
            self.assertEqual(author.capabilities_from_source(
                (ROOT / "hepta/cli.py").read_text()), capabilities)
        self.assertEqual(len(profiles), 5)
        self.assertEqual(profiles["native"]["max_text_bytes"], 1 << 24)
        self.assertEqual(profiles["native"]["max_artifact_bytes"], 1 << 26)
        self.assertEqual(profiles["aarch64-direct"]["core_schemas"],
                         ["hepta.hia.program.v" + str(i) for i in range(1, 9)])

    def test_actual_changed_literal_is_read_and_rebinding_is_rejected(self):
        with data_copy() as root:
            path = root / "hepta/hia_program_native.py"
            original = path.read_text()
            self.assertEqual(original.count("MAX_TEXT_BYTES = 16 * 1024 * 1024"), 1)
            path.write_text(original.replace("MAX_TEXT_BYTES = 16 * 1024 * 1024",
                                             "MAX_TEXT_BYTES = 32 * 1024 * 1024"))
            self.assertEqual(projected(root)["native"]["max_text_bytes"], 1 << 25)
            path.write_text(original + "\nMAX_TEXT_BYTES = 7\n")
            with self.assertRaisesRegex(ValueError, "one constant declaration"):
                projected(root)

    def test_changed_complete_function_and_import_refuse(self):
        for name, before, after in (
            ("hepta/hia_core_api.py", '"kinds": ["object", "shared"]',
             '"kinds": ["shared"]'),
            ("hepta/hia_arm64_scalar.py", '"functions": 1', '"functions": 2'),
            ("hepta/hia_android_arm64_scalar.py", '"relocations": 0', '"relocations": 1'),
            ("hepta/hia_program_native.py", "from .hia_opcodes import WORD_LOADS",
             "from .hia_schema import WORD_LOADS"),
        ):
            with self.subTest(path=name), data_copy() as root:
                path = root / name
                source = path.read_text()
                self.assertEqual(source.count(before), 1)
                path.write_text(source.replace(before, after))
                with self.assertRaisesRegex(ValueError, "fixed build-profile source"):
                    projected(root)

    def test_descriptor_target_must_still_match_dispatch(self):
        with data_copy() as root:
            path = root / "hepta/hia_program_aarch64_direct.py"
            source = path.read_text()
            path.write_text(source.replace('TARGET = "aarch64-unknown-linux-gnu"',
                                           'TARGET = "x86_64-unknown-linux-gnu"'))
            with self.assertRaisesRegex(ValueError, "differs from dispatch"):
                projected(root)

    def test_new_call_has_no_arguments_and_cannot_be_a_bare_binding(self):
        source = (ROOT / "hepta/cli.py").read_text()
        for replacement in ('"profiles": build_profiles', '"profiles": build_profiles(1)'):
            with self.subTest(replacement=replacement):
                changed = source.replace('"profiles": build_profiles()', replacement)
                with self.assertRaisesRegex(ValueError, "unsupported current capability expression"):
                    author.capabilities_from_source(changed)

    def test_complete_import_declarations_are_required(self):
        # Duplicate declarations are outside the admitted complete shape.
        # The projector never executes either module body.
        for name, before, after in (
            ("hepta/hia_program_native.py",
             "from .hia_opcodes import WORD_LOADS, WORD_STORES, WORD_MEMORY",
             "from .hia_opcodes import WORD_LOADS, WORD_STORES, WORD_MEMORY, WORD_MEMORY"),
            ("hepta/hia_schema.py", "from types import MappingProxyType",
             "from types import MappingProxyType, MappingProxyType"),
        ):
            with self.subTest(path=name), data_copy() as root:
                path = root / name
                source = path.read_text()
                self.assertEqual(source.count(before), 1)
                path.write_text(source.replace(before, after))
                with self.assertRaisesRegex(ValueError, "complete data import differs"):
                    projected(root)

    def test_descriptor_source_refusal_precedes_installation_profile_io(self):
        from hepta import hia_agent_contract_profile as profile
        with mock.patch.object(author, "build_profiles_from_source",
                               side_effect=ValueError("unreviewed descriptor source")), \
                mock.patch.object(profile, "installed_contract_profile",
                                  side_effect=AssertionError("profile was read")):
            with self.assertRaisesRegex(ValueError, "unreviewed descriptor source"):
                author.capabilities_from_source((ROOT / "hepta/cli.py").read_text())

    def test_current_and_standalone_source_domains_include_actual_writers(self):
        old = author.identities()
        current = author.identities(include_build_profiles=True)
        standalone = author.identities(standalone=True)
        self.assertEqual(len(old), 12)
        self.assertEqual(current[:12], old)
        self.assertEqual(len(current), 19)
        self.assertEqual(len(standalone), 20)
        self.assertEqual(standalone[:19], current)
        self.assertEqual([row["path"] for row in current[12:]],
                         [*DATA_SOURCES, "tools/hia_build_profiles_source.py",
                          "tools/generate_hia_cli_discovery_json.py"])
        self.assertEqual([row["path"] for row in standalone[19:]],
                         ["tools/generate_hia_agent_stdio.py"])

    def test_small_integer_bytes_stay_exact_and_wide_domain_is_explicit(self):
        table = author.Table()
        for value in (None, False, True, 0, 65535):
            table.node(value)
        expected = b"".join(struct.pack("<BBHHH", kind, 0, value, 0, 0)
                            for kind, value in ((0, 0), (1, 0), (1, 1), (2, 0), (2, 65535)))
        self.assertEqual(table.encode(), expected)
        for value in (65536, 1 << 32, (1 << 63), (1 << 64) - 1):
            wide = author.Table()
            self.assertEqual(wide.node(value), 1)
            self.assertEqual(wide.nodes, [(10, 0, value)])
            self.assertEqual(wide.encode(), struct.pack("<BBHHH", 10, 0, author.TABLE_BASE + 8, 8, 0)
                             + struct.pack("<Q", value))
        for value in (-1, 1 << 64):
            with self.subTest(value=value), self.assertRaises(ValueError):
                author.Table().node(value)

    def test_wide_table_bounds_keep_canonical_integer_type_and_range(self):
        original = author.Table()
        original.node(1 << 32)
        self.assertTrue(author.current_table_bounds(original, 9)["all_child_ids_valid"])
        for kind, flags, value in ((10, 0, True), (10, 0, 65535),
                                   (10, 0, 1 << 64), (10, 1, 1 << 32)):
            table = copy.deepcopy(original)
            table.nodes[0] = (kind, flags, value)
            with self.subTest(record=(kind, flags, value)), self.assertRaises(ValueError):
                author.current_table_bounds(table, 9)

    def test_current_seed_writes_exact_table_and_complete_capabilities(self):
        source, metadata = author.source_program()
        raw, report = author.generation()
        self.assertLessEqual(report["counts"]["operations"], 8192)
        self.assertEqual(len(report["sources"]), 19)
        program = assemble_program(raw)
        machine = _Machine(program, 10_000_000, 8 << 20, None, 128)
        names = [node.name for node in ast.parse(source).body
                 if isinstance(node, ast.FunctionDef)]
        work = _Owner(0, bytearray(b"\x33" * author.WORK_BYTES))
        returned = machine.invoke(machine.functions["f" + str(names.index("initialize"))],
                                  [_View(work, True)])
        self.assertEqual(list(returned), [0])
        table, _, _ = author.structured_table()
        encoded = table.encode()
        seed = encoded + bytes((-len(encoded)) % 32)
        expected_work = bytearray(b"\x33" * author.WORK_BYTES)
        expected_work[author.TABLE_BASE:author.TABLE_BASE + len(seed)] = seed
        self.assertEqual(bytes(work.data), bytes(expected_work))
        self.assertEqual(metadata["seed_bytes"], len(encoded))
        expected = (json.dumps(cli.agent_capabilities(), sort_keys=True,
                               indent=2, ensure_ascii=False) + "\n").encode()
        request = struct.pack("<QQQQ", author.MAGIC, 1, 0, 0)
        owners = [_Owner(i, bytearray(data)) for i, data in enumerate(
            [request, b"\xa5" * (len(expected) + 17), b"\x33" * author.WORK_BYTES])]
        returned = machine.invoke(machine.functions["f0"],
            [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])
        self.assertEqual(list(returned), [len(expected)])
        self.assertEqual(bytes(owners[0].data), request)
        self.assertEqual(bytes(owners[1].data), expected + b"\xa5" * 17)

    def test_actual_authored_hia_renders_u64_numbers_and_keeps_buffer_refusals(self):
        value = {"numbers": [0, 65535, 65536, (1 << 32) - 1, 1 << 32,
                             (1 << 32) + 1, (1 << 63) - 1, 1 << 63, (1 << 64) - 1],
                 "truth": True, "falsity": False, "nothing": None}
        expected = (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()
        raw, report = author.generation(capabilities=value, schema_version=9)
        self.assertLessEqual(report["counts"]["operations"], 8192)
        program = assemble_program(raw)
        request = struct.pack("<QQQQ", author.MAGIC, 1, 0, 0)
        for label, output_size, work_size, wanted in (
            ("full-u64-json", len(expected) + 17, author.WORK_BYTES, len(expected)),
            ("short-output", len(expected) - 1, author.WORK_BYTES, 0xfffffffe),
            ("short-work", len(expected) + 17, author.WORK_BYTES - 1, 0xfffffffc),
        ):
            with self.subTest(label=label):
                before = [request, b"\xa5" * output_size, b"\x33" * work_size]
                owners = [_Owner(i, bytearray(data)) for i, data in enumerate(before)]
                machine = _Machine(program, 10_000_000, 8 << 20, None, 128)
                returned = machine.invoke(machine.functions["f0"],
                    [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])
                self.assertEqual(list(returned), [wanted])
                self.assertEqual(bytes(owners[0].data), request)
                expected_output = (expected + b"\xa5" * 17) if label == "full-u64-json" else before[1]
                self.assertEqual(bytes(owners[1].data), expected_output)
                if label == "short-work":
                    self.assertEqual(bytes(owners[2].data), before[2])


if __name__ == "__main__":
    unittest.main()



