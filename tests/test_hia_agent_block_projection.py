"""Structural validation for explicit proposals. Do not trust the proposer."""
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from tools.hia_agent_block_projection import ProjectionRejected, propose, verify_projection

ROOT = Path(__file__).resolve().parents[1]
LOOP = """hia-asm.v1 hepta.hia.program.v8 sample
fn f0(c:bool,a:u32,b:u32) -> (u32) effects() entry(start)
block start(c:bool,a:u32,b:u32)
  jump loop(c,a,b)
block loop(q:bool,x:u32,y:u32)
  branch q loop(q,x,y) done(x)
block done(z:u32)
  ret(z)
end
"""
VIEW = """hia-asm.v1 hepta.hia.program.v8 sample
fn f0(c:readbuf,a:u32,b:u32) -> (u32) effects(read,trap) entry(start)
block start(c:readbuf,a:u32,b:u32)
  jump done(c,a,b)
block done(d:readbuf,x:u32,y:u32)
  ret(x)
end
"""


class AgentProjectionTests(TestCase):
    def test_recursive_demand(self):
        old = assemble_program(LOOP).canonical_bytes
        new = propose(old).canonical_bytes
        self.assertEqual(propose(new).canonical_bytes,new)
        self.assertEqual(verify_projection(old,old)["removed_parameters"],0)
        with patch("tools.hia_agent_block_projection.propose",side_effect=AssertionError):
            report = verify_projection(old,new)
        self.assertEqual((report["removed_parameters"],report["removed_edge_arguments"]),(1,2))
        self.assertEqual(verify_program(new).as_dict()["functions"][0]["params"],
                         verify_program(old).as_dict()["functions"][0]["params"])

    def test_backward_demand_both_edges(self):
        # On a backedge the third parameter becomes live, even though it is
        # never consumed directly by an instruction or a return.
        src = assemble_program(LOOP.replace("branch q loop(q,x,y)","branch q loop(q,y,x)"))
        self.assertEqual(propose(src.canonical_bytes).canonical_bytes,src.canonical_bytes)

    def test_view_preserved_even_without_direct_read(self):
        old = assemble_program(VIEW).canonical_bytes
        new = propose(old)
        self.assertEqual(verify_projection(old,new.canonical_bytes)["removed_parameters"],1)
        bad = new.as_dict()
        start,done = bad["functions"][0]["blocks"]
        self.assertEqual(done["params"][0]["type"],"readbuf")
        del start["term"]["args"][0]
        del done["params"][0]
        verify_program(bad)
        with self.assertRaises(ProjectionRejected):
            verify_projection(old,bad)

    def test_other_well_typed_edits(self):
        old = assemble_program(LOOP).canonical_bytes
        good = propose(old).as_dict()
        changed = deepcopy(good)
        changed["functions"][0]["blocks"][0]["term"]["args"][1] = "b"
        edited = [changed]
        swapped = deepcopy(good)
        term = swapped["functions"][0]["blocks"][1]["term"]
        term["then"],term["else"] = term["else"],term["then"]
        edited.append(swapped)
        reordered = deepcopy(good)
        fn = reordered["functions"][0]
        fn["params"][1:] = fn["params"][1:][::-1]
        fn["blocks"][0]["params"][1:] = fn["blocks"][0]["params"][1:][::-1]
        edited.append(reordered)
        for i,bad in enumerate(edited):
            with self.subTest(edit=i):
                verify_program(bad)
                with self.assertRaises(ProjectionRejected):
                    verify_projection(old,bad)

    def test_legacy_identity_and_constants(self):
        old = (ROOT/"tests/fixtures/hia_payload_bound/legacy_core.core.hepta").read_bytes()
        new = propose(old)
        r = verify_projection(old,new.canonical_bytes)
        self.assertEqual((r["max_before"],r["max_after"]),(25,10))
        self.assertEqual((r["removed_parameters"],r["removed_edge_arguments"]),(1152,1195))
        self.assertEqual(r["candidate"],"dfad83011d3d5fbf6089caa0444836f073c87d361fd241112ac3da39601d5a63")
        edit = new.as_dict()
        edit["functions"][0]["blocks"][1]["ops"][0]["attrs"]["value"] = 2
        verify_program(edit)
        with self.assertRaises(ProjectionRejected):
            verify_projection(old,edit)

    def test_no_implicit_nominal_lowering(self):
        raw = (ROOT/"examples/hia_program/partial_record.hepta").read_bytes()
        with patch("hepta.hia_program_composite.elaborate_program",side_effect=AssertionError):
            with self.assertRaises(ProjectionRejected):
                propose(raw)
