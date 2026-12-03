"""Construction capability source and physical receipt controls.

These independent receipt fixtures grant no native qualification. The actual
ELF/cross-filesystem/race controls live in qualify_hia_cold_construction_scratch.
"""
import ast
from hashlib import sha256
import os
from pathlib import Path
import stat
import struct
import tempfile
import unittest

from tools import generate_hia_cold_build_entry as author
from tools import hia_construction_scratch_receipt as reader
from tools.build_hia_native_distribution import _read_bound_file

ROOT = Path(__file__).resolve().parents[1]
Q = lambda *values: struct.pack("<" + "Q" * len(values), *values)


def fixture_stat(path):
    info = path.stat(follow_symlinks=False)
    raw = bytearray(144)
    struct.pack_into("<3Q3I", raw, 0, info.st_dev, info.st_ino, info.st_nlink,
                     info.st_mode, info.st_uid, info.st_gid)
    struct.pack_into("<4Q", raw, 40, info.st_rdev, info.st_size, info.st_blksize, info.st_blocks)
    struct.pack_into("<6Q", raw, 72, info.st_atime_ns // 10**9, info.st_atime_ns % 10**9,
                     info.st_mtime_ns // 10**9, info.st_mtime_ns % 10**9,
                     info.st_ctime_ns // 10**9, info.st_ctime_ns % 10**9)
    return bytes(raw)


class ConstructionScratchSourceTests(unittest.TestCase):
    def test_retained_policy_and_packer_are_exact_predecessors(self):
        self.assertEqual(sha256(author.source(construction_scratch=False).encode()).hexdigest(),
                         "2cb0b6e85c2daddbae930e3f45bff791ee05f400777d11b9dbc4b50c560b7515")
        from hepta.hia_agent_assembly import render_assembly
        prior = render_assembly(author.packer_document(author.packer(construction_scratch=False),
                                                       "cold_build_entry_packer")).encode()
        self.assertEqual(sha256(prior).hexdigest(),
                         "13fbecda8df44d6baa0524e7cf200ad9d3da9c481f48cbc86c6e26834d428326")

    def test_primary_dispatch_and_secondary_phase_domain_are_closed(self):
        primary, secondary = (ast.parse(author.source(scratch_policy=value)) for value in (False, True))
        first = primary.body[0]
        dispatch = [node for node in ast.walk(first) if isinstance(node, ast.Return)
                    and isinstance(node.value, ast.Constant) and node.value.value == 5]
        self.assertEqual(len(dispatch), 1)
        branch = next(node for node in ast.walk(first) if isinstance(node, ast.If)
                      and dispatch[0] in node.body)
        self.assertEqual(ast.unparse(branch.test), "p == 0 or (p >= 1700 and p < 2000)")
        self.assertFalse(any(isinstance(node, ast.Return) and isinstance(node.value, ast.Constant)
                             and node.value.value == 5 for node in ast.walk(secondary)))
        self.assertEqual(ast.unparse(secondary.body[0].body[-1]), "return finish(o, w, 65)")
        self.assertEqual(ast.unparse(secondary.body[0].body[0]), ast.unparse(first.body[0]))

    def test_actual_build_topology_consumes_and_publishes_the_new_native_policy(self):
        from tools.generate_hia_cold_toolchain_build import Build, stage_semantic, stage_orchestration
        build = Build(ROOT)
        stage_semantic(build)
        stage_orchestration(build)
        stage = build.stages[1]
        source = "examples/hia_bootstrap/cold_construction_scratch.hepta"
        self.assertEqual(sum(row.get("source") == source and row["kind"] == 1
                             for row in stage.bindings), 1)
        publication = next(row for row in build.publications if row["name"] == "tmp-build-entry-scratch")
        self.assertEqual((publication["path"], publication["flags"]), ("", 0))
        calls = [row for row in stage.p.describe() if row["operation"] == 5]
        self.assertTrue(any(row["label"].startswith("cold_construction_scratch:") for row in calls))

    def test_reader_is_in_the_portable_frontend_inventory(self):
        from tools.hia_native_sdist import FRONTEND_MODULES
        self.assertEqual(FRONTEND_MODULES.count("tools/hia_construction_scratch_receipt.py"), 1)
        from tools.generate_hia_native_distribution_entry import INPUT_PINS
        for name in ("tools/hia_cold_construction_scratch.py", "tools/hia_distribution_construction_scratch.py"):
            self.assertEqual(sha256((ROOT / name).read_bytes()).hexdigest(), INPUT_PINS[name])


class ConstructionScratchReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-scratch-receipt-")
        self.base = Path(self.temporary.name)
        self.root = self.base / "scratch"
        self.output = self.base / "distribution"
        self.durable = self.output / "toolchain"
        self.root.mkdir(mode=0o700)
        self.output.mkdir(mode=0o700)
        self.durable.mkdir(mode=0o700)
        for number in range(7):
            (self.root / ("s" + str(number))).mkdir(mode=0o500)
        info = self.root.stat()
        claim = b"HIACSC01" + Q(1, os.getpid(), info.st_dev, info.st_ino, os.getuid(), 0o700, 0)
        self.write(self.root / "construction.claim", claim)
        self.write(self.durable / "source.manifest.hiasxm", b"HIASXM01" + Q(1, 1, 0))
        self.write(self.durable / "toolchain.manifest.hiasxm", b"HIASXM01" + Q(0, 1, 0))
        self.write(self.durable / "build.receipt", b"HIATBOK1" + bytes(120))
        path = str(self.root).encode("ascii")
        raw = bytearray(1649 + len(path))
        raw[:64] = b"HIACSR01" + Q(1, len(raw), 7, 1, len(path), 180, 3_000_000_000)
        raw[64:96] = sha256((self.durable / "source.manifest.hiasxm").read_bytes()).digest()
        raw[96:128] = sha256((self.durable / "toolchain.manifest.hiasxm").read_bytes()).digest()
        raw[128:272] = fixture_stat(self.root)
        raw[272:416] = fixture_stat(self.durable)
        raw[416:448] = sha256(claim).digest()
        raw[512:640] = (self.durable / "build.receipt").read_bytes()
        for number in range(7):
            raw[640 + number*144:784 + number*144] = fixture_stat(self.root / ("s" + str(number)))
        raw[1648:] = path + b"\0"
        self.receipt = self.durable / "construction-scratch.receipt"
        self.write(self.receipt, raw)

    def tearDown(self):
        self.temporary.cleanup()

    def write(self, path, raw):
        if path.exists():
            path.chmod(0o600)
        path.write_bytes(raw)
        path.chmod(0o400)

    def row(self, path):
        raw = path.read_bytes()
        return {"path": str(path), "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
                "mode": stat.S_IMODE(path.stat().st_mode)}

    def verify(self, *, read_file=_read_bound_file):
        return reader.verify(self.root, {"path": str(self.root), "receipt": self.row(self.receipt)},
                             output=self.output, source_manifest=self.row(self.durable / "source.manifest.hiasxm"),
                             tool_manifest=self.row(self.durable / "toolchain.manifest.hiasxm"),
                             read_file=read_file, captured={})

    def refresh_fixture_directory_identities(self):
        # This is independently authored reader-test data, never a native
        # receipt. Re-establish a positive fixture before each separate fault.
        raw = bytearray(self.receipt.read_bytes())
        raw[128:272] = fixture_stat(self.root)
        raw[272:416] = fixture_stat(self.durable)
        for number in range(7):
            raw[640 + number*144:784 + number*144] = fixture_stat(self.root / ("s" + str(number)))
        self.write(self.receipt, raw)
        self.verify()

    def test_complete_physical_binding_and_original_limits(self):
        self.assertEqual(self.verify()["path"], str(self.root))

    def test_changed_header_extent_original_limits_and_bindings_are_refused(self):
        original = self.receipt.read_bytes()
        for offset in (0, 8, 16, 24, 32, 40, 48, 56, 64, 96, 128, 272, 416, 448, 512, 640, 1648):
            with self.subTest(offset=offset):
                changed = bytearray(original)
                changed[offset] ^= 1
                self.write(self.receipt, changed)
                with self.assertRaises((ValueError, OSError)):
                    self.verify()
        self.write(self.receipt, original)
        self.verify()

    def test_complete_modes_not_only_permission_subset_are_bound(self):
        for path, original, changed in ((self.root, 0o700, 0o1700),
                                        (self.root / "s3", 0o500, 0o1500),
                                        (self.receipt, 0o400, 0o1400)):
            with self.subTest(path=path.name):
                self.verify()
                path.chmod(changed)
                with self.assertRaises((ValueError, OSError)):
                    self.verify()
                path.chmod(original)
                self.refresh_fixture_directory_identities()

    def test_root_and_stage_named_replacement_are_refused(self):
        for path in (self.root, self.root / "s2"):
            with self.subTest(path=path.name):
                self.verify()
                held = path.with_name(path.name + "-held")
                path.rename(held)
                path.mkdir(mode=0o700 if path == self.root else 0o500)
                with self.assertRaises((ValueError, OSError)):
                    self.verify()
                path.rmdir()
                held.rename(path)
                self.refresh_fixture_directory_identities()

    def test_extra_entry_claim_hardlink_and_receipt_hardlink_are_refused(self):
        extra = self.root / "unexpected"
        extra.write_bytes(b"retain")
        with self.assertRaises(ValueError):
            self.verify()
        extra.unlink()
        self.refresh_fixture_directory_identities()
        for original in (self.root / "construction.claim", self.receipt):
            self.verify()
            other = self.base / "link"
            os.link(original, other)
            with self.assertRaises(ValueError):
                self.verify()
            other.unlink()

    def test_symlink_root_is_refused(self):
        held = self.root.with_name("held-root")
        self.root.rename(held)
        self.root.symlink_to(held, target_is_directory=True)
        with self.assertRaises((ValueError, OSError)):
            self.verify()
        self.root.unlink()
        held.rename(self.root)

    def test_terminal_directory_readback_rejects_an_actual_inflight_change(self):
        changed = []
        def take(row, captured, **kwargs):
            result = _read_bound_file(row, captured, **kwargs)
            if row["path"] == str(self.root / "construction.claim"):
                (self.root / "s5").chmod(0o700)
                changed.append(True)
            return result
        with self.assertRaises(ValueError):
            self.verify(read_file=take)
        self.assertEqual(changed, [True])


if __name__ == "__main__":
    unittest.main()
