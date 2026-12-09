"""Current explicit Apple Mach-O author and native object controls.

The HIA compilers run on Linux x86-64 and emit Apple arm64 objects. These
controls cover source retention, original admission limits and object bytes.
They do not claim Apple hardware execution, linking, installation or full cold.
"""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
import importlib.util
import inspect
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from hepta.object_structure import qualified_object
from hepta.object_symbols import inspect_object_symbols
from tools import generate_hia_selfhost_aarch64 as a64
from tools import generate_hia_selfhost_aarch64_macho as apple
from tools import hia_selfhost_aarch64_macho_codegen as machine
from tools.hia_selfhost_exports_cases import (
    document, allocated_document, dense_document, assembly, refusals)
from tools.qualify_hia_borrowed_u64 import Image, scalar_source

ROOT = Path(__file__).resolve().parents[1]
CAP = 1 << 20
INVALID, NO_SPACE = (1 << 32) - 1, (1 << 32) - 2
COMPILER_PIN = {"bytes": 646696, "sha256": "cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"}
SOURCE_PINS = {
    "macos": {"bytes": 471705, "sha256": "ea91d275ed2964d540ef49f03b0663e013167ff2c73d98aadeded8d88534ae63"},
    "ios": {"bytes": 471743, "sha256": "8ac51c91dd7c37361b832a62ccba7d946abd2532180cbbadbc1021ac8e29928d"},
}
# Independent expected target contracts, not aliases of the producer's table.
TARGETS = {"macos": (1, 13 << 16, 0), "ios": (2, 17 << 16, (27 << 16) | (2 << 8))}


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def object_readback(raw, target):
    """Read the bounded target object independently of the HIA writer."""
    require(type(target) is str and target in TARGETS, "explicit target required")
    require(qualified_object(raw, "MACHO64", 0x100000C), "Mach-O structure")
    require(struct.unpack_from("<8I", raw) == (0xFEEDFACF, 0x100000C, 0, 1, 4, 280, 0, 0),
            "closed arm64 object header")
    commands, at = [], 32
    while at < 312:
        kind, size = struct.unpack_from("<II", raw, at)
        commands.append((kind, size, at))
        at += size
    require(commands == [(0x19, 152, 32), (2, 24, 184), (11, 80, 208), (0x32, 24, 288)],
            "exact command domain")
    require(raw[312:320] == bytes(8), "header padding")
    require(struct.unpack_from("<4I", raw, 296) == (*TARGETS[target], 0), "platform and version")
    seg = struct.unpack_from("<II16sQQQQiiII", raw, 32)
    sec = struct.unpack_from("<16s16sQQ8I", raw, 104)
    require(sec[0] == b"__text" + bytes(10) and sec[1] == b"__TEXT" + bytes(10),
            "executable section names")
    text_size, text_at, rel_at, rel_count = sec[3], sec[4], sec[6], sec[7]
    require(text_size > 0 and text_size % 4 == 0 and sec[2] == 0 and text_at == 320
            and sec[5] == 2 and sec[8:] == (0x80000400, 0, 0, 0), "text shape")
    require(seg[2:] == (bytes(16), 0, text_size, 320, text_size, 7, 7, 1, 0), "segment shape")
    symbols_at, count, strings_at, strings_size = struct.unpack_from("<4I", raw, 192)
    require(symbols_at == (320 + text_size + 7) & ~7 and 0 < count <= 130,
            "symbol location")
    require(strings_at == symbols_at + count * 16 and strings_size > 0
            and rel_at == (strings_at + strings_size + 7) & ~7
            and len(raw) == rel_at + rel_count * 8, "complete object extent")
    require(raw[320 + text_size:symbols_at] == bytes(symbols_at - 320 - text_size),
            "text alignment padding")
    require(raw[strings_at + strings_size:rel_at] == bytes(rel_at - strings_at - strings_size),
            "string alignment padding")
    strings, names, kinds, values, pos = raw[strings_at:strings_at + strings_size], [], [], [], 1
    require(strings[0] == 0, "initial string terminator")
    for i in range(count):
        off, kind, section, desc, value = struct.unpack_from("<IBBHQ", raw, symbols_at + i * 16)
        require(off == pos and off < len(strings), "canonical symbol name offset")
        end = strings.find(b"\0", off)
        require(end > off and strings[off] == 95, "Darwin symbol prefix and terminator")
        name = strings[off:end].decode("ascii")
        require(desc == 0 and ((kind == 0x0F and section == 1 and value < text_size)
                              or (kind == 1 and section == 0 and value == 0)), "symbol kind")
        names.append(name); kinds.append(kind); values.append(value); pos = end + 1
    require(pos == len(strings) and len(set(names)) == count, "complete unique symbols")
    undefined = [i for i, kind in enumerate(kinds) if kind == 1]
    imports = 2 if rel_count else 0
    exported = count - imports
    require(undefined == list(range(exported, count)), "import indices")
    require((not imports) or names[-2:] == ["_calloc", "_free"], "closed owned imports")
    dysym = struct.unpack_from("<20I", raw, 208)
    require(dysym == (11, 80, 0, 0, 0, exported, exported, imports, *([0] * 12)),
            "dynamic symbol groups")
    text = raw[320:320 + text_size]
    relocations, previous = [], text_size
    for i in range(rel_count):
        address, info = struct.unpack_from("<II", raw, rel_at + i * 8)
        symbol = info & 0xFFFFFF
        require(address % 4 == 0 and address < previous and address + 4 <= text_size,
                "bounded descending relocation")
        require(info >> 24 == 0x2D and symbol in undefined, "external PC-relative BRANCH26")
        require(struct.unpack_from("<I", text, address)[0] == 0x94000000, "zero-addend BL")
        relocations.append({"address": address, "symbol": names[symbol]})
        previous = address
    inventory = inspect_object_symbols(raw, "MACHO64", 0x100000C)
    require(inventory["defined"] == frozenset(name[1:] for name in names[:exported])
            and inventory["undefined"] == frozenset(name[1:] for name in names[exported:]),
            "independent symbol inventory")
    return {"text": text, "symbols": names, "values": values, "defined": inventory["defined"],
            "undefined": inventory["undefined"], "relocations": relocations,
            "build_version": TARGETS[target]}


