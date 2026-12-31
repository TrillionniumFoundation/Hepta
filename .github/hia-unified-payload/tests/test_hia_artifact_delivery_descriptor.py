"""Exercise generated publication bytes against the retained native consumers.

These controls call the actual HIA source-filter predicate. Synthetic malformed
headers are refusal inputs; no synthetic header is an executable qualification.
"""
from __future__ import annotations

from pathlib import Path
import re
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import execute_program
from tools.hia_selfhost_bulk import Body
from tools.generate_hia_artifact_publication import document, packer_source, template

ROOT = Path(__file__).resolve().parents[1]
PROGRAMS = ROOT / "examples/hia_bootstrap"
BASE = 0x400000
HEADER_BYTES = 352
ROLE = int.from_bytes(b"HIAPUB01", "little")


def function(source, name):
    match = re.search(r"^fn " + re.escape(name) + r"\([\s\S]*?^end\n", source, re.M)
    if match is None:
        raise AssertionError("retained HIA function missing: " + name)
    return match.group(0)


def generated_image():
    prefix, holes = template()
    # Real native payloads are independently exercised by the kernel suite.
    # This relation needs only the generated descriptor and two nonempty inputs.
    parts = (b"\xc3", b"\xc3")
    image = bytearray(prefix + b"".join(parts))
    struct.pack_into("<Q", image, 96, len(image))
    struct.pack_into("<Q", image, 104, len(image))
    for name, at in holes.items():
        target = len(prefix) + (len(parts[0]) if name == "sha_hole" else 0)
        struct.pack_into("<I", image, at, target - at - 4)
    return bytes(image)


def source_filter_accepts(image):
    retained = (PROGRAMS / "source_filter_member.hepta").read_text()
    body = Body(0)
    owners, views = [], []
    # The consumer reads exactly the fixed descriptor and the explicit extent.
    for raw, capacity in ((image[:HEADER_BYTES], max(1, len(image))),
                          (bytes(96) + struct.pack("<Q", ROLE), 128)):
        owner = body.value("buffer", "buffer.new", [body.const("usize", capacity)])
        view = body.value("mutbuf", "borrow.mut", [owner])
        owners.append(owner)
        views.append(view)
        for at, value in enumerate(raw):
            if value:
                body.effect("buffer.store",
                            [view, body.const("usize", at), body.const("u8", value)])
    accepted = body.value("bool", "call",
                          [*views, body.const("u64", len(image))],
                          {"function": "valid_delivery_descriptor"})
    for view in views:
        body.effect("loan.end", [view])
    for owner in owners:
        body.effect("owner.drop", [owner])
    source = (
        "hia-asm.v1 hepta.hia.program.v8 publication_descriptor_relation\n"
        "fn observe() -> (bool) effects(alloc,read,write,trap) entry(b0)\n"
        "block b0()\n" + body.text() + "  ret(" + accepted + ")\nend\n"
        + function(retained, "valid_delivery_descriptor")
        + function(retained, "get")
    )
    result = execute_program(assemble_program(source), "observe", [], max_steps=2000000)
    if result["status"] != "returned":
        raise AssertionError(result)
    return result["values"] == [True]


