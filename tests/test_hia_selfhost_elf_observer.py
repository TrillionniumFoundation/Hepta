"""Real shared-ELF loading paired with the independent disposable Python loader."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import struct
import tempfile
import unittest
from unittest.mock import patch

from tools import generate_hia_native_elf_observer as generator
from tools import hia_selfhost_elf_observer as elf_observer
from tools import hia_selfhost_native_observer as transport


class ElfObserverLayoutTests(unittest.TestCase):
    def test_complete_dynamic_image_has_exact_loader_relocations_and_nonexecuting_stack(self):
        image = generator.reference_image()
        self.assertEqual(image[:16], b"\x7fELF\x02\x01\x01" + bytes(9))
        header = struct.unpack_from("<HHIQQQIHHHHHH", image, 16)
        kind, machine, version, entry, phoff, shoff, flags, ehsize, phsize, count, shsize, shcount, shstr = header
        self.assertEqual((kind, machine, version, phoff, shoff, flags, ehsize, phsize),
                         (2, 62, 1, 64, 0, 0, 64, 56))
        self.assertEqual((count, shsize, shcount, shstr), (7, 0, 0, 0))
        rows = [struct.unpack_from("<IIQQQQQQ", image, phoff + i * phsize) for i in range(count)]
        loads = [row for row in rows if row[0] == 1]
        self.assertEqual([row[1] for row in loads], [5, 6])
        for row in loads:
            self.assertLessEqual(row[2] + row[5], len(image))
            self.assertLessEqual(row[5], row[6])
            self.assertEqual(row[2] % row[7], row[3] % row[7])
        self.assertLessEqual(loads[0][3], entry)
        self.assertLess(entry, loads[0][3] + loads[0][5])
        self.assertLessEqual(loads[0][3] + loads[0][6], loads[1][3])
        interp = next(row for row in rows if row[0] == 3)
        self.assertEqual(image[interp[2]:interp[2] + interp[5]], b"/lib64/ld-linux-x86-64.so.2\0")
        self.assertEqual(next(row for row in rows if row[0] == 0x6474E551)[1], 6)
        relro = next(row for row in rows if row[0] == 0x6474E552)
        self.assertEqual(relro[3], loads[1][3])
        self.assertGreaterEqual(relro[6], loads[1][5])

        def file_offset(address):
            matches = [row[2] + address - row[3] for row in loads
                       if row[3] <= address < row[3] + row[5]]
            self.assertEqual(len(matches), 1)
            return matches[0]

        dynamic = next(row for row in rows if row[0] == 2)
        tags = dict(struct.unpack_from("<qQ", image, at)
                    for at in range(dynamic[2], dynamic[2] + dynamic[5], 16))
        strings = image[file_offset(tags[5]):file_offset(tags[5]) + tags[10]]
        self.assertEqual(strings[tags[1]:].split(b"\0", 1)[0], b"libc.so.6")
        self.assertIn(24, tags)  # DT_BIND_NOW resolves both imports before entry.
        self.assertEqual((tags[8], tags[9], tags[11]), (48, 24, 24))
        symbols = [struct.unpack_from("<IBBHQQ", image, file_offset(tags[6]) + i * 24)
                   for i in range(3)]
        self.assertEqual(symbols[0], (0, 0, 0, 0, 0, 0))
        self.assertEqual([strings[row[0]:].split(b"\0", 1)[0] for row in symbols[1:]],
                         [b"dlopen", b"dlsym"])
        relocations = [struct.unpack_from("<QQq", image, file_offset(tags[7]) + i * 24)
                       for i in range(2)]
        self.assertEqual(relocations, [(loads[1][3], (1 << 32) | 6, 0),
                                       (loads[1][3] + 8, (2 << 32) | 6, 0)])
        self.assertEqual(image[entry - loads[0][3]:entry - loads[0][3] + len(generator.ADAPTER)],
                         generator.ADAPTER)


@unittest.skipUnless(platform.system() == "Linux"
    and platform.machine().lower() in ("x86_64", "amd64")
    and shutil.which("as") and shutil.which("ld"), "Linux x86-64 assembler/linker required")
class ElfObserverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from hepta import hia_agent_assembly as assembly
        from hepta import hia_program as program
        from hepta import hia_program_runtime as runtime
        from tools import qualify_hia_selfhost as q

        cls.temp = tempfile.TemporaryDirectory(prefix="hia-elf-observer-")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.machines = []
        original_machine = runtime._Machine

        def fresh_machine(*args, **kwargs):
            machine = original_machine(*args, **kwargs)
            cls.machines.append(machine)
            return machine

        # This real VM proof precedes B0; mocks only count actual executions.
        with patch.object(assembly, "assemble_program", wraps=assembly.assemble_program) as assemble, \
             patch.object(program, "execute_program", wraps=program.execute_program) as execute_vm, \
             patch.object(runtime, "_Machine", side_effect=fresh_machine):
            cls.reference = elf_observer.independent_reference()
        cls.core_count = assemble.call_count
        cls.vm_calls = execute_vm.call_args_list
        with patch.object(q, "NATIVE_OBSERVER", None), patch.object(q, "NATIVE_ELF_OBSERVER", None):
            cls.seed, _ = q.build_seed(cls.root)
            cls.compiler, _ = q.compile_stage(cls.root, "elf-B1", cls.seed, q.SOURCE.read_bytes(),
                                               image_format="seed-shared")
            cls.executable, cls.build_receipt = elf_observer.build(cls.root, cls.compiler, cls.reference)
            obj, _ = q.compile_stage(cls.root, "elf-compiler-object", cls.compiler,
                                    q.profile_source(q.SOURCE.read_bytes(), "selfhost_elf"),
                                    output_extension=".o")
            q.inspect_selfhost_object(obj.read_bytes())
            cls.linked_compiler = cls.root / "elf-compiler.so"
            q.observe_native_tool(cls.root, "elf-compiler-link", "ld", ["-m", "elf_x86_64", "-shared",
                "-z", "defs", "-z", "noexecstack", "-z", "relro", "-z", "now", "--build-id=none",
                obj, "-o", cls.linked_compiler])

    def shared_image(self, name, body, *, extra="", entry="f0"):
        from tools.qualify_hia_selfhost import observe_native_tool
        source, obj, image = (self.root / (name + suffix) for suffix in (".S", ".o", ".so"))
        source.write_text(".intel_syntax noprefix\n.text\n.global " + entry
                          + "\n.type " + entry + ",@function\n" + entry + ":\n"
                          + body + "\n.size " + entry + ",.-" + entry + "\n" + extra
                          + '\n.section .note.GNU-stack,"",@progbits\n')
        observe_native_tool(self.root, name + "-as", "as", ["--64", source, "-o", obj])
        observe_native_tool(self.root, name + "-ld", "ld", ["-m", "elf_x86_64", "-shared", "-z", "defs",
            "-z", "noexecstack", "-z", "relro", "-z", "now", "--build-id=none", obj, "-o", image])
        return image

    def paired(self, name, image, source=b"", *, image_format="linked-selfhost", capacity=32,
               workspace_size=1032, workspace_fill=90, output_initial=None, observe_trap_writes=False):
        from tools import qualify_hia_selfhost as q
        options = dict(image_format=image_format, capacity=capacity, workspace_size=workspace_size,
                       workspace_fill=workspace_fill, output_initial=output_initial,
                       observe_trap_writes=observe_trap_writes)
        actual, output = transport.invoke(self.root, name, self.executable, image, source, **options)
        with patch.object(q, "NATIVE_OBSERVER", None), patch.object(q, "NATIVE_ELF_OBSERVER", None):
            original, old_output = q.invoke(self.root, name + "-python", image, source, **options)
        self.assertEqual(actual["status"], original["status"], name)
        self.assertEqual(output, old_output, name)
        if actual["status"] == "returned":
            for key in ("result_u64", "abi_status", "return_encoding", "core_u32", "source_unchanged",
                        "output_unchanged", "workspace_header", "source_sha256", "image_sha256",
                        "output_sha256", "limits", "forbidden_compiler_modules_loaded"):
                self.assertEqual(actual[key], original[key], (name, key))
        else:
            self.assertEqual(actual["returncode"], original["returncode"], name)
        if observe_trap_writes:
            for key in ("available", "initial_sha256", "observed_sha256", "observed_bytes", "unchanged"):
                self.assertEqual(actual["shared_output_observation"][key],
                                 original["shared_output_observation"][key], (name, key))
        self.assertTrue(actual["fresh_native_exec"])
        self.assertFalse(actual["successor_process_reuse"])
        self.assertEqual(actual["transport"], "HIA-emitted-glibc-ELF-observer-v1")
        self.assertEqual(json.loads((self.root / (name + ".receipt.json")).read_text()), actual)
        return actual, output

    def test_each_VM_window_freshly_executes_and_HIA_emits_every_expected_ELF_byte(self):
        image = generator.reference_image()
        expected = [(at, min(at + 128, len(image))) for at in range(0, len(image), 128)]
        windows = self.reference["vm_windows"]
        self.assertEqual([(row["begin"], row["end"]) for row in windows], expected)
        self.assertEqual(self.core_count, len({end - begin for begin, end in expected}))
        self.assertEqual(len(self.vm_calls), len(expected))
        self.assertEqual(len({id(machine) for machine in self.machines}), len(expected))
        observed = []
        for row, call, machine, (begin, end) in zip(windows, self.vm_calls, self.machines, expected):
            self.assertEqual(call.args[1:], ("reference_entry", [begin]))
            self.assertEqual(row["vm_arguments"], [begin])
            self.assertEqual(row["vm_core_sha256"], call.args[0].sha256)
            self.assertEqual(row["result"]["status"], "returned")
            self.assertEqual(row["result"]["values"], [len(image), *image[begin:end]])
            observed.extend(row["result"]["values"][1:])
            self.assertFalse(machine.owners)
            self.assertFalse(machine.chains)
            self.assertEqual(machine.loans_started, machine.loans_ended)
        self.assertEqual(bytes(observed), image)
        self.assertEqual(self.executable.read_bytes(), image)
        self.assertTrue(self.reference["before_B0"])
        self.assertTrue(self.reference["every_output_byte_compared"])
        self.assertEqual(self.build_receipt["executable_sha256"], sha256(image).hexdigest())
        self.assertEqual(self.build_receipt["source_sha256"], sha256(elf_observer.PACKER.read_bytes()).hexdigest())
        self.assertTrue(self.build_receipt["independent_reference_before_B0"])
        self.assertFalse(self.build_receipt["production_activated"])
        self.assertFalse(self.build_receipt["whole_stack_rewritten_in_hia"])
        self.assertEqual(json.loads((self.root / "native-elf-observer-build.json").read_text()), self.build_receipt)

    def test_real_relative_relocation_and_full_u64_return_keep_both_ABI_encodings(self):
        image = self.shared_image("relocation", "mov rax, [rip+pointer]\nmov rax, [rax]\nret",
                                  extra=".data\n.p2align 3\nvalue: .quad 0xdeadbeef0000002a\npointer: .quad value\n")
        raw = image.read_bytes()
        shoff = struct.unpack_from("<Q", raw, 40)[0]
        shsize, shcount = struct.unpack_from("<HH", raw, 58)
        sections = [struct.unpack_from("<IIQQQQIIQQ", raw, shoff + i * shsize) for i in range(shcount)]
        types = [struct.unpack_from("<QQq", raw, at)[1] & 0xFFFFFFFF
                 for row in sections if row[1] == 4
                 for at in range(row[4], row[4] + row[5], row[9])]
        self.assertIn(8, types)  # R_X86_64_RELATIVE; extracting .text cannot satisfy this.
        for image_format in ("seed-shared", "linked-selfhost"):
            result, _ = self.paired("relocation-" + image_format, image, b"A\0\xff", image_format=image_format)
            self.assertEqual(result["result_u64"], 0xDEADBEEF0000002A)
            self.assertEqual((result["abi_status"], result["core_u32"]), (0xDEADBEEF, 42))

    def test_all_six_arguments_zero_extents_and_maximum_buffers_match_Python(self):
        image = self.shared_image("buffers", """mov rax, rsi
