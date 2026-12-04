"""Data-only source controls for the sealed archive forward-read window.

The exact old and current state machines are evaluated over bounded Python
buffers and scripted read responses. No generated image, compiler, producer,
VM, native syscall capsule or artifact is executed by these controls.
"""
import ast
import base64
import gzip
import hashlib
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]
OLD_ARCHIVE_GIT = "991a617a949744a648a3f1def9033f0aaf2f55ea"
COMMON_GIT = "a5ebb4e05b9f32cbfc50b879a3bfb2afa37f25a2"
RELEASE_GIT = "022855709d5ac3e1a2ffe6f7644f346ba0c1d65b"
BACKREF_GIT = "761ff13fb2517dc0598c4a43c9a81ba6780b91d2"
OLD_ARCHIVE_GZIP = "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"
U64 = (1 << 64) - 1
WINDOW = 3866624
WINDOW_SIZE = 65536
CODED = 800000
DECODED = 940000
WORKSPACE = 4194304


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def literal(raw, name):
    tree = ast.parse(raw)
    nodes = [n.value for n in tree.body if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    if len(nodes) != 1:
        raise AssertionError("missing unique source literal: " + name)
    value = ast.literal_eval(nodes[0])
    for node in tree.body:
        if isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and node.target.id == name:
            if not isinstance(node.op, ast.Add):
                raise AssertionError("unexpected source-literal update")
            value += ast.literal_eval(node.value)
    return value


def old_archive():
    raw = gzip.decompress(base64.b64decode(OLD_ARCHIVE_GZIP))
    if git_blob(raw) != OLD_ARCHIVE_GIT:
        raise AssertionError("complete original archive fixture differs")
    return raw


def source_with_magic(raw):
    source = literal(raw, "SOURCE")
    for key, value in (("REQUEST", b"HIAQARQ1"), ("DRIVER_OK", b"HIAQOK01"),
                       ("JOURNAL", b"HIAQJL01"), ("ARCHIVE", b"HIAQAR01"),
                       ("SUCCESS", b"HIAQAS01"), ("BACKREF", b"HIAQAZ03"),
                       ("AZ01", b"HIAQAZ01"), ("AZ02", b"HIAQAZ02")):
        source = source.replace("@" + key + "@", str(int.from_bytes(value, "little")))
    return source


def source_scope(raw):
    common = (ROOT / "tools/generate_hia_cold_master_common.py").read_bytes()
    release = (ROOT / "tools/generate_hia_release_owner.py").read_bytes()
    backrefs = (ROOT / "tools/hia_cold_journal_backrefs.py").read_bytes()
    if (git_blob(common), git_blob(release), git_blob(backrefs)) != (COMMON_GIT, RELEASE_GIT, BACKREF_GIT):
        raise AssertionError("complete original decoder/transfer source boundary differs")
    helpers_node = next(n for n in ast.parse(common).body if isinstance(n, ast.FunctionDef) and n.name == "helpers")
    author_scope = {"ast": ast, "RELEASE_HELPERS": literal(release, "POLICY"),
                    "HELPER_NAMES": literal(common, "HELPER_NAMES")}
    exec(compile(ast.Module(body=[helpers_node], type_ignores=[]), "exact-source-text-selection", "exec"), author_scope)
    helper_source = author_scope["helpers"]()

    def checked(at, count, size):
        if not (0 <= at <= size and 0 <= count <= size - at):
            raise AssertionError(("out-of-range model access", at, count, size))

    def byte(buffer, at):
        checked(at, 1, len(buffer))
        return buffer[at]

    def store(buffer, at, value):
        checked(at, 1, len(buffer))
        buffer[at] = value & 255
        return 0

    def word_load(buffer, at):
        checked(at, 8, len(buffer))
        return int.from_bytes(buffer[at:at + 8], "little")

    def fill_range(buffer, at, size, value):
        checked(at, size, len(buffer))
        buffer[at:at + size] = bytes([value & 255]) * size
        return 0

    scope = {"readbuf": bytes, "mutbuf": bytearray, "u64": int, "u32": int,
             "length": len, "byte": byte, "store": store, "word_load": word_load,
             "fill_range": fill_range, "zero_range": lambda w, at, size: fill_range(w, at, size, 0),
             "choose": lambda condition, yes, no: yes if condition else no}
    complete = source_with_magic(raw) + "\n" + literal(common, "DECODER") + "\n" + literal(backrefs, "HELPERS") + "\n" + helper_source
    # The source scalar operations are u64. In particular FNV multiplication
    # wraps before its result is compared with the stored table word.
    class NativeWords(ast.NodeTransformer):
        def visit_BinOp(self, node):
            node = self.generic_visit(node)
            if isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.LShift)):
                return ast.copy_location(ast.BinOp(left=node, op=ast.BitAnd(),
                                                  right=ast.Constant(U64)), node)
            return node
    tree = ast.fix_missing_locations(NativeWords().visit(ast.parse(complete)))
    exec(compile(tree, "exact-archive-data-state-machine", "exec"), scope)
    return scope


