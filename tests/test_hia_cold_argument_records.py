"""Complete-author and deterministic source controls, with no native claims."""
import ast
import struct
import unittest

from tools import generate_hia_cold_qualification_driver as parent
from tools import generate_hia_cold_argument_record_driver as generated
from tools import hia_cold_argument_record_coalescing as author


class ColdArgumentRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = parent.policy_source()
        cls.after = author.transform(cls.before)

    def test_complete_source_inverse_only_changes_threshold(self):
        self.assertEqual(author.restore(self.after), self.before)
        self.assertEqual(self.after.replace(author.AFTER, author.BEFORE), self.before)
        self.assertEqual(author.pin(self.before.encode()), author.PARENT_SOURCE)
        old, new = author.functions(self.before), author.functions(self.after)
        self.assertEqual(list(old), list(new))
        self.assertEqual([name for name in old if old[name] != new[name]], ["journal"])

    def test_complete_core_verification_and_checked_in_source(self):
        raw, report = generated.rendered()
        self.assertEqual(raw, (generated.ROOT / generated.OUTPUT).read_bytes())
        self.assertEqual(report["retained_functions"], 74)
        self.assertTrue(report["full_core_inverse"])
        self.assertFalse(report["whole_cold_qualified"])
        self.assertEqual(report["native_entries"], 0)

    def test_predecessor_author_and_hia_remain_exact(self):
        self.assertEqual(parent.policy_source(), self.before)
        raw = parent.render_assembly(parent.document(self.before, generated.MODULE)).encode()
        self.assertEqual(raw, (parent.ROOT / "examples/hia_bootstrap/cold_qualification_driver.hepta").read_bytes())

    def test_unrelated_author_mutations_are_refused(self):
        for old, new in (("n > 128", "n > 129"), ("length(w) != 4194304", "length(w) != 4194303"),
                         ("minimum(16384, remaining)", "minimum(16385, remaining)"),
                         ("copyw(w, 700000", "copyw(w, 700001"),
                         ("if phase == 1133:", "if phase == 1134:")):
            with self.subTest(change=old), self.assertRaises(ValueError):
                author.transform(self.before.replace(old, new, 1))

    def test_candidate_mutation_and_reapplication_are_refused(self):
        for candidate in (self.after.replace(author.AFTER, "journal_body_size <= 1025:", 1),
                          self.after.replace("return finish(o, w, 74)", "return finish(o, w, 0)", 1),
                          self.after + "\ndef extra() -> u64:\n    return 0\n"):
            with self.assertRaises(ValueError):
                author.restore(candidate)
        with self.assertRaises(ValueError):
            author.transform(self.after)

    @staticmethod
    def observe(source, arguments, payload=b"", *, failed=False, result_header=None):
        nodes = [n for n in ast.parse(source).body if n.name in ("journal", "result_partition")]
        assert len(nodes) == 2
        w = bytearray(b"\xa5" * 4194304)
        body = b"".join(struct.pack("<Q", value) for value in arguments) + payload
        for at, value in ((144, 9), (152, 73), (1500008, 11), (1500016, 5 if result_header else 7),
                          (1500024, 3), (1500032, len(arguments)), (1500040, len(payload)),
                          (1500064, 5), (1500072, 8), (1500080, 0)):
            struct.pack_into("<Q", w, at, value)
        w[2097152:2097152 + len(body)] = body
        calls, copies, effects = [], [], []
        def load(buffer, offset):
            return struct.unpack_from("<Q", buffer, offset)[0]
        def put(buffer, offset, value):
            struct.pack_into("<Q", buffer, offset, value)
        def copy(buffer, destination, origin, length):
            copies.append((destination, origin, length))
            buffer[destination:destination + length] = buffer[origin:origin + length]
        def archive(s, o, buffer, offset, length, continuation):
            calls.append((offset, length, continuation, bytes(buffer[offset:offset + length])))
            return continuation
        def read(o, buffer, fd, offset, length, file_offset, continuation):
            effects.append(("read", fd, offset, length, file_offset, continuation))
            assert length == len(result_header) == 64
            buffer[offset:offset + length] = result_header
            return continuation
        def archive_file(s, o, buffer, fd, length, continuation):
            effects.append(("archive_file", fd, length, continuation))
            return continuation
        namespace = {"readbuf": bytes, "mutbuf": bytearray, "u64": int, "u32": int,
                     "failed": lambda value: value == 99, "finish": lambda o, w, code: ("finish", code),
                     "word_load": load, "put": put, "copyw": copy, "archive_memory": archive,
                     "reading": read, "archive_file": archive_file, "minimum": min}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), "<complete-journal-source>", "exec"), namespace)
        next_state = namespace["journal"](b"", bytearray(), w, 1000, 99 if failed else 0)
        if next_state == 1001:
            next_state = namespace["journal"](b"", bytearray(), w, 1001, 0)
        if result_header is not None and next_state == 1002:
            next_state = namespace["journal"](b"", bytearray(), w, 1002, 0)
            assert next_state == 1003
            next_state = namespace["journal"](b"", bytearray(), w, 1003, 0)
        return {"calls": calls, "copies": copies, "state": next_state, "effects": effects,
                "record": b"".join(row[3] for row in calls), "workspace": w}

    def test_all_129_admitted_counts_keep_complete_record_and_state(self):
        for count in range(129):
            args = tuple((0x0102030405060708 + i * 0x1111111111111111) & ((1 << 64) - 1)
                         for i in range(count))
            old, new = self.observe(self.before, args), self.observe(self.after, args)
            with self.subTest(argument_count=count):
                self.assertEqual(old["record"], new["record"])
                self.assertEqual(old["state"], new["state"])
                self.assertEqual(new["state"], 1002)
                self.assertEqual(old["workspace"][:62064], new["workspace"][:62064])
                self.assertEqual(old["workspace"][62064 + count * 8:], new["workspace"][62064 + count * 8:])
                if count:
                    self.assertEqual([(a, n, state) for a, n, state, _ in new["calls"]],
                                     [(62000, 64 + count * 8, 1002)])
                    self.assertEqual(new["copies"], [(62064, 2097152, count * 8)])
                else:
                    self.assertEqual(new, old)

    def test_payload_and_outside_admission_keep_old_transitions(self):
        for count, payload in ((0, b"x"), (4, b"x"), (5, b"x"), (128, b"x"),
                               (128, bytes(range(256)) * 4096), (129, b"")):
            with self.subTest(arguments=count, payload=len(payload)):
                self.assertEqual(self.observe(self.before, tuple(range(count)), payload),
                                 self.observe(self.after, tuple(range(count)), payload))

    def test_prior_failure_preserves_rejection_and_no_archive(self):
        for count in (0, 1, 4, 5, 8, 64, 128):
            old = self.observe(self.before, tuple(range(count)), failed=True)
            new = self.observe(self.after, tuple(range(count)), failed=True)
            self.assertEqual(old, new)
            self.assertEqual(new["state"], ("finish", 74))
            self.assertEqual(new["calls"], [])
            self.assertEqual(new["copies"], [])

    def test_result_header_overwrites_scratch_after_complete_record(self):
        header = struct.pack("<8Q", int.from_bytes(b"HIAQRR01", "little"), 9, 0, 0, 0, 0, 0, 0)
        for count in (5, 8, 9, 127, 128):
            old = self.observe(self.before, tuple(range(count)), result_header=header)
            new = self.observe(self.after, tuple(range(count)), result_header=header)
            self.assertEqual(new["record"], old["record"])
            self.assertEqual(new["effects"], old["effects"])
            self.assertEqual(new["state"], old["state"])
            self.assertEqual(new["state"], 1004)
            self.assertEqual(new["workspace"][62064:62128], header)
            self.assertEqual(new["workspace"][1501200:1501272], old["workspace"][1501200:1501272])


if __name__ == "__main__":
    unittest.main()
