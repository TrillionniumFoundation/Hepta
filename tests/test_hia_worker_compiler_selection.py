"""Execute the native selected-compiler owner against real compiler bytes."""
from __future__ import annotations

import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import unittest

from hepta.hia_compiler_producer import SelfhostProducer
from tests.test_hia_mcp_job_bridge_status import FlatImage
from tools import generate_hia_worker_compiler_selection as owner

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "selfhost_compiler_manifest"
PIN = "selfhost_compiler_sha256"
DELIVERY = "selfhost_delivery_profile"
EXECUTION = "selfhost_execution_profile"
SHARED = "selfhost-scalar-shared-v1"
SHARED_EXECUTION = "selfhost-scalar-shared-execution-v1"


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def packet(selection, manifest, executable, sources, worker_pin):
    pieces = [selection if type(selection) is bytes else wire(selection),
              manifest if type(manifest) is bytes else wire(manifest), executable,
              *(sources[name] for name in owner.SOURCE_FILES)]
    return struct.pack("<8s8Q32s", owner.INPUT_MAGIC, 1,
                       *(len(piece) for piece in pieces), worker_pin) + b"".join(pieces)


def intake_packet(selection, manifest=None, worker_pin=bytes(32)):
    pieces = [selection if type(selection) is bytes else wire(selection)]
    if manifest is not None:
        pieces.append(manifest if type(manifest) is bytes else wire(manifest))
    mode = 3 if manifest is None else 2
    return struct.pack("<8s8Q32s", owner.INPUT_MAGIC, mode,
                       *(len(piece) for piece in pieces), *(0 for _ in range(7 - len(pieces))),
                       worker_pin) + b"".join(pieces)


def decode_intake(raw):
    magic, mode, size, path_size, name_size, executable_size, delivery, execution = struct.unpack_from("<8s7Q", raw)
    if magic != owner.INTAKE_MAGIC or mode not in (2, 3) or size != len(raw) or size != 128 + path_size + name_size:
        raise AssertionError("invalid non-authoritative intake result frame")
    return {"mode": mode, "manifest_path": raw[128:128 + path_size].decode(),
            "executable_name": raw[128 + path_size:].decode(), "executable_bytes": executable_size,
            "manifest_sha256": raw[64:96].hex(), "executable_sha256": raw[96:128].hex(),
            "delivery": delivery, "execution": execution}


def decode(raw):
    magic, size, path_size, name_size, description_size, delivery, execution, reserved = struct.unpack_from("<8s7Q", raw)
    if magic != owner.OUTPUT_MAGIC or size != len(raw) or reserved or size != 160 + path_size + name_size + description_size:
        raise AssertionError("invalid native selection result frame")
    at = 160
    path = raw[at:at + path_size].decode(); at += path_size
    name = raw[at:at + name_size].decode(); at += name_size
    return {"backend_sha256": raw[64:96].hex(), "manifest_sha256": raw[96:128].hex(),
            "executable_sha256": raw[128:160].hex(), "manifest_path": path,
            "executable_name": name, "producer_raw": raw[at:],
            "producer": json.loads(raw[at:]), "delivery": delivery, "execution": execution}


class WorkerCompilerSelectionSourceTests(unittest.TestCase):
    def test_executable_hia_source_matches_its_author(self):
        self.assertEqual((ROOT / owner.SOURCE).read_text(), owner.render())


@unittest.skipUnless(os.environ.get("HIA_TEST_WORKER_COMPILER_SELECTION"),
                     "requires source-bound native selection image and a real native compiler")
class WorkerCompilerSelectionNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = Path(os.environ["HIA_TEST_WORKER_COMPILER_SELECTION"]).resolve(strict=True)
        parts = json.loads((directory / "parts.json").read_bytes())
        raw = (directory / "selection.flat").read_bytes()
        if sha256(raw).hexdigest() != parts["selection_sha256"]:
            raise AssertionError("selection image differs")
        if sha256((ROOT / owner.SOURCE).read_bytes()).hexdigest() != parts["selection_source_sha256"]:
            raise AssertionError("selection source differs")
        cls.image = FlatImage(raw)
        cls.addClassCleanup(cls.image.close)
        cls.manifest_path = directory / "compiler-manifest.json"
        cls.manifest = json.loads(cls.manifest_path.read_bytes())
        cls.executable = (directory / cls.manifest["executable_path"]).read_bytes()
        cls.sources = {name: (ROOT / name).read_bytes() for name in owner.SOURCE_FILES}
        cls.worker_pin = bytes.fromhex("a5" * 32)

    def selected(self, manifest=None, delivery=None, execution=None):
        body = wire(self.manifest if manifest is None else manifest)
        value = {MANIFEST: str(self.manifest_path), PIN: sha256(body).hexdigest()}
        if delivery is not None:
            value[DELIVERY] = delivery
        if execution is not None:
            value[EXECUTION] = execution
        return value

    def invoke(self, selected=None, manifest=None, executable=None, sources=None, worker_pin=None):
        manifest = self.manifest if manifest is None else manifest
        selected = self.selected(manifest) if selected is None else selected
        body = packet(selected, manifest, self.executable if executable is None else executable,
                      self.sources if sources is None else sources, self.worker_pin if worker_pin is None else worker_pin)
        return self.image.bytes_call(body, owner.OUTPUT_BYTES, owner.WORKSPACE_BYTES)

    def test_actual_manifest_executable_sources_and_backend_identity_match_reference(self):
        for delivery, execution in ((None, None), (SHARED, None), (SHARED, SHARED_EXECUTION)):
            with self.subTest(delivery=delivery, execution=execution):
                selected = self.selected(delivery=delivery, execution=execution)
                count, raw = self.invoke(selected)
                self.assertLess(count, owner.OUTPUT_BYTES)
                observed = decode(raw)
                # This reference reads and rechecks actual compiler/source files;
                # its declaration cannot make the native admission test pass.
                producer = SelfhostProducer(self.manifest_path, selected[PIN],
                                            delivery_profile=delivery, execution_profile=execution)
                self.assertEqual(observed["producer_raw"], wire(producer.description()))
                self.assertEqual(observed["backend_sha256"], producer.backend_identity(self.worker_pin.hex()))
                self.assertEqual(observed["manifest_path"], str(self.manifest_path))
                self.assertEqual(observed["executable_name"], self.manifest["executable_path"])
                self.assertEqual(observed["executable_sha256"], sha256(self.executable).hexdigest())
                self.assertEqual(observed["manifest_sha256"], selected[PIN])
                self.assertEqual((observed["delivery"], observed["execution"]), (int(delivery is not None), int(execution is not None)))

    def test_selected_profiles_and_worker_source_change_the_real_backend_digest(self):
        backends = []
        for delivery, execution in ((None, None), (SHARED, None), (SHARED, SHARED_EXECUTION)):
            count, raw = self.invoke(self.selected(delivery=delivery, execution=execution))
            self.assertLess(count, owner.OUTPUT_BYTES)
            backends.append(decode(raw)["backend_sha256"])
        count, raw = self.invoke(worker_pin=bytes.fromhex("5a" * 32))
        self.assertLess(count, owner.OUTPUT_BYTES)
        backends.append(decode(raw)["backend_sha256"])
        self.assertEqual(len(set(backends)), 4)

    def test_partial_intake_only_identifies_the_next_real_capture(self):
        selected = self.selected(delivery=SHARED, execution=SHARED_EXECUTION)
        for manifest in (None, self.manifest):
            with self.subTest(manifest=manifest is not None):
                body = intake_packet(selected, manifest, self.worker_pin)
                count, raw = self.image.bytes_call(body, owner.OUTPUT_BYTES, owner.WORKSPACE_BYTES)
                self.assertLess(count, owner.OUTPUT_BYTES)
                observed = decode_intake(raw)
                self.assertEqual(observed["manifest_path"], selected[MANIFEST])
                self.assertEqual(observed["manifest_sha256"], selected[PIN])
                self.assertEqual((observed["delivery"], observed["execution"]), (1, 1))
                self.assertNotIn("backend_sha256", observed)
                self.assertNotIn("producer", observed)
                if manifest is None:
                    self.assertEqual((observed["mode"], observed["executable_name"], observed["executable_bytes"]), (3, "", 0))
                    self.assertEqual(observed["executable_sha256"], "0" * 64)
                else:
                    self.assertEqual((observed["mode"], observed["executable_name"], observed["executable_bytes"]),
                                     (2, manifest["executable_path"], manifest["executable_bytes"]))
                    self.assertEqual(observed["executable_sha256"], manifest["executable_sha256"])
                # A partial intake must not be mistaken for terminal admission.
                with self.assertRaises(AssertionError):
                    decode(raw)

    def test_partial_intake_retains_closed_validation_without_unread_payloads(self):
        selected = self.selected()
        cases = [(intake_packet({**selected, "unknown": None}), owner.REFUSALS["selection"]),
                 (intake_packet({MANIFEST: selected[MANIFEST]}), owner.REFUSALS["selection"]),
                 (intake_packet({**selected, EXECUTION: SHARED_EXECUTION}), owner.REFUSALS["selection"]),
                 (intake_packet({**selected, PIN: "0" * 64}, self.manifest), owner.REFUSALS["pin"])]
        changed = {**self.manifest, "unknown": None}
        cases.append((intake_packet({**selected, PIN: sha256(wire(changed)).hexdigest()}, changed), owner.REFUSALS["manifest"]))
        for mode in (2, 3):
            body = bytearray(intake_packet(selected, self.manifest if mode == 2 else None))
            body.extend(b"unread")
            struct.pack_into("<Q", body, 32 if mode == 2 else 24, 6)
            cases.append((bytes(body), owner.REFUSALS["frame"]))
        for index, (body, expected) in enumerate(cases):
            with self.subTest(index=index):
                self.assertEqual(self.image.bytes_call(body, owner.OUTPUT_BYTES, owner.WORKSPACE_BYTES)[0], expected)

    def test_exact_manifest_bytes_are_pinned_before_parsing(self):
        selected = self.selected()
        for raw in (wire(self.manifest) + b"\n", wire(self.manifest) + b" ", b"not JSON"):
            with self.subTest(raw=raw[-20:]):
                self.assertEqual(self.invoke(selected, raw)[0], owner.REFUSALS["pin"])
        raw = json.dumps(self.manifest, indent=2).encode() + b"\n"
        count, output = self.invoke({**selected, PIN: sha256(raw).hexdigest()}, raw)
        self.assertLess(count, owner.OUTPUT_BYTES)
        self.assertEqual(decode(output)["manifest_sha256"], sha256(raw).hexdigest())

    def test_missing_pair_wrong_hash_profile_type_path_and_unknown_selection_refuse(self):
        selected = self.selected()
        cases = [{}, {MANIFEST: selected[MANIFEST]}, {PIN: selected[PIN]},
                 {**selected, MANIFEST: None}, {**selected, PIN: None},
                 {**selected, MANIFEST: "relative.json"}, {**selected, MANIFEST: "/a/../manifest.json"},
                 {**selected, MANIFEST: "/a//manifest.json"}, {**selected, MANIFEST: "/a/manifest.json/"},
                 {**selected, MANIFEST: "/a/\x00manifest.json"}, {**selected, PIN: "A" * 64},
                 {**selected, PIN: "f" * 63}, {**selected, PIN: 12},
                 {**selected, "ignored": None}, {**selected, DELIVERY: "shared"},
                 {**selected, DELIVERY: True}, {**selected, EXECUTION: SHARED_EXECUTION},
                 {**selected, DELIVERY: SHARED, EXECUTION: "selfhost-scalar-leaf-execution-v1"},
                 {**selected, DELIVERY: "selfhost-scalar-leaf-v1"}]
        for changed in cases:
            with self.subTest(selection=changed):
                self.assertEqual(self.invoke(changed)[0], owner.REFUSALS["selection"])
        self.assertEqual(self.invoke({**selected, PIN: "0" * 64})[0], owner.REFUSALS["pin"])
        absent = self.invoke(selected)
        self.assertEqual(self.invoke({**selected, DELIVERY: None, EXECUTION: None}), absent)

    def test_duplicate_and_escaped_duplicate_fields_remain_refused(self):
        raw = wire(self.selected())
        duplicate = b'"selfhost_compiler_sha256":"' + self.selected()[PIN].encode() + b'"'
        for following in (duplicate, duplicate.replace(b'"selfhost', b'"\\u0073elfhost', 1)):
            changed = raw[:-1] + b"," + following + b"}"
            self.assertEqual(self.invoke(changed)[0], owner.REFUSALS["selection"])
        raw = wire(self.manifest)
        changed = raw[:-1] + b',"schema":"hepta.hia.program-selfhost-compiler.v1"}'
        self.assertEqual(self.invoke({**self.selected(), PIN: sha256(changed).hexdigest()}, changed)[0], owner.REFUSALS["manifest"])

    def test_closed_manifest_and_all_required_hash_fields_remain_checked(self):
        cases = []
        for key in self.manifest:
            changed = copy.deepcopy(self.manifest); del changed[key]; cases.append(changed)
        cases.extend(({**self.manifest, "extra": None}, {**self.manifest, "target": "aarch64-unknown-linux-gnu"},
                      {**self.manifest, "output_profile": "flat"}, {**self.manifest, "executable_bytes": True},
                      {**self.manifest, "executable_bytes": 176}, {**self.manifest, "executable_bytes": 1048577}))
        for name in ("../hia-core-json", "a/hia-core-json", ".", "..", "", "nul\x00"):
            cases.append({**self.manifest, "executable_path": name})
        for key in ("compiler_sha256", "frontend_sha256", "packer_sha256", "executable_sha256", "cold_report_sha256"):
            for bad in ("A" * 64, "0" * 63, False):
                cases.append({**self.manifest, key: bad})
        for changed in cases:
            with self.subTest(changed=changed):
                self.assertEqual(self.invoke(manifest=changed)[0], owner.REFUSALS["manifest"])

    def test_each_real_executable_and_source_byte_change_refuses(self):
        changed = bytearray(self.executable); changed[-1] ^= 1
        self.assertEqual(self.invoke(executable=bytes(changed))[0], owner.REFUSALS["executable"])
        for name in owner.SOURCE_FILES:
            sources = dict(self.sources); sources[name] = sources[name] + b"\n"
            with self.subTest(source=name):
                self.assertEqual(self.invoke(sources=sources)[0], owner.REFUSALS["source"])
        for at in (0, 16, 24, 64, 96, 104, 120, 168):
            changed = bytearray(self.executable); changed[at] ^= 1
            manifest = {**self.manifest, "executable_sha256": sha256(changed).hexdigest()}
            with self.subTest(elf_offset=at):
                self.assertEqual(self.invoke(manifest=manifest, executable=bytes(changed))[0], owner.REFUSALS["executable"])

    def test_declared_cold_pin_never_becomes_independent_qualification(self):
        manifest = {**self.manifest, "cold_report_sha256": "a7" * 32}
        count, raw = self.invoke(manifest=manifest)
        self.assertLess(count, owner.OUTPUT_BYTES)
        observed = decode(raw)
        self.assertEqual(observed["producer"]["qualification"], "operator_pinned_cold_report_identity_not_independent_replay")
        self.assertFalse(observed["producer"]["whole_worker_self_hosted"])

    def test_frame_truncation_trailing_bytes_sizes_and_version_refuse(self):
        raw = packet(self.selected(), self.manifest, self.executable, self.sources, self.worker_pin)
        cases = [b"", raw[:103], raw[:-1], raw + b"x", b"wrong!!!" + raw[8:]]
        for at, value in ((8, 2), (16, 0), (16, 16385), (32, 1048577), (48, (1 << 64) - 1)):
            changed = bytearray(raw); struct.pack_into("<Q", changed, at, value); cases.append(bytes(changed))
        for index, changed in enumerate(cases):
            with self.subTest(index=index):
                self.assertEqual(self.image.bytes_call(changed, owner.OUTPUT_BYTES, owner.WORKSPACE_BYTES)[0], owner.REFUSALS["frame"])


if __name__ == "__main__":
    unittest.main()
