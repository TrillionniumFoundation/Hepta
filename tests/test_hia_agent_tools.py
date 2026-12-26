"""Test the HIA selector, named compiler roles and checked, fixed static linkage."""
from __future__ import annotations

import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

from hepta.hia_safe_core_elf import _ELF
from tools.build_hia_agent_tools import (
    BOOT, ROOT, SLOTS, bootstrap, build, capture, frame, inspect_layout, link,
)
from tools.build_hia_primitive_import import digest
from tools.check_hia_agent_rebuild import source_stream
from tools.generate_hia_agent_rebuild import INPUTS, LARGE_START, MAXIMUM, heading
from tools.generate_hia_agent_tools import ROLES, adapter, author, catalog_bytes
from tools.qualify_hia_selfhost import build_seed, compile_stage


class AgentToolsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        shared = tempfile.TemporaryDirectory(prefix="hia-unified-")
        cls.addClassCleanup(shared.cleanup)
        cls.work = Path(shared.name)
        cls.box = cls.work / "without-build-tree"
        cls.box.mkdir(mode=0o700)
        chosen = os.getenv("HEPTA_HIA_AGENT_TOOLS_TEST_COMPILER")
        if chosen:
            cls.compiler = Path(chosen)
        else:
            seed, _ = build_seed(cls.work)
            cls.compiler, _ = compile_stage(cls.work, "B1", seed, (BOOT / "selfhost.hepta").read_bytes(),
                                            image_format="seed-shared")
        cls.data, cls.record = bootstrap(cls.work, cls.compiler, capture())
        cls.exe = cls.box / "hia-tools"
        cls.exe.write_bytes(cls.data)
        cls.exe.chmod(0o500)
        cls.linker = cls.work / "linker.image.bin"
        cls.parts = {k: cls.data[v["offset"]:v["offset"]+v["bytes"]]
                     for k, v in cls.record["components"].items()}

    def invoke(self, args, raw=b""):
        return subprocess.run([self.exe, *args], input=raw, cwd=self.box, timeout=30,
                              capture_output=True, env={"LANG": "C", "PATH": ""})

    def get(self, args, raw=b""):
        reply = self.invoke(args, raw)
        self.assertEqual((reply.returncode, reply.stderr), (0, b""))
        self.assertTrue(reply.stdout)
        return reply.stdout

    def test_native_discovery(self):
        for path, data in author():
            self.assertEqual(path.read_bytes(), data)
        raw = self.get(["tools"])
        self.assertEqual(raw, catalog_bytes())
        self.assertEqual([r["role"] for r in json.loads(raw)["tools"]], list(ROLES))
        for profile, name in enumerate(("flat", "elf")):
            self.assertEqual(json.loads(self.get([name, "capabilities"]))["build_profile"], profile)
        self.assertEqual(list(self.box.iterdir()), [self.exe])

    def test_no_implicit_profile(self):
        for args in ([], [""], ["tools", "extra"], ["capabilities"], ["elf"], ["task", "assemble"],
                     ["scalar", ""], ["assemble"], ["asm-elfX"], ["flat", "capabilities", "extra"]):
            with self.subTest(args=args):
                bad = self.invoke(args)
                self.assertNotEqual(bad.returncode, 0)
                self.assertFalse(bad.stdout)
        for role in ROLES[2:]:
            with self.subTest(role=role):
                bad = self.invoke([role], b"{")
                self.assertIn(bad.returncode, (2, 3))
                self.assertFalse(bad.stdout)

    def test_syntax_pipeline(self):
        raw = (ROOT / "benchmarks/hia_upstream_factorial/c_stb_div_floor-before.hepta").read_bytes()
        for trial in (raw, raw.replace(b"c_stb_div_floor", b"custom_floor")):
            wire = self.get(["syntax"], trial)
            self.assertIn("schema", json.loads(wire))
            expected = self.get(["scalar"], wire)
            self.assertEqual(self.get(["asm-elf"], trial), expected)
            _ELF(expected, 1)

    def test_all_profiles(self):
        examples = [
            (["elf", "compile"], "examples/hia_program/parameter_loan_return_v8"),
            (["elf", "assemble"], "docs/evidence/hia-audit-20261206/mcp-cold-onboarding/baseline"),
            (["scalar"], "examples/hia_program/capability_borrow_access"),
            (["wide"], "tests/fixtures/hia_payload_bound/legacy_core.core"),
            (["borrow"], "examples/hia_safe_core/guarded_update.core"),
            (["task"], "examples/hia_recursive_chain/composite_v2"),
            (["record"], "examples/hia_program/partial_record"),
            (["enum"], "examples/hia_program/generic_owned_enum"),
        ]
        for args, path in examples:
            with self.subTest(args=args):
                result = self.get(args, (ROOT / (path + ".hepta")).read_bytes())
                _ELF(result, 1)
        self.assertEqual(self.get(["flat", "assemble"], (BOOT / "selfhost.hepta").read_bytes()),
                         self.compiler.read_bytes())
        self.assertEqual(digest(self.get(["large"], (BOOT / "selfhost_large.hepta").read_bytes())),
                         self.record["images"]["G4"])

    def test_hia_linker_replay(self):
        packet = frame(self.parts)
        replay = link(self.linker, packet)
        self.assertEqual((replay.returncode, replay.stderr), (0, b""))
        self.assertEqual(replay.stdout, self.data)
        self.assertEqual(digest(packet), self.record["packet_sha256"])
        self.assertEqual(set(self.parts), set(SLOTS))
        for at, value in ((0, 0), (8, 0), (16, 3), (24, 0), (40, (1 << 20) + 1)):
            wrong = bytearray(packet)
            struct.pack_into("<Q", wrong, at, value)
            bad = link(self.linker, wrong)
            self.assertIn(bad.returncode, (2, 3))
            self.assertFalse(bad.stdout)
        for raw in (packet[:-1], packet + b"0"):
            bad = link(self.linker, raw)
            self.assertIn(bad.returncode, (2, 3))
            self.assertFalse(bad.stdout)

    def test_layout_readback(self):
        prefix, sites = adapter()
        self.assertEqual(inspect_layout(self.data, self.parts)[0], self.record["executable"])
        # Compare readback only. Altered buffers are never executed.
        for at in (96, 177, *sites, len(prefix), len(self.data)-1):
            changed = bytearray(self.data)
            changed[at] ^= 1
            with self.subTest(at=at), self.assertRaises(ValueError):
                inspect_layout(bytes(changed), self.parts)

    def test_rebuild_source_contract(self):
        sources = capture()
        details = json.loads(self.get(["tools"]))["tools"]
        item = next(x for x in details if x["role"] == "rebuild")
        self.assertEqual(item["sources"], [name + ".hepta" for name in INPUTS])
        self.assertEqual(set(INPUTS), set(sources) - {"native_filter_packer"})
        self.assertTrue(all(sources[k].startswith(heading(k)) and sources[k].endswith(b"end\n")
                            for k in INPUTS))
        self.assertEqual(len(self.parts["large_entry"]), LARGE_START)
        self.assertEqual(digest(self.parts["selfhost_large"]), self.record["images"]["G4"])
        self.assertEqual(len(self.parts), 17)
        stream = source_stream(sources)
        for sample in (stream[:20], sources[INPUTS[1]], stream.replace(b"fn f0(", b"fn -0(", 1),
                       sources[INPUTS[0]]*2, b" " * (MAXIMUM+1)):
            with self.subTest(size=len(sample)):
                bad = self.invoke(["rebuild"], sample)
                self.assertIn(bad.returncode, (2, 3))
                self.assertEqual((bad.stdout, bad.stderr), (b"", b""))

    def test_native_successor(self):
        proc = subprocess.run([self.exe, "rebuild"], input=source_stream(capture()),
                              capture_output=True, cwd=self.box, timeout=120,
                              env={"LANG": "C", "PATH": ""})
        self.assertEqual((proc.returncode, proc.stderr), (0, b""))
        self.assertEqual(proc.stdout, self.data)
        self.assertEqual(list(self.box.iterdir()), [self.exe])

    def test_unqualified(self):
        cold = self.work / "empty.json"
        cold.write_bytes(b"{}")
        output = self.work / "absent"
        with self.assertRaises(ValueError):
            build(output, self.compiler, cold)
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