rol rax, 7
xor rax, rcx
rol rax, 11
xor rax, r9
cmp rcx, 24
jb short_output
mov [rdx], rsi
mov [rdx+8], rcx
mov [rdx+16], r9
short_output:
test rsi, rsi
jz workspace
test rcx, rcx
jz workspace
mov r10b, [rdi]
xor r10b, [rdi+rsi-1]
mov [rdx+rcx-1], r10b
workspace:
test r9, r9
jz done
mov byte ptr [r8], 60
mov byte ptr [r8+r9-1], 195
done:
ret""")
        cases = ((0, 0, 0, 0), (0, 1, 1, 255), (1, 0, 257, 90), (1, 1, 0, 0),
                 (257, 257, 1032, 255), (1 << 20, 1, 1, 90), (1, 1 << 20, 1 << 20, 255))
        for index, (length, capacity, workspace, fill) in enumerate(cases):
            source = (bytes(range(256)) * ((length + 255) // 256))[:length]
            self.paired("buffers-" + str(index), image, source, capacity=capacity,
                        workspace_size=workspace, workspace_fill=fill)
        padded = self.root / "maximum-image.so"
        padded.write_bytes(image.read_bytes().ljust(4 << 20, b"\0"))
        self.paired("maximum-image", padded, b"bounded", capacity=0, workspace_size=0)

    def test_actual_seed_and_linked_HIA_compilers_match_independent_Python(self):
        from tools.qualify_hia_selfhost import SAMPLE
        for image_format, image in (("seed-shared", self.seed), ("linked-selfhost", self.linked_compiler)):
            for index, source in enumerate((SAMPLE.read_bytes(), b"invalid")):
                self.paired("compiler-" + image_format + "-" + str(index), image, source,
                            image_format=image_format, capacity=1 << 20, workspace_size=1 << 20)

    def test_source_mutation_is_observed_and_original_input_remains_immutable(self):
        image = self.shared_image("source-mutation", "mov byte ptr [rdi], 97\nxor eax, eax\nret")
        result, output = self.paired("source-mutation-call", image, b"XYZ")
        self.assertFalse(result["source_unchanged"])
        self.assertEqual(output, b"\xa5" * 32)
        self.assertEqual((self.root / "source-mutation-call.modified-source.bin").read_bytes(), b"aYZ")
        self.assertEqual((self.root / "source-mutation-call.input.bin").read_bytes(), b"XYZ")

    def test_resource_limits_and_dumpability_are_measured_inside_actual_shared_ELF(self):
        resources = ((0, 10), (9, 256 << 20), (3, 8 << 20), (1, 16 << 20), (7, 32), (4, 0))
        body = ["push r12", "push r13", "mov r12, rdx", "mov r13, r8"]
        for index, (resource, _) in enumerate(resources):
            body += ["xor edi, edi", "mov esi, " + str(resource), "xor edx, edx", "mov r10, r13",
                     "mov eax, 302", "syscall", "test rax, rax", "jne limits_done",
                     "mov rax, [r13]", "mov [r12+" + str(index * 16) + "], rax",
                     "mov rax, [r13+8]", "mov [r12+" + str(index * 16 + 8) + "], rax"]
        body += ["mov edi, 3", "mov eax, 157", "syscall", "limits_done:", "pop r13", "pop r12", "ret"]
        image = self.shared_image("limits", "\n".join(body))
        result, output = self.paired("limits-call", image, capacity=96, workspace_size=16)
        self.assertEqual(result["result_u64"], 0)
        self.assertEqual(struct.unpack("<12Q", output), tuple(value for _, value in resources for _ in range(2)))

    def test_custom_shared_preimages_and_prior_writes_survive_real_SIGILL(self):
        for index, body in enumerate(("xor eax, eax\nret", "mov byte ptr [rdx], 99\nxor eax, eax\nret",
                                      "mov byte ptr [rdx], 99\nud2")):
            image = self.shared_image("shared-" + str(index), body)
            for initial in (b"\0", b"Z\0\xff", b"\xff" * 31):
                name = "shared-" + str(index) + "-" + str(len(initial))
                result, output = self.paired(name, image, b"input", capacity=len(initial),
                    output_initial=initial, observe_trap_writes=True)
                self.assertTrue(result["shared_output_observation"]["available"])
                self.assertEqual(output, initial if index == 0 else b"c" + initial[1:])
                if index == 2:
                    self.assertEqual((result["status"], result["returncode"]), ("child_failed", -4))

    def test_malformed_shared_images_and_missing_f0_keep_real_loader_failure(self):
        missing = self.shared_image("missing-entry", "xor eax, eax\nret", entry="g0")
        images = [missing]
        for index, raw in enumerate((b"not an ELF", b"\x7fELF" + bytes(60), missing.read_bytes()[:64])):
            image = self.root / ("malformed-" + str(index) + ".so")
            image.write_bytes(raw)
            images.append(image)
        for index, image in enumerate(images):
            result, output = self.paired("loader-failure-" + str(index), image, capacity=0, workspace_size=0)
            self.assertEqual((result["status"], result["returncode"], output), ("child_failed", 1, b""))
            self.assertEqual((self.root / ("loader-failure-" + str(index) + ".stderr.log")).read_bytes(), b"")

    def test_unexpected_stdout_retains_exact_protocol_failure_bytes(self):
        image = self.shared_image("stdout", """mov rdx, rsi
