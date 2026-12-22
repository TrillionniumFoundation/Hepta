"""Exact original spans, error context and live loan provenance."""
from copy import deepcopy
from hashlib import sha256
import unittest
from unittest.mock import patch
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


def returned_loan_span_sources():
    """Valid returned-loan JSON tokens retain actual list indices and spelling."""
    variants = (
        ("escaped-first", r'["\u0070","q"]', ["p", "q"],
         [br"\u0070", b"q"]),
        ("null-before-and-between", r'[null,"\u0070",null,"q"]',
         [None, "p", None, "q"], [b"null", br"\u0070", b"null", b"q"]),
        ("both-escaped", r'["\u0070","\u0071"]', ["p", "q"],
         [br"\u0070", br"\u0071"]),
    )
    for version in (1, 2):
        for revision in (8, 9):
            for label, spelling, origins, tokens in variants:
                returns = ",".join("u8" if value is None else "readbuf" for value in origins)
                values = ",".join("x" if value is None else value for value in origins)
                params = "p:readbuf,q:readbuf,x:u8"
                source = ("# 归还借用原始位置\n" if version == 2 else "")
                source += (f"hia-asm.v{version} hepta.hia.program.v{revision} loan_spans\n"
                           f"\tfn\u2003identity({params}) -> ({returns}) effects() entry(start) "
                           f"return_loans({spelling})\n"
                           f"block start({'*' if version == 2 else params})\n"
                           f"  ret({values})\nend\n")
                for ending in ("lf", "crlf", "eof"):
                    text = source.replace("\n", "\r\n") if ending == "crlf" else source
                    if ending == "eof":
                        text = text.removesuffix("\n")
                    yield {"label": (version, revision, label, ending),
                           "source": text.encode("utf-8"),
                           "origins": origins, "tokens": tokens}


def returned_loan_refusal_sources():
    """Escaped spellings do not admit invalid names or change loan authority."""
    for case in returned_loan_span_sources():
        version, revision, variant, ending = case["label"]
        if variant != "escaped-first" or ending != "lf":
            continue
        source = case["source"]
        for label, raw, code, phase in (
                ("escaped-space", source.replace(br"\u0070", br"\u0020"),
                 "E_HIA_ASSEMBLY", "syntax"),
                ("unpaired-surrogate", source.replace(br"\u0070", br"\ud800"),
                 "E_HIA_ASSEMBLY", "syntax"),
                ("unknown-origin", source.replace(br"\u0070", br"\u007a"),
                 "E_HIA_LOAN", "core_verification"),
                ("wrong-return", source.replace(b"ret(p,q)", b"ret(q,p)"),
                 "E_HIA_LOAN", "core_verification")):
            yield {"label": (version, revision, label), "source": raw,
                   "code": code, "phase": phase}


def cfg_refusal_sources(version=2):
    """Existing edge refusals must identify their own original terminator."""
    cases = (
        ("missing-target", "x:u8", "jump absent(x)", "jump to missing block"),
        ("entry-before-arity", "x:u8", "jump start(x,x)",
         "entry cannot have incoming CFG edges; use a loop header"),
        ("edge-arity", "x:u8", "jump next(x,x)", "edge arity differs from block parameters"),
        ("branch-else-target", "x:u8,flag:bool", "branch flag next(x) absent(x)",
         "jump to missing block"),
        ("branch-first-edge-priority", "x:u8,flag:bool", "branch flag next(x,x) start(x,flag)",
         "edge arity differs from block parameters"),
    )
    prefix = "# 原始控制流位置\n" if version == 2 else ""
    for label, params, term, message in cases:
        source = (prefix + "hia-asm.v" + str(version) + " hepta.hia.program.v9 edges\n"
                  "fn calculate(" + params + ") -> (u8) effects() entry(start)\n"
                  "block start(" + ("*" if version == 2 else params) + ")\n"
                  "  " + term + "\nblock next(y:u8)\n  ret(y)\nend\n")
        yield {"label": label, "code": "E_HIA_CFG", "message": message,
               "line": 4 + (version == 2), "path": "/functions/0/blocks/0/term",
               "arguments": [0, True] if "flag" in params else [0],
               "source": source.replace("\n", "\r\n").encode()}


