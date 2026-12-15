"""Regressions for original Core / final ELF validation using real HIA modules."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program, execute_program
from tests.test_hia_scalar_modules_native import project_sixteen_u64
from tools.build_hia_json_preflight import build as build_owner
from tools.hia_scalar_partition import build
from tools.hia_typed_elf_check import check, decode

SHARED = """hia-asm.v1 hepta.hia.program.v8 shared
exports(entry)
fn entry() -> (u32) effects() entry(start)
block start()
  a:u32 = const() {"value":10}
  b:u32 = const() {"value":21}
  x:u32 = call(a) {"function":"double"}
  y:u32 = call(b) {"function":"double"}
  z:u32 = int.sub.wrap(y,x)
  ret(z)
end
fn double(v:u32) -> (u32) effects() entry(start)
block start(v:u32)
  sum:u32 = int.add.wrap(v,v)
  ret(sum)
end
"""


class FinalImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Rebuild all three native owners. Do not admit images by filename.
        report = Path(os.environ["HEPTA_HIA_SCALAR_MODULES_COLD_REPORT"]).absolute()
        detail = json.loads(Path(json.loads(report.read_bytes())["nested_report"]).read_bytes())
        compiler = Path(detail["generations"][-1]["produced_image"])
        cls.folder = Path(cls.enterClassContext(tempfile.TemporaryDirectory())).resolve()
        cls.options = {}
        for name, kind in (("graph", "core-module-graph"), ("object", "scalar-module-object"),
                           ("linker", "elf-linker")):
            manifest = build_owner(cls.folder / name, compiler, report, candidate=kind)
            cls.options[name + "_manifest"] = str(manifest)
            cls.options[name + "_manifest_sha256"] = sha256(manifest.read_bytes()).hexdigest()

    def test_caller_and_repeated_arguments(self):
        core = assemble_program(SHARED)
        file = build(core, self.folder / "shared", entry="entry", budget=5, **self.options)
        image = file.read_bytes()
        record = check(core, image)
        self.assertEqual(record["result"], 22)
        self.assertEqual(len(record["calls"]), 2)
        self.assertFalse(record["agent_adoption_authorized"])
        self.assertFalse(record["executed"])
        with self.assertRaisesRegex(ValueError, "insufficient"):
            decode(core, image, stack_limit=record["required_stack_bytes"] - 1)
        changed = assemble_program(SHARED.replace('"value":21', '"value":23'))
        with self.assertRaisesRegex(ValueError, "constant"):
            decode(changed, image)
        for offset in range(len(image)):
            changed = bytearray(image)
            changed[offset] ^= 1
            with self.assertRaises(ValueError, msg=str(offset)):
                decode(core, bytes(changed))

    def test_sixteen_full_width_arguments(self):
        workspace, values, weights = project_sixteen_u64()
        app, lib = workspace["modules"]
        doc = app["core"]
        doc["exports"] = ["entry"]
        doc["functions"].extend(lib["core"]["functions"])
        doc["functions"][0]["blocks"][0]["ops"][-1]["attrs"]["function"] = "weighted"
        core = verify_program(doc)
        file = build(core, self.folder / "weighted", entry="entry", budget=49, **self.options)
        record = check(core, file.read_bytes())
        expected = sum(x*y for x, y in zip(values, weights, strict=True)) % (1 << 64)
        self.assertEqual(record["result"], expected)
        self.assertEqual(execute_program(core, "entry", [])["values"], [expected])
        self.assertEqual(record["exit_byte"], expected % 256)
