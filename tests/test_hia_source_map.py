"""Exact original spans, error context and live loan provenance."""
from copy import deepcopy
from hashlib import sha256
import unittest
from hepta.hia_agent_assembly import assemble_program, assemble_program_with_map, diagnose_assembly

SOURCE = """# Original UTF-8 注释
hia-asm.v2 hepta.hia.program.v9 mapped
fn f(x:u8) -> (u8) effects() entry(start)
block start(*)
  three:u8 = const 3
  result:u8 = int.add.wrap(x,three)
  ret(result)
end
"""


def duplicate_function_source(version=2, *, invalid_type=False):
    """Keep two original declarations distinct despite their repeated name."""
    declaration = ("fn calculate(x:u8) -> (u8) effects() entry(start)\n"
                   "block start(x:u8)\n  ret(x)\nend\n")
    second = declaration.replace("x:u8", "x:UNKNOWN", 1) if invalid_type else declaration
    prefix = "# 原始函数位置\n" if version == 2 else ""
    source = prefix + "hia-asm.v" + str(version) + " hepta.hia.program.v9 repeated\n" + declaration + second
    return source.replace("\n", "\r\n").encode(), 6 + (version == 2)


def structural_refusal_sources(version=2):
    """Actual earlier shape refusals, with distinct structural definitions."""
    cases = (
        ("block", "E_HIA_CFG", 7, "/blocks/2", ["/blocks/1"],
         "fn calculate(x:u8) -> (u8) effects() entry(start)\n"
         "block start(x:u8)\n  jump next(x)\n"
         "block next(y:u8)\n  ret(y)\n"
         "block next(z:UNKNOWN)\n  ret(z)\nend\n"),
        ("formals", "E_HIA_SSA", 2, "/params/1", ["/params/0"],
         "fn calculate(x:u8,x:u8) -> (u8) effects() entry(start)\n"
         "block start(x:u8,x:u8)\n  ret(x)\nend\n"),
        ("block-values", "E_HIA_SSA", 5, "/blocks/1/params/1", ["/blocks/1/params/0"],
         "fn calculate(x:u8) -> (u8) effects() entry(start)\n"
         "block start(x:u8)\n  jump next(x,x)\n"
         "block next(y:u8,y:u8)\n  ret(y)\nend\n"),
        ("outputs", "E_HIA_SSA", 4, "/blocks/0/ops/0/out/1", ["/blocks/0/ops/0/out/0"],
         "fn calculate(x:u8) -> (u8) effects() entry(start)\n"
         "block start(x:u8)\n  y:u8,y:u8 = const() {\"value\":1}\n  ret(y)\nend\n"),
        ("shape-order", "E_HIA_SSA", 6, "/blocks/0/ops/2/out/1", ["/blocks/0/ops/2/out/0"],
         "fn calculate(x:u8) -> (u8) effects() entry(start)\n"
         "block start(x:u8)\n  a:u8 = const() {\"value\":1}\n"
         "  a:u8 = const() {\"value\":2}\n  z:u8,z:u8 = const() {\"value\":3}\n  ret(z)\nend\n"),
    )
    prefix = "# 原始定义位置\n" if version == 2 else ""
    for label, code, line, path, related, body in cases:
        source = prefix + "hia-asm.v" + str(version) + " hepta.hia.program.v9 repeated\n" + body
        yield {"label": label, "code": code, "line": line + (version == 2),
               "path": "/functions/0" + path,
               "related": ["/functions/0" + item for item in related],
               "source": source.replace("\n", "\r\n").encode()}


