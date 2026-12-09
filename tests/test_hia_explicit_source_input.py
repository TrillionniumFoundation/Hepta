"""Native explicit source routing preserves the original parser and Core gate."""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest
import zlib

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tests.test_hia_agent_entry import fixture
from tools.generate_hia_explicit_source_input import (
    SOURCE, SYNTAX, document, renamed_syntax, OUTPUT_BYTES, WORK_BYTES,
)

ROOT = Path(__file__).resolve().parents[1]


def invoke(program, source, function=None, scalar_arguments=(), output_bytes=OUTPUT_BYTES):
    owners = [_Owner(-1, bytearray(source)), _Owner(-2, bytearray(output_bytes)),
              _Owner(-3, bytearray(WORK_BYTES))]
    machine = _Machine(program, 25000000, 64 << 20, None, 128)
    functions = program.as_dict()["functions"]
    entry = functions[0] if function is None else next(fn for fn in functions if fn["name"] == function)
    args = ([_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)]
            if function is None else [_View(owners[0], False), *scalar_arguments])
    result = machine.invoke(entry, args)[0]
    extent = struct.unpack_from("<Q", owners[2].data)[0]
    return result, bytes(owners[1].data[:extent]), bytes(owners[2].data)


class ExplicitSourceInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(SOURCE.read_bytes())
        cls.assembly = render_assembly(fixture()).encode()

    def test_checked_in_owner_reproduces_original_parser_without_budget_growth(self):
        current = self.program.as_dict()
        generated = document()
        self.assertEqual(SOURCE.read_text(), render_assembly(generated))
        original = renamed_syntax(assemble_program(SYNTAX.read_bytes()).as_dict())
        self.assertEqual([fn for fn in current["functions"] if fn["name"].startswith("syntax_")],
                         original)
        self.assertLessEqual(len(current["functions"]), 128)
        self.assertLessEqual(sum(len(fn["blocks"]) for fn in current["functions"]), 1536)
        self.assertLessEqual(sum(len(block["ops"]) for fn in current["functions"]
                                 for block in fn["blocks"]), 8192)
        self.assertLessEqual(len(SOURCE.read_bytes()), 1 << 20)

    def test_explicit_assembly_translates_and_json_remains_unchanged(self):
        expected = verify_program(fixture()).sha256
        for wire in (self.assembly, b"\r\n \t\r\n" + self.assembly.replace(b"\n", b"\r\n")):
            with self.subTest(prefix=wire[:20]):
                code, core, _work = invoke(self.program, wire)
                self.assertEqual(code, 1)
                self.assertEqual(verify_program(core).sha256, expected)
        for wire in (b"", json.dumps(fixture()).encode(), b"hia-assembly.v1",
                     b'{"module":"hia-asm.v1"}'):
            with self.subTest(wire=wire[:32]):
                code, core, work = invoke(self.program, wire)
                self.assertEqual(code, 0)
                self.assertEqual(core, b"")
                self.assertEqual(work, bytes(WORK_BYTES))

    def test_invalid_selected_syntax_and_existing_budget_fail_closed(self):
        cases = [
            (self.assembly.replace(b"hia-asm.v1", b"hia-asm.v99", 1), 2),
            (self.assembly + b"\nnot an instruction\n", 2),
            (self.assembly + b"\x00", 2),
            (self.assembly + b"\xff", 2),
            (b"hia-asm.v1\n" + bytes(1 << 20), 3),
        ]
        for wire, expected in cases:
            with self.subTest(prefix=wire[:24], extent=len(wire)):
                code, diagnostic, _work = invoke(self.program, wire)
                self.assertEqual(code, expected)
                self.assertLessEqual(len(diagnostic), 512)
                self.assertIs(json.loads(diagnostic)["ok"], False)

    def test_syntax_translation_requires_the_existing_core_admission(self):
        unsafe = self.assembly.replace(b"int.add.wrap", b"owner.drop", 1)
        code, core, _work = invoke(self.program, unsafe)
        self.assertEqual(code, 1)
        with self.assertRaises(HIAProgramRejected):
            verify_program(core)

    def test_native_source_link_roles_pin_the_exact_new_module_header(self):
        source = SOURCE.read_bytes()
        wrong = source.replace(b"native_explicit_assembly_source_input",
                               b"native_explicit_assembly_source_other", 1)
        for relative, function, role in (
            ("source_core_edit_link.hepta", "source_header", 70),
            ("source_sqlite_unit.hepta", "constructor_header", 59),
        ):
            program = assemble_program((ROOT / "examples/hia_bootstrap" / relative).read_bytes())
            with self.subTest(policy=relative):
                self.assertEqual(invoke(program, source, function, (0, len(source), role),
                                        output_bytes=128)[0], 1)
                self.assertEqual(invoke(program, wrong, function, (0, len(wrong), role),
                                        output_bytes=128)[0], 0)
                self.assertEqual(invoke(program, source, function, (0, 8, role),
                                        output_bytes=128)[0], 0)
                self.assertEqual(invoke(program, source, function, (len(source) + 1, 0, role),
                                        output_bytes=128)[0], 0)
                self.assertLessEqual(sum(len(block["ops"]) for fn in program.as_dict()["functions"]
                                         for block in fn["blocks"]), 8192)

    def test_nominal_compile_groups_keep_the_twelve_source_batch_limit(self):
        from tools import build_hia_core_edit as core
        labels = {**core.NOMINAL_IMAGE_LABELS, **core.NOMINAL_BUILD_IMAGES}
        common = {mapping[key] for mapping in (core.NOMINAL_COMPONENTS, core.NOMINAL_BUILD_SOURCES)
                  for key in labels}
        paths = sorted(common.union(*(set(value) for value in core.NOMINAL_CLI_IMAGES.values())))
        expected = [
            ["compile", "3", "nominal-%d" % (ordinal // 12),
             "unit-%d.hepta" % (ordinal % 12),
             path.removeprefix("examples/hia_bootstrap/")]
            for ordinal, path in enumerate(paths)]
        lines = (ROOT / "examples/hia_bootstrap/release_stage_sources.tsv").read_text().splitlines()
        actual = [line.split("\t") for line in lines if line.startswith("compile\t3\tnominal-")]
        self.assertEqual(actual, expected)
        self.assertIn("core_cli/source_input.hepta", [row[4] for row in actual])

    def test_release_dag_binds_full_presentation_to_every_edit_consumer(self):
        from tools import build_hia_core_edit as core
        from tools.generate_hia_release_core_recipe import CoreRecipe
        recipe = CoreRecipe().build()
        nodes = {identity: (operation, args, payload)
                 for operation, identity, args, payload in recipe.nodes if identity}
        def atoms(identity):
            operation, args, _payload = nodes[identity]
            if operation == 16:
                return [item for part in args for item in atoms(part)]
            return [identity]
        full = recipe.source_views[core.NOMINAL_COMPONENTS["public-presentation"]]
        narrow = recipe.source_views[core.NOMINAL_BUILD_SOURCES["public-presentation"]]
        explicit = recipe.source_views["examples/hia_bootstrap/core_cli/source_input.hepta"]
        build_role = core.NOMINAL_ADAPTER_ROLES["tools/hia_core_edit_build_object.S"][1]
        seen = set()
        for operation, _identity, args, _payload in recipe.nodes:
            if operation != 6:
                continue
            parts = atoms(args[2])
            header_operation, _header_args, header = nodes[parts[0]]
            if header_operation != 12 or not header.startswith(b"HIACELK1"):
                continue
            _magic, role, count = struct.unpack("<8s2Q", header)
            self.assertNotIn(role, seen)
            seen.add(role)
            bodies = parts[1 + count:]
            self.assertEqual(len(bodies), count)
            if role == build_role:
                self.assertIn(narrow, bodies)
                self.assertNotIn(full, bodies)
                self.assertIn(explicit, bodies)
            else:
                self.assertIn(full, bodies, "edit consumer lost full presentation: " + str(role))
                self.assertNotIn(narrow, bodies)
                self.assertNotIn(explicit, bodies)
        self.assertEqual(seen, {
            core.NOMINAL_ADAPTER_ROLES["tools/hia_core_edit_" + kind + ".S"][1]
            for kind in core.NOMINAL_CLI_IMAGES})

    def test_successor_frames_keep_the_original_constructor_frame_abis(self):
        from tests.test_hia_release_stage_plan import frame_request
        program = assemble_program((ROOT / "examples/hia_bootstrap/source_release_stage_plan.hepta").read_bytes())
        def frame(operation, ordinal, parts, auxiliary=0):
            wire = frame_request(2, operation, ordinal, parts, auxiliary=auxiliary)
            owners = [_Owner(-1, bytearray(wire)), _Owner(-2, bytearray(1 << 20)),
                      _Owner(-3, bytearray(65536))]
            struct.pack_into("<Q", owners[2].data, 0, 1)
            struct.pack_into("<Q", owners[2].data, 16, 1)
            machine = _Machine(program, 25000000, 64 << 20, None, 128)
            status = machine.invoke(program.as_dict()["functions"][0],
                                    [_View(owners[0], False), _View(owners[1], True),
                                     _View(owners[2], True)])[0]
            extent = struct.unpack_from("<Q", owners[2].data, 88)[0]
            return status, bytes(owners[1].data[:extent])
        for operation, ordinal, count, magic in (
            (4, 58, 1, b"HIACTIM1"), (5, 0, 23, b"HIACTLK1"),
            (7, 59, 1, b"HIACTIM1"), (6, 0, 24, b"HIACTLK1"),
        ):
            parts = [bytes([65 + index % 26]) * (index + 3) for index in range(count)]
            expected = (struct.pack("<8s2Q", magic, ordinal, len(parts[0])) + parts[0]
                        if count == 1 else struct.pack("<8s" + "Q" * count, magic,
                                                       *map(len, parts)) + b"".join(parts))
            with self.subTest(operation=operation, ordinal=ordinal):
                self.assertEqual(frame(operation, ordinal, parts), (0, expected))
                self.assertNotEqual(frame(operation, ordinal, parts, auxiliary=1)[0], 0)
        for operation, ordinal, count in ((6, 0, 23), (6, 1, 24), (7, 58, 1),
                                           (7, 59, 2), (4, 59, 1), (5, 0, 24)):
            self.assertNotEqual(frame(operation, ordinal, [b"x"] * count)[0], 0)
        self.assertLessEqual(sum(len(fn["blocks"]) for fn in program.as_dict()["functions"]), 1536)


class PackedSourceInputTests(unittest.TestCase):
    """The fifth image has the same whole-packet admission as the original four."""

    @classmethod
    def setUpClass(cls):
        from tools.build_hia_core_edit import PACKED_BUILD_IMAGES
        cls.names = tuple(PACKED_BUILD_IMAGES.values())
        cls.positions = (17, 18, 19, 20, 33)
        cls.program = assemble_program((ROOT / "examples/hia_bootstrap/source_core_packed_assets.hepta").read_bytes())
        embedder = assemble_program((ROOT / "examples/hia_bootstrap/elf_embed_image.hepta").read_bytes())
        cls.raw = [bytes([i + 1]) * (9 + i) for i in range(5)]
        cls.objects = [bytes(64) for _ in range(34)]
        cls.descriptors = []
        for position, name, raw in zip(cls.positions, cls.names, cls.raw):
            label = name.encode()
            wire = struct.pack("<8s3Q", b"HIAEMB01", len(label), len(raw), 0) + label + raw
            owners = [_Owner(-1, bytearray(wire)), _Owner(-2, bytearray(4096)),
                      _Owner(-3, bytearray(4096))]
            machine = _Machine(embedder, 25000000, 64 << 20, None, 128)
            extent = machine.invoke(embedder.as_dict()["functions"][0],
                                    [_View(owners[0], False), _View(owners[1], True),
                                     _View(owners[2], True)])[0]
            if not 0 < extent <= 4096:
                raise AssertionError("the existing HIA ELF wrapper rejected the fixture")
            cls.objects[position] = bytes(owners[1].data[:extent])
            encoder = zlib.compressobj(9, zlib.DEFLATED, -15, strategy=zlib.Z_FIXED)
            compressed = encoder.compress(raw) + encoder.flush()
            cls.descriptors.append(struct.pack("<QQ32s", len(raw), len(compressed),
                                                sha256(raw).digest()) + compressed)

    @classmethod
    def packet(cls, objects=None, descriptors=None):
        objects = cls.objects if objects is None else objects
        descriptors = cls.descriptors if descriptors is None else descriptors
        wire = struct.pack("<8s3Q", b"HIALNK01", len(objects), 6, 0) + b"_start"
        wire += b"".join(struct.pack("<Q", len(obj)) + obj for obj in objects)
        return struct.pack("<8sQ", b"HIACPA01", len(wire)) + wire + b"".join(descriptors)

    def run_packet(self, packet):
        work = _Owner(-3, bytearray(1114112))
        output = _Owner(-2, bytearray(65536))
        def run(wire):
            source = _Owner(-1, bytearray(wire))
            machine = _Machine(self.program, 25000000, 64 << 20, None, 128)
            return machine.invoke(self.program.as_dict()["functions"][0],
                                  [_View(source, False), _View(output, True),
                                   _View(work, True)])[0]
        self.assertEqual(run(struct.pack("<QQ", 1, 5) + b"build"), 0)
        struct.pack_into("<Q", work.data, 0, 1)
        status = run(packet)
        state, extent = (struct.unpack_from("<Q", work.data, at)[0] for at in (16, 88))
        return status, state, extent, bytes(output.data[:extent])

    def test_five_images_preserve_physical_ordinals_and_complete_native_author(self):
        from tools import generate_hia_core_packed_assets as generator
        from tools import build_hia_core_edit as core
        self.assertEqual(self.names, ("build_simd_subject", "build_simd_object",
                                     "build_scalar_subject", "build_scalar_object",
                                     "explicit_source_input"))
        labels = {**core.NOMINAL_IMAGE_LABELS, **core.NOMINAL_BUILD_IMAGES}
        common = {core.NOMINAL_BUILD_SOURCES[key]: label for key, label in labels.items()}
        payloads = {**common, **core.NOMINAL_CLI_IMAGES["build_object"]}
        self.assertEqual(tuple(list(payloads).index(path) + 2 for path in core.PACKED_BUILD_IMAGES),
                         self.positions)
        self.assertEqual(generator.render().encode(),
                         (ROOT / "examples/hia_bootstrap/source_core_packed_assets.hepta").read_bytes())
        functions = self.program.as_dict()["functions"]
        self.assertLessEqual(len(functions), 128)
        self.assertLessEqual(sum(len(fn["blocks"]) for fn in functions), 1536)
        self.assertLessEqual(sum(len(block["ops"]) for fn in functions for block in fn["blocks"]), 8192)
        status, state, extent, wire = self.run_packet(self.packet())
        self.assertEqual((status, state, extent), (0, 7, len(wire)))
        self.assertEqual(wire[:38], struct.pack("<8s3Q", b"HIALNK01", 34, 6, 0) + b"_start")
        at = 38
        for index, original in enumerate(self.objects):
            size = struct.unpack_from("<Q", wire, at)[0]
            obj = wire[at + 8:at + 8 + size]
            at += 8 + size
            if index not in self.positions:
                self.assertEqual(obj, original)
                continue
            slot = self.positions.index(index)
            sections = struct.unpack_from("<Q", obj, 40)[0]
            origin, length = struct.unpack_from("<QQ", obj, sections + 4 * 64 + 24)
            descriptor = obj[origin:origin + length]
            self.assertEqual(descriptor, self.descriptors[slot])
            raw, compressed, digest = struct.unpack_from("<QQ32s", descriptor)
            self.assertEqual((raw, compressed, digest),
                             (len(self.raw[slot]), len(descriptor) - 48, sha256(self.raw[slot]).digest()))
            self.assertEqual(zlib.decompress(descriptor[48:], -15), self.raw[slot])
        self.assertEqual(at, len(wire))

    def test_late_image_corruption_or_descriptor_inventory_never_publishes(self):
        def changed_descriptor(offset, value):
            changed = list(self.descriptors)
            raw = bytearray(changed[-1])
            raw[offset:offset + len(value)] = value
            changed[-1] = bytes(raw)
            return self.packet(descriptors=changed)
        wrong_digest = bytes([self.descriptors[-1][16] ^ 1])
        wrong_stream = bytes([self.descriptors[-1][48] ^ 1])
        wrong_image = list(self.objects)
        altered = bytearray(wrong_image[-1])
        altered[64] ^= 1
        wrong_image[-1] = bytes(altered)
        wrong_label = list(self.objects)
        wrong_label[-1] = wrong_label[-1].replace(b"explicit_source_input_start", b"explicit_source_other_start", 1)
        packets = {
            "fifth-digest": changed_descriptor(16, wrong_digest),
            "fifth-stream": changed_descriptor(48, wrong_stream),
            "missing-fifth": self.packet(descriptors=self.descriptors[:-1]),
            "extra-sixth": self.packet(descriptors=self.descriptors + self.descriptors[-1:]),
            "swapped-fourth-fifth": self.packet(descriptors=self.descriptors[:3] + self.descriptors[3:][::-1]),
            "fifth-image": self.packet(objects=wrong_image),
            "fifth-label": self.packet(objects=wrong_label),
            "fifth-raw-too-large": changed_descriptor(0, struct.pack("<Q", (1 << 20) + 1)),
            "fifth-compressed-too-large": changed_descriptor(8, struct.pack("<Q", (1 << 20) - 47)),
        }
        for name, packet in packets.items():
            with self.subTest(case=name):
                status, state, extent, published = self.run_packet(packet)
                self.assertNotEqual(status, 0)
                self.assertNotEqual(state, 7)
                self.assertEqual((extent, published), (0, b""))


class GenericWordAuthorTests(unittest.TestCase):
    def test_incomplete_helper_group_uses_the_original_checked_builder(self):
        from tools import generate_hia_cli_discovery_json as generator
        source = """
def ordinary(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    put(w, 0, word_load(s, 0))
    return word_load(w, 0)
def put(w:mutbuf, at:u64, value:u64) -> u64:
    word_store(w, at, value)
    return 0
"""
        program = verify_program(generator.document(source, word_memory=True))
        self.assertEqual(program.as_dict()["schema"], "hepta.hia.program.v9")
        owners = [_Owner(-1, bytearray(struct.pack("<Q", 42))), _Owner(-2, bytearray()),
                  _Owner(-3, bytearray(8))]
        machine = _Machine(program, 10000, 8 << 20, None, 128)
        self.assertEqual(machine.invoke(program.as_dict()["functions"][0],
                                       [_View(owners[0], False), _View(owners[1], True),
                                        _View(owners[2], True)]), [42])
        self.assertEqual(bytes(owners[2].data), struct.pack("<Q", 42))
        bad = source.replace("put(w, 0, word_load(s, 0))", "word_store(s, 0, 42)")
        with self.assertRaises(HIAProgramRejected):
            verify_program(generator.document(bad, word_memory=True))

    def test_every_complete_reviewed_helper_keeps_its_exact_body_guard(self):
        from tools import generate_hia_cli_discovery_json as generator
        authored, _metadata = generator.source_program()
        nodes = ast.parse(authored).body
        helpers = generator.current_linear_helpers(nodes)
        probe = "def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u64:\n    return record(0)\n"
        for name in helpers:
            changed = copy.deepcopy(list(helpers.values()))
            selected = next(node for node in changed if node.name == name)
            selected.body[-1] = ast.Return(value=ast.Constant(0))
            if ast.dump(selected) == ast.dump(helpers[name]):
                selected.body[-1] = ast.Return(value=ast.Constant(1))
            source = probe + "\n".join(ast.unparse(node) for node in changed)
            with self.subTest(helper=name):
                with self.assertRaisesRegex(ValueError, "linear helper body changed"):
                    generator.document(source, word_memory=True)
