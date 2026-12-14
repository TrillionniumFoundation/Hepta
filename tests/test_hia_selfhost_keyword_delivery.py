"""Native and independent-format controls for the keyword delivery packer.

These are packaging tests, not keyword compiler self-host qualification.
A supplied native predecessor is explicitly developmental; otherwise the test
builds the documented B0 seed. Full component/bundle generations have their own
matching-source qualification.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import itertools
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost_keyword_modules import adapter_template, lower, counts
from tools.hia_selfhost_keyword_delivery import (
    delivery_packer_source, executable_template, FRAME_MAGIC, LIMIT,
)
from tools.qualify_hia_selfhost import (
    build_seed, compile_stage, invoke, inspect_selfhost_object, INVALID, NO_SPACE,
)
from tools.qualify_hia_selfhost_cli import execute, inspect_executable, echo_source
from tools.hia_selfhost_keyword_profiles import V1,GENERAL,select

BOOTSTRAP = "HEPTA_HIA_KEYWORD_DELIVERY_BOOTSTRAP"
EVIDENCE = "HEPTA_HIA_KEYWORD_DELIVERY_EVIDENCE"
KEYWORD_PROFILE = "HEPTA_HIA_KEYWORD_DELIVERY_PROFILE"

INITIALIZER = """
def initialize(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    store(w, 1016592, 90)
    return 5296
"""
ECHO = """
def echo(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if byte(w, 1016592) != 90:
        return 4294967295
    size = length(s)
    if size > length(o):
        return 4294967294
    i = 0
    while i < size:
        store(o, i, byte(s, i))
        i = i + 1
    return size
"""


def assembly(source, module,*,keyword_profile=V1):
    return render_assembly(lower(ast.parse(source).body,module,profile=keyword_profile)).encode()


def wire(initializer, semantic, profile=0,*,keyword_profile=V1):
    selected=select(keyword_profile)
    return struct.pack("<4Q",selected.frame_magic,len(initializer),len(semantic),
                       selected.version | (profile << 32))+initializer+semantic


class KeywordDeliverySourceTests(unittest.TestCase):
    def test_source_uses_unchanged_compiler_capacity_and_closed_adapter_holes(self):
        prefix, holes = adapter_template()
        self.assertEqual(len(prefix), 395)
        document = lower(ast.parse(delivery_packer_source(prefix, holes)).body,
                         "selfhost_keyword_bundle_packer")
        inventory = counts(document)
        self.assertLessEqual(inventory["functions"], 128)
        self.assertLessEqual(inventory["blocks"], 1536)
        self.assertLessEqual(inventory["instructions"], 8192)
        self.assertLessEqual(inventory["maximum_SSA_names_per_function"], 2048)
        self.assertTrue(all(row["blocks"] <= 256 for row in inventory["per_function"]))
        for changed in ({}, {**holes, "extra": 0},
                        {**holes, "initializer": holes["semantic"]},
                        {**holes, "initializer": True}):
            with self.subTest(holes=changed), self.assertRaises(ValueError):
                delivery_packer_source(prefix, changed)


@unittest.skipUnless(platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"},
                     "explicit Linux x86-64 native delivery profile")
class KeywordDeliveryNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keyword_profile=os.environ.get(KEYWORD_PROFILE,V1)
        cls.layout=select(cls.keyword_profile)
        selected = os.environ.get(EVIDENCE)
        cls.temporary = None
        if selected:
            cls.directory = Path(selected).absolute()
            cls.directory.mkdir(mode=0o700, parents=True)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="hia-keyword-delivery-")
            cls.directory = Path(cls.temporary.name)
            cls.addClassCleanup(cls.temporary.cleanup)
        predecessor = os.environ.get(BOOTSTRAP)
        if predecessor:
            cls.compiler = Path(predecessor).resolve(strict=True)
            cls.compiler_format = "flat-x86-64"
        else:
            cls.compiler, _ = build_seed(cls.directory)
            cls.compiler_format = "seed-shared"
        cls.sequence = itertools.count()
        prefix, holes = adapter_template(cls.keyword_profile)
        cls.prefix, cls.holes = prefix, holes
        cls.packer, _ = cls.compile("packer",
            assembly(delivery_packer_source(prefix, holes,profile=cls.keyword_profile), "selfhost_keyword_bundle_packer",keyword_profile=cls.keyword_profile))
        cls.initializer, _ = cls.compile("initializer", assembly(INITIALIZER.replace("1016592",str(cls.layout.table_start)).replace("5296",str(cls.layout.table_bytes)), "initializer",keyword_profile=cls.keyword_profile))
        cls.semantic, _ = cls.compile("echo", assembly(ECHO.replace("1016592",str(cls.layout.table_start)), "echo",keyword_profile=cls.keyword_profile))
        cls.parts = (cls.initializer.read_bytes(), cls.semantic.read_bytes())
        cls.packed = {}
        for profile in range(3):
            cls.packed[profile], _ = compile_stage(cls.directory, "packed-" + str(profile),
                cls.packer, wire(*cls.parts, profile,keyword_profile=cls.keyword_profile), output_extension=(".elf" if profile == 2 else ".bin"))
        cls.packed[2].chmod(0o700)
        (cls.directory / "scope.json").write_text(json.dumps({
            "scope": "PACKAGING_CONTROLS_ONLY","keyword_profile":cls.keyword_profile,
            "compiler_format": cls.compiler_format,
            "compiler_sha256": sha256(cls.compiler.read_bytes()).hexdigest(),
            "matching_source_keyword_qualification": False,
            "initializer_fixture_checks_shared_workspace": True,
        }, indent=2) + "\n")

    @classmethod
    def compile(cls, label, source):
        return compile_stage(cls.directory, label, cls.compiler, source,
                             image_format=cls.compiler_format)

    def test_flat_object_and_executable_embed_the_same_actual_bundle(self):
        flat = self.packed[0].read_bytes()
        expected = bytearray(self.prefix)
        for name, offset in self.holes.items():
            destination = len(self.prefix) + (len(self.parts[0]) if name == "semantic" else 0)
            struct.pack_into("<i", expected, offset, destination - offset - 4)
        self.assertEqual(flat, bytes(expected) + b"".join(self.parts))
        obj = self.packed[1].read_bytes()
        inventory = inspect_selfhost_object(obj)
        self.assertEqual(inventory["text_sha256"], sha256(flat).hexdigest())
        self.assertEqual(inventory["entry_wrapper_bytes"], len(self.prefix))
        executable = self.packed[2].read_bytes()
        self.assertEqual(inspect_executable(executable)["bytes"], len(executable))
        template, holes = executable_template()
        self.assertEqual(executable[len(template):], flat)
        self.assertEqual(holes.keys(), {"bundle"})
        target = holes["bundle"] + 4 + struct.unpack_from("<i", executable, holes["bundle"])[0]
        self.assertEqual(target, len(template))
        # Compare against the existing independently emitted syscall entry,
        # including every branch/error label. Only actual load extents differ.
        legacy, _ = self.compile("legacy-exec-prefix",
            echo_source().replace(b"v8 selfhost\n", b"v8 selfhost_exec\n", 1))
        prefix = bytearray(legacy.read_bytes()[:len(template)])
        struct.pack_into("<Q", prefix, 96, len(executable))
        struct.pack_into("<Q", prefix, 104, len(executable))
        self.assertEqual(executable[:len(template)], bytes(prefix))

    def test_actual_linked_elf_executes_initializer_then_semantic(self):
        linker = shutil.which("ld")
        self.assertIsNotNone(linker, "explicit ELF qualification requires GNU ld")
        shared = self.directory / "linked-bundle.so"
        completed = subprocess.run([linker, "-m", "elf_x86_64", "-shared", "-z", "defs",
            "-z", "noexecstack", "-z", "relro", "-z", "now", "--build-id=none",
            str(self.packed[1]), "-o", str(shared)], capture_output=True, timeout=20)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        data = bytes(range(256))
        result, output = invoke(self.directory, "linked-echo", shared, data,
                                image_format="linked-selfhost", capacity=len(data))
        self.assertEqual(result.get("status"), "returned", result)
        self.assertEqual(result.get("abi_status"), 0, result)
        self.assertEqual(result.get("core_u32"), len(data), result)
        self.assertIs(result.get("source_unchanged"), True)
        self.assertEqual(output, data)

    def test_actual_executable_keeps_original_stdio_and_capacity_boundaries(self):
        executable = self.packed[2]
        for name, data in (("empty", b""), ("all-bytes", bytes(range(256)) * 4),
                           ("exact-limit", b"Z" * LIMIT)):
            with self.subTest(case=name):
                result, output = execute(self.directory, "cli-" + name, executable, data)
                self.assertEqual(result["status"], "OWNED_PROCESS_COMPLETED", result)
                self.assertEqual(result["returncode"], 0, result)
                self.assertIs(result["cleanup"]["complete"], True)
                self.assertEqual(output, data)
        cases = (
            ("argument", b"x", 64, {"arguments": ["unexpected"]}),
            ("input-overflow", b"x" * (LIMIT + 1), 3, {}),
            ("closed-stdin", b"x", 4, {"mode": "closed-stdin"}),
            ("full-stdout", b"x", 4, {"mode": "full-stdout"}),
            ("mmap-failure", b"x", 4, {"mode": "mmap-failure"}),
        )
        for name, data, status, options in cases:
            with self.subTest(case=name):
                result, output = execute(self.directory, "cli-" + name, executable, data, **options)
                self.assertEqual(result["returncode"], status, result)
                self.assertIs(result["cleanup"]["complete"], True)
                self.assertEqual(output, b"")
        for status, expected in ((INVALID, 2), (NO_SPACE, 3), (LIMIT + 1, 3)):
            with self.subTest(semantic_status=status):
                source = f"def status(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n    return {status}\n"
                semantic, _ = self.compile("status-" + str(status), assembly(source, "status",keyword_profile=self.keyword_profile))
                artifact, _ = compile_stage(self.directory, "status-exec-" + str(status),
                    self.packer, wire(self.parts[0], semantic.read_bytes(), 2,keyword_profile=self.keyword_profile), output_extension=".elf")
                artifact.chmod(0o700)
                result, output = execute(self.directory, "cli-status-" + str(status), artifact, b"input")
                self.assertEqual(result["returncode"], expected, result)
                self.assertIs(result["cleanup"]["complete"], True)
                self.assertEqual(output, b"")

    def test_bad_frame_and_short_output_refuse_before_publication(self):
        ordinary = wire(*self.parts,keyword_profile=self.keyword_profile)
        bad = [b"", ordinary[:31], ordinary[:-1], ordinary + b"x"]
        other=GENERAL if self.keyword_profile==V1 else V1
        bad.append(wire(*self.parts,keyword_profile=other))
        for offset, value in ((0, 0), (8, 0), (16, LIMIT + 1),
                              (24, 0), (24, self.layout.version+1), (24, (3 << 32) | self.layout.version)):
            changed = bytearray(ordinary)
            struct.pack_into("<Q", changed, offset, value)
            bad.append(bytes(changed))
        for index, data in enumerate(bad):
            with self.subTest(frame=index):
                result, _ = invoke(self.directory, "bad-frame-" + str(index), self.packer, data)
                self.assertEqual(result.get("core_u32"), INVALID, result)
                self.assertIs(result.get("source_unchanged"), True)
                self.assertIs(result.get("output_unchanged"), True)
        for profile in range(3):
            with self.subTest(profile=profile):
                result, _ = invoke(self.directory, "short-output-" + str(profile), self.packer,
                    wire(*self.parts, profile,keyword_profile=self.keyword_profile), capacity=self.packed[profile].stat().st_size - 1)
                self.assertEqual(result.get("core_u32"), NO_SPACE, result)
                self.assertIs(result.get("source_unchanged"), True)
                self.assertIs(result.get("output_unchanged"), True)
        data = wire(b"x", b"x" * (LIMIT - 33),keyword_profile=self.keyword_profile)
        self.assertEqual(len(data), LIMIT)
        result, _ = invoke(self.directory, "frame-exact-limit-no-space", self.packer, data)
        self.assertEqual(result.get("core_u32"), NO_SPACE, result)
        self.assertIs(result.get("output_unchanged"), True)


if __name__ == "__main__":
    unittest.main()