def loan_refusal_sources(version=2):
    """Only capabilities known to the refusing checker belong in related spans."""
    cases = (
        ("parent-end", "E_HIA_LOAN", 7, {"parent", "child"},
         "fn calculate(n:usize) -> () effects(alloc,trap) entry(start)\n"
         "block start(n:usize)\n  owner:buffer = buffer.new(n)\n"
         "  parent:mutbuf = borrow.mut(owner)\n  child:readbuf = borrow.read(parent)\n"
         "  _ = loan.end(parent)\n  ret()\nend\n"),
        ("wrong-return", "E_HIA_LOAN", 4, {"left", "right"},
         "fn calculate(left:readbuf,right:readbuf,spare:readbuf) -> (readbuf) effects() entry(start) return_loans([\"left\"])\n"
         "block start(left:readbuf,right:readbuf,spare:readbuf)\n  ret(right)\nend\n"),
        ("live-return", "E_HIA_RESOURCE", 8, {"owner", "reader"},
         "fn calculate(n:usize) -> () effects(alloc,trap) entry(start)\n"
         "block start(n:usize)\n  owner:buffer = buffer.new(n)\n"
         "  reader:readbuf = borrow.read(owner)\n  consumed:buffer = buffer.new(n)\n"
         "  _ = owner.drop(consumed)\n  ret()\nend\n"),
        ("dropped-edge", "E_HIA_RESOURCE", 6, {"reader"},
         "fn calculate(n:usize) -> () effects(alloc,trap) entry(start)\n"
         "block start(n:usize)\n  owner:buffer = buffer.new(n)\n"
         "  reader:readbuf = borrow.read(owner)\n  jump next(owner)\n"
         "block next(moved:buffer)\n  _ = owner.drop(moved)\n  ret()\nend\n"),
    )
    prefix = "# 原始借用位置\n" if version == 2 else ""
    for label, code, line, values, body in cases:
        source = prefix + "hia-asm.v" + str(version) + " hepta.hia.program.v9 loans\n" + body
        yield {"label": label, "code": code, "line": line + (version == 2),
               "values": values, "source": source.replace("\n", "\r\n").encode()}


