"""New assembly and C++ assignment routes re-enter the shared Core verifier."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.hia_core_reference import main
from hepta.hia_agent_assembly import assembly_language_profile, render_assembly
from hepta.hia_language_registry import assembly_input_formats
from hepta.hia_program import verify_program
from hepta.hia_routes import admit_route, RouteRejected, execute_route, route_inventory
from tests.test_hia_optimization import constant_program


class Round4Routes(unittest.TestCase):
    def program(self):
        doc = constant_program()
        doc["schema"] = "hepta.hia.program.v6"
        return verify_program(doc)

    def test_assembly_exact_core_execution_and_context_refusal(self):
        original = self.program()
        text = render_assembly(original)
        self.assertEqual(admit_route("agent-assembly",text),original)
        self.assertEqual(execute_route("agent-assembly",text,"calculate",[7]),
                         execute_route("standalone-hia",original,"calculate",[7]))
        for context in ({"source":"override"},{"module":"override"},{"path":"override"},
                        {"clangxx":"override"},{"variant":"override"}):
            with self.subTest(context=context),self.assertRaises(RouteRejected):
                admit_route("agent-assembly",text,**context)

    def test_route_discovery_covers_every_admitted_assembly_header_and_schema(self):
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            inventory = route_inventory()
        route = next(row for row in inventory["inputs"] if row["route"] == "agent-assembly")
        grammar = assembly_language_profile()
        for header in assembly_input_formats():
            self.assertIn(header, route["input"])
            for schema in grammar["core_schemas"]:
                with self.subTest(header=header, schema=schema):
                    self.assertIn(schema.rsplit(".", 1)[1], route["input"])
                    document = constant_program()
                    document["schema"] = schema
                    expected = verify_program(document)
                    source = render_assembly(expected).replace(grammar["canonical_header"], header, 1)
                    self.assertEqual(admit_route("agent-assembly", source), expected)
                    self.assertEqual(execute_route("agent-assembly", source, "calculate", [7])["result"], 49)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["routes"]), 0)
        self.assertEqual(json.loads(output.getvalue())["inputs"], inventory["inputs"])

    def test_discovered_v2_route_accepts_authoring_syntax_and_wrapping_boundary(self):
        source = ("hia-asm.v2 hepta.hia.program.v9 route_increment\n"
                  "fn calculate(value:u8) -> (u8) effects() entry(start)\n"
                  "block start(*)\n"
                  "  one:u8 = const 1\n"
                  "  result:u8 = int.add.wrap(value,one)\n"
                  "  ret(result)\nend\n")
        route = next(row for row in route_inventory()["inputs"] if row["route"] == "agent-assembly")
        self.assertIn("hia-asm.v2", route["input"])
        checked = admit_route("agent-assembly", source)
        self.assertEqual(checked, admit_route("agent-assembly", render_assembly(checked)))
        for value, expected in ((0, 1), (1, 2), (254, 255), (255, 0)):
            with self.subTest(value=value):
                self.assertEqual(execute_route("agent-assembly", source, "calculate", [value])["result"], expected)

    def test_cli_import_render_check_actual_roundtrip_and_no_replace(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            source,assembly,back=root/"core.json",root/"program.hepta",root/"back.json"
            source.write_text(json.dumps(self.program().as_dict()))
            for argv in (["render-assembly",str(source),"-o",str(assembly)],
                         ["check-assembly",str(assembly)],
                         ["import-assembly",str(assembly),"-o",str(back)]):
                output=io.StringIO()
                with contextlib.redirect_stdout(output):self.assertEqual(main([*argv]),0)
                result=json.loads(output.getvalue())
                if argv[0]=="check-assembly":
                    self.assertTrue(result["accepted"])
                    self.assertFalse(result["deployment_authority"])
            self.assertEqual(verify_program(back.read_bytes()),self.program())
            before=assembly.read_bytes()
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertNotEqual(main(["render-assembly",str(source),"-o",str(assembly)]),0)
            self.assertEqual(assembly.read_bytes(),before)

    def test_bad_assembly_diagnostic_does_not_publish_core(self):
        with tempfile.TemporaryDirectory() as td:
            source=Path(td)/"bad.hepta"
            source.write_text("hia-asm.v1 unregistered_schema malicious\n")
            output=io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(["check-assembly",str(source)]),1)
            result=json.loads(output.getvalue())
            self.assertFalse(result["accepted"])
            self.assertFalse(result["native_artifact_created"])
            target=Path(td)/"core.json"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertNotEqual(main(["import-assembly",str(source),"-o",str(target)]),0)
            self.assertFalse(target.exists())

    def test_removed_assignment_routes_refuse_before_any_capture(self):
        for route in ("cpp-unique-assignment-project", "cpp-unique-assignment-matrix"):
            with self.subTest(route=route), self.assertRaises(RouteRejected):
                admit_route(route,b"not an admitted HIA input")


if __name__=="__main__":unittest.main()
