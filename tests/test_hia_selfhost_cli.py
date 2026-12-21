"""Independent references and structural refusals for the native filter entry."""
from __future__ import annotations

import ast
from pathlib import Path
import platform
import struct
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from tools.qualify_hia_selfhost_cli import (CAPACITY, independent_reference,
    execute, inspect_executable, limit_source, output_capacity_source, padded_source)


def executable_entry_fixture():
    """Run the actual authoring functions in Core, then append a GET-only oracle.

    This is a finite native entry regression, not a self-hosting qualification.
    The privileged byte views only observe the existing Core emitter ABI.
    """
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    from tools.generate_hia_selfhost import AUTHORING_SCHEMA, Builder, source_program

    all_nodes = {node.name: node for node in ast.parse(source_program()).body
                 if isinstance(node, ast.FunctionDef)}
    needed = {"cli_begin", "cli_finish", "emit_bytes"}
    pending = list(needed)
    while pending:
        for node in ast.walk(all_nodes[pending.pop()]):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in all_nodes and node.func.id not in needed):
                needed.add(node.func.id)
                pending.append(node.func.id)
    nodes = [all_nodes[name] for name in sorted(needed)]
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args],
                             node.returns.id) for node in nodes}
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures)
        builder.statements(node.body)
        functions.append(dict(name=names[node.name],
            params=[builder.param(value) for value in builder.params],
            returns=[builder.returns], effects=["read", "write", "trap"],
            entry="b0", blocks=builder.blocks))
    program = assemble_program(render_assembly(dict(schema=AUTHORING_SCHEMA,
        module="executable_entry_oracle", functions=functions)))
    checked = {fn["name"]: fn for fn in program.as_dict()["functions"]}
    machine = _Machine(program, 1_000_000, 16 << 20, None, 256)
    output = _Owner(-1, bytearray(1024))
    workspace = _Owner(-2, bytearray(1024))
    views = [_View(output, True), _View(workspace, True)]

    # Linux x86-64 prctl(PR_GET_DUMPABLE, 0, 0, 0, 0); ret. This body
    # never clears dumpability. Its result is the CLI's output byte count.
    oracle = bytes.fromhex("b8 9d 00 00 00 bf 03 00 00 00 31 f6 31 d2"
                           " 45 31 d2 45 31 c0 0f 05 c3")
    exports_sentinel = bytes(range(16))
    workspace.data[640:656] = exports_sentinel
    sizes = []
    for phase in (1, 2):
        workspace.data[48:64] = phase.to_bytes(8, "little") + bytes(8)
        assert machine.invoke(checked[names["cli_begin"]], views) == [0]
        body_offset = int.from_bytes(workspace.data[448:456], "little")
        for start in range(0, len(oracle), 8):
            chunk = oracle[start:start + 8]
            assert machine.invoke(checked[names["emit_bytes"]],
                views + [int.from_bytes(chunk, "little"), len(chunk)]) == [0]
        assert machine.invoke(checked[names["cli_finish"]], views) == [0]
        sizes.append(int.from_bytes(workspace.data[56:64], "little"))
        assert workspace.data[640:656] == exports_sentinel
    assert sizes[0] == sizes[1]
    image = bytes(output.data[:sizes[1]])
    assert image[body_offset:] == oracle
    inspect_executable(image)
    return image, body_offset


