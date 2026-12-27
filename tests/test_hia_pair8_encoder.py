"""Opt-in HIA pair producer controls. No generated function is executed."""
from dataclasses import FrozenInstanceError
from hashlib import sha256
import platform
import shutil
import unittest
from unittest.mock import patch

from hepta import hia_pair8 as producer
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program import VerifiedProgram
from hepta.hia_safe_core_leaf_elf import bind_pair8_artifact

SOURCE = """hia-asm.v2 hepta.hia.program.v9 selectcost
exports(calculate)
fn calculate(x:u32,y:u32) -> (u32) effects() entry(start)
block start(*)
  lt:bool = compare.lt(x,y)
  result:u32 = select(lt,x,y)
  ret(result)
end
"""
HOST = platform.system() == "Linux" and platform.machine().lower() in {"amd64", "x86_64"}


class Pair8InputTests(unittest.TestCase):
    def test_request_is_derived_only_from_a_complete_verified_comparison(self):
        for src in (SOURCE.replace("program.v9", "program.v8"), SOURCE.replace("u32", "u64"),
                    SOURCE.replace("select(lt,x,y)", "select(lt,x,x)"),
                    SOURCE.replace("compare.lt(x,y)", "compare.lt(y,x)"),
                    SOURCE.replace("ret(result)", "ret(y)")):
            with self.subTest(source=src), self.assertRaises(producer.Pair8Rejected):
                producer.request_for(assemble_program(src))
        program = assemble_program(SOURCE)
        private = program.as_dict()
        private["exports"] = []
        with self.assertRaises(producer.Pair8Rejected):
            producer.request_for(private)
        with self.assertRaises(ValueError):
            producer.request_for(VerifiedProgram(b"{}"))

    def test_no_reserved_export_can_reach_a_link_command(self):
        with patch.object(producer, "_run_logged") as run:
            for name in ("_init", "_fini", "_DYNAMIC", "_GLOBAL_OFFSET_TABLE_", "__cxa_finalize"):
                with self.subTest(name=name), self.assertRaises(producer.Pair8Rejected):
                    producer.build_pair8(assemble_program(SOURCE.replace("calculate", name)))
            run.assert_not_called()

    def test_reject_untyped_descriptors_and_invalid_budgets(self):
        for request in (bytearray(2), b"", b"\0", bytes(3), bytes((6, 0)), bytes((5, 2))):
            with self.subTest(request=request), self.assertRaises(producer.Pair8Rejected):
                producer._encode(request)
        for budget in (True, 0, -1, 61, float("inf"), float("nan")):
            with self.subTest(budget=budget), self.assertRaises(producer.Pair8Rejected):
                producer.build_pair8(None, timeout_seconds=budget)

    def test_selected_worker_is_not_overridden(self):
        with patch("hepta.hia_compiler_producer.selected_compiler_producer", return_value=object()), \
                self.assertRaisesRegex(producer.Pair8Rejected, "active worker"):
            producer.build_pair8(assemble_program(SOURCE))


@unittest.skipUnless(HOST and shutil.which("ld"), "requires Linux x86-64 with GNU ld")
class Pair8EncoderTests(unittest.TestCase):
    def test_hia_vm_encodes_all_twelve_forms_and_linked_bytes_match(self):
        for i, cc in enumerate((0x44, 0x45, 0x42, 0x46, 0x47, 0x43)):
            relation = ("eq", "ne", "lt", "le", "gt", "ge")[i]
            for direction, (no, yes) in enumerate(((0xf0, 0xc7), (0xf8, 0xc6))):
                with self.subTest(relation=relation, direction=direction):
                    src = SOURCE.replace("compare.lt", "compare." + relation)
                    if direction:
                        src = src.replace("select(lt,x,y)", "select(lt,y,x)")
                    program = assemble_program(src)
                    image = producer.build_pair8(program)
                    self.assertEqual((image.core_sha256, image.input_sha256),
                                     (program.sha256, program.input_sha256))
                    self.assertEqual(image.request, bytes((i, direction)))
                    self.assertEqual(image.encoder_source_sha256, sha256(producer._source()).hexdigest())
                    self.assertEqual(image.export, "calculate")
                    self.assertEqual(image.text_bytes,
                                     bytes((0x89, no, 0x39, 0xf7, 0x0f, cc, yes, 0xc3)))
                    bound = bind_pair8_artifact(image.object_bytes, image.final_bytes, image.export)
                    self.assertEqual(bound["text"], image.text_bytes)
                    with self.assertRaises(FrozenInstanceError):
                        image.export = "other"

    def test_missing_or_modified_encoder_never_falls_back(self):
        program = assemble_program(SOURCE)
        with patch.object(producer, "_run_logged") as run:
            with patch.object(producer, "regular_bytes", side_effect=FileNotFoundError), \
                    self.assertRaisesRegex(producer.Pair8Rejected, "resource unavailable"):
                producer.build_pair8(program)
            with patch.object(producer, "regular_bytes", return_value=b"substitute"), \
                    self.assertRaisesRegex(producer.Pair8Rejected, "encoder source differs"):
                producer.build_pair8(program)
            with patch.object(producer, "assemble_program", return_value=program), \
                    self.assertRaisesRegex(producer.Pair8Rejected, "encoder Core differs"):
                producer.build_pair8(program)
            run.assert_not_called()

    def test_unexpected_import_or_export_is_rejected_before_link(self):
        program = assemble_program(SOURCE)
        body = bytes.fromhex("e800000000c39090")
        for symbol, relocs in (("other", []), ("calculate", [
                {"offset": 1, "symbol": "abort", "type": 4, "addend": -4}])):
            bad = write_elf_object(body, [{"name": symbol, "size": 8, "offset": 0, "global": True}], relocs)
            with self.subTest(symbol=symbol), patch.object(producer, "write_elf_object", return_value=bad), \
                    patch.object(producer, "_run_logged") as run:
                with self.assertRaises(ValueError):
                    producer.build_pair8(program)
                run.assert_not_called()

    def test_deadline_and_changed_linker_are_refused(self):
        program = assemble_program(SOURCE)
        with self.assertRaisesRegex(producer.Pair8Rejected, "budget"):
            producer.build_pair8(program, timeout_seconds=0.001)
        with patch.object(producer, "digest_executable", side_effect=["a" * 64, "b" * 64]), \
                self.assertRaisesRegex(producer.Pair8Rejected, "linker changed"):
            producer.build_pair8(program)
