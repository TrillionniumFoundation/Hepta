"""Native installed-entry admission and packing component controls.

These tests execute the compiled policy and packer. Synthetic argument/config
packets test their byte protocol only; they are never a Worker installation,
installation receipt, selected-release subject or lifecycle qualification.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import build_hia_installed_worker_entry as builder
from tools import generate_hia_installed_worker_entry as author
from tools.hia_native_adapter_binding import read_adapter_binding, verify_adapter

ROOT = Path(__file__).resolve().parents[1]


class EntrySourceControls(unittest.TestCase):
    def test_current_author_reproduces_both_checked_sources_and_three_bindings(self):
        self.assertEqual((ROOT / author.SOURCE).read_text(), render_assembly(author.source_document()))
        self.assertEqual((ROOT / author.PACKER).read_text(), render_assembly(author.packer_document()))
        identity, extent, holes = read_adapter_binding(
            (ROOT / author.PACKER).read_bytes(), (ROOT / author.ADAPTER).read_bytes(), calls=3)
        self.assertEqual(len(identity), 32)
        self.assertEqual(len(set(holes)), 3)
        self.assertTrue(all(0 < hole <= extent - 4 for hole in holes))

    def test_unqualified_compiler_is_refused_before_output_or_native_launch(self):
        with tempfile.TemporaryDirectory(prefix="hia-entry-invalid-cold-") as folder:
            root = Path(folder)
            compiler, cold = root / "compiler.fixture", root / "cold.json"
            compiler.write_bytes(b"nonexecutable refusal input")
            cold.write_text("{}")
            target, scratch = root / "hia-agent-worker", root / "build"
            with patch.object(builder, "compile_stage", side_effect=AssertionError("unqualified input compiled")):
                with self.assertRaisesRegex(ValueError, "completed matching native cold"):
                    builder.build(target, scratch, compiler, cold, profile=root / "absent",
                                  release=root / "absent", capsule=root / "absent", capsule_pin="0" * 64,
                                  expected_launcher=root / "absent", identities={}, artifact_roots=[])
            self.assertFalse(target.exists())
            self.assertFalse(scratch.exists())

    def test_three_call_author_rejects_unbound_or_duplicate_holes(self):
        with self.assertRaisesRegex(ValueError, "three admitted policy calls"):
            author.entry_packer_source(b"not an ELF template", (1, 2, 3))
        prefix = author.elf_header() + b"\xe8\0\0\0\0" * 3
        holes = tuple(len(author.elf_header()) + 1 + i * 5 for i in range(3))
        author.entry_packer_source(prefix, holes)
        for changed in ((holes[0],), (holes[0], holes[0], holes[2]), (holes[0] - 1, *holes[1:])):
            with self.subTest(holes=changed), self.assertRaises(ValueError):
                author.entry_packer_source(prefix, changed)


class EntryNativeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage
        cls.temp = tempfile.TemporaryDirectory(prefix="hia-entry-native-components-")
        cls.root = Path(cls.temp.name)
        seed, _ = build_seed(cls.root)
        compiler_source = (ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
        first, _ = compile_stage(cls.root, "B1", seed, compiler_source, image_format="seed-shared")
        second, _ = compile_stage(cls.root, "B2", first, compiler_source)
        if first.read_bytes() != second.read_bytes():
            raise AssertionError("native compiler generations differ")
        cls.images, cls.receipts = {}, {}
        for label, source in (("entry", author.SOURCE), ("packer", author.PACKER)):
            path, receipt = compile_stage(cls.root, label, second, (ROOT / source).read_bytes())
            raw = path.read_bytes()
            cls.images[label] = NativeHiaJsonImage(raw, sha256(raw).hexdigest())
            cls.receipts[label] = receipt
        cls.configure_protocol_inputs()

    @classmethod
    def configure_protocol_inputs(cls):
        cls.install = cls.root / "component-protocol-input"
        cls.install.mkdir()
        cls.profile, cls.capsule = cls.install / "worker.json", cls.install / "capsule.fixture"
        cls.profile.write_bytes(b'{"scope":"admission-component-test-only"}\n')
        cls.capsule.write_bytes(b"nonexecutable capsule protocol input")
        cls.artifacts = cls.root / "artifacts"
        cls.artifacts.mkdir()
        cls.identities = {name + "_sha256": value * 64
                          for name, value in (("worker", "1"), ("backend", "2"), ("catalog", "3"))}
        cls.identities["native_helpers_sha256"] = sha256(cls.profile.read_bytes()).hexdigest()
        cls.config = builder.configuration(
            cls.profile, cls.install, cls.capsule, sha256(cls.capsule.read_bytes()).hexdigest(),
            b"nonexecutable launcher protocol input", cls.identities, [cls.artifacts], cls.install)

    @classmethod
    def tearDownClass(cls):
        cls.images.clear()
        cls.temp.cleanup()

    def raw(self, image, source, capacity, workspace):
        src = ctypes.create_string_buffer(source, max(1, len(source)))
        out = ctypes.create_string_buffer(b"\xa5" * (capacity + 8), capacity + 8)
        work = ctypes.create_string_buffer(workspace + b"\x5a" * 8, len(workspace) + 8)
        result = self.images[image]._entry(src, len(source), out, capacity, work, len(workspace))
        self.assertEqual(src.raw, source or b"\0")
        self.assertEqual(out.raw[capacity:], b"\xa5" * 8)
        self.assertEqual(work.raw, workspace + b"\x5a" * 8)
        return result, out.raw[:capacity]

    def admit(self, arguments):
        raw = builder.vector(arguments)
        packet = raw + builder.vector([self.profile]) + struct.pack("<Q", len(raw))
        return self.raw("entry", packet, 8, self.config)

    def request(self, state):
        pins = []
        for name in ("worker", "backend", "catalog"):
            pins.extend(("--expected-" + name + "-sha256", self.identities[name + "_sha256"]))
        return [*builder.PREFIX, "--state-root", state, *pins, "--artifact-root", str(self.artifacts),
                "--native-helpers-manifest", str(self.profile), "--expected-native-helpers-sha256",
                self.identities["native_helpers_sha256"], "--request-json-stdin"]

    def test_exact_discovery_and_request_vectors_are_admitted_with_native_source_receipts(self):
        self.assertEqual(self.admit([*builder.PREFIX, "--installation-manifest"])[0], 2)
        args = self.request("/private/worker-state")
        result, out = self.admit(args)
        self.assertEqual(result, 1)
        self.assertEqual(struct.unpack("<Q", out)[0], len(builder.vector([*builder.PREFIX, "--state-root"])))
        for receipt in self.receipts.values():
            self.assertEqual(receipt["forbidden_compiler_modules_loaded"], [])

    def test_native_admission_refuses_each_changed_identity_and_unsafe_state_spelling(self):
        for name in ("worker", "backend", "catalog", "native-helpers"):
            args = self.request("/private/worker-state")
            index = args.index("--expected-" + name + "-sha256") + 1
            args[index] = "f" * 64
            with self.subTest(identity=name):
                self.assertEqual(self.admit(args)[0], 0)
        for state in ("/", "relative", "/a//b", "/a/./b", "/a/../b", "/a/", "/" + "a" * 4096):
            with self.subTest(state=state):
                if len(state.encode()) > 4095:
                    with self.assertRaises(ValueError):
                        self.admit(self.request(state))
                else:
                    self.assertEqual(self.admit(self.request(state))[0], 0)

    def test_native_anchor_selector_rejects_duplicates_invalid_numbers_and_large_environment(self):
        prefix = b"HEPTA_RUNTIME_WORKER_ENTRY_FD="
        good = b"PATH=/usr/bin\0" + prefix + b"17\0"
        code, out = self.raw("entry", good, 16, self.config)
        self.assertEqual((code, struct.unpack("<2Q", out)), (1, (17, 2)))
        for raw in (prefix + b"2\0", prefix + b"2147483648\0", prefix + b"x\0",
                    prefix + b"3\0" + prefix + b"4\0", prefix + b"3", b"x" * 65537):
            with self.subTest(bytes=len(raw)):
                self.assertEqual(self.raw("entry", raw, 16, self.config)[0], 0)

    def test_native_anchor_metadata_requires_owned_readonly_single_link_exact_extent(self):
        row = bytearray(168)
        struct.pack_into("<Q", row, 16, 1)
        struct.pack_into("<II", row, 24, 0o100500, os.geteuid())
        struct.pack_into("<Q", row, 48, 4096)
        struct.pack_into("<3Q", row, 144, os.geteuid(), 4096, 0)
        self.assertEqual(self.raw("entry", bytes(row), 24, self.config)[0], 1)
        for offset, form, value in ((16, "<Q", 2), (24, "<I", 0o100520),
                                    (24, "<I", 0o040500), (28, "<I", os.geteuid() + 1),
                                    (48, "<Q", 103), (152, "<Q", 4097), (160, "<Q", 1)):
            changed = bytearray(row)
            struct.pack_into(form, changed, offset, value)
            with self.subTest(offset=offset, value=value):
                self.assertEqual(self.raw("entry", bytes(changed), 24, self.config)[0], 0)

    def test_native_packer_preserves_exact_application_and_three_adapter_relocations(self):
        # Protocol payload only: this output is never executed as a Worker.
        payload = b"component-packer-input"
        packet = struct.pack("<2Q", author.MAGIC, len(payload)) + payload
        result, out = self.raw("packer", packet, 1 << 20, b"")
        self.assertLess(result, 1 << 20)
        binding = read_adapter_binding((ROOT / author.PACKER).read_bytes(),
                                       (ROOT / author.ADAPTER).read_bytes(), calls=3)
        verify_adapter(out[:result], payload, binding, entries=(0, 0, 0))
        for packet in (b"", struct.pack("<2Q", author.MAGIC, 4) + b"abc",
                       struct.pack("<2Q", 0, 3) + b"abc"):
            self.assertEqual(self.raw("packer", packet, 4096, b"")[0], 0xffffffff)
        packet = struct.pack("<2Q", author.MAGIC, len(payload)) + payload
        self.assertEqual(self.raw("packer", packet, 1, b"")[0], 0xfffffffe)


if __name__ == "__main__":
    unittest.main()