class SourceMapTests(unittest.TestCase):
    def test_cfg_shape_refusals_select_original_terminators_and_keep_priority(self):
        for version in (1, 2):
            for case in cfg_refusal_sources(version):
                for raw in (case["source"], case["source"].replace(b"\r\n", b"\n")):
                    with self.subTest(version=version, case=case["label"], crlf=b"\r" in raw):
                        diagnostic = diagnose_assembly(raw)["diagnostic"]
                        self.assertEqual(diagnostic["code"], case["code"])
                        self.assertEqual(diagnostic["message"], case["code"] + ": " + case["message"])
                        self.assertEqual(diagnostic["line"], case["line"])
                        self.assertEqual(diagnostic["span"]["path"], case["path"])
                        self.assertEqual(diagnostic["source_sha256"], sha256(raw).hexdigest())
                        self.assertEqual(diagnostic["related"], [])
                        span = diagnostic["span"]
                        self.assertEqual(raw[span["byte_start"]:span["byte_end"]].decode(),
                                         raw.decode().splitlines()[case["line"] - 1].strip())

    def test_cfg_shape_refusal_does_not_merge_same_named_functions(self):
        first = (b"fn calculate(x:u8) -> (u8) effects() entry(start)\r\n"
                 b"block start(x:u8)\r\n  ret(x)\r\nend\r\n")
        for case in cfg_refusal_sources(1):
            with self.subTest(case=case["label"]):
                header, body = case["source"].split(b"\r\n", 1)
                raw = header + b"\r\n" + first + body
                diagnostic = diagnose_assembly(raw)["diagnostic"]
                self.assertEqual(diagnostic["code"], case["code"])
                self.assertEqual(diagnostic["line"], case["line"] + 4)
                self.assertEqual(diagnostic["span"]["path"], "/functions/1/blocks/0/term")
                self.assertEqual(diagnostic["core_location"]["function_index"], 1)

    def test_earlier_shape_refusal_still_precedes_invalid_cfg_edge(self):
        case = next(cfg_refusal_sources(2))
        raw = case["source"].replace(b"next(y:u8)", b"next(y:UNKNOWN)")
        diagnostic = diagnose_assembly(raw)["diagnostic"]
        self.assertEqual(diagnostic["code"], "E_HIA_TYPE")
        self.assertEqual(diagnostic["span"]["path"], "/functions/0")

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
        for case in returned_loan_span_sources():
            with self.subTest(returned_loan=case["label"]):
                raw = case["source"]
                checked, source_map = assemble_program_with_map(raw)
                self.assertEqual(checked.canonical_bytes, assemble_program(raw).canonical_bytes)
                rows = [row for row in source_map["nodes"] if row["kind"] == "returned_loan_origin"]
                self.assertEqual([row["path"] for row in rows],
                                 [f"/functions/0/return_loans/{i}" for i in range(len(case["origins"]))])
                self.assertEqual([row.get("value") for row in rows], case["origins"])
                self.assertEqual([raw[row["byte_start"]:row["byte_end"]] for row in rows], case["tokens"])
                for row in rows:
                    line = raw.decode("utf-8").split("\n")[row["line"] - 1]
                    self.assertEqual(raw[row["byte_start"]:row["byte_end"]].decode("utf-8"),
                                     line[row["column"] - 1:row["end_column"] - 1])
        for case in returned_loan_refusal_sources():
            with self.subTest(returned_loan_refusal=case["label"]):
                report = diagnose_assembly(case["source"])
                self.assertFalse(report["accepted"])
                self.assertFalse(report["native_artifact_created"])
                self.assertFalse(report["safety_certificate"])
                self.assertEqual(report["diagnostic"]["code"], case["code"])
                self.assertEqual(report["diagnostic"]["phase"], case["phase"])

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

NORMALIZATION_SOURCE = """# 原始 UTF-8 normalization source
hia-asm.v2 hepta.hia.program.v9 normalization
exports(transform)
fn helper(x:u8) -> (u8) effects() entry(start)
block start(*)
  three:u8 = const 3 # 精确常量位置
  result:u8 = int.add.wrap(x,three)
  ret(result)
end
fn transform(x:u8) -> (u8) effects() entry(start)
block start(*)
  twice:u8 = int.add.wrap(x,x)
  result:u8 = call helper(twice) # 精确调用位置
  ret(result)
end
"""



