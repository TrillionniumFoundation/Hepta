"""Deterministic v2 expansion through CLI, actual Agent import and direct ELF."""
from contextlib import redirect_stdout
import ctypes
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest
from hepta.hia_agent_assembly import (
    HIAAssemblyRejected, assemble_program, assemble_program_with_map,
    canonicalize_assembly, render_assembly, _parse_assembly_document)
from hepta.hia_program_runtime import execute_program
from tests.test_hia_agent_native_tools import AgentToolCase
from tools.hia_agent_native_qualification import exhaustive_u8_workload

SOURCE="""# Exact conveniences, explicit semantics
hia-asm.v2 hepta.hia.program.v9 add_three
exports(transform)
fn helper(x:u8) -> (u8) effects() entry(start)
block start(*)
  three:u8 = const 3
  result:u8 = int.add.wrap(x,three)
  ret(result)
end
fn transform(x:u8) -> (u8) effects() entry(start)
block start(*)
  result:u8 = call helper(x) # explicit typed call
  ret(result)
end
"""


def function_header_whitespace_cases():
    """One original-byte corpus for public and native function-header admission."""
    header = "fn identity(value:u32) -> (u32) effects() entry(start)"
    rows = [
        ("implicit", header, True, False),
        ("implicit-ascii-tail", header + " \t", True, False),
        ("explicit", header + " return_loans([null])", True, True),
        ("explicit-ascii-tail", header + " return_loans([null]) \t", True, True),
    ]
    for label, space in (("nbsp", "\u00a0"), ("ideographic", "\u3000")):
        rows.extend([
            (label + "-word", header.replace("fn identity", "fn" + space + "identity"),
             True, False),
            (label + "-before-loans", header + space + "return_loans([null]) \t",
             True, True),
            (label + "-implicit-tail", header + space, False, False),
            (label + "-explicit-tail", header + " return_loans([null])" + space + " \t",
             False, True),
        ])
    for assembly in (1, 2):
        for version in (8, 9):
            selected = list(rows)
            if assembly == 2:
                selected.extend([
                    ("implicit-comment", header + " \t# trailing \u00a0", True, False),
                    ("implicit-unicode-before-comment", header + "\u00a0 # trailing",
                     False, False),
                    ("explicit-comment", header + " return_loans([null]) \t# trailing",
                     True, True),
                    ("explicit-unicode-before-comment",
                     header + " return_loans([null])\u00a0 # trailing", False, True),
                ])
            for label, function, accepted, explicit in selected:
                source = (
                    f"hia-asm.v{assembly} hepta.hia.program.v{version} header_space\n"
                    "exports(identity)\n"
                    f"{function}\n"
                    "block start(value:u32)\n"
                    "  ret(value)\n"
                    "end\n").encode("utf-8")
                yield f"v{assembly}/Core{version}/{label}", source, accepted, explicit


