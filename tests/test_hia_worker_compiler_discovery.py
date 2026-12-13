"""Run selected capsule and Discovery owners on actual compiler observations.

The original installed capsule is an independently retained native product.
Rebinding its backend here is a data-admission fixture only; the public Worker
qualification must separately install and invoke the real selected role bytes.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import unittest

from tests.test_hia_mcp_job_bridge_status import FlatImage
from tests import test_hia_worker_compiler_install_entry as entry_tests
from tools import generate_hia_worker_compiler_capsule as capsule
from tools import generate_hia_worker_compiler_discovery as discovery

ROOT = Path(__file__).resolve().parents[1]
INVALID = 4294967293


def word(raw, at):
    return struct.unpack_from("<Q", raw, at)[0]


def packet(base, admitted):
    return struct.pack("<8s3Q", capsule.MAGIC, len(base), len(admitted), 0) + base + admitted


def configuration(raw):
    at = 56 + word(raw, 16) * 48 + word(raw, 24)
    return at, raw[at:at + word(raw, 32)]


class WorkerCompilerDiscoverySourceTests(unittest.TestCase):
    def test_all_selected_sources_match_their_authors(self):
        for owner in (discovery, capsule):
            for kind, path in owner.SOURCES.items():
                self.assertEqual((ROOT / path).read_text(), owner.render(kind), path)


@unittest.skipUnless(os.environ.get("HIA_TEST_WORKER_COMPILER_DISCOVERY"),
                     "requires actual compiler and installed capsule observations")
class WorkerCompilerDiscoveryNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = Path(os.environ["HIA_TEST_WORKER_COMPILER_DISCOVERY"]).resolve(strict=True)
        pins = json.loads((cls.directory / "parts.json").read_bytes())
        cls.images = {}
        for kind, value in pins["images"].items():
            raw = (cls.directory / (kind + ".flat")).read_bytes()
            if sha256(raw).hexdigest() != value["sha256"]:
                raise AssertionError("selected native image differs: " + kind)
            cls.images[kind] = FlatImage(raw)
            cls.addClassCleanup(cls.images[kind].close)
        for name, expected in pins["sources"].items():
            if sha256((ROOT / name).read_bytes()).hexdigest() != expected:
                raise AssertionError("selected native source differs: " + name)
        entry = entry_tests.WorkerCompilerInstallEntryNativeTests
        entry.setUpClass()
        cls.addClassCleanup(entry.doClassCleanups)
        binding = json.loads((entry.directory / "parts.json").read_bytes())["installed_entry"]
        entry_path = Path(binding["path"])
        parts = entry.original_parts
        name, expected, empty = parts[3].split(b"\0")
        if empty:
            raise AssertionError("original capsule binding has trailing bytes")
        cls.original = (entry_path.parent / os.fsdecode(name)).read_bytes()
        if sha256(cls.original).hexdigest() != expected.decode():
            raise AssertionError("original installed capsule differs from frozen entry")
        cls.cases = entry.cases
        cls.identities = entry.identities
        cls.selected, _, cls.frozen, cls.admitted = entry.cases[0]
        old = entry.identities["backend_sha256"].encode()
        if cls.original.count(old) != 4:
            raise AssertionError("original installed backend relationship changed")
        cls.base = cls.original.replace(old, cls.admitted[64:96].hex().encode())
        count, cls.projected = cls.images["project"].bytes_call(packet(cls.base, cls.admitted), capsule.OUTPUT_LIMIT, capsule.WORKSPACE_BYTES)
        if count >= capsule.OUTPUT_LIMIT or count != len(cls.projected):
            raise AssertionError("actual selected compiler capsule projection failed: " + str(count))
        path, name, size = (word(cls.admitted, at) for at in (16, 24, 32))
        cls.producer_wire = cls.admitted[160 + path + name:]
        if len(cls.producer_wire) != size:
            raise AssertionError("actual selected producer has wrong framing")
        cls.producer = json.loads(cls.producer_wire)

    def project(self, base=None, admitted=None, raw=None):
        return self.images["project"].bytes_call(
            packet(self.base if base is None else base, self.admitted if admitted is None else admitted) if raw is None else raw,
            capsule.OUTPUT_LIMIT, capsule.WORKSPACE_BYTES)

    def authenticate(self, raw, *, ordinary=False, expected=None):
        source = ctypes.create_string_buffer(raw, len(raw))
        output = ctypes.create_string_buffer(88)
        output[32:64] = sha256(raw).digest() if expected is None else expected
        struct.pack_into("<3Q", output, 64, 1, 0, len(raw))
        workspace = ctypes.create_string_buffer(1088)
        return self.images["ordinary-authority" if ordinary else "authority"].entry(
            source, len(raw), output, 88, workspace, 1088)

    def plan(self, slot, *, config=None):
        _, raw = configuration(self.projected)
        value = bytearray(raw if config is None else config)
        struct.pack_into("<Q", value, 8, slot)
        return self.images["plan"].bytes_call(bytes(value), 8192, 8192)

    def profile(self, slot):
        count, raw = self.plan(slot)
        self.assertEqual(count, len(raw))
        self.assertEqual(word(raw, 8), 1)
        self.assertEqual(word(raw, 24), len(raw) - 32)
        self.assertEqual(raw[32:40], discovery.PROFILE_MAGIC)
        count, body = self.images["discovery"].bytes_call(raw[32:], 1048576, 73728)
        self.assertEqual(count, len(body))
        self.assertEqual(word(body, 24), len(body) - 32)
        return json.loads(body[32:])

    def test_native_projection_preserves_roles_and_binds_exact_preimage(self):
        old_at, old = configuration(self.base)
        new_at, new = configuration(self.projected)
        self.assertEqual(old_at, new_at)
        extra = word(new, 32)
        self.assertEqual(len(self.projected), len(self.base) + extra)
        self.assertEqual(self.projected[:32], self.base[:32])
        self.assertEqual(self.projected[40:old_at], self.base[40:old_at])
        self.assertEqual(self.projected[new_at + len(new):], self.base[old_at + len(old):])
        expected = discovery.PREIMAGE_HEAD + self.producer_wire + discovery.PREIMAGE_TAIL
        expected += self.identities["worker_sha256"].encode() + b'"}'
        self.assertEqual(new[len(old):], expected)
        self.assertEqual(sha256(expected).digest(), self.admitted[64:96])
        self.assertEqual(new[:8], discovery.BOOTSTRAP_MAGIC)
        self.assertEqual(word(new, 40), 0)

    def test_selected_and_default_authorities_keep_separate_closed_domains(self):
        self.assertEqual(self.authenticate(self.original, ordinary=True), 1)
        self.assertEqual(self.authenticate(self.projected), 1)
        self.assertEqual(self.authenticate(self.original), 0)
        self.assertEqual(self.authenticate(self.projected, ordinary=True), 0)
        self.assertEqual(self.authenticate(self.projected, expected=bytes(32)), 0)

    def test_recomputed_outer_pin_cannot_hide_producer_or_worker_drift(self):
        at, config = configuration(self.projected)
        preimage = at + len(config) - word(config, 32)
        for offset in (preimage + len(discovery.PREIMAGE_HEAD) + 20,
                       at + len(config) - 66, at + 40,
                       at + 176 + capsule.BACKEND_OFFSET):
            changed = bytearray(self.projected)
            changed[offset] ^= 1
            self.assertEqual(self.authenticate(bytes(changed)), 0)
        for changed in (self.projected[:-1], self.projected + b"x"):
            self.assertEqual(self.authenticate(changed), 0)

    def test_unqualified_shared_flags_and_forged_selection_refuse_projection(self):
        for case in self.cases[1:]:
            old = self.identities["backend_sha256"].encode()
            base = self.original.replace(old, case[3][64:96].hex().encode())
            self.assertEqual(self.project(base, case[3])[0], INVALID)
        for offset in (0, 56, 64, len(self.admitted) - 10):
            changed = bytearray(self.admitted)
            changed[offset] ^= 1
            self.assertEqual(self.project(admitted=bytes(changed))[0], INVALID)
        self.assertEqual(self.project(base=self.original)[0], INVALID)
        self.assertEqual(self.project(base=self.projected)[0], INVALID)
        raw = packet(self.base, self.admitted)
        for changed in (raw[:-1], raw + b"x", b"HIAWDC02" + raw[8:], raw[:24] + b"\x01" + raw[25:]):
            self.assertEqual(self.project(raw=changed)[0], INVALID)

    def test_public_profiles_describe_the_actual_native_selected_producer(self):
        values = {name: self.profile(index) for index, name in enumerate(discovery.normal.PROFILE_NAMES)}
        for name in ("compiler", "backend", "lowering"):
            self.assertEqual(values[name]["producer"], self.producer)
            self.assertEqual(values[name]["implementation"]["backend_sha256"], self.admitted[64:96].hex())
        self.assertEqual(values["compiler"]["backend"], "hia-selfhost")
        backend = values["backend"]
        self.assertEqual(backend["core_schemas"], ["hepta.hia.program.v8"])
        self.assertEqual(backend["output_kinds"], ["object"])
        self.assertEqual(backend["codegen_kinds"], ["canonical"])
        self.assertFalse(backend["hosted_admission_and_publication"])
        self.assertTrue(backend["native_admission_and_publication"])
        self.assertFalse(backend["whole_worker_self_hosted"])
        self.assertFalse(backend["whole_native_delivery_qualified"])
        self.assertFalse(backend["evaluate_supported"])
        self.assertFalse(backend["adopt_supported"])
        self.assertEqual(values["plan"]["supported_schemas"], [])
        self.assertFalse(values["validation"]["independent_native_refinement"]["available"])
        self.assertEqual(values["artifact"]["path_root_count"], 0)

    def test_plan_and_discovery_reject_unversioned_or_malformed_selected_data(self):
        at, config = configuration(self.projected)
        for changed in (b"HIADBQ01" + config[8:], config[:-1], config + b"x",
                        config[:40] + b"\x01" + config[41:], config[:-2] + b"xx"):
            self.assertEqual(self.plan(0, config=changed)[0], INVALID)
        _, query = self.plan(0)
        for changed in (b"HIADISPF" + query[40:], query[32:-1], query[32:] + b"x"):
            self.assertEqual(self.images["discovery"].bytes_call(changed, 1048576, 73728)[0], INVALID)

