"""Independent scope, entry, liveness and bounded-fallback controls."""
import ast
import copy
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_seed_cold_endian_shift_backend as author
from tools.generate_hia_worker_config_json import document
from tools.hia_seed_scalar_liveness import HELPERS, LAYOUT, PARENT, scalar_liveness_program, scalar_liveness_direct_edge_program
from tools.hia_seed_direct_edges import direct_edge_program
from tools.hia_seed_composed_backend import PRIVATE_LAYOUT
from tools.hia_seed_scalar_liveness_controls import cfg_cases

ROOT = Path(__file__).resolve().parents[1]


def source_observer():
    def read(view, at):
        if not 0 <= at <= len(view)-8:
            raise AssertionError(("word outside borrowed view", at, len(view)))
        return int.from_bytes(view[at:at+8], "little")

    def byte(view, at):
        if not 0 <= at < len(view):
            raise AssertionError(("byte outside borrowed view", at, len(view)))
        return view[at]

    def store(view, at, value):
        if not 0 <= at < len(view) or not 0 <= value < 256:
            raise AssertionError(("write outside borrowed view", at, len(view), value))
        view[at] = value

    namespace = {
        "word_load": read, "byte": byte, "store": store, "length": len,
        "choose": lambda condition, yes, no: yes if condition else no,
    }
    exec(compile("from __future__ import annotations\n"+author.program(),
                 "<actual-source-with-independent-bounds-observer>", "exec"), namespace)
    return namespace


class ScalarLivenessSourceTests(unittest.TestCase):
    def test_only_preparation_and_two_scalar_spills_change(self):
        parent = author.word_read_program()
        self.assertEqual(sha256(parent.encode()).hexdigest(), PARENT)
        before = ast.parse(parent)
        current = ast.parse(scalar_liveness_program(parent))
        old = {node.name: node for node in before.body}
        new = {node.name: node for node in current.body}
        helpers = {node.name for node in ast.parse(HELPERS).body}
        self.assertEqual(set(new)-set(old), helpers)
        for name in set(old)-{"generate", "scalar"}:
            self.assertEqual(ast.dump(old[name]), ast.dump(new[name]), name)
        restored = copy.deepcopy(current)
        restored.body = [
            copy.deepcopy(old[node.name]) if node.name in {"generate", "scalar"} else node
            for node in restored.body if node.name not in helpers
        ]
        self.assertEqual(ast.dump(restored), ast.dump(before))
        original_store = ast.dump(ast.parse("value_save(o,w,0,word(s,at+8))").body[0])
        guarded = [
            node for node in ast.walk(new["scalar"])
            if isinstance(node, ast.If)
            and ast.unparse(node.test) == "spill_required(w, at) != 0"
        ]
        self.assertEqual(len(guarded), 2)
        self.assertTrue(all(len(node.body)==1 and ast.dump(node.body[0])==original_store
                            and not node.orelse for node in guarded))
        generate = [ast.unparse(node) for node in new["generate"].body]
        entry = generate.index("mark_shift_entries(s, w)")
        self.assertEqual(generate[entry+1:entry+3],
                         ["spill_prepare(s, w)", "scalar_cache_reset(w)"])

    def test_changed_or_reapplied_parent_is_refused(self):
        parent = author.word_read_program()
        mutations = (
            parent+"\n", author.program(),
            parent.replace("registers > 2048", "registers > 4096"),
            parent.replace("length(w) < 1048576", "length(w) < 1001320"),
            parent.replace("normalize(o, w, width)", "normalize(o, w, 64)"),
        )
        for changed in mutations:
            with self.subTest(digest=sha256(changed.encode()).hexdigest()):
                self.assertNotEqual(parent, changed)
                with self.assertRaises(ValueError):
                    scalar_liveness_program(changed)
                with self.assertRaises(ValueError):
                    scalar_liveness_direct_edge_program(changed)

    def test_complete_disjoint_composition_and_both_inverses(self):
        parent = author.word_read_program()
        old = {node.name: node for node in ast.parse(parent).body}
        live = ast.parse(scalar_liveness_program(parent))
        edges = ast.parse(direct_edge_program(parent, profile="endian-shift"))
        current = ast.parse(author.liveness_direct_edge_program())
        helpers = {node.name for node in ast.parse(HELPERS).body}
        self.assertEqual(len({node.name for node in current.body}), len(current.body))
        for selected, removed, expected in (
            ({"generate", "scalar"}, helpers, edges),
            ({"edge"}, {"copy_injective_edge"}, live),
        ):
            inverse = copy.deepcopy(current)
            inverse.body = [copy.deepcopy(old[node.name]) if node.name in selected else node
                            for node in inverse.body if node.name not in removed]
            self.assertEqual(ast.dump(inverse), ast.dump(expected))

    def test_every_analysis_range_is_disjoint_and_inside_original_workspace(self):
        intervals = list(LAYOUT.values()) + list(PRIVATE_LAYOUT.values())
        self.assertEqual(intervals[0][0], 700000+16384*8)
        for (left, right), (next_left, next_right) in zip(intervals, intervals[1:]):
            self.assertLess(left, right)
            self.assertEqual(right, next_left)
        self.assertLessEqual(intervals[-1][1], 1 << 20)
        self.assertEqual(LAYOUT["eligible"][1]-LAYOUT["eligible"][0], 16384//8)
        self.assertEqual(LAYOUT["live_in"][1]-LAYOUT["live_in"][0], 128*2048//8)
        header = next(node for node in ast.parse(author.program()).body if node.name=="header")
        self.assertIn("registers > 2048", ast.unparse(header))
        self.assertIn("functions > 128", ast.unparse(header))

    def test_cfg_oracles_and_entire_function_fallback(self):
        native = source_observer()
        for control in cfg_cases():
            with self.subTest(name=control["name"]):
                wire = control["wire"]
                work = bytearray(b"\x6d"*(1 << 20))
                self.assertEqual(native["header"](wire, work), 1)
                self.assertEqual(native["instructions"](wire, work), 1)
                native["mark_shift_entries"](wire, work)
                native["spill_prepare"](wire, work)
                begin, end = (struct.unpack_from("<Q",work,at)[0] for at in (40,48))
                observed = [at for at in range(begin,end,64)
                            if native["spill_required"](work,at)==0]
                self.assertEqual(observed,control["expected_sites"])
                if control.get("work_cap_reached"):
                    self.assertEqual(struct.unpack_from("<Q",work,1001312)[0],0)

    def test_unused_scalar_fields_are_admitted_before_any_analysis(self):
        native = source_observer()
        wire = bytearray(next(cfg_cases())["wire"])
        start = struct.unpack_from("<Q",wire,64)[0]
        # The producer is a unary cast. Its unused third input still belongs
        # to the original admission contract and cannot index the bitset.
        struct.pack_into("<Q",wire,start+2*64+32,2048)
        work = bytearray(1 << 20)
        self.assertEqual(native["header"](wire,work),1)
        self.assertEqual(native["instructions"](wire,work),0)

    def test_checked_in_hia_is_the_complete_current_author(self):
        expected = render_assembly(document(author.program(), "seed_cold_endian_shift_backend")).encode()
        self.assertEqual(expected, (ROOT/"examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta").read_bytes())


if __name__=="__main__":
    unittest.main()
