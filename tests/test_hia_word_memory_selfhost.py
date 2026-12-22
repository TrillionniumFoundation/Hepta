"""Execute v9 word memory through both current native compiler layouts.

The keyword compiler's table and schema-state word must coexist. These tests
build fresh native images, execute their generated code and retain the existing
full-width borrowed ABI; they do not widen any compiler resource limit.
"""
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest

from tools.build_hia_selfhost_keyword_bundle import (
    ROOT, SOURCE_PATHS, compile_components, pack_components,
)
from tools.qualify_hia_selfhost import SOURCE, build_seed, compile_stage, digest, invoke
from tools.qualify_hia_word_memory import qualify_raw, qualify_refusals


def _state_read_source(*, byte_word_io=False):
    import ast
    from hepta.hia_agent_assembly import render_assembly
    from tools import generate_hia_selfhost as author
    nodes = ast.parse(author.source_program(byte_word_io=byte_word_io)).body
    names = author._source_function_names(nodes)
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args],
                             node.returns.id) for node in nodes}
    selected = [node for node in nodes if node.name == "state_get32"]
    if len(selected) != 1:
        raise ValueError("one actual compiler state read helper")
    node = selected[0]
    builder = author.Builder(node, names, signatures, author.total_scalar_functions(nodes))
    builder.statements(node.body)
    function = {"name": names[node.name], "params": [builder.param(value) for value in builder.params],
                "returns": [builder.returns], "effects": ["read", "write", "trap"],
                "entry": "b0", "blocks": builder.blocks}
    document = author.fold_authoring_constants(author.compact_authoring_cfg(
        {"schema": author.AUTHORING_SCHEMA, "module": "selfhost", "functions": [function]}))
    helper = render_assembly(document).encode()
    helper = helper[helper.index(b"fn "):]
    lines = ["hia-asm.v1 " + author.AUTHORING_SCHEMA + " selfhost",
             "fn f0(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)",
             "block start(s:readbuf,o:mutbuf,w:mutbuf)",
             '  zero:usize = const() {"value":0}',
             "  offset:u64 = buffer.load.u64.le(s,zero)",
             '  value:u64 = call(o,offset) {"function":"' + names[node.name] + '"}',
             '  result:u32 = int.cast(value) {"mode":"wrap"}',
             "  ret(result)", "end", ""]
    return "\n".join(lines).encode() + helper


def _state_read_layouts():
    return ([(0, size) for size in range(10)] +
            [(1, 4), (1, 5), (1, 8), (1, 9), (7, 10), (7, 11),
             (7, 14), (7, 15), (8, 11), (8, 12), (8, 15), (8, 16),
             ((1 << 32) - 1, 8), ((1 << 64) - 1, 8)])


class StateHeaderReadTests(unittest.TestCase):
    def test_actual_byte_and_word_state_reads_preserve_bounds_and_all_bytes(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import _Machine, _Owner, _View, HIAProgramTrap
        for byte_author in (True, False):
            checked = assemble_program(_state_read_source(byte_word_io=byte_author))
            entry = next(function for function in checked.as_dict()["functions"] if function["name"] == "f0")
            for at, size in _state_read_layouts():
                with self.subTest(byte_author=byte_author, offset=at, size=size):
                    initial = bytes((137 * index + 211) & 255 for index in range(size))
                    incoming = at.to_bytes(8, "little")
                    owners = [_Owner(-1, bytearray(incoming)), _Owner(-2, bytearray(initial)), _Owner(-3, bytearray())]
                    machine = _Machine(checked, 1000000, 16 << 20, None, 256)
                    try:
                        values = machine.invoke(entry, [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])
                    except HIAProgramTrap as error:
                        actual = machine.report("f0", "trapped", error=error)
                    else:
                        actual = machine.report("f0", "returned", values=values)
                    if at + 4 > size:
                        self.assertEqual(actual["status"], "trapped", actual)
                        self.assertEqual(actual["error"]["code"], "bounds", actual)
                    else:
                        self.assertEqual(actual["status"], "returned", actual)
                        self.assertEqual(actual["values"], [int.from_bytes(initial[at:at + 4], "little")], actual)
                    self.assertEqual(bytes(owners[0].data), incoming)
                    self.assertEqual(bytes(owners[1].data), initial)
                    self.assertEqual(bytes(owners[2].data), b"")


def _state_write_source(*, byte_word_io=False):
    import ast
    from hepta.hia_agent_assembly import render_assembly
    from tools import generate_hia_selfhost as author
    nodes = ast.parse(author.source_program(byte_word_io=byte_word_io)).body
    names = author._source_function_names(nodes)
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args],
                             node.returns.id) for node in nodes}
    selected = [node for node in nodes if node.name == "state_put32"]
    if len(selected) != 1:
        raise ValueError("one actual compiler state write helper")
    node = selected[0]
    builder = author.Builder(node, names, signatures, author.total_scalar_functions(nodes))
    builder.statements(node.body)
    function = {"name": names[node.name], "params": [builder.param(value) for value in builder.params],
                "returns": [builder.returns], "effects": ["read", "write", "trap"],
                "entry": "b0", "blocks": builder.blocks}
    document = author.fold_authoring_constants(author.compact_authoring_cfg(
        {"schema": author.AUTHORING_SCHEMA, "module": "selfhost", "functions": [function]}))
    helper = render_assembly(document).encode()
    helper = helper[helper.index(b"fn "):]
    lines = ["hia-asm.v1 " + author.AUTHORING_SCHEMA + " selfhost",
             "fn f0(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)",
             "block start(s:readbuf,o:mutbuf,w:mutbuf)",
             '  zero:usize = const() {"value":0}',
             '  eight:usize = const() {"value":8}',
             "  offset:u64 = buffer.load.u64.le(s,zero)",
             "  incoming:u64 = buffer.load.u64.le(s,eight)",
             '  value:u64 = call(o,offset,incoming) {"function":"' + names[node.name] + '"}',
             '  result:u32 = int.cast(value) {"mode":"wrap"}',
             "  ret(result)", "end", ""]
    return "\n".join(lines).encode() + helper