def header(index, result_size=0, *, failure=0):
    return b"HIAQJL01" + struct.pack("<7Q", index, 2, 1, 0, 0, result_size, failure)


def raw_chunk(data):
    if not 0 < len(data) <= 65504:
        raise AssertionError("test chunk outside original size domain")
    return b"HIAQAZ01" + struct.pack("<3Q", len(data), len(data), 0) + data


def stream(records, chunk_size=65504):
    raw = b"".join(records)
    return b"".join(raw_chunk(raw[i:i + chunk_size]) for i in range(0, len(raw), chunk_size))


class Machine:
    """Runs only source functions over data; pread/clock/exit are scripted events."""
    def __init__(self, journal, nodes, *, old=False, read_script=(), read_limit=None,
                 fail_clock=None, reported_size=None, source_override=None):
        source = old_archive() if old else (ROOT / "tools/generate_hia_cold_master_archive.py").read_bytes()
        self.scope = source_scope(source if source_override is None else source_override)
        self.w = bytearray(WORKSPACE)
        self.o = bytearray(128)
        self.s = bytearray(128)
        self.raw = journal
        self.script = list(read_script)
        self.read_limit = read_limit
        self.fail_clock = fail_clock
        self.reads = []
        self.clocks = 0
        self.exit_code = None
        self.completed = False
        self.publications = []
        self.deadline = 180_000_000_000
        self.put(self.s, 16, self.deadline)
        self.put(self.s, 24, 7)
        self.put(self.s, 64, nodes)
        self.put(self.w, 2008, 55)
        self.put(self.w, 10024, len(journal) if reported_size is None else reported_size)
        self.w[4096:4128] = self.w[10032:10064] = hashlib.sha256(journal).digest()
        self.w[WINDOW:WINDOW + WINDOW_SIZE] = b"\xa5" * WINDOW_SIZE

    @staticmethod
    def put(buffer, at, value):
        struct.pack_into("<Q", buffer, at, value & U64)

    def get(self, at):
        return struct.unpack_from("<Q", self.w, at)[0]

    def start(self):
        # Exactly the original post-seal, post-SHA-match admission transition.
        action = self.scope["admission"](self.s, self.o, self.w, 24, 0)
        return self.drive(action)

    def drive(self, action, limit=200000, stop_phase=None):
        for _ in range(limit):
            if action == 4:
                if self.get(0) == stop_phase:
                    return self
                action = self.scope["advance"](self.s, self.o, self.w)
                continue
            if action != 1:
                raise AssertionError(("unexpected external action", action, self.get(0)))
            syscall, a, b, c, d, e, f, mask = struct.unpack_from("<8Q", self.o)
            if syscall == 60:
                self.exit_code = a
                return self
            if syscall == 257 and self.get(0) == 300:
                self.completed = True
                return self
            if syscall == 228:
                self.clocks += 1
                now = self.deadline if self.fail_clock == self.clocks else 1_000_000_000
                self.put(self.w, 1400, now // 1_000_000_000)
                self.put(self.w, 1408, now % 1_000_000_000)
                self.put(self.w, 8, 0)
            elif syscall == 17:
                if a != 55 or c == 0 or b + c > len(self.w):
                    raise AssertionError(("unexpected physical read", a, b, c, d))
                response = self.script.pop(0) if self.script else None
                if response == "EINTR":
                    returned = U64 - 3
                    data = b""
                elif response == "EOF":
                    returned = 0
                    data = b""
                elif response == "OVERSIZE":
                    returned = c + 1
                    data = b""
                else:
                    amount = c if response is None else min(c, response)
                    if self.read_limit is not None:
                        amount = min(amount, self.read_limit)
                    data = self.raw[d:d + amount]
                    returned = len(data)
                    self.w[b:b + len(data)] = data
                self.reads.append({"target": b, "count": c, "offset": d, "returned": returned,
                                   "valid_before_return": self.get(2296)})
                self.put(self.w, 8, returned)
            else:
                raise AssertionError(("unhandled scripted syscall", syscall))
            action = self.scope["advance"](self.s, self.o, self.w)
        raise AssertionError("state machine exceeded its diagnostic step bound")


class ArchiveForwardReadTests(unittest.TestCase):
    def compare(self, encoded, nodes, **kwargs):
        old = Machine(encoded, nodes, old=True, **kwargs).start()
        new = Machine(encoded, nodes, **kwargs).start()
        self.assertEqual((old.completed, old.exit_code, old.clocks),
                         (new.completed, new.exit_code, new.clocks))
        for at in (2032, 2040, 2048, 2056):
            self.assertEqual(old.get(at), new.get(at), at)
        return old, new

    def test_exact_original_fixture_and_unchanged_helpers(self):
        self.assertEqual(git_blob(old_archive()), OLD_ARCHIVE_GIT)
        source_scope(old_archive())

    def test_empty_or_partial_journal_stays_refused(self):
        for raw in (b"", b"HIAQAZ01", b"HIAQAZ01" + bytes(24)):
            with self.subTest(bytes=len(raw)):
                old, new = self.compare(raw, 1)
                self.assertEqual(new.exit_code, 74)

    def test_one_small_chunk_uses_one_forward_physical_read(self):
        old, new = self.compare(stream([header(0)]), 1)
        self.assertTrue(new.completed)
        self.assertEqual(len(old.reads), 2)
        self.assertEqual(len(new.reads), 1)
        self.assertEqual(new.get(2296), 0)

    def test_many_small_chunks_preserve_every_node_and_deadline(self):
        encoded = stream([header(i) for i in range(1000)], 64)
        old, new = self.compare(encoded, 1000)
        self.assertTrue(new.completed)
        self.assertEqual(new.clocks, 1000)
        self.assertEqual(len(old.reads), 2000)
        self.assertEqual(len(new.reads), (len(encoded) + 65535) // 65536)

    def test_header_straddles_forward_window_boundary(self):
        # These incompatible chunk strides split both encoded headers and
        # logical record headers across the same 65536-byte physical window.
        records = [header(i) for i in range(1200)]
        for size in (33, 47, 64, 97):
            with self.subTest(chunk_size=size):
                old, new = self.compare(stream(records, size), len(records))
                self.assertTrue(new.completed)
                self.assertLess(len(new.reads), len(old.reads))

    def test_maximum_payload_crosses_two_window_fills(self):
        raw = header(0, 200000) + bytes((i * 17) & 255 for i in range(200000))
        old, new = self.compare(b"".join(raw_chunk(raw[i:i + 65504]) for i in range(0, len(raw), 65504)), 1)
        self.assertTrue(new.completed)
        self.assertTrue(all(r["count"] <= 65536 for r in new.reads))
        self.assertEqual(new.get(2032), len(new.raw))

    def test_short_reads_and_eintr_use_original_transfer_loop(self):
        encoded = stream([header(i) for i in range(80)], 64)
        old, new = self.compare(encoded, 80, read_script=(7, "EINTR", 11), read_limit=97)
        self.assertTrue(new.completed)
        self.assertTrue(any(r["returned"] == U64 - 3 for r in new.reads))
        self.assertTrue(all(r["valid_before_return"] == 0 for r in new.reads))

    def test_partial_fill_eof_never_publishes_valid_window(self):
        new = Machine(stream([header(i) for i in range(80)], 64), 80,
                      read_script=(7, "EOF")).start()
        self.assertEqual(new.exit_code, 74)
        self.assertEqual(new.get(2296), 0)
        self.assertEqual(new.get(2040), 0)

    def test_oversized_read_result_stays_refused(self):
        new = Machine(stream([header(0)]), 1, read_script=("OVERSIZE",)).start()
        self.assertEqual(new.exit_code, 74)
        self.assertEqual(new.get(2296), 0)

    def test_reported_file_extent_does_not_authorize_premature_eof(self):
        encoded = stream([header(0)])
        new = Machine(encoded, 1, reported_size=len(encoded) + 64).start()
        self.assertEqual(new.exit_code, 74)
        self.assertEqual(new.get(2296), 0)

    def test_each_original_chunk_deadline_remains_in_force(self):
        encoded = stream([header(i) for i in range(100)], 64)
        old, new = self.compare(encoded, 100, fail_clock=3)
        self.assertEqual(new.exit_code, 124)
        self.assertEqual(new.get(2040), 2)
        self.assertEqual(new.clocks, 3)

    def test_back_reference_keeps_both_original_physical_reads(self):
        first = raw_chunk(header(0, 128))
        payload = raw_chunk(b"x" * 64)
        reference = b"HIAQAZ03" + struct.pack("<4Q", 64, 8, 3, len(first))
        encoded = first + payload + reference
        old, new = self.compare(encoded, 1)
        self.assertTrue(new.completed)
        original_backrefs = [r for r in old.reads if r["offset"] in (len(first), len(first) + 32)][-2:]
        retained_backrefs = [r for r in new.reads if r["target"] in (800000, 800032)]
        self.assertEqual([(r["target"], r["count"], r["offset"]) for r in retained_backrefs],
                         [(r["target"], r["count"], r["offset"]) for r in original_backrefs])

    def test_invalid_back_reference_never_uses_forward_window_as_witness(self):
        first = raw_chunk(header(0, 64))
        for prior in (len(first), U64, 1):
            with self.subTest(prior=prior):
                encoded = first + b"HIAQAZ03" + struct.pack("<4Q", 64, 8, 3, prior)
                old, new = self.compare(encoded, 1)
                self.assertEqual(new.exit_code, 74)

    def test_node_failure_and_wrong_sequence_are_still_rejected(self):
        for raw in (header(0, failure=74), header(1)):
            with self.subTest(record=raw.hex()):
                old, new = self.compare(raw_chunk(raw), 1)
                self.assertEqual(new.exit_code, 74)

    def test_forward_range_guard_preserves_coded_buffer_and_eof_bounds(self):
        m = Machine(stream([header(0)]), 1)
        for target, size, at in ((799999, 1, 0), (865536, 1, 0), (800000, 32, U64),
                                 (800000, 1, len(m.raw)), (800000, 65537, 0)):
            with self.subTest(target=target, size=size, at=at):
                action = m.scope["forward_read"](m.s, m.o, m.w, target, size, at, 502)
                self.assertEqual(action, 1)
                self.assertEqual(struct.unpack_from("<2Q", m.o), (60, 74))

    def test_full_hash_gate_precedes_window_initialization(self):
        m = Machine(stream([header(0)]), 1)
        m.put(m.w, 2296, 12345)
        m.w[4096] ^= 1
        m.start()
        self.assertEqual(m.exit_code, 74)
        self.assertEqual(m.get(2296), 12345)
        self.assertEqual(m.reads, [])

    def test_outside_window_refills_from_physical_source(self):
        encoded = stream([header(i) for i in range(2200)], 64)
        m = Machine(encoded, 2200)
        for position, count, expected_read_offset in ((65520, 32, 65520),
                                                      (131050, 50, 131056),
                                                      (8, 60, 8)):
            with self.subTest(position=position, count=count):
                before = len(m.reads)
                action = m.scope["forward_read"](m.s, m.o, m.w, 800000, count, position, 600)
                m.drive(action, stop_phase=600)
                self.assertEqual(m.w[800000:800000 + count], encoded[position:position + count])
                self.assertGreater(len(m.reads), before)
                self.assertEqual(m.reads[before]["offset"], expected_read_offset)

    def test_zero_sized_forward_range_performs_no_read(self):
        m = Machine(stream([header(0)]), 1)
        action = m.scope["forward_read"](m.s, m.o, m.w, 800000, 0, len(m.raw), 600)
        m.drive(action, stop_phase=600)
        self.assertEqual(m.reads, [])

    def test_scan_window_and_coded_destinations_stay_disjoint(self):
        encoded = stream([header(i) for i in range(1300)], 47)
        m = Machine(encoded, 1300)
        sentinel = b"\x83\x41\x23\xe7\x19\xa2\xc6\x5d"
        m.w[WINDOW + WINDOW_SIZE:WINDOW + WINDOW_SIZE + 8] = sentinel
        m.w[-8:] = sentinel
        m.start()
        self.assertTrue(m.completed)
        self.assertEqual(m.w[WINDOW + WINDOW_SIZE:WINDOW + WINDOW_SIZE + 8], sentinel)
        self.assertEqual(m.w[-8:], sentinel)
        self.assertTrue(all(WINDOW <= r["target"] and r["target"] + r["count"] <= WINDOW + WINDOW_SIZE
                            for r in m.reads))

    def test_only_admission_and_scan_functions_change(self):
        old = {n.name: n for n in ast.parse(source_with_magic(old_archive())).body}
        new_raw = (ROOT / "tools/generate_hia_cold_master_archive.py").read_bytes()
        new = {n.name: n for n in ast.parse(source_with_magic(new_raw)).body}
        self.assertEqual(set(new) - set(old), {"forward_read"})
        self.assertEqual(set(old) - set(new), set())
        for name in set(old) - {"admission", "journal_scan"}:
            self.assertEqual(ast.dump(old[name]), ast.dump(new[name]), name)
        for phase in (500, 502, 503, 505, 506, 507):
            before = next(n for n in ast.walk(old["journal_scan"]) if isinstance(n, ast.If)
                          and ast.unparse(n.test) == "p == " + str(phase))
            after = next(n for n in ast.walk(new["journal_scan"]) if isinstance(n, ast.If)
                         and ast.unparse(n.test) == "p == " + str(phase))
            old_tests = [ast.dump(n.test) for n in ast.walk(before) if isinstance(n, ast.If)]
            new_tests = [ast.dump(n.test) for n in ast.walk(after) if isinstance(n, ast.If)]
            self.assertEqual(old_tests, new_tests, phase)
            if phase in (503, 505, 506, 507):
                self.assertEqual(ast.dump(before), ast.dump(after), phase)


if __name__ == "__main__":
    unittest.main()
