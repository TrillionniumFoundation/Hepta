"""Identifier character classification preserves the exact previous HIA routine."""
import ast
import ctypes
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools.generate_hia_selfhost import (
    AUTHORING_SCHEMA, Builder, compact_authoring_cfg, fold_authoring_constants, source_program,
)

# Exact pre-optimization routine after the existing private-state lowering.
# Keep the full routine so status, offsets, hashing and unchanged bytes compare.
PREVIOUS = "def identifier(s:readbuf, w:mutbuf) -> u64:\n    quoted = byte(w, 32)\n    begin = state_get32(w, 24) + quoted\n    size = state_get32(w, 0) - quoted - begin\n    if size == 0 or size > 128:\n        return fail(w, 67)\n    i = 0\n    h = 5381\n    c = 0\n    good = 0\n    while i < size:\n        c = byte(s, begin + i)\n        good = 0\n        if (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or c == 95:\n            good = 1\n        if i != 0 and c >= 48 and c <= 57:\n            good = 1\n        if good == 0:\n            return fail(w, 67)\n        h = ((h * 33) ^ c) & 4294967295\n        i = i + 1\n    if size >= 6:\n        if match(s, begin, 6, 6, 104871984914271, 0, 0, 0) == 1:\n            return fail(w, 67)\n    put(w, 456, begin)\n    put(w, 464, size)\n    put(w, 472, h)\n    return 0\n\n"
WORKSPACE = 512


@lru_cache(maxsize=1)
def sources():
    nodes = {node.name: node for node in ast.parse(source_program()).body}
    entry = ast.parse(
        "def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n"
        "    identifier(s, w)\n"
        "    return 0\n"
    ).body[0]
    result = {}
    for label, identifier in (("previous", ast.parse(PREVIOUS).body[0]),
                              ("candidate", nodes["identifier"])):
        available = {**nodes, "identifier": identifier}
        needed = {"identifier"}
        pending = ["identifier"]
        while pending:
            for child in ast.walk(available[pending.pop()]):
                if (isinstance(child, ast.Call)
                        and isinstance(child.func, ast.Name)
                        and child.func.id in available
                        and child.func.id not in needed):
                    needed.add(child.func.id)
                    pending.append(child.func.id)
        selected = [entry, identifier] + [
            node for name, node in available.items()
            if name in needed and name != "identifier"
        ]
        names = {node.name: "f" + str(i) for i, node in enumerate(selected)}
        signatures = {
            node.name: ([arg.annotation.id for arg in node.args.args],
                        node.returns.id)
            for node in selected
        }
        functions = []
        for node in selected:
            builder = Builder(node, names, signatures)
            builder.statements(node.body)
            functions.append(dict(
                name=names[node.name],
                params=[builder.param(param) for param in builder.params],
                returns=[builder.returns], effects=["read", "write", "trap"],
                entry="b0", blocks=builder.blocks,
            ))
        document = dict(schema=AUTHORING_SCHEMA,
                        module="identifier_probe", functions=functions)
        result[label] = render_assembly(
            fold_authoring_constants(compact_authoring_cfg(document))
        ).encode()
    return result


def buffers(name, quoted, *, offset=7, prior_error=0):
    token = b'"' + name + b'"' if quoted else name
    source = b"Q" * offset + token + b"Z" * 9
    work = bytearray((index * 73 + 19) & 255 for index in range(WORKSPACE))
    for at, value in ((0, offset + len(token)), (24, offset), (32, int(quoted)),
                      (40, prior_error), (104, 0)):
        work[at:at + 8] = value.to_bytes(8, "little")
    return source, b"output guard", bytes(work)


@lru_cache(maxsize=2)
def checked(label):
    return assemble_program(sources()[label])


def vm(label, source, output, work):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    program = checked(label)
    machine = _Machine(program, 4000000, 16 << 20, None, 128)
    owners = [_Owner(-1, bytearray(source)), _Owner(-2, bytearray(output)),
              _Owner(-3, bytearray(work))]
    result = machine.invoke(
        program.as_dict()["functions"][0],
        [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)],
    )
    return result, *(bytes(owner.data) for owner in owners)


class IdentifierSourceTests(unittest.TestCase):
    def test_VM_boundaries_preserve_complete_buffers_and_hashes(self):
        boundaries = (0, 47, 48, 57, 58, 63, 64, 65, 90, 91, 94, 95,
                      96, 97, 122, 123, 127, 128, 255)
        names = [b"", b"A", b"_", b"A" * 128, b"A" * 129,
                 b"_hia_x", b"_hia_", b"_HIA_x"]
        names += [bytes([value]) for value in boundaries]
        names += [b"A" + bytes([value]) for value in boundaries]
        for name in names:
            for quoted in (False, True):
                with self.subTest(name=name, quoted=quoted):
                    data = buffers(name, quoted)
                    self.assertEqual(vm("previous", *data), vm("candidate", *data))


class IdentifierNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        from tools.qualify_hia_selfhost import build_seed, compile_stage
        cls.folder = Path(tempfile.mkdtemp(prefix="hia-identifier-parity-"))
        seed, _ = build_seed(cls.folder)
        cls.images = {}
        for label, source in sources().items():
            image, _ = compile_stage(cls.folder, label, seed, source,
                                     image_format="seed-shared")
            raw = image.read_bytes()
            cls.images[label] = NativeHiaJsonImage(raw, sha256(raw).hexdigest())

    def compare(self, name, quoted, *, offset=7, prior_error=0):
        data = buffers(name, quoted, offset=offset, prior_error=prior_error)
        observations = []
        for label in ("previous", "candidate"):
            arrays = [ctypes.create_string_buffer(value) for value in data]
            result = self.images[label]._entry(
                arrays[0], len(data[0]), arrays[1], len(data[1]),
                arrays[2], len(data[2]),
            )
            observations.append((result, *(array.raw for array in arrays)))
        self.assertEqual(observations[0], observations[1])
        return observations[1]

    def test_every_byte_at_first_middle_and_last_position(self):
        for value in range(256):
            byte = bytes([value])
            for name in (byte + b"Ab", b"A" + byte + b"b", b"Ab" + byte):
                for quoted in (False, True):
                    with self.subTest(value=value, name=name, quoted=quoted):
                        self.compare(name, quoted)

    def test_length_offsets_reserved_prefix_and_prior_error(self):
        reserved = (104871984914271).to_bytes(6, "little")
        names = [b"", b"_", b"A", b"0", b"A" * 127, b"A" * 128,
                 b"A" * 129, reserved, reserved + b"name",
                 reserved[:-1], reserved[:-1] + b"X",
                 b"A0_", b"Z9a", b"a.", b"a-", b"\xff" * 128]
        for name in names:
            for quoted in (False, True):
                for offset in (0, 7, 257):
                    for prior_error in (0, 41):
                        with self.subTest(name=name, quoted=quoted,
                                          offset=offset, prior_error=prior_error):
                            self.compare(name, quoted, offset=offset,
                                         prior_error=prior_error)


if __name__ == "__main__":
    unittest.main()

