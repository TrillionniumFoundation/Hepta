"""VM, framing and pre-link controls for the HIA ELF writer. No native execution."""
from pathlib import Path
import struct
from subprocess import CompletedProcess
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cold_elf as e
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program_runtime import _Machine, _Owner, _View


class WriterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = e.WRITER_SOURCE.read_bytes()
        e.n._pin(cls.source, e.SOURCE_SHA, 14129, "writer source")
        cls.program = e.n.assemble_program(cls.source)
        model = (e.n.ROOT / e.n.MODEL).read_bytes()
        e.require(e.digest(model) == e.n.PINS[e.n.MODEL], "model changed")
        cls.table = e.n.literals(model)
        symbols = [{"name": "calculate", "offset": 0, "size": 8, "global": True}]
        cls.objects = {body: write_elf_object(body, symbols, []) for body in cls.table.values()}

    def vm(self, code, capacity):
        machine = _Machine(self.program, 480, 0, None, 3)
        initial = bytes([0xa5]) * capacity
        source = _Owner(-1, bytearray(code))
        out = _Owner(-2, bytearray(initial))
        scratch = _Owner(-3, bytearray(b"\x5a" * 8))
        result = machine.invoke(machine.functions["f0"],
                                [_View(source, False), _View(out, True), _View(scratch, True)])
        self.assertEqual(source.data, code)
        self.assertEqual(scratch.data, b"\x5a" * 8)
        self.assertFalse(machine.owners or machine.chains or machine.allocation_attempts)
        self.assertEqual(machine.loans_started, machine.loans_ended)
        if code not in self.objects:
            self.assertEqual(result, [0xffffffff])
            self.assertEqual(out.data, initial)
        elif capacity < e.OBJECT_SIZE:
            self.assertEqual(result, [0xfffffffe])
            self.assertEqual(out.data, initial)
        else:
            self.assertEqual(result, [e.OBJECT_SIZE])
            self.assertEqual(out.data, self.objects[code] + initial[e.OBJECT_SIZE:])
            self.assertEqual(machine.steps, 464)
        return bytes(out.data)

    def test_exact_object_and_tail(self):
        self.assertEqual(self.program.sha256, e.CORE_SHA)
        for code in self.table.values():
            raw = self.vm(code, 664)
            self.vm(code, 721)
            self.assertEqual(raw[64:72], code)
            self.assertEqual(struct.unpack_from("<HHIQQQIHHHHHH", raw, 16),
                             (1, 62, 1, 0, 0, 216, 0, 64, 0, 0, 64, 7, 5))
            self.assertEqual(struct.unpack_from("<IBBHQQ", raw, 120), (1, 18, 0, 1, 0, 8))
            self.assertEqual(raw[144:155], b"\0calculate\0")
            self.assertEqual(raw[155:215],
                             b"\0.text\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0")
            headers = list(struct.iter_unpack("<IIQQQQIIQQ", raw[216:]))
            self.assertEqual(headers, [
                (0,) * 10,
                (1, 1, 6, 0, 64, 8, 0, 0, 16, 0),
                (7, 4, 0, 0, 72, 0, 3, 1, 8, 24),
                (18, 2, 0, 0, 72, 72, 4, 2, 8, 24),
                (26, 3, 0, 0, 144, 11, 0, 0, 1, 0),
                (34, 3, 0, 0, 155, 60, 0, 0, 1, 0),
                (44, 1, 0, 0, 215, 0, 0, 0, 1, 0),
            ])

    def test_short_output_is_untouched(self):
        for size in range(664):
            self.vm(self.table[0, 0], size)
        for code in self.table.values():
            self.vm(code, 663)

    def test_invalid_input_precedes_capacity(self):
        for code in e._controls(self.table):
            self.vm(code, 0)
            self.vm(code, 664)

    def test_each_bit_against_the_twelve_literals(self):
        transitions = 0
        for text in self.table.values():
            for bit in range(64):
                data = bytearray(text)
                data[bit // 8] ^= 1 << (bit % 8)
                candidate = bytes(data)
                transitions += int(candidate in self.objects)
                self.vm(candidate, 664)
        self.assertEqual(transitions, 28)

    def test_writer_pin_and_compiler_controls(self):
        with patch.object(e.n, "execute") as execute:
            with self.assertRaisesRegex(ValueError, "writer ELF"):
                e._emit(None, bytes(e.WRITER_SIZE), self.table[0, 0], self.table)
            with self.assertRaisesRegex(ValueError, "B3"):
                e._build(None, bytes(628108), b"", self.source, 0)
            execute.assert_not_called()
        header = b"HIAOBR02" + struct.pack("<QQ", e.WRITER_SIZE, 0)
        raw = header + self.source + bytes(e.WRITER_SIZE) + b"\xa5" * (e.n.LIMIT - e.WRITER_SIZE) + bytes(e.n.LIMIT)
        for offset, message in ((0, "observation"), (24, "observation"), (8, "extent"),
                                (24 + len(self.source) + e.WRITER_SIZE, "extent"),
                                (24 + len(self.source), "writer ELF")):
            data = bytearray(raw)
            data[offset] ^= 1
            with self.assertRaisesRegex(ValueError, message):
                e._image(CompletedProcess([], 0, bytes(data), b""), self.source)

    def test_mismatched_result_and_unsolicited_requests(self):
        text = self.table[0, 0]
        obj = self.objects[text]
        with patch.object(e.n, "_pin"), patch.object(e.n, "execute") as execute:
            for code, status, stdout, stderr in (
                    (text, 0, obj[:-1], b""), (text, 0, obj, b"bad"),
                    (text, 0, self.objects[self.table[0, 1]], b""),
                    (text, 2, b"", b""), (b"", 2, obj, b""), (b"", 0, b"", b"")):
                execute.return_value = CompletedProcess([], status, stdout, stderr)
                with self.assertRaises(ValueError):
                    e._emit(None, None, code, self.table)
            execute.reset_mock()
            for code in (b"unlisted", bytearray(text), b"anything else"):
                with self.assertRaises(ValueError):
                    e._emit(None, None, code, self.table)
            execute.assert_not_called()

    def test_changed_object_stops_before_link(self):
        source = (e.n.ROOT / e.n.BASE).read_bytes()
        core = e.n.assemble_program(source)
        text = self.table[2, 0]
        obj = self.objects[text]
        previous = {"body": text.hex(), "subject": {"entry_symbol": "calculate",
                    "object_sha256": e.digest(obj), "core_sha256": core.sha256}}
        with patch.object(e, "_link_object") as link:
            for pos in (0, 40, 64, 120, 145, 166, 216, 288, 663):
                changed = bytearray(obj)
                changed[pos] ^= 1
                with self.assertRaisesRegex(ValueError, "unexpected object"):
                    e._prove(None, core, text, bytes(changed), previous, None)
            link.assert_not_called()


if __name__ == "__main__":
    unittest.main()