class NormalizationProvenanceTests(unittest.TestCase):
    def captured(self, source=None):
        from hepta.hia_agent_assembly import render_assembly
        raw = (NORMALIZATION_SOURCE.replace("\n", "\r\n").encode("utf-8")
               if source is None else source)
        checked, original = assemble_program_with_map(raw, source_name="原文.hepta")
        canonical_raw = render_assembly(checked).encode("utf-8")
        migrated, canonical = assemble_program_with_map(
            canonical_raw, source_name="<canonical>")
        self.assertEqual(checked.canonical_bytes, migrated.canonical_bytes)
        return raw, canonical_raw, checked, original, canonical

    def test_default_migration_keeps_its_existing_result_and_core(self):
        from hepta.hia_agent_assembly import canonicalize_assembly
        default = canonicalize_assembly(NORMALIZATION_SOURCE)
        mapped = canonicalize_assembly(NORMALIZATION_SOURCE, include_provenance=True)
        self.assertNotIn("normalization_provenance", default)
        self.assertEqual({key: value for key, value in mapped.items()
                          if key != "normalization_provenance"}, default)
        self.assertEqual(assemble_program(default["source"]).canonical_bytes,
                         assemble_program(NORMALIZATION_SOURCE).canonical_bytes)
        with self.assertRaises(TypeError):
            canonicalize_assembly(NORMALIZATION_SOURCE, include_provenance=1)

    def test_two_actual_parsers_bind_all_original_and_canonical_spans(self):
        import json
        from hepta.hia_agent_assembly import canonicalize_assembly
        raw, canonical_raw, checked, original, canonical = self.captured()
        receipt = canonicalize_assembly(raw, source_name="原文.hepta",
                                        include_provenance=True)
        mapping = receipt["normalization_provenance"]
        self.assertEqual(mapping["schema"], "hepta.hia.assembly-normalization-provenance.v1")
        self.assertEqual(mapping["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(mapping["canonical_source_sha256"], sha256(canonical_raw).hexdigest())
        self.assertEqual(mapping["source_bytes"], len(raw))
        self.assertEqual(mapping["canonical_source_bytes"], len(canonical_raw))
        self.assertEqual(mapping["core_sha256"], checked.sha256)
        self.assertEqual(mapping["source_name"], "原文.hepta")
        self.assertTrue(mapping["complete"])
        self.assertFalse(mapping["mapping_grants_admission"])
        self.assertEqual(mapping["node_count"], len(original["nodes"]))
        for name, source_map in (("source_map_sha256", original),
                                 ("canonical_source_map_sha256", canonical)):
            wire = json.dumps(source_map, ensure_ascii=False, sort_keys=True,
                              separators=(",", ":"), allow_nan=False).encode("utf-8")
            self.assertEqual(mapping[name], sha256(wire).hexdigest())
        self.assertEqual({row["path"] for row in mapping["nodes"]},
                         {row["path"] for row in canonical["nodes"]})
        for pair in mapping["nodes"]:
            for side, content in (("source", raw), ("canonical", canonical_raw)):
                span = pair[side]
                line = content.decode("utf-8").split("\n")[span["line"] - 1]
                self.assertEqual(content[span["byte_start"]:span["byte_end"]].decode(),
                                 line[span["column"] - 1:span["end_column"] - 1])
                self.assertEqual(span["path"], pair["path"])
            if pair["source"]["kind"] == "expanded_value_definition":
                origin = pair["source_origin"]
                self.assertEqual(pair["source"]["origin_path"], origin["path"])
                self.assertEqual(raw[pair["source"]["byte_start"]:pair["source"]["byte_end"]], b"*")
                self.assertEqual(raw[origin["byte_start"]:origin["byte_end"]], b"x")
                target = pair["canonical"]
                self.assertEqual(canonical_raw[target["byte_start"]:target["byte_end"]], b"x")
                self.assertEqual(origin["kind"], "value_definition")
        constants = [row for row in mapping["nodes"]
                     if row["source"]["kind"] == "expanded_attributes"]
        self.assertEqual(len(constants), 2)
        self.assertEqual({raw[row["source"]["byte_start"]:row["source"]["byte_end"]]
                          for row in constants}, {b"3", b"helper"})
        call = next(row for row in mapping["nodes"] if row["kind"] == "function_reference")
        self.assertEqual(raw[call["source"]["byte_start"]:call["source"]["byte_end"]], b"helper")
        self.assertEqual(canonical_raw[call["canonical"]["byte_start"]:call["canonical"]["byte_end"]], b"helper")

    def test_repeated_values_match_structural_occurrences_without_text_search(self):
        from hepta.hia_source_map import _normalization_provenance_document
        raw, canonical_raw, checked, original, canonical = self.captured()
        # The join must not depend on parser list order or repeated name spelling.
        canonical["nodes"].reverse()
        mapping = _normalization_provenance_document(
            raw, canonical_raw, checked, original, canonical, authoring=True)
        rows = {row["path"]: row for row in mapping["nodes"]}
        base = "/functions/1/blocks/0/ops/0/args/"
        left, right = rows[base + "0"], rows[base + "1"]
        for side, content in (("source", raw), ("canonical", canonical_raw)):
            self.assertNotEqual(left[side]["byte_start"], right[side]["byte_start"])
            self.assertEqual(content[left[side]["byte_start"]:left[side]["byte_end"]], b"x")
            self.assertEqual(content[right[side]["byte_start"]:right[side]["byte_end"]], b"x")
        formal0, formal1 = rows["/functions/0/params/0"], rows["/functions/1/params/0"]
        self.assertNotEqual(formal0["source"]["line"], formal1["source"]["line"])
        saved = deepcopy(mapping)
        original["nodes"].clear()
        canonical["nodes"].clear()
        self.assertEqual(mapping, saved)

    def test_escaped_json_call_member_has_its_exact_string_token(self):
        from hepta.hia_agent_assembly import canonicalize_assembly
        source = NORMALIZATION_SOURCE.replace(
            "call helper(twice)", r'call(twice) {"funct\u0069on":"hel\u0070er"}')
        raw = source.replace("\n", "\r\n").encode("utf-8")
        receipt = canonicalize_assembly(raw, include_provenance=True)
        row = next(row for row in receipt["normalization_provenance"]["nodes"]
                   if row["kind"] == "function_reference")
        self.assertEqual(row["source"]["value"], "helper")
        self.assertEqual(raw[row["source"]["byte_start"]:row["source"]["byte_end"]],
                         br"hel\u0070er")
        self.assertEqual(row["canonical"]["value"], "helper")

    def test_empty_attribute_spelling_keeps_instruction_provenance_without_invented_token(self):
        from hepta.hia_agent_assembly import canonicalize_assembly, render_assembly
        source = render_assembly(assemble_program(NORMALIZATION_SOURCE))
        source = source.replace("int.add.wrap(x,x)", "int.add.wrap(x,x) {}")
        receipt = canonicalize_assembly(source, include_provenance=True)
        paths = {row["path"]: row for row in receipt["normalization_provenance"]["nodes"]}
        path = "/functions/1/blocks/0/ops/0"
        self.assertNotIn(path + "/attrs", paths)
        span = paths[path]["source"]
        self.assertTrue(source.encode()[span["byte_start"]:span["byte_end"]].endswith(b" {}"))

    def test_branches_and_returned_loan_origins_have_complete_structural_pairs(self):
        from hepta.hia_agent_assembly import canonicalize_assembly
        source = """hia-asm.v2 hepta.hia.program.v9 edges
fn choose(flag:bool,x:u8) -> (u8) effects() entry(start)
block start(*)
  branch flag yes(x) no(x)
block yes(left:u8)
  jump done(left)
block no(right:u8)
  jump done(right)
block done(answer:u8)
  ret(answer)
end
fn identity(input:readbuf) -> (readbuf) effects() entry(start) return_loans(["input"])
block start(*)
  ret(input)
end
"""
        mapping = canonicalize_assembly(source, include_provenance=True)["normalization_provenance"]
        kinds = {row["kind"] for row in mapping["nodes"]}
        self.assertIn("block_reference", kinds)
        self.assertIn("returned_loan_origin", kinds)
        self.assertTrue(mapping["complete"])
        for case in returned_loan_span_sources():
            with self.subTest(returned_loan=case["label"]):
                raw = case["source"]
                receipt = canonicalize_assembly(raw, include_provenance=True)
                pairs = [row for row in receipt["normalization_provenance"]["nodes"]
                         if row["kind"] == "returned_loan_origin"]
                self.assertEqual([row["path"] for row in pairs],
                                 [f"/functions/0/return_loans/{i}" for i in range(len(case["origins"]))])
                self.assertEqual([row["source"].get("value") for row in pairs], case["origins"])
                self.assertEqual([raw[row["source"]["byte_start"]:row["source"]["byte_end"]]
                                  for row in pairs], case["tokens"])
                self.assertEqual([row["canonical"].get("value") for row in pairs], case["origins"])
                self.assertTrue(receipt["normalization_provenance"]["complete"])
                self.assertFalse(receipt["normalization_provenance"]["mapping_grants_admission"])

    def test_missing_duplicate_changed_binding_and_inconsistent_positions_refuse(self):
        from hepta.hia_source_map import _normalization_provenance_document

        def missing(original, canonical):
            canonical["nodes"].pop()

        def missing_both(original, canonical):
            original["nodes"].pop(0)
            canonical["nodes"].pop(0)

        def duplicate(original, canonical):
            canonical["nodes"].append(deepcopy(canonical["nodes"][0]))

        def wrong_value(original, canonical):
            next(row for row in canonical["nodes"] if "value" in row)["value"] = "changed"

        def wrong_kind(original, canonical):
            canonical["nodes"][0]["kind"] = "instruction"

        def wrong_origin(original, canonical):
            next(row for row in original["nodes"] if "origin_path" in row)["origin_path"] = "/functions/1/params/0"

        def wrong_position(original, canonical):
            canonical["nodes"][0]["byte_start"] += 1

        def wrong_core(original, canonical):
            canonical["core_sha256"] = "0" * 64

        def wrong_source(original, canonical):
            original["source_sha256"] = "0" * 64

        for mutation in (missing, missing_both, duplicate, wrong_value, wrong_kind,
                         wrong_origin, wrong_position, wrong_core, wrong_source):
            with self.subTest(mutation=mutation.__name__):
                raw, canonical_raw, checked, original, canonical = self.captured()
                mutation(original, canonical)
                with self.assertRaises(ValueError):
                    _normalization_provenance_document(
                        raw, canonical_raw, checked, original, canonical, authoring=True)
        for side in ("source", "canonical"):
            with self.subTest(changed_bytes=side):
                raw, canonical_raw, checked, original, canonical = self.captured()
                if side == "source":
                    raw += b" "
                else:
                    canonical_raw += b" "
                with self.assertRaises(ValueError):
                    _normalization_provenance_document(
                        raw, canonical_raw, checked, original, canonical, authoring=True)

    def test_canonicalizer_refuses_changed_core_or_missing_actual_parser_match(self):
        from unittest.mock import patch
        from hepta.hia_agent_assembly import canonicalize_assembly, HIAAssemblyRejected
        original_parser = assemble_program_with_map

        def missing_canonical(source, **options):
            checked, mapping = original_parser(source, **options)
            if options.get("source_name") == "<canonical>":
                mapping["nodes"].pop()
            return checked, mapping

        with patch("hepta.hia_agent_assembly.assemble_program_with_map", side_effect=missing_canonical):
            with self.assertRaises(HIAAssemblyRejected) as caught:
                canonicalize_assembly(NORMALIZATION_SOURCE, include_provenance=True)
            self.assertEqual(caught.exception.code, "E_HIA_ASSEMBLY_PROVENANCE")
        replacement = canonicalize_assembly(NORMALIZATION_SOURCE)["source"].replace(
            '{"value":3}', '{"value":4}')
        with patch("hepta.hia_agent_assembly.render_assembly", return_value=replacement):
            with self.assertRaises(HIAAssemblyRejected) as caught:
                canonicalize_assembly(NORMALIZATION_SOURCE, include_provenance=True)
            self.assertEqual(caught.exception.code, "E_HIA_ASSEMBLY_ROUNDTRIP")


if __name__ == "__main__":
    unittest.main()
