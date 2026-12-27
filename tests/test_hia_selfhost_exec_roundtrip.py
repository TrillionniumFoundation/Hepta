"""Native HIA compiler upgrade and source-level recovery on Linux x86-64.

This direct regression uses a fresh Python/GNU ld seed. Once E1 exists, every
translation runs an HIA-emitted static ELF with an empty PATH. Python arranges
the fixed fixtures, process supervision and byte comparisons. The test grants
no installed release authority and does not replace source-only cold replay.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import platform
import shutil
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools.hia_authoring_cfg import thread_authoring_branches
from tools.hia_authoring_return_tails import share_authoring_return_tails
from tools.hia_selfhost_contract import validate_contract
from tools.hia_selfhost_names import profile_source
from tools.qualify_hia_selfhost import SAMPLE, SOURCE, build_seed, compile_stage, mutate_compiler
from tools.qualify_hia_selfhost_cli import CAPACITY, execute, inspect_executable

NATIVE = (platform.system() == "Linux"
          and platform.machine().lower() in {"x86_64", "amd64"}
          and shutil.which("ld"))


@unittest.skipUnless(NATIVE, "Linux x86-64 and GNU ld seed linker required")
class SelfhostExecutableRecoveryTests(unittest.TestCase):
    def test_modified_compiler_rebuilds_original_from_source(self):
        source = SOURCE.read_bytes()
        contract = validate_contract()
        self.assertEqual(sha256(source).hexdigest(),
                         contract["source_identity"]["files"]["examples/hia_bootstrap/selfhost.hepta"])
        original = profile_source(source, "selfhost_exec")
        modified = profile_source(mutate_compiler(source), "selfhost_exec")
        self.assertNotEqual(original, modified)
        probe_exec = SOURCE.with_name("stdio_identity.hepta").read_bytes()
        probe = profile_source(probe_exec, "selfhost")

        # Explicit authoring choices for the compiler itself. Perform and
        # recheck these source edits before any bootstrapped ELF is launched.
        original_core = assemble_program(source)
        threaded = thread_authoring_branches(original_core)
        compact_core = share_authoring_return_tails(threaded)
        compact = render_assembly(compact_core).encode("utf-8")
        self.assertTrue(assemble_program(compact).as_dict() == compact_core)
        self.assertLess(len(compact), len(source))

        def shape(program):
            blocks = [b for f in program["functions"] for b in f["blocks"]]
            return len(program["functions"]), len(blocks), sum(len(b["ops"]) for b in blocks)

        functions, blocks, ops = shape(original_core.as_dict())
        self.assertEqual(shape(compact_core)[0], functions)
        self.assertLess(shape(compact_core)[1], blocks)
        self.assertLess(shape(compact_core)[2], ops)
        compact_exec = profile_source(compact, "selfhost_exec")

        with tempfile.TemporaryDirectory(prefix="hia-exec-recovery-") as tmp:
            directory = Path(tmp)

            def invoke(name, compiler, payload, code=0):
                receipt, data = execute(directory, name, compiler, payload, empty_path=True)
                self.assertEqual(receipt["returncode"], code, name)
                expected = "OWNED_PROCESS_COMPLETED" if code == 0 else "QUALIFICATION_FAILED"
                self.assertEqual(receipt["status"], expected, name)
                self.assertIs(receipt["cleanup"]["complete"], True, name)
                self.assertEqual(receipt["runtime_path"], "", name)
                self.assertEqual(receipt["stderr_hex"], "", name)
                return data

            def rebuild(name, predecessor, payload):
                image = invoke(name, predecessor, payload)
                inspect_executable(image)
                path = directory / (name + ".elf")
                with path.open("xb") as stream:
                    stream.write(image)
                path.chmod(0o700)
                return path

            seed, _ = build_seed(directory, source)
            e1, _ = compile_stage(directory, "E1", seed, original,
                                  image_format="seed-shared", output_extension=".elf")
            baseline = e1.read_bytes()
            inspect_executable(baseline)
            e1.chmod(0o700)
            e2 = rebuild("E2", e1, original)
            e3 = rebuild("E3", e2, original)
            self.assertTrue(e2.read_bytes() == e3.read_bytes() == baseline)

            # The first changed build still uses the previous emitter.
            m1 = rebuild("M1", e3, modified)
            m2 = rebuild("M2", m1, modified)
            m3 = rebuild("M3", m2, modified)
            self.assertTrue(m1.read_bytes() != m2.read_bytes() == m3.read_bytes())
            self.assertNotEqual(m3.read_bytes(), baseline)
            self.assertEqual(invoke("refuse", m3, b"bad", code=2), b"")

            # Recompile using M3 itself. No saved E-generation binary is a
            # predecessor of R1, R2 or R3. The old wrapper returns at R2.
            r1 = rebuild("R1", m3, original)
            r2 = rebuild("R2", r1, original)
            r3 = rebuild("R3", r2, original)
            self.assertTrue(r1.read_bytes() != r2.read_bytes() == r3.read_bytes() == baseline)

            # The explicitly compacted source must bootstrap as well. Its
            # compiler must reproduce the original from the original source.
            c1 = rebuild("C1", e3, compact_exec)
            c2 = rebuild("C2", c1, compact_exec)
            c3 = rebuild("C3", c2, compact_exec)
            self.assertTrue(c1.read_bytes() == c2.read_bytes() == c3.read_bytes())
            self.assertLess(c3.stat().st_size, len(baseline))
            self.assertTrue(invoke("recover-from-compact", c3, original) == baseline)
            for key, payload in (("original", source), ("compact", compact),
                                 ("bytesum", SAMPLE.read_bytes()), ("identity", probe_exec)):
                expected = invoke("baseline-" + key, e3, payload)
                actual = invoke("compact-" + key, c3, payload)
                self.assertTrue(expected and expected == actual, key)
            self.assertEqual(invoke("compact-refuse", c3, b"bad", code=2), b"")

            # A distinct program witnesses the emitter change, recovery of
            # identical flat bytes, and actual output from all four CLIs.
            flat = {}
            for label, compiler in (("old", e3), ("changed", m3), ("restored", r3), ("compact", c3)):
                flat[label] = invoke(label + "-flat", compiler, probe)
                echo = rebuild(label + "-echo", compiler, probe_exec)
                for index, data in enumerate((b"", b"\x00I\xff", bytes(range(256)) * (CAPACITY // 256))):
                    actual = invoke(label + "-" + str(index), echo, data)
                    self.assertTrue(actual == data, (label, index, len(actual)))
                self.assertEqual(invoke(label + "-too-large", echo, b"x" * (CAPACITY + 1), code=3), b"")
            self.assertEqual(flat["old"][:8], bytes.fromhex("554889e54883ec40"))
            self.assertEqual(flat["changed"][:8], bytes.fromhex("554889e54883ec50"))
            self.assertEqual(flat["restored"], flat["old"])
            self.assertEqual(flat["compact"], flat["old"])
            self.assertEqual(SOURCE.read_bytes(), source)