class ArtifactDeliveryDescriptorTests(unittest.TestCase):
    def test_generated_bytes_pass_retained_source_filter(self):
        self.assertTrue(source_filter_accepts(generated_image()))

    def test_generated_descriptor_has_complete_fixed_profile(self):
        image = generated_image()
        self.assertEqual(struct.unpack_from("<Q", image, 24)[0], BASE + HEADER_BYTES)
        self.assertEqual(struct.unpack_from("<H", image, 56)[0], 3)
        self.assertEqual(struct.unpack_from("<IIQQQQQQ", image, 176),
                         (4, 4, 232, BASE + 232, BASE + 232, 120, 120, 4))
        self.assertEqual(struct.unpack_from("<III", image, 232), (9, 96, 1))
        self.assertEqual(image[244:256], b"HIADELIV\0\0\0\0")
        words = struct.unpack_from("<12Q", image, 256)
        self.assertEqual(words[:3],
                         (int.from_bytes(b"HIADCTL1", "little"), 1, BASE + HEADER_BYTES))
        self.assertGreater(words[3], BASE + HEADER_BYTES)
        self.assertLess(words[3], BASE + len(image))
        self.assertEqual(words[4:], (16, 128, 96, 24, 0, 0, 63, 0))

    def test_legacy_header_and_every_declared_field_are_refused(self):
        image = generated_image()
        legacy = bytearray(image)
        struct.pack_into("<Q", legacy, 24, BASE + 176)
        struct.pack_into("<H", legacy, 56, 2)
        self.assertFalse(source_filter_accepts(legacy))
        # Every fixed word is checked independently by the retained predicate.
        for at in (0, 8, 16, 24, 32, 40, 48, 56, 64, 72, 80, 88, 96, 104,
                   112, 120, 128, 136, 144, 152, 160, 168, 176, 184, 192,
                   200, 208, 216, 224, 232, 240, 248, 256, 264, 272, 288,
                   296, 304, 312, 320, 328, 336, 344):
            with self.subTest(offset=at):
                changed = bytearray(image)
                changed[at] ^= 1
                self.assertFalse(source_filter_accepts(changed))
        for entry in (0, BASE + HEADER_BYTES, BASE + len(image), (1 << 64) - 1):
            with self.subTest(control_entry=entry):
                changed = bytearray(image)
                struct.pack_into("<Q", changed, 280, entry)
                self.assertFalse(source_filter_accepts(changed))

    def test_ordinary_inspector_accepts_only_the_complete_delivery_profile(self):
        from tools.qualify_hia_selfhost_cli import inspect_executable

        image = generated_image()
        inspection = inspect_executable(image)
        self.assertEqual(inspection["entry"], BASE + HEADER_BYTES)
        self.assertEqual(inspection["program_headers"],
                         ["PT_LOAD_RX", "PT_GNU_STACK_RW", "PT_NOTE_HIADELIV"])
        self.assertEqual(inspection["delivery_control"], {
            "protocol": "HIADCTL1", "version": 1,
            "entry": struct.unpack_from("<Q", image, 280)[0],
            "request_words": 16, "request_bytes": 128, "receipt_bytes": 96,
            "path_role_bytes": 24, "operations_mask": 63,
        })
        # Generated bytes and their malformed variants are also checked by
        # the independent retained HIA consumer in the original controls.
        for at in (0, 8, 16, 24, 32, 40, 48, 56, 64, 72, 80, 88, 96, 104,
                   112, 120, 128, 136, 144, 152, 160, 168, 176, 184, 192,
                   200, 208, 216, 224, 232, 240, 248, 256, 264, 272, 288,
                   296, 304, 312, 320, 328, 336, 344):
            with self.subTest(offset=at):
                changed = bytearray(image)
                changed[at] ^= 1
                with self.assertRaises(ValueError):
                    inspect_executable(changed)
        for entry in (0, BASE + HEADER_BYTES, BASE + len(image), (1 << 64) - 1):
            with self.subTest(control_entry=entry):
                changed = bytearray(image)
                struct.pack_into("<Q", changed, 280, entry)
                with self.assertRaises(ValueError):
                    inspect_executable(changed)
        for length in (0, 175, 176, 231, 255, 351, 352):
            with self.subTest(length=length):
                with self.assertRaises(ValueError):
                    inspect_executable(image[:length])

    def test_ordinary_inspector_preserves_the_strict_legacy_layout(self):
        from tools.qualify_hia_selfhost_cli import inspect_executable

        image = bytearray(177)
        image[:16] = b"\x7fELF\x02\x01\x01" + bytes(9)
        struct.pack_into("<HHIQQQIHHHHHH", image, 16,
                         2, 62, 1, BASE + 176, 64, 0, 0, 64, 56, 2, 0, 0, 0)
        struct.pack_into("<IIQQQQQQ", image, 64,
                         1, 5, 0, BASE, BASE, len(image), len(image), 4096)
        struct.pack_into("<IIQQQQQQ", image, 120,
                         0x6474e551, 6, 0, 0, 0, 0, 0, 16)
        image[176] = 0xc3
        inspection = inspect_executable(image)
        self.assertEqual(inspection["entry"], BASE + 176)
        self.assertEqual(inspection["program_headers"], ["PT_LOAD_RX", "PT_GNU_STACK_RW"])
        self.assertNotIn("delivery_control", inspection)
        for at in (0, 8, 16, 24, 32, 40, 48, 56, 64, 72, 80, 88,
                   96, 104, 112, 120, 128, 136, 144, 152, 160, 168):
            with self.subTest(offset=at):
                changed = bytearray(image)
                changed[at] ^= 1
                with self.assertRaises(ValueError):
                    inspect_executable(changed)

    def test_truncated_descriptor_and_stale_generated_source_are_refused(self):
        image = generated_image()
        for length in (0, 175, 176, 231, 255, 351, 352):
            with self.subTest(length=length):
                self.assertFalse(source_filter_accepts(image[:length]))
        self.assertEqual(
            (PROGRAMS / "artifact_publication_packer.hepta").read_text(),
            render_assembly(document(packer_source(), "artifact_publication_packer")),
        )


if __name__ == "__main__":
    unittest.main()