class SourceMapTests(unittest.TestCase):
    def test_duplicate_block_and_parameter_definitions_keep_exact_structural_positions(self):
        for version in (1, 2):
            for case in structural_refusal_sources(version):
                with self.subTest(version=version, case=case["label"]):
                    diagnostic = diagnose_assembly(case["source"])["diagnostic"]
                    self.assertEqual(diagnostic["code"], case["code"])
                    self.assertEqual(diagnostic["line"], case["line"])
                    self.assertEqual(diagnostic["span"]["path"], case["path"])
                    self.assertEqual([row["path"] for row in diagnostic["related"]], case["related"])
                    for span in [diagnostic["span"], *diagnostic["related"]]:
                        token = case["source"][span["byte_start"]:span["byte_end"]].decode()
                        line = case["source"].decode().splitlines()[span["line"] - 1]
                        self.assertEqual(token, line[span["column"] - 1:span["end_column"] - 1])
                        if case["label"] != "block":
                            self.assertEqual(token, "x" if case["label"] == "formals" else
                                             "z" if case["label"] == "shape-order" else "y")

    def test_loan_related_spans_retain_actual_children_origins_and_unreleased_values(self):
        for version in (1, 2):
            for case in loan_refusal_sources(version):
                with self.subTest(version=version, case=case["label"]):
                    diagnostic = diagnose_assembly(case["source"])["diagnostic"]
                    self.assertEqual(diagnostic["code"], case["code"])
                    self.assertEqual(diagnostic["line"], case["line"])
                    self.assertEqual({row.get("value") for row in diagnostic["related"]}, case["values"])
                    for span in diagnostic["related"]:
                        self.assertEqual(case["source"][span["byte_start"]:span["byte_end"]].decode(), span["value"])

    def test_local_duplicate_positions_do_not_join_same_named_functions(self):
        first = (b"fn calculate(x:u8) -> (u8) effects() entry(start)\r\n"
                 b"block start(x:u8)\r\n  ret(x)\r\nend\r\n")
        for case in structural_refusal_sources(1):
            with self.subTest(case=case["label"]):
                header, body = case["source"].split(b"\r\n", 1)
                diagnostic = diagnose_assembly(header + b"\r\n" + first + body)["diagnostic"]
                self.assertEqual(diagnostic["code"], case["code"])
                self.assertEqual(diagnostic["line"], case["line"] + 4)
                self.assertEqual(diagnostic["span"]["path"], case["path"].replace("/functions/0", "/functions/1"))
                self.assertEqual([row["path"] for row in diagnostic["related"]],
                                 [path.replace("/functions/0", "/functions/1") for path in case["related"]])

    def test_second_same_named_function_shape_error_has_its_original_structural_position(self):
        for version in (1, 2):
            with self.subTest(version=version):
                source, line = duplicate_function_source(version, invalid_type=True)
                diagnostic = diagnose_assembly(source)["diagnostic"]
                self.assertEqual(diagnostic["code"], "E_HIA_TYPE")
                self.assertEqual(diagnostic["line"], line)
                self.assertEqual(diagnostic["span"]["path"], "/functions/1")
                self.assertEqual(diagnostic["core_location"]["function_index"], 1)
                self.assertEqual(diagnostic["related"], [])
                span = diagnostic["span"]
                self.assertIn(b"x:UNKNOWN", source[span["byte_start"]:span["byte_end"]])

    def test_duplicate_function_points_to_first_repetition_and_original_declaration(self):
        for version in (1, 2):
            with self.subTest(version=version):
                source, line = duplicate_function_source(version)
                # A later malformed declaration must not displace the first
                # repeated function, which the checker already refuses.
                source += b"fn calculate(x:UNKNOWN) -> (u8) effects() entry(start)\r\nblock start(x:UNKNOWN)\r\n  ret(x)\r\nend\r\n"
                diagnostic = diagnose_assembly(source)["diagnostic"]
                self.assertEqual(diagnostic["code"], "E_HIA_NAME")
                self.assertEqual(diagnostic["line"], line)
                self.assertEqual(diagnostic["span"]["path"], "/functions/1")
                self.assertEqual(diagnostic["core_location"]["function_index"], 1)
                self.assertEqual([row["path"] for row in diagnostic["related"]], ["/functions/0"])
                self.assertEqual([row["line"] for row in diagnostic["related"]], [line - 4])
                for span in [diagnostic["span"], *diagnostic["related"]]:
                    self.assertEqual(source[span["byte_start"]:span["byte_end"]],
                                     b"fn calculate(x:u8) -> (u8) effects() entry(start)")

    def test_all_ids_and_value_uses_bind_exact_original_utf8_crlf(self):
        raw = SOURCE.replace("\n","\r\n").encode()
        core, mapping = assemble_program_with_map(raw,source_name="source.hepta")
        self.assertEqual(mapping["core_sha256"],core.sha256)
        self.assertEqual(mapping["source_sha256"],sha256(raw).hexdigest())
        rows=mapping["nodes"]
        for kind in ("function","block","instruction","terminator","value_definition","value_use"):
            self.assertTrue(any(row["kind"]==kind for row in rows),kind)
        lines=raw.decode().split("\n")
        for row in rows:
            token=lines[row["line"]-1][row["column"]-1:row["end_column"]-1]
            self.assertEqual(raw[row["byte_start"]:row["byte_end"]].decode(),token,row)
        parameter=next(r for r in rows if r["kind"]=="expanded_value_definition")
        origin=next(r for r in rows if r["path"]==parameter["origin_path"])
        self.assertEqual(origin["value"],"x")
        self.assertEqual(origin["line"],3)

    def test_maps_are_separate_detached_and_cannot_change_core(self):
        core,mapping=assemble_program_with_map(SOURCE)
        snapshot=deepcopy(mapping)
        mapping["nodes"].clear()
        other,fresh=assemble_program_with_map(SOURCE)
        self.assertEqual(core.canonical_bytes,other.canonical_bytes)
        self.assertEqual(fresh,snapshot)
        self.assertEqual(core.canonical_bytes,assemble_program(SOURCE).canonical_bytes)

    def test_instruction_type_error_has_exact_position_and_operand_origins(self):
        invalid=SOURCE.replace("result:u8 = int.add.wrap(x,three)","result:bool = int.add.wrap(x,three)")
        diagnostic=diagnose_assembly(invalid,source_name="bad.hepta")["diagnostic"]
        self.assertEqual(diagnostic["line"],6)
        self.assertEqual(diagnostic["column"],3)
        self.assertEqual(diagnostic["source_name"],"bad.hepta")
        self.assertTrue(any(r.get("value")=="three" and r["line"]==5 for r in diagnostic["related"]))

    def test_conflicting_mutable_borrow_points_to_live_shared_borrow(self):
        source="""hia-asm.v1 hepta.hia.program.v9 loans
fn f(n:usize) -> () effects(alloc,read,write,trap) entry(start)
block start(n:usize)
  owner:buffer = buffer.new(n)
  reader:readbuf = borrow.read(owner)
  writer:mutbuf = borrow.mut(owner)
  _ = loan.end(reader)
  _ = loan.end(writer)
  _ = owner.drop(owner)
  ret()
end
"""
        result=diagnose_assembly(source)
        self.assertFalse(result["accepted"])
        diagnostic=result["diagnostic"]
        self.assertEqual(diagnostic["code"],"E_HIA_LOAN")
        self.assertEqual(diagnostic["line"],6)
        self.assertTrue(any(r.get("value")=="reader" and r["line"]==5 for r in diagnostic["related"]))

    def test_repeated_definition_points_to_first_refused_definition_not_later_copies(self):
        source = """hia-asm.v1 hepta.hia.program.v9 repeated
fn f(x:u8) -> (u8) effects() entry(start)
block start(x:u8)
  duplicate:u8 = const() {"value":1}
  duplicate:u8 = const() {"value":2}
  duplicate:u8 = const() {"value":3}
  ret(duplicate)
end
"""
        for wire in (source, source.replace("hia-asm.v1", "hia-asm.v2").replace("\n", "\r\n")):
            with self.subTest(header=wire.splitlines()[0]):
                diagnostic = diagnose_assembly(wire)["diagnostic"]
                self.assertEqual(diagnostic["code"], "E_HIA_SSA")
                self.assertEqual(diagnostic["line"], 5)
                self.assertEqual(diagnostic["span"]["path"], "/functions/0/blocks/0/ops/1/out/0")
                self.assertEqual([row["line"] for row in diagnostic["related"]], [4])
                raw = wire.encode()
                span = diagnostic["span"]
                self.assertEqual(raw[span["byte_start"]:span["byte_end"]], b"duplicate")

    def test_duplicate_definition_keeps_block_and_expanded_entry_origins(self):
        sources = (
            ("""hia-asm.v2 hepta.hia.program.v9 repeated_entry
fn f(x:u8) -> (u8) effects() entry(start)
block start(*)
  x:u8 = const 1
  x:u8 = const 2
  ret(x)
end
""", 4, "/functions/0/blocks/0/ops/0/out/0", {2, 3}),
            ("""hia-asm.v2 hepta.hia.program.v9 repeated_block
fn f(x:u8) -> (u8) effects() entry(start)
block start(*)
  duplicate:u8 = const 1
  jump next(duplicate)
block next(duplicate:u8)
  duplicate:u8 = const 2
  ret(duplicate)
end
""", 6, "/functions/0/blocks/1/params/0", {4}),
            ("""hia-asm.v2 hepta.hia.program.v9 repeated_expansion
fn f(x:u8) -> (u8) effects() entry(start)
block earlier(y:u8)
  x:u8 = const 1
  jump start(x)
block start(*)
  ret(x)
end
""", 6, "/functions/0/blocks/1/params/0", {2, 4}),
        )
        for source, line, path, origins in sources:
            with self.subTest(path=path):
                diagnostic = diagnose_assembly(source)["diagnostic"]
                self.assertEqual(diagnostic["code"], "E_HIA_SSA")
                self.assertEqual(diagnostic["line"], line)
                self.assertEqual(diagnostic["span"]["path"], path)
                self.assertEqual({row["line"] for row in diagnostic["related"]}, origins)

    def test_repeated_function_spelling_does_not_merge_definition_inventories(self):
        source = """hia-asm.v2 hepta.hia.program.v9 repeated_function
fn f(x:u8) -> (u8) effects() entry(start)
block start(*)
  duplicate:u8 = const 1
  ret(duplicate)
end
fn f(x:u8) -> (u8) effects() entry(start)
block start(*)
  duplicate:u8 = const 2
  duplicate:u8 = const 3
  duplicate:u8 = const 4
  ret(duplicate)
end
"""
        diagnostic = diagnose_assembly(source)["diagnostic"]
        self.assertEqual(diagnostic["code"], "E_HIA_SSA")
        self.assertEqual(diagnostic["line"], 10)
        self.assertEqual(diagnostic["span"]["path"], "/functions/1/blocks/0/ops/1/out/0")
        self.assertEqual([row["line"] for row in diagnostic["related"]], [9])


    def test_complete_large_map_pages_include_wire_overhead(self):
        from hepta.hia_agent_store import wire
        from hepta.hia_source_map import publish_source_map
        import json

        class Store:
            def __init__(self):
                self.documents = {}
            def json(self, value, kind):
                raw = wire(value)
                reference = {"id": "p" + str(len(self.documents)),
                             "sha256": sha256(raw).hexdigest(),
                             "uri": "hia://maps/" + str(len(self.documents))}
                self.documents[reference["id"]] = raw
                return reference

        operations = ["  one:u8 = const 1"]
        previous = "x"
        for number in range(600):
            name = "value" + str(number)
            operations.append("  " + name + ":u8 = int.add.wrap(" + previous + ",one)")
            previous = name
        source = ("hia-asm.v2 hepta.hia.program.v9 large\n"
                  "fn f(x:u8) -> (u8) effects() entry(start)\n"
                  "block start(*)\n" + "\n".join(operations)
                  + "\n  ret(" + previous + ")\nend\n")
        _, mapping = assemble_program_with_map(source, source_name="完整.hepta")
        store = Store()
        reference = publish_source_map(store, mapping)
        index = json.loads(store.documents[reference["id"]])
        self.assertGreater(len(index["pages"]), 1)
        rows = []
        for page_ref in index["pages"]:
            raw = store.documents[page_ref["id"]]
            self.assertLessEqual(len(raw), 256 * 1024)
            self.assertEqual(sha256(raw).hexdigest(), page_ref["sha256"])
            page = json.loads(raw)
            self.assertEqual(page["source_sha256"], mapping["source_sha256"])
            self.assertEqual(page["core_sha256"], mapping["core_sha256"])
            rows.extend(page["nodes"])
        self.assertEqual(rows, mapping["nodes"])
        self.assertEqual(index["node_count"], len(rows))
        self.assertTrue(index["complete"])
        self.assertLessEqual(len(store.documents[reference["id"]]), 256 * 1024)

    def test_plain_and_mapped_syntax_keep_fresh_equal_documents(self):
        from hepta.hia_agent_assembly import _parse_assembly_document
        samples = (
            SOURCE,
            SOURCE.replace("\n", "\r\n").encode(),
            "hia-asm.v1 hepta.hia.program.v9 exits\n"
            "fn stop(x:bool) -> () effects(trap) entry(first)\n"
            "block first(x:bool)\n  branch x left() right()\n"
            "block left()\n  jump done()\n"
            "block right()\n  trap overflow\n"
            "block done()\n  ret()\nend\n",
        )
        for source in samples:
            with self.subTest(source=str(source)[:60]):
                locations = []
                plain = _parse_assembly_document(source)
                mapped = _parse_assembly_document(source, locations=locations)
                self.assertEqual(plain, mapped)
                self.assertIsNot(plain, mapped)
                self.assertTrue(locations)
                raw = source.encode() if isinstance(source, str) else source
                lines = raw.decode().split("\n")
                for span in locations:
                    self.assertEqual(raw[span["byte_start"]:span["byte_end"]].decode(),
                                     lines[span["line"] - 1][span["column"] - 1:span["end_column"] - 1])
                # Each syntax document remains detached, even before any Core
                # authority is requested. Mapping is not a parsed-document cache.
                plain["functions"][0]["name"] = "changed_by_caller"
                self.assertEqual(_parse_assembly_document(source), mapped)

    def test_plain_core_refusals_rebuild_the_same_complete_original_locations(self):
        from unittest.mock import patch
        from hepta import hia_agent_assembly as assembly
        from hepta.hia_program import HIAProgramRejected
        from hepta.hia_diagnostics import assembly_rejection
        sources = (
            SOURCE.replace("result:u8 = int.add.wrap", "result:bool = int.add.wrap"),
            SOURCE.replace("result:u8 = int.add.wrap", "result:u8 = not.a.real.op"),
        )
        verifier = assembly.verify_program
        admitted_inputs = []

        def fresh_verify(document):
            admitted_inputs.append(document)
            return verifier(document)

        with patch.object(assembly, "verify_program", side_effect=fresh_verify):
            for source in sources:
                observations = []
                for operation in (assembly.assemble_program, assembly.assemble_program_with_map):
                    with self.assertRaises(HIAProgramRejected) as caught:
                        operation(source, source_name="原始.hepta")
                    observations.append(assembly_rejection(caught.exception))
                self.assertEqual(observations[0], observations[1])
                self.assertEqual(observations[0]["diagnostic"]["phase"], "core_verification")
                self.assertEqual(observations[0]["diagnostic"]["line"], 6)
        self.assertEqual(len(admitted_inputs), 4)
        self.assertEqual(len({id(value) for value in admitted_inputs}), 4)


if __name__ == "__main__":
    unittest.main()
