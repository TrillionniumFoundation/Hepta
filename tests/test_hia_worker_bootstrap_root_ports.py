"""Real Linux effects and inode-race controls for Worker root initialization.

This harness includes the exact bootstrap root port emitted by the ordinary
adapter author. The generated HIA program independently admits each observed
directory. These are bounded component controls, not a whole installation or
a replacement for the common source/cold/restart acceptance.
"""
from __future__ import annotations

import ast
import os
from pathlib import Path
import platform
import select
import shutil
import struct
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_worker_bootstrap_flow as author
from tools import generate_hia_worker_flow_packer as packer
from tests.test_hia_worker_bootstrap_root import word, workspace, BOUND_ROOT, ROOT_BIND

ROOT = Path(__file__).resolve().parents[1]
BAD = 0xfffffffd


class Policy:
    def __init__(self):
        self.checked = assemble_program((ROOT / author.SOURCE).read_bytes())
        functions = {fn["name"]: fn for fn in self.checked.as_dict()["functions"]}
        self.entry = functions["f" + str(next(i for i, node in enumerate(
            ast.parse(author.program()).body) if node.name == "bootstrap"))]

    def step(self, observation):
        work = workspace(BOUND_ROOT, ROOT_BIND)
        struct.pack_into("<Q", work, 8, 1)
        vm = _Machine(self.checked, 1_000_000, 16 << 20, None, 128)
        incoming = _Owner(-1, bytearray(observation))
        outgoing = _Owner(-2, bytearray(2048))
        private = _Owner(-3, work)
        count, = vm.invoke(self.entry, [_View(incoming, False), _View(outgoing, True),
                                       _View(private, True)])
        return count, outgoing.data, private.data


HARNESS = r"""
.intel_syntax noprefix
.text
.global _start
.equ SCRATCH, 65536
.equ COMMAND, 4096
.equ HEADER, 512
.equ OBS, 8192
.equ OBS_SIZE, 34064
.equ CURRENT, 34080
.equ BOOT_ROOT, 34992
.equ BOOT_STAT, 35000
.equ BOOT_NAMED_STAT, 35144
_start:
 mov r15, rsp
 sub rsp, 131072
 mov rbp, rsp
 mov rdi, rbp
 xor eax, eax
 mov ecx, 16384
 rep stosq
 mov QWORD PTR [rbp+OBS_SIZE], 64
 mov rax, 0x31304f4644414948
 mov [rbp+OBS], rax
 mov QWORD PTR [rbp+OBS+8], 1
 mov rax, [r15+24]
 cmp BYTE PTR [rax], 99
 je .Ltest_create
 mov QWORD PTR [rbp+CURRENT], 14
 jmp .Lboot_bind
.Ltest_create:
 mov QWORD PTR [rbp+CURRENT], 28
 jmp .Lboot_create_root
.Lnext:
 mov rax, [rbp+CURRENT]
 mov [rbp+OBS+16], rax
 mov eax, 1
 mov edi, 1
 lea rsi, [rbp+OBS]
 mov rdx, [rbp+OBS_SIZE]
 syscall
 cmp rax, [rbp+OBS_SIZE]
 jne .Lrefused
 mov rax, [r15+24]
 cmp BYTE PTR [rax], 114
 jne .Ltest_done
 cmp QWORD PTR [rbp+CURRENT], 14
 jne .Ltest_done
 xor eax, eax
 xor edi, edi
 lea rsi, [rbp+60000]
 mov edx, 1
 syscall
 cmp rax, 1
 jne .Lrefused
 mov QWORD PTR [rbp+CURRENT], 17
 jmp .Lboot_check
.Ltest_done:
 mov eax, 60
 xor edi, edi
 syscall
.Lrefused:
 mov eax, 60
 mov edi, 4
 syscall
"""


@unittest.skipUnless(platform.system() == "Linux" and
                     platform.machine().lower() in ("x86_64", "amd64") and
                     shutil.which("as") and shutil.which("ld"), "Linux x64 assembler ports")
class BootstrapRootLinuxPortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-bootstrap-root-ports-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.directory = Path(cls.temporary.name)
        flow = packer.bootstrap_root_transport((ROOT / packer.FLOW).read_bytes()).decode()
        start = flow.index(".Lboot_bind:\n")
        end = flow.index("\n.endif", start)
        source = cls.directory / "ports.S"
        source.write_text(HARNESS + flow[start:end] + "\n"
                          + packer.ROOT_CREATE_TRANSPORT.decode())
        obj = cls.directory / "ports.o"
        cls.binary = cls.directory / "ports"
        subprocess.run(["as", "--64", "-o", str(obj), str(source)], check=True,
                       capture_output=True, timeout=10)
        subprocess.run(["ld", "-z", "noexecstack", "-o", str(cls.binary), str(obj)],
                       check=True, capture_output=True, timeout=10)
        cls.policy = Policy()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=self.directory)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "state"

    def call(self, mode="bind", root=None):
        result = subprocess.run([str(self.binary), str(root or self.root), mode],
                                capture_output=True, timeout=5)
        self.assertEqual(result.stderr, b"")
        return result

    def admitted(self, result):
        return (result.returncode == 0 and len(result.stdout) == 104
                and self.policy.step(result.stdout)[0] != BAD)

    def test_missing_create_bind_and_existing_eexist_preserve_private_directory(self):
        missing = self.call()
        self.assertEqual((missing.returncode, len(missing.stdout), word(missing.stdout, 24)),
                         (0, 64, 2))
        count, command, _ = self.policy.step(missing.stdout)
        self.assertEqual((count, word(command, 16)), (512, 28))
        created = self.call("create")
        self.assertEqual((created.returncode, word(created.stdout, 24)), (0, 0))
        self.assertEqual(self.root.stat().st_mode & 0o777, 0o700)
        self.assertTrue(self.admitted(self.call()))
        marker = self.root / "retained"
        marker.write_bytes(b"untouched")
        self.assertEqual(word(self.call("create").stdout, 24), 17)
        self.assertEqual(marker.read_bytes(), b"untouched")
        self.assertEqual(self.root.stat().st_mode & 0o777, 0o700)

    def test_symlink_and_regular_file_are_never_followed_or_replaced(self):
        target = self.root.with_name("target")
        target.mkdir()
        self.root.symlink_to(target, target_is_directory=True)
        bound = self.call()
        self.assertEqual((bound.returncode, bound.stdout), (4, b""))
        self.assertEqual(word(self.call("create").stdout, 24), 17)
        self.assertEqual(list(target.iterdir()), [])
        self.root.unlink()
        self.root.write_bytes(b"retained")
        self.assertFalse(self.admitted(self.call()))
        self.assertEqual(word(self.call("create").stdout, 24), 17)
        self.assertEqual(self.root.read_bytes(), b"retained")

    def test_unsafe_existing_directory_is_observed_and_refused_by_hia(self):
        self.root.mkdir(mode=0o700)
        self.root.chmod(0o777)
        bound = self.call()
        self.assertEqual((bound.returncode, len(bound.stdout)), (0, 104))
        self.assertFalse(self.admitted(bound))
        self.assertEqual(word(self.call("create").stdout, 24), 17)
        self.assertEqual(self.root.stat().st_mode & 0o777, 0o777)

    @unittest.skipIf(os.getuid() == 0, "requires a different directory owner")
    def test_foreign_owned_directory_observation_is_refused_by_hia(self):
        # Read-only open/flock/fstat of this existing kernel-owned directory.
        bound = self.call(root=Path("/proc"))
        self.assertEqual((bound.returncode, len(bound.stdout)), (0, 104))
        self.assertNotEqual(word(bound.stdout, 64), word(bound.stdout, 96))
        self.assertFalse(self.admitted(bound))

    def test_create_does_not_make_missing_ancestors(self):
        result = self.call("create", self.root / "child")
        self.assertEqual(word(result.stdout, 24), 2)
        self.assertFalse(self.root.exists())

    def test_create_rejects_symlink_parent_without_changing_its_target(self):
        target = self.root.with_name("target")
        target.mkdir()
        self.root.symlink_to(target, target_is_directory=True)
        result = self.call("create", self.root / "child")
        self.assertEqual(word(result.stdout, 24), 20)
        self.assertEqual(list(target.iterdir()), [])

    def test_creation_path_grammar_cannot_select_ambiguous_components(self):
        parent = str(self.root.parent)
        for path in ("relative", "/", parent + "/state/", parent + "//state",
                     parent + "/./state", parent + "/../state"):
            with self.subTest(path=path):
                result = self.call("create", path)
                self.assertEqual((result.returncode, result.stdout), (4, b""))
        self.assertFalse(self.root.exists())

    def test_eexist_race_still_requires_original_directory_admission(self):
        first = self.call()
        self.assertEqual(word(first.stdout, 24), 2)
        self.root.mkdir(mode=0o700)
        result = self.call("create")
        self.assertEqual(word(result.stdout, 24), 17)
        self.assertTrue(self.admitted(self.call()))
        self.root.rmdir()
        self.root.symlink_to(self.root.parent, target_is_directory=True)
        self.assertEqual(word(self.call("create").stdout, 24), 17)
        self.assertFalse(self.admitted(self.call()))

    def test_locked_root_replacement_is_refused_at_custody_recheck(self):
        self.root.mkdir(mode=0o700)
        child = subprocess.Popen([str(self.binary), str(self.root), "race"],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE)
        try:
            ready, _, _ = select.select([child.stdout], [], [], 5)
            self.assertTrue(ready, "root bind did not complete within the bound")
            bound = child.stdout.read(104)
            self.assertEqual(len(bound), 104)
            self.assertNotEqual(self.policy.step(bound)[0], BAD)
            self.root.rename(self.root.with_name("original"))
            self.root.mkdir(mode=0o700)
            stdout, stderr = child.communicate(b"x", timeout=5)
            self.assertEqual((child.returncode, stdout, stderr), (4, b"", b""))
        finally:
            if child.poll() is None:
                child.kill()
                child.communicate(timeout=3)


if __name__ == "__main__":
    unittest.main()
