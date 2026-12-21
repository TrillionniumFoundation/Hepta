"""v9 word-memory programs retain returned-loan contracts in Agent views."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_edit_batch import apply_batch, prepare_batch, render_batch_context
from hepta.hia_edit_query import apply_edit, prepare_edit, render_edit_context
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import execute_program
from hepta.hia_program_tools import HIAEditRejected, inspect_program
from tests.test_hia_returned_loan_interfaces import choose_loan, scalar, select

ROOT = Path(__file__).resolve().parents[1]


def word_loan_program():
    """Use real v9 word operations through an explicit returned shared loan."""
    document = choose_loan()
    document["schema"] = "hepta.hia.program.v9"
    main = document["functions"][0]
    main["returns"] = ["u64"]
    for operation in main["blocks"][0]["ops"]:
        if operation["op"] == "const":
            output = operation["out"][0]
            if output["name"] == "size":
                operation["attrs"]["value"] = 8
            elif output["name"] in {"left_byte", "right_byte"}:
                output["type"] = "u64"
        elif operation["op"] == "buffer.store":
            operation["op"] = "buffer.store.u64.le"
        elif operation["op"] == "buffer.load":
            operation["op"] = "buffer.load.u64.le"
            operation["out"][0]["type"] = "u64"
    return document


class V9InterfaceContextTests(unittest.TestCase):
    def test_v9_word_fixture_requires_v9_and_releases_its_loans(self):
        document = word_loan_program()
        result = execute_program(document, "entrypoint", [])
        self.assertEqual(result["result"], 17)
        self.assertEqual(result["resources"]["live_owners"], 0)
        self.assertEqual(result["resources"]["live_local_loans"], 0)
        older = deepcopy(document)
        older["schema"] = "hepta.hia.program.v8"
        with self.assertRaises(HIAProgramRejected):
            verify_program(older)

    def test_inspection_exposes_v8_and_v9_contracts_without_mutating_source(self):
        for document in (choose_loan(), word_loan_program()):
            with self.subTest(schema=document["schema"]):
                view = inspect_program(document)
                self.assertEqual(view["schema"], "hepta.hia.inspect.v2")
                self.assertEqual([fn["return_loans"] for fn in view["functions"]],
                                 [[None], ["left"]])
                self.assertEqual(view["program_sha256"], verify_program(document).sha256)
                view["functions"][1]["return_loans"][0] = "right"
                self.assertEqual(document["functions"][1]["return_loans"], ["left"])

    def test_v9_single_and_batch_views_keep_callee_contract_and_execute_edits(self):
        source = word_loan_program()
        query = prepare_edit(source, **select())
        self.assertEqual(query["schema"], "hepta.hia.edit-query.v3")
        self.assertEqual(query["context"]["function"]["return_loans"], [None])
        self.assertEqual(query["context"]["callees"][0]["return_loans"], ["left"])
        self.assertIn('"return_loans":["left"]', render_edit_context(query))
        revised, receipt = apply_edit(source, query, {"attrs": {"value": 1 << 40}})
        self.assertEqual(receipt["edit_query"]["schema"], "hepta.hia.edit-query.v3")
        self.assertEqual(execute_program(revised, "entrypoint", [])["result"], 1 << 40)
        batch = prepare_batch(source, [select(), select("right_byte")])
        self.assertEqual(batch["schema"], "hepta.hia.edit-batch-query.v3")
        self.assertEqual(render_batch_context(batch).count('"return_loans":["left"]'), 1)
        revised, receipt = apply_batch(source, batch, {"edits": [
            {"site": 0, "changes": {"attrs": {"value": (1 << 64) - 1}}},
            {"site": 1, "changes": {"attrs": {"value": 47}}},
        ]})
        self.assertEqual(receipt["edit_batch"]["schema"], "hepta.hia.edit-batch-query.v3")
        observed = execute_program(revised, "entrypoint", [])
        self.assertEqual(observed["result"], (1 << 64) - 1)
        self.assertEqual(observed["resources"]["live_owners"], 0)
        self.assertEqual(observed["resources"]["live_local_loans"], 0)
        self.assertEqual(source["functions"][1]["return_loans"], ["left"])

    def test_v9_origin_forgery_and_query_downgrade_are_rejected_at_application(self):
        source = word_loan_program()
        query = prepare_edit(source, **select())
        self.assertEqual(query["schema"], "hepta.hia.edit-query.v3")
        forged = deepcopy(query)
        forged["context"]["callees"][0]["return_loans"] = ["right"]
        render_edit_context(forged)
        with self.assertRaises(HIAEditRejected):
            apply_edit(source, forged, {"attrs": {"value": 31}})
        downgraded = deepcopy(query)
        downgraded["schema"] = "hepta.hia.edit-query.v2"
        for signature in [downgraded["context"]["function"],
                          *downgraded["context"]["callees"]]:
            signature.pop("return_loans")
        render_edit_context(downgraded)
        with self.assertRaises(HIAEditRejected):
            apply_edit(source, downgraded, {"attrs": {"value": 31}})
        batch = prepare_batch(source, [select(), select("right_byte")])
        for site in batch["sites"]:
            site["query"]["context"]["callees"][0]["return_loans"] = ["right"]
        render_batch_context(batch)
        with self.assertRaises(HIAEditRejected):
            apply_batch(source, batch, {"edits": [
                {"site": 0, "changes": {"attrs": {"value": 31}}},
                {"site": 1, "changes": {"attrs": {"value": 47}}},
            ]})

    def test_older_primitive_views_keep_existing_wire_protocols(self):
        source = scalar(7)
        selector = select("seven", "scalar")
        query = prepare_edit(source, **selector)
        self.assertEqual(inspect_program(source)["schema"], "hepta.hia.inspect.v1")
        self.assertEqual(query["schema"], "hepta.hia.edit-query.v2")
        self.assertNotIn("return_loans", query["context"]["function"])
        self.assertEqual(prepare_batch(source, [selector])["schema"],
                         "hepta.hia.edit-batch-query.v2")

    def test_cli_inspection_single_and_batch_queries_match_python_v9_views(self):
        source = word_loan_program()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "word-loan.hepta"
            path.write_text(json.dumps(source), encoding="utf-8")
            selections = Path(directory) / "selections.json"
            selections.write_text(json.dumps([select(), select("right_byte")]),
                                  encoding="utf-8")
            cases = (
                (["inspect", str(path)], inspect_program(source)),
                (["edit-query", str(path), "--function", "entrypoint", "--block",
                  "entry", "--value", "left_byte", "--fields", "attrs"],
                 prepare_edit(source, **select())),
                (["edit-batch-query", str(path), "--selections", str(selections)],
                 prepare_batch(source, [select(), select("right_byte")])),
            )
            for arguments, expected in cases:
                with self.subTest(command=arguments[0]):
                    run = subprocess.run(
                        [sys.executable, "-B", "-m", "tools.hia_core_reference", *arguments],
                        cwd=ROOT, capture_output=True, text=True, timeout=20)
                    self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                    self.assertEqual(json.loads(run.stdout), expected)


if __name__ == "__main__":
    unittest.main()