mov rsi, rdi
mov edi, 1
mov eax, 1
syscall
mov eax, 42
ret""")
        result, output = transport.invoke(self.root, "stdout-call", self.executable, image, b"prefix",
            capacity=1, workspace_size=0, workspace_fill=0, image_format="linked-selfhost")
        self.assertEqual((result["status"], output), ("protocol_failed", b""))
        raw = (self.root / "stdout-call.failure-stdout.raw").read_bytes()
        self.assertTrue(raw.startswith(b"prefixHIAOBR02"))
        self.assertEqual(result["response_bytes"], len(raw))
        self.assertEqual(result["response_sha256"], sha256(raw).hexdigest())

    def test_invalid_frames_and_arguments_fail_before_loading_the_image(self):
        image = self.shared_image("frame-image", "xor eax, eax\nret")
        good = transport.frame(image.read_bytes(), b"", 0, 0, 0)
        bad = [b"", good[:47], b"badMAGIC" + good[8:], good + b"\0", good[:-1]]
        for index in range(5):
            raw = bytearray(good)
            struct.pack_into("<Q", raw, 8 + index * 8, (1 << 64) - 1)
            bad.append(bytes(raw))
        for descriptor in (0, 1, 2, 2147483648, (1 << 64) - 2):
            raw = bytearray(good)
            struct.pack_into("<Q", raw, 48, descriptor)
            bad.append(bytes(raw))
        for raw in bad:
            completed = transport.execute(self.executable.read_bytes(), raw, cwd=self.root)
            self.assertEqual((completed.returncode, completed.stdout, completed.stderr), (2, b"", b""))
        completed = transport.execute(self.executable.read_bytes(), good, cwd=self.root, arguments=("extra",))
        self.assertEqual((completed.returncode, completed.stdout, completed.stderr), (64, b"", b""))

    def test_explicit_qualifier_selection_keeps_the_independent_Python_route(self):
        from tools import qualify_hia_selfhost as q
        image = self.shared_image("selected", "mov eax, 42\nret")
        with patch.object(q, "NATIVE_OBSERVER", None), patch.object(q, "NATIVE_ELF_OBSERVER", self.executable):
            native, actual = q.invoke(self.root, "selected-native", image, b"", image_format="linked-selfhost",
                                       capacity=1, workspace_size=0)
        with patch.object(q, "NATIVE_OBSERVER", None), patch.object(q, "NATIVE_ELF_OBSERVER", None):
            python, expected = q.invoke(self.root, "selected-python", image, b"", image_format="linked-selfhost",
                                         capacity=1, workspace_size=0)
        self.assertEqual((native["core_u32"], actual), (python["core_u32"], expected))
        self.assertEqual(native["transport"], "HIA-emitted-glibc-ELF-observer-v1")
        self.assertEqual(native["runner_sha256"], sha256(self.executable.read_bytes()).hexdigest())
        self.assertEqual(python["runner_sha256"], sha256(q.CHILD.read_bytes()).hexdigest())

    def test_invalid_format_or_flat_compiler_capture_is_refused_before_IO(self):
        before = set(self.root.iterdir())
        with patch.object(transport, "execute", side_effect=AssertionError("unexpected child")) as execute:
            with self.assertRaisesRegex(ValueError, "unknown fixed observer image format"):
                transport.invoke(self.root, "bad-format", self.root / "absent-observer", self.root / "absent-image",
                    b"", capacity=0, workspace_size=0, workspace_fill=0, image_format="other")
            with self.assertRaisesRegex(ValueError, "compiler workspace observation requires the original flat image"):
                transport.invoke(self.root, "bad-capture", self.root / "absent-observer", self.root / "absent-image",
                    b"", capacity=0, workspace_size=0, workspace_fill=0, image_format="linked-selfhost",
                    compiler_observation=object())
        execute.assert_not_called()
        self.assertEqual(set(self.root.iterdir()), before)


class ElfObserverReferenceSourceTests(unittest.TestCase):
    def test_each_call_rechecks_the_complete_packer_source_after_actual_VM_execution(self):
        from hepta import hia_program as program
        original_execute = program.execute_program
        with tempfile.TemporaryDirectory(prefix="hia-elf-packer-change-") as directory:
            packer = Path(directory) / "packer.hepta"
            original = elf_observer.PACKER.read_bytes()
            packer.write_bytes(original)
            changed = False

            def execute_and_change(*args, **kwargs):
                nonlocal changed
                result = original_execute(*args, **kwargs)
                if not changed:
                    packer.write_bytes(original + b"\n")
                    changed = True
                return result

            with patch.object(elf_observer, "PACKER", packer), \
                 patch.object(program, "execute_program", side_effect=execute_and_change):
                with self.assertRaisesRegex(AssertionError, "^independent observer packer source changed$"):
                    elf_observer.independent_reference()
            self.assertTrue(changed)


if __name__ == "__main__":
    unittest.main()