class AppleMachOSourceTests(unittest.TestCase):
    def test_platform_selection_is_explicit_and_closed(self):
        self.assertIs(inspect.signature(apple.source_program).parameters["platform"].default,
                      inspect.Parameter.empty)
        self.assertIs(inspect.signature(apple.document).parameters["platform"].default,
                      inspect.Parameter.empty)
        for value in (None, True, 0, "", "darwin", "iOS", "ios-simulator"):
            with self.subTest(platform=value), self.assertRaises(ValueError):
                machine.source_program(value)
        with self.assertRaises(TypeError):
            apple.source_program()

    def test_current_compiler_retains_every_unmodified_function(self):
        original, _ = a64.source_program()
        self.assertEqual(sha256(original.encode()).hexdigest(), apple.ORIGINAL_A64_EXPANDED_SHA256)
        before = a64._functions(original)
        for target in TARGETS:
            derived, proof = apple.source_program(target)
            after = a64._functions(derived)
            modified = {"elf_begin", "export_wrapper", "owned_elf_relocations", "exports_finish", "compile"}
            self.assertEqual(set(proof["modified_functions"]), modified)
            self.assertEqual(set(before) - set(after), {"elf_finish", "owned_elf_finish", "elf_section"})
            self.assertEqual(len(set(after) - modified), 119)
            for name in set(after) - modified:
                self.assertEqual(after[name], before[name], name)
            self.assertFalse(proof["native_execution_qualified"])
            self.assertFalse(proof["installed_or_device_qualified"])

    def test_current_generated_hia_retains_original_resource_limits(self):
        for target in TARGETS:
            value, _, _ = apple.document(target)
            raw = render_assembly(value).encode()
            self.assertEqual(pin(raw), SOURCE_PINS[target])
            self.assertLessEqual(len(value["functions"]), 128)
            self.assertLessEqual(sum(len(f["blocks"]) for f in value["functions"]), 1536)
            self.assertLessEqual(sum(len(b["ops"]) for f in value["functions"] for b in f["blocks"]), 8192)
            self.assertLessEqual(len(raw), CAP)

    def test_existing_darwin_object_default_stays_macos(self):
        path = ROOT / "authoring/aarch64_darwin_object/generate.py"
        spec = importlib.util.spec_from_file_location("retained_darwin_object_for_apple_test", path)
        original = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(original)
        _, header = original._original_source_program()
        self.assertEqual(struct.unpack_from("<6I", header, 288),
                         (0x32, 24, 1, 11 << 16, 11 << 16, 0))

    def test_cli_does_not_choose_an_implicit_platform_or_create_outputs(self):
        with tempfile.TemporaryDirectory(prefix="hia-apple-explicit-") as temp:
            folder = Path(temp)
            result = subprocess.run(
                [sys.executable, "-B", str(ROOT / "tools/generate_hia_selfhost_aarch64_macho.py"),
                 "--output", str(folder / "out.hepta"), "--report", str(folder / "report.json")],
                capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"--platform", result.stderr)
            self.assertEqual(list(folder.iterdir()), [])


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64",
                     "native construction observer uses the Linux x86-64 compiler host")
class AppleMachONativeObjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = None
        requested = os.environ.get("HIA_APPLE_TEST_OUTPUT")
        if requested:
            cls.folder = Path(requested)
            cls.folder.mkdir(parents=True, exist_ok=False)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="hia-apple-native-")
            cls.folder = Path(cls.temporary.name)
        cls.rows, cls.serial, cls.images = [], 0, {}
        given = os.environ.get("HIA_APPLE_TEST_COMPILER")
        if given:
            compiler = Path(given).read_bytes()
        else:
            from tools.hia_native_seed_test_support import NativeSeeds
            seeds = NativeSeeds(ROOT, ROOT / "native/bootstrap/linux-x86_64/bin", cls.folder / "seeds")
            source = (ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
            seed = seeds.compile(source, "cold-bulk-word")
            generations = []
            for fill in (0, 0x5A):
                with Image(seed) as image:
                    rc, output, _ = image.call(source, b"\xa5" * CAP, bytes([fill]) * CAP)
                if not 0 < rc <= CAP or output[rc:] != b"\xa5" * (CAP - rc):
                    raise AssertionError("current compiler construction failed")
                seed = output[:rc]
                generations.append(seed)
            if generations[0] != generations[1]:
                raise AssertionError("current compiler fixed point differs")
            compiler = seed
        if pin(compiler) != COMPILER_PIN:
            raise AssertionError("explicit current compiler identity differs")
        cls.compiler_pin = pin(compiler)
        with Image(compiler) as constructor:
            for target in TARGETS:
                program, _, _ = apple.document(target)
                source = render_assembly(program).encode()
                if pin(source) != SOURCE_PINS[target]:
                    raise AssertionError("current Apple source differs")
                rc, output, _ = constructor.call(source, b"\xa5" * CAP, bytes(CAP))
                if not 0 < rc <= CAP or output[rc:] != b"\xa5" * (CAP - rc):
                    raise AssertionError("Apple compiler construction failed")
                raw = output[:rc]
                (cls.folder / (target + "-compiler.flat")).write_bytes(raw)
                (cls.folder / (target + "-compiler.hepta")).write_bytes(source)
                cls.images[target] = Image(raw)
            source = (ROOT / "examples/hia_bootstrap/selfhost_aarch64.hepta").read_bytes()
            rc, output, _ = constructor.call(source, b"\xa5" * CAP, bytes(CAP))
            if not 0 < rc <= CAP or output[rc:] != b"\xa5" * (CAP - rc):
                raise AssertionError("retained A64 compiler construction failed")
            cls.retained = Image(output[:rc])
        ordered = document()
        reversed_doc = copy.deepcopy(ordered)
        reversed_doc["functions"].reverse()
        reversed_doc["exports"].reverse()
        cls.documents = {"scalar": ordered, "reordered": reversed_doc,
                         "allocator": allocated_document(), "dense128": dense_document()}
        cls.products = {}
        for target in TARGETS:
            cls.products[target] = {}
            for label, value in cls.documents.items():
                raw = assembly(value)
                first, second = (cls.compile(target, label, raw, fill=fill) for fill in (0, 0x5A))
                if first != second or not 0 < first[0] <= CAP:
                    raise AssertionError("native object depends on poisoned workspace")
                cls.products[target][label] = first[1][:first[0]]
        cls.save()

    @classmethod
    def save(cls):
        value = {"schema": "hepta.hia.apple-direct-native-object-observations.v1",
                 "compiler": cls.compiler_pin, "native_calls": cls.rows,
                 "apple_target_execution": False, "installed_qualification": False,
                 "whole_cold_qualification": False}
        (cls.folder / "native-observations.json").write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")

    @classmethod
    def compile(cls, target, label, source, *, fill=0, capacity=CAP, workspace=CAP):
        cls.serial += 1
        name = f"{cls.serial:03d}-{target}-{label}"
        (cls.folder / (name + ".input.hepta")).write_bytes(source)
        rc, output, _ = cls.images[target].call(source, b"\xa5" * capacity, bytes([fill]) * workspace)
        row = {"name": name, "target": target, "source": pin(source), "result": rc,
               "capacity": capacity, "workspace_bytes": workspace, "workspace_fill": fill,
               "output_unchanged": output == b"\xa5" * capacity, "input_and_outer_guards_unchanged": True}
        if 0 < rc <= capacity:
            raw = output[:rc]
            (cls.folder / (name + ".product")).write_bytes(raw)
            row["product"] = pin(raw)
            if output[rc:] != b"\xa5" * (capacity - rc):
                raise AssertionError("native output suffix changed")
        cls.rows.append(row)
        cls.save()
        return rc, output

    @classmethod
    def tearDownClass(cls):
        cls.save()
        for image in cls.images.values():
            image.close()
        cls.retained.close()
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def test_existing_scalar_allocator_and_dense_export_documents(self):
        for target, products in self.products.items():
            for label, raw in products.items():
                with self.subTest(target=target, document=label):
                    observed = object_readback(raw, target)
                    self.assertEqual(observed["defined"], frozenset(self.documents[label]["exports"]))
                    expected = frozenset({"calloc", "free"}) if label == "allocator" else frozenset()
                    self.assertEqual(observed["undefined"], expected)
                    self.assertEqual(bool(observed["relocations"]), bool(expected))
                    self.assertNotIn("private_value", observed["defined"])

    def test_only_explicit_platform_words_differ_between_target_objects(self):
        for label in self.documents:
            macos, ios = self.products["macos"][label], self.products["ios"][label]
            normalized = bytearray(ios)
            normalized[296:308] = macos[296:308]
            self.assertEqual(bytes(normalized), macos, label)

    def test_flat_profile_stays_retained_and_implicit_object_is_explicit(self):
        flat = scalar_source("ordinary_core_label", "u32", 37)
        rc, output, _ = self.retained.call(flat, b"\xa5" * CAP, bytes(CAP))
        self.assertTrue(0 < rc <= CAP)
        expected = output[:rc]
        for target in TARGETS:
            result, body = self.compile(target, "ordinary-flat", flat)
            self.assertEqual(body[:result], expected)
            source = scalar_source("selfhost_elf", "u32", 37)
            result, body = self.compile(target, "implicit-object", source)
            self.assertTrue(0 < result <= CAP)
            observed = object_readback(body[:result], target)
            self.assertEqual(observed["defined"], frozenset({"f0"}))
            self.assertFalse(observed["undefined"])

    def test_every_original_export_refusal_input_still_refuses(self):
        original = refusals()
        self.assertEqual(len(original), 27)
        for target in TARGETS:
            for name, source in original.items():
                with self.subTest(target=target, refusal=name):
                    rc, output = self.compile(target, "refuse-" + name, source, fill=0xA5)
                    self.assertEqual(rc, INVALID)
                    self.assertEqual(output, b"\xa5" * CAP)

    def test_original_input_output_and_workspace_limits_still_refuse(self):
        source = assembly(document())
        for target in TARGETS:
            for label, raw, capacity, workspace, expected in (
                ("short-output", source, 1, CAP, NO_SPACE),
                ("short-workspace", source, CAP, CAP - 1, NO_SPACE),
                ("oversize-input", b" " * (CAP + 1), CAP, CAP, INVALID),
            ):
                with self.subTest(target=target, limit=label):
                    rc, output = self.compile(target, label, raw, capacity=capacity, workspace=workspace)
                    self.assertEqual(rc, expected)
                    self.assertEqual(output, b"\xa5" * capacity)

    def test_independent_readback_rejects_wrong_target_and_section_extent(self):
        for target in TARGETS:
            original = self.products[target]["allocator"]
            for offset, value in ((4, 0x1000007), (296, 3), (152, len(original) + 4)):
                changed = bytearray(original)
                struct.pack_into("<I", changed, offset, value)
                with self.subTest(target=target, offset=offset), self.assertRaises(ValueError):
                    object_readback(bytes(changed), target)


if __name__ == "__main__":
    unittest.main()
