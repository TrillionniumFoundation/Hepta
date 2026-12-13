"""Execute native selector binding and the original installed argv policy.

The baseline entry, profile and launcher bytes are real installed products.
These tests qualify immutable configuration and argv admission only; public
selected Emit and installed source authority require the separate full gate.
"""
from __future__ import annotations

import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import unittest

from tests import test_hia_worker_compiler_bound as bound_tests
from tests.test_hia_mcp_job_bridge_status import FlatImage
from tests.test_hia_worker_compiler_selection import (
    DELIVERY, EXECUTION, MANIFEST, PIN, SHARED, SHARED_EXECUTION, wire,
)
from tools import generate_hia_worker_compiler_install_entry as owner

ROOT = Path(__file__).resolve().parents[1]
INVALID = 4294967293


def sections(raw):
    if raw[:8] != b"HIAWEC01" or struct.unpack_from("<Q", raw, 8)[0] != len(raw):
        raise AssertionError("invalid actual installed entry configuration")
    result = []
    at = 104
    for index in range(11):
        if struct.unpack_from("<Q", raw, 16 + 8 * index)[0] != at:
            raise AssertionError("noncontiguous actual entry section")
        size, = struct.unpack_from("<Q", raw, at)
        result.append(raw[at + 8:at + 8 + size])
        at += 8 + size
    if at != len(raw):
        raise AssertionError("trailing actual entry configuration")
    return result


def assemble(parts):
    at = 104
    offsets = []
    for part in parts:
        offsets.append(at)
        at += 8 + len(part)
    return struct.pack("<8s12Q", b"HIAWEC01", at, *offsets) + b"".join(
        struct.pack("<Q", len(part)) + part for part in parts)


def packet(base, frozen, admitted):
    return struct.pack("<8s3Q", owner.MAGIC, len(base), len(frozen), len(admitted)) + base + frozen + admitted


def arguments(config, *, controller=False, manifest=False):
    parts = sections(config)
    profile = b"/absolute/private/native-worker/worker.json\0"
    root = b"/absolute/private/selected-worker/state\0"
    slot = parts[9] if manifest else parts[6]
    before, = struct.unpack_from("<Q", slot)
    body = slot[8:]
    if manifest:
        raw = body[:before] + profile + body[before:]
    elif controller:
        identity_slot = parts[9]
        identity_before, = struct.unpack_from("<Q", identity_slot)
        first = identity_slot.index(b"\0", 8) + 1
        helpers = identity_slot[first:8 + identity_before]
        suffix = identity_slot[8 + identity_before:]
        raw = helpers + profile + suffix + parts[8] + root
        raw += body[before + len(suffix):] + body[:before - len(helpers)]
    else:
        raw = parts[8] + root + body[:before] + profile + body[before:]
    return raw + profile + struct.pack("<Q", len(raw))


class WorkerCompilerInstallEntrySourceTests(unittest.TestCase):
    def test_native_owner_matches_author(self):
        self.assertEqual((ROOT / owner.SOURCE).read_text(), owner.render())


@unittest.skipUnless(os.environ.get("HIA_TEST_WORKER_COMPILER_INSTALL_ENTRY"),
                     "requires actual installed entry and native selected compiler")
class WorkerCompilerInstallEntryNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = Path(os.environ["HIA_TEST_WORKER_COMPILER_INSTALL_ENTRY"]).resolve(strict=True)
        pins = json.loads((cls.directory / "parts.json").read_bytes())
        cls.images = {}
        for kind in ("entry-config", "entry-policy"):
            body = (cls.directory / (kind + ".flat")).read_bytes()
            if sha256(body).hexdigest() != pins["images"][kind]["sha256"]:
                raise AssertionError("native entry image differs")
            cls.images[kind] = FlatImage(body)
            cls.addClassCleanup(cls.images[kind].close)
        for name, expected in pins["sources"].items():
            if sha256((ROOT / name).read_bytes()).hexdigest() != expected:
                raise AssertionError("native entry source differs: " + name)
        executable = Path(pins["installed_entry"]["path"]).read_bytes()
        if sha256(executable).hexdigest() != pins["installed_entry"]["sha256"]:
            raise AssertionError("actual installed baseline differs")
        size, = struct.unpack_from("<Q", executable, len(executable) - 8)
        cls.original = executable[-8 - size:-8]
        cls.original_parts = sections(cls.original)
        cls.identities = json.loads(cls.original_parts[5])
        bound_tests.WorkerCompilerBoundNativeTests.setUpClass()
        helper = bound_tests.WorkerCompilerBoundNativeTests("runTest")
        helper.setUp()
        cls.addClassCleanup(helper.doCleanups)
        helper.worker_pin = bytes.fromhex(cls.identities["worker_sha256"])
        cls.helper = helper
        cls.cases = []
        for extras in ({}, {DELIVERY: SHARED}, {DELIVERY: SHARED, EXECUTION: SHARED_EXECUTION}):
            selected = dict(helper.selected, **extras)
            frozen = helper.frozen(selected=selected)
            run, _, _ = helper.invoke(config=frozen)
            if run.returncode != 0:
                raise AssertionError("actual selected compiler failed")
            selected_size, = struct.unpack_from("<Q", run.stdout, 104)
            admitted = run.stdout[256:256 + selected_size]
            backend = admitted[64:96].hex()
            parts = list(cls.original_parts)
            identities = dict(cls.identities, backend_sha256=backend)
            parts[5] = wire(identities) + b"\n"
            old = cls.identities["backend_sha256"].encode()
            if parts[6].count(old) != 1:
                raise AssertionError("original backend argv binding differs")
            parts[6] = parts[6].replace(old, backend.encode())
            base = assemble(parts)
            cls.cases.append((selected, base, frozen, admitted))

    def invoke(self, case=None, *, base=None, frozen=None, admitted=None, raw=None):
        selected, b, f, a = self.cases[0] if case is None else case
        data = packet(b if base is None else base, f if frozen is None else frozen,
                      a if admitted is None else admitted) if raw is None else raw
        return self.images["entry-config"].bytes_call(data, owner.OUTPUT_LIMIT, owner.WORKSPACE_BYTES)

    def admitted(self, case=None):
        count, output = self.invoke(case)
        self.assertLess(count, owner.OUTPUT_LIMIT)
        self.assertEqual(count, len(output))
        return output

    def entry_admit(self, config, data):
        count, _ = self.images["entry-policy"].bytes_call(data, 8, len(config), config)
        return count

    def test_real_compiler_choice_is_bound_to_both_existing_vectors(self):
        for case in self.cases:
            selected, base, frozen, admitted = case
            output = self.admitted(case)
            expected = sections(base)
            argv = []
            for field, flag in ((MANIFEST, "--selfhost-compiler-manifest"), (PIN, "--selfhost-compiler-sha256"),
                                (DELIVERY, "--selfhost-delivery-profile"), (EXECUTION, "--selfhost-execution-profile")):
                if field in selected:
                    argv.extend((flag, selected[field]))
            extra = b"".join(item.encode() + b"\0" for item in argv)
            ending = owner.TEXT["request"]
            self.assertTrue(expected[6].endswith(ending))
            expected[6] = expected[6][:-len(ending)] + extra + ending
            expected[9] += extra
            self.assertEqual(output, assemble(expected))
            self.assertEqual(json.loads(expected[5])["backend_sha256"], admitted[64:96].hex())

    def test_original_entry_accepts_native_and_controller_orders(self):
        for case in self.cases:
            output = self.admitted(case)
            for controller in (False, True):
                self.assertEqual(self.entry_admit(output, arguments(output, controller=controller)), 1)
            self.assertEqual(self.entry_admit(output, arguments(output, manifest=True)), 2)

    def test_changed_or_missing_selector_is_rejected_before_launch(self):
        for case in self.cases:
            output = self.admitted(case)
            valid = arguments(output)
            for field in (MANIFEST, PIN, DELIVERY, EXECUTION):
                if field not in case[0]:
                    continue
                value = case[0][field].encode()
                before, after = valid[:-8], valid[-8:]
                self.assertIn(value + b"\0", before)
                mutated = before.replace(value + b"\0", b"x" + value[1:] + b"\0", 1) + after
                self.assertEqual(self.entry_admit(output, mutated), 0)
            # Existing entry admission rejects all unknown and duplicated argv.
            end, = struct.unpack_from("<Q", valid, len(valid) - 8)
            profile = valid[end:-8]
            for extra in (b"--unknown-selection\0true\0", b"--selfhost-compiler-sha256\0" + case[0][PIN].encode() + b"\0"):
                changed = valid[:end] + extra
                self.assertEqual(self.entry_admit(output, changed + profile + struct.pack("<Q", len(changed))), 0)

    def test_missing_pair_wrong_hash_profile_and_unknown_fields_refuse(self):
        current = self.cases[0]
        selected = current[0]
        invalid = ({MANIFEST: selected[MANIFEST]}, {PIN: selected[PIN]},
            dict(selected, **{PIN: "0" * 64}), dict(selected, **{PIN: selected[PIN].upper()}),
            dict(selected, **{DELIVERY: "selfhost-scalar-leaf-v1"}),
            dict(selected, **{EXECUTION: SHARED_EXECUTION}),
            dict(selected, **{DELIVERY: SHARED, EXECUTION: "wrong-profile"}),
            dict(selected, ignored=True))
        for value in invalid:
            frozen = self.helper.frozen(selected=value)
            self.assertEqual(self.invoke(frozen=frozen)[0], INVALID)

    def test_backend_worker_and_admitted_selection_must_match(self):
        selected, base, frozen, admitted = self.cases[0]
        for offset in (64, 96, 160):
            changed = bytearray(admitted)
            changed[offset] ^= 1
            self.assertEqual(self.invoke(admitted=bytes(changed))[0], INVALID)
        for offset in (32, 96):
            changed = bytearray(frozen)
            changed[offset] ^= 1
            self.assertEqual(self.invoke(frozen=bytes(changed))[0], INVALID)
        self.assertEqual(self.invoke(base=self.cases[1][1])[0], INVALID)
        self.assertEqual(self.invoke(admitted=self.cases[1][3])[0], INVALID)

    def test_existing_default_entry_and_closed_original_shape_are_preserved(self):
        self.assertEqual(self.entry_admit(self.original, arguments(self.original)), 1)
        self.assertEqual(self.entry_admit(self.original, arguments(self.original, manifest=True)), 2)
        self.assertEqual(self.entry_admit(self.original, arguments(self.admitted())), 0)
        selected, base, frozen, admitted = self.cases[0]
        raw = packet(base, frozen, admitted)
        for changed in (raw[:-1], raw + b"x", b"HIAWCI02" + raw[8:], raw[:8] + bytes(8) + raw[16:]):
            self.assertEqual(self.invoke(raw=changed)[0], INVALID)
        parts = sections(base)
        parts[9] += b"--ignored\0true\0"
        self.assertEqual(self.invoke(base=assemble(parts))[0], INVALID)
        self.assertEqual(self.invoke(base=self.admitted())[0], INVALID)