class AssemblyV2Tests(unittest.TestCase):
    def test_expansion_preserves_exact_core_and_wrapping_behavior(self):
        core=assemble_program(SOURCE)
        migration=canonicalize_assembly(SOURCE)
        self.assertTrue(migration["canonical_core_bytes_equal"])
        self.assertFalse(migration["implicit_core_version_upgrade"])
        self.assertEqual(assemble_program(migration["source"]).canonical_bytes,core.canonical_bytes)
        self.assertTrue(migration["source"].startswith("hia-asm.v1 "))
        self.assertEqual(render_assembly(core),migration["source"])
        for x in (0,1,127,252,253,254,255):
            self.assertEqual(execute_program(core,"transform",[x])["result"],(x+3)&255)

    def test_expanded_entry_parameters_retain_the_original_formal_positions(self):
        _,mapping=assemble_program_with_map(SOURCE)
        rows=mapping["nodes"]
        for row in rows:
            if row["kind"]=="expanded_value_definition":
                origin=next(r for r in rows if r["path"]==row["origin_path"])
                self.assertEqual(origin["value"],row["value"])
                self.assertEqual(origin["kind"],"value_definition")
        self.assertTrue(any(r["kind"]=="function_reference" and r["value"]=="helper" for r in rows))

    def test_v1_and_required_semantic_fields_remain_explicit(self):
        bad=(SOURCE.replace("hia-asm.v2","hia-asm.v1"),
             SOURCE.replace("three:u8 = const 3","three = const 3"),
             SOURCE.replace("effects() ",""),
             SOURCE.replace("const 3","const 03"),
             SOURCE.replace("call helper(x)","call absent(x)"),
             SOURCE.replace("entry(start)","entry(other)",1))
        for source in bad:
            with self.subTest(source=source),self.assertRaises(HIAAssemblyRejected):
                assemble_program(source)

        for label, source, accepted, explicit in function_header_whitespace_cases():
            with self.subTest(function_header=label):
                if accepted:
                    document = _parse_assembly_document(source)
                    function = document["functions"][0]
                    self.assertEqual("return_loans" in function, explicit)
                    if explicit:
                        self.assertEqual(function["return_loans"], [None])
                    core = assemble_program(source)
                    canonical = render_assembly(core)
                    self.assertTrue(canonical.startswith("hia-asm.v1 "))
                    self.assertEqual(assemble_program(canonical).canonical_bytes,
                                     core.canonical_bytes)
                else:
                    for parser in (_parse_assembly_document, assemble_program):
                        with self.subTest(parser=parser.__name__):
                            with self.assertRaises(HIAAssemblyRejected) as refused:
                                parser(source)
                            self.assertEqual(refused.exception.code, "E_HIA_ASSEMBLY")
                            self.assertEqual(refused.exception.phase, "syntax")
                            self.assertEqual(refused.exception.line, 3)

    def test_comments_do_not_consume_quoted_attribute_content_or_allow_controls(self):
        source=SOURCE.replace("three:u8 = const 3",
            'three:u8 = const() {"value":3,"note":"#quoted"} # actual comment')
        doc=_parse_assembly_document(source)
        self.assertEqual(doc["functions"][0]["blocks"][0]["ops"][0]["attrs"]["note"],"#quoted")
        with self.assertRaises(HIAAssemblyRejected):
            assemble_program(SOURCE+"\x00")

    def test_cli_import_format_and_check_share_the_exact_core(self):
        from hepta.cli import _reference_hia_main
        with tempfile.TemporaryDirectory(prefix="hia-v2-cli-") as folder:
            path=Path(folder)/"program.hepta"
            path.write_text(SOURCE)
            out=io.StringIO()
            with redirect_stdout(out):
                result=_reference_hia_main(["import-assembly",str(path)])
            self.assertEqual(result,0,out.getvalue())
            document=json.loads(out.getvalue())
            self.assertEqual(document,assemble_program(SOURCE).as_dict())
            out=io.StringIO()
            with redirect_stdout(out):
                result=_reference_hia_main(["render-assembly",str(path)])
            self.assertEqual(result,0,out.getvalue())
            self.assertEqual(assemble_program(out.getvalue()).canonical_bytes,
                             assemble_program(SOURCE).canonical_bytes)
            out=io.StringIO()
            with redirect_stdout(out):
                result=_reference_hia_main(["check-assembly",str(path)])
            self.assertEqual(result,0,out.getvalue())
            self.assertTrue(json.loads(out.getvalue())["accepted"])

    def test_direct_machine_execution_consumes_canonicalized_v2_core(self):
        from hepta.hia_program_native import build_program_machine
        core=assemble_program(SOURCE)
        with tempfile.TemporaryDirectory(prefix="hia-v2-machine-") as folder:
            path=Path(folder)/"program.so"
            result=build_program_machine(core,path,kind="shared",linker="ld")
            self.assertEqual(result["artifact_sha256"],sha256(path.read_bytes()).hexdigest())
            library=ctypes.CDLL(str(path))
            function=library.transform
            function.argtypes=[ctypes.c_uint8]
            function.restype=ctypes.c_uint8
            for x in (0,1,252,253,255):
                self.assertEqual(function(x),(x+3)&255)


class AssemblyV2AgentTests(AgentToolCase):
    def test_import_has_exact_core_and_complete_readable_source_map(self):
        session=self.session
        session.freeze(exhaustive_u8_workload(increment=3))
        source=session.artifact(SOURCE)
        args=session.arguments(change={"kind":"import","format":"hia-asm.v2","source":source})
        result=self.client.result("hia_candidate",args)
        self.assertEqual(session.read(result["candidate"]),assemble_program(SOURCE).canonical_bytes)
        diagnostic=session.read_json(result["diagnostics"])
        index=session.read_json(diagnostic["source_map"])
        self.assertTrue(index["complete"])
        self.assertEqual(index["source_sha256"],source["sha256"])
        self.assertEqual(index["core_sha256"],assemble_program(SOURCE).sha256)
        nodes=[]
        for page in index["pages"]:
            nodes.extend(session.read_json(page)["nodes"])
        self.assertEqual(len(nodes),index["node_count"])
        self.assertEqual(nodes,assemble_program_with_map(SOURCE,source_name=source["uri"])[1]["nodes"])
        self.reject("hia_candidate",session.arguments(change={
            "kind":"import","format":"hia-asm.v1","source":source}))


if __name__=="__main__":
    unittest.main()
