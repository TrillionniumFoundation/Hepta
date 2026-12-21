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


class SourceMapTests(unittest.TestCase):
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

if __name__ == "__main__":
    unittest.main()