def _state_write_cases():
    for at, size in _state_read_layouts():
        for value in (0, 0xffffffff, 0x0123456789abcdef, 0xffffffffffffffff):
            initial = bytes((137 * index + 211) & 255 for index in range(size))
            expected = bytearray(initial)
            # This byte result includes the observable prefix on a short-view trap.
            count = min(4, max(0, size - at))
            if count:
                expected[at:at + count] = value.to_bytes(8, "little")[:count]
            yield at, size, value, initial, bytes(expected)


class StateHeaderWriteTests(unittest.TestCase):
    def test_actual_byte_and_word_state_writes_preserve_neighbors_and_trap_prefixes(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import _Machine, _Owner, _View, HIAProgramTrap
        for byte_author in (True, False):
            checked = assemble_program(_state_write_source(byte_word_io=byte_author))
            entry = next(function for function in checked.as_dict()["functions"] if function["name"] == "f0")
            for at, size, value, initial, expected in _state_write_cases():
                with self.subTest(byte_author=byte_author, offset=at, size=size, value=value):
                    incoming = at.to_bytes(8, "little") + value.to_bytes(8, "little")
                    owners = [_Owner(-1, bytearray(incoming)), _Owner(-2, bytearray(initial)), _Owner(-3, bytearray())]
                    machine = _Machine(checked, 1000000, 16 << 20, None, 256)
                    try:
                        values = machine.invoke(entry, [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])
                    except HIAProgramTrap as error:
                        actual = machine.report("f0", "trapped", error=error)
                    else:
                        actual = machine.report("f0", "returned", values=values)
                    if at + 4 > size:
                        self.assertEqual(actual["status"], "trapped", actual)
                        self.assertEqual(actual["error"]["code"], "bounds", actual)
                    else:
                        self.assertEqual(actual["status"], "returned", actual)
                        self.assertEqual(actual["values"], [0], actual)
                    self.assertEqual(bytes(owners[0].data), incoming)
                    self.assertEqual(bytes(owners[1].data), expected)
                    self.assertEqual(bytes(owners[2].data), b"")


@unittest.skipUnless(platform.system() == "Linux" and
                     platform.machine().lower() in {"x86_64", "amd64"} and
                     shutil.which("ld"), "Linux x86-64 native compiler required")
class WordMemorySelfhostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        destination = os.environ.get("HEPTA_HIA_WORD_MEMORY_SELFHOST_EVIDENCE")
        if destination:
            cls.directory = Path(destination).absolute()
            cls.directory.mkdir(parents=True, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-v9-layouts-")
            cls.addClassCleanup(temporary.cleanup)
            cls.directory = Path(temporary.name)
        seed, _ = build_seed(cls.directory)
        cls.source = SOURCE.read_bytes()
        cls.classic, _ = compile_stage(cls.directory, "B1", seed, cls.source,
                                      image_format="seed-shared")
        sources = {key: (ROOT / path).read_bytes() for key, path in SOURCE_PATHS.items()}
        images, _ = compile_components(cls.directory, "keyword", cls.classic, sources)
        cls.keyword, _, _, _ = pack_components(cls.directory, "keyword", images)

    def test_both_compilers_execute_word_semantics_and_full_width_borrowed_abi(self):
        for label, compiler in (("classic", self.classic), ("keyword", self.keyword)):
            with self.subTest(layout=label):
                output = self.directory / label
                output.mkdir()
                report = {"source_hashes": {}, "compiler_sha256": digest(compiler.read_bytes()),
                          "scope": "direct x86-64 and native selfhost borrowed-buffer ABI",
                          "llvm_or_rust_execution_qualified": False}
                original = qualify_raw(output, compiler, report)
                report["refusals"] = qualify_refusals(output, compiler, original)
                self.assertEqual(len(report["refusals"]), 9)
                self.assertEqual(report["raw"]["high_offset_calls"], 4)
                self.assertGreater(report["raw"]["high_offset"], 1 << 32)
                for row in report["raw"]["backends"]:
                    self.assertGreater(row["valid_calls"], 400)
                    self.assertGreater(row["trap_cases"], 60)
                    self.assertTrue(row["trap_store_output_unchanged"])
                report["passed"] = True
                (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")

    def test_keyword_compiler_reproduces_current_v9_selfhost_image(self):
        # The compiler now uses word operations itself. Both native layouts
        # must reproduce its complete current source, not an obsolete v8 tag.
        self.assertTrue(self.source.startswith(b"hia-asm.v1 hepta.hia.program.v9 "))
        image, _ = compile_stage(self.directory, "classic-from-keyword", self.keyword, self.source)
        self.assertEqual(image.read_bytes(), self.classic.read_bytes())

    def test_both_v9_compilers_preserve_v8_byte_program_behavior(self):
        source = (ROOT / "examples/hia_bootstrap/bytesum.hepta").read_bytes()
        self.assertTrue(source.startswith(b"hia-asm.v1 hepta.hia.program.v8 "))
        images = []
        data = bytes(range(256))
        expected = 5381
        for byte in data:
            expected = ((expected * 33) & 0xffffffff) ^ byte
        for label, compiler in (("classic", self.classic), ("keyword", self.keyword)):
            with self.subTest(layout=label):
                image, _ = compile_stage(self.directory, label + "-v8-bytesum", compiler, source)
                images.append(image.read_bytes())
                result, output = invoke(self.directory, label + "-v8-execution", image, data,
                                        capacity=1, workspace_size=1)
                self.assertEqual(result.get("status"), "returned", result)
                self.assertEqual(result.get("abi_status"), 0, result)
                self.assertEqual(result.get("core_u32"), expected, result)
                self.assertIs(result.get("source_unchanged"), True)
                self.assertEqual(output, bytes([expected & 0xff]))
        self.assertEqual(images[0], images[1])

    def test_both_compilers_preserve_actual_private_state_read_boundaries(self):
        helper_source = _state_read_source()
        observations = []
        for layout, compiler in (("classic", self.classic), ("keyword", self.keyword)):
            image, build = compile_stage(self.directory, layout + "-state-get32-helper", compiler, helper_source)
            for at, size in _state_read_layouts():
                with self.subTest(layout=layout, offset=at, size=size):
                    initial = bytes((137 * index + 211) & 255 for index in range(size))
                    result, output = invoke(self.directory, f"{layout}-state-get32-{at}-{size}", image,
                        at.to_bytes(8, "little"), capacity=size, workspace_size=0,
                        output_initial=initial, observe_trap_writes=True)
                    if at + 4 > size:
                        self.assertEqual(result.get("status"), "child_failed", result)
                        self.assertEqual(result.get("returncode"), -4, result)
                    else:
                        self.assertEqual(result.get("status"), "returned", result)
                        self.assertEqual(result.get("abi_status"), 0, result)
                        self.assertEqual(result.get("core_u32"), int.from_bytes(initial[at:at + 4], "little"), result)
                        self.assertIs(result.get("source_unchanged"), True)
                    self.assertEqual(output, initial)
                    self.assertTrue(result["shared_output_observation"]["available"], result)
                    self.assertTrue(result["shared_output_observation"]["unchanged"], result)
                    observations.append({"layout": layout, "offset": at, "size": size,
                                         "compilation": build, "native": result, "output_hex": output.hex()})
        self.assertEqual(len(observations), 48)
        (self.directory / "state-get32-observations.json").write_text(json.dumps(observations, indent=2) + "\n")

    def test_both_compilers_preserve_actual_private_state_write_boundaries(self):
        helper_source = _state_write_source()
        observations = []
        for layout, compiler in (("classic", self.classic), ("keyword", self.keyword)):
            image, build = compile_stage(self.directory, layout + "-state-put32-helper", compiler, helper_source)
            for at, size, value, initial, expected in _state_write_cases():
                with self.subTest(layout=layout, offset=at, size=size, value=value):
                    incoming = at.to_bytes(8, "little") + value.to_bytes(8, "little")
                    result, output = invoke(self.directory, f"{layout}-state-put32-{at}-{size}-{value}", image,
                        incoming, capacity=size, workspace_size=0,
                        output_initial=initial, observe_trap_writes=True)
                    if at + 4 > size:
                        self.assertEqual(result.get("status"), "child_failed", result)
                        self.assertEqual(result.get("returncode"), -4, result)
                    else:
                        self.assertEqual(result.get("status"), "returned", result)
                        self.assertEqual(result.get("abi_status"), 0, result)
                        self.assertEqual(result.get("core_u32"), 0, result)
                        self.assertIs(result.get("source_unchanged"), True)
                    self.assertEqual(output, expected)
                    self.assertTrue(result["shared_output_observation"]["available"], result)
                    self.assertEqual(result["shared_output_observation"]["unchanged"], expected == initial, result)
                    observations.append({"layout": layout, "offset": at, "size": size, "value": value,
                                         "compilation": build, "native": result, "output_hex": output.hex(),
                                         "expected_hex": expected.hex()})
        self.assertEqual(len(observations), 192)
        (self.directory / "state-put32-observations.json").write_text(json.dumps(observations, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()