class SelfhostExecutableSourceTests(unittest.TestCase):
    def test_vm_echo_observations_close_resources_before_seed(self):
        report = independent_reference()
        self.assertTrue(report["before_B0"])
        self.assertFalse(report["whole_stack_rewrite_complete"])
        self.assertFalse(report["all_input_correctness_proved"])
        self.assertEqual([row["result"]["values"] for row in report["echo"]],
            [[1, 0], [1, 73], [1, 255]])

    def test_exact_source_capacity_is_same_ordinary_core_not_blank_line_failure(self):
        source = limit_source(); padded = padded_source(source)
        self.assertEqual(len(padded), CAPACITY)
        self.assertEqual(assemble_program(padded).sha256, assemble_program(source).sha256)
        self.assertLessEqual(max(map(len, padded.splitlines())), 16384)
        self.assertEqual(len(padded.splitlines()), len(source.splitlines()))

    def test_output_capacity_control_is_real_acyclic_core_inside_old_caps(self):
        source = output_capacity_source()
        program = assemble_program(source).as_dict()
        self.assertLess(len(source), CAPACITY)
        self.assertEqual(len(program["functions"]), 121)
        self.assertLessEqual(sum(len(block["ops"]) for fn in program["functions"]
            for block in fn["blocks"]), 8192)

    def test_elf_inspection_rejects_loader_writable_code_stack_and_size_mutations(self):
        raw = (b"\x7fELF\x02\x01\x01" + bytes(9)
            + struct.pack("<HHIQQQIHHHHHH", 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
            + struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, 178, 178, 4096)
            + struct.pack("<IIQQQQQQ", 0x6474e551, 6, 0, 0, 0, 0, 0, 16) + b"\x0f\x0b")
        self.assertIsNone(inspect_executable(raw)["interpreter"])
        for offset in (0, 4, 5, 6, 7, 16, 18, 20, 24, 32, 40, 48, 52, 54,
                56, 58, 60, 62, 64, 68, 72, 80, 88, 96, 104, 112, 120, 124,
                128, 136, 144, 152, 160, 168):
            changed = bytearray(raw); changed[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                inspect_executable(changed)
        header_only = bytearray(raw[:176])
        struct.pack_into("<QQ", header_only, 96, 176, 176)
        for changed in (raw[:175], raw[:-1], raw + b"\0", header_only):
            with self.assertRaises(ValueError):
                inspect_executable(changed)


@unittest.skipUnless(platform.system() == "Linux"
    and platform.machine().lower() in ("x86_64", "amd64"),
    "Linux x86-64 kernel ELF execution required")
class SelfhostExecutableDumpabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image, cls.body_offset = executable_entry_fixture()

    def run_image(self, image, expected_code):
        with tempfile.TemporaryDirectory(prefix="hia-cli-dumpability-") as name:
            root = Path(name)
            executable = root / "entry.elf"
            executable.write_bytes(image)
            executable.chmod(0o700)
            receipt, output = execute(root, "run", executable, b"", empty_path=True)
            self.assertEqual(receipt["returncode"], expected_code, receipt)
            self.assertEqual(receipt["status"], "OWNED_PROCESS_COMPLETED"
                if expected_code == 0 else "QUALIFICATION_FAILED", receipt)
            self.assertTrue(receipt["cleanup"]["complete"], receipt)
            self.assertFalse(receipt["timed_out"], receipt)
            self.assertEqual(receipt["stderr_hex"], "", receipt)
            self.assertEqual(output, b"")

    def test_generated_entry_clears_dumpability_after_actual_kernel_exec(self):
        self.run_image(self.image, 0)

    def test_keyword_delivery_uses_the_same_actual_executable_entry(self):
        from tools.hia_selfhost_keyword_delivery import executable_template
        template, holes = executable_template()
        self.assertEqual(set(holes), {"bundle"})
        self.assertEqual(len(template), self.body_offset)
        prefix = bytearray(template)
        struct.pack_into("<QQ", prefix, 96, len(self.image), len(self.image))
        struct.pack_into("<i", prefix, holes["bundle"],
                         self.body_offset - holes["bundle"] - 4)
        self.assertEqual(bytes(prefix), self.image[:self.body_offset])

    def test_set_and_get_failures_take_existing_os_error_exit(self):
        for option in (4, 3):
            with self.subTest(option=option):
                prefix = bytes.fromhex("b8 9d 00 00 00 bf")
                instruction = prefix + option.to_bytes(4, "little")
                entry = self.image[:self.body_offset]
                self.assertEqual(entry.count(instruction), 1)
                at = entry.index(instruction) + len(prefix)
                changed = bytearray(self.image)
                changed[at:at + 4] = (0x7fffffff).to_bytes(4, "little")
                self.run_image(bytes(changed), 4)


if __name__ == "__main__":
    unittest.main()
