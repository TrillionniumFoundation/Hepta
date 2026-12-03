"""Complete transform inverses and private scratch separation for the final seed."""
import ast
import copy
from hashlib import sha256
from pathlib import Path
import tempfile
import json
import unittest
from tools import generate_hia_seed_cold_endian_shift_backend as author
from tools.hia_seed_composed_backend import composed_seed_program, private_edge_program, PRIVATE_LAYOUT
from tools.hia_seed_private_literals import private_literal_program, HELPERS as PRIVATE_HELPERS
from tools.hia_seed_scalar_liveness import scalar_liveness_direct_edge_program, LAYOUT, HELPERS as LIVE_HELPERS
from tools.hia_seed_direct_edges import direct_edge_program


def functions(source):
    return {node.name: node for node in ast.parse(source).body}


def undo_addresses(module):
    class Undo(ast.NodeTransformer):
        def visit_Constant(self,node):
            if type(node.value) is int and node.value in (1001320,1001328):
                return ast.copy_location(ast.Constant({1001320:850000,1001328:850008}[node.value]),node)
            return node
    return Undo().visit(module)


class ComposedSeedTests(unittest.TestCase):
    def test_original_private_source_is_retained_exactly(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_worker_config_json import document
        raw=render_assembly(document(author.private_literal_only_program(),'seed_cold_endian_shift_backend')).encode()
        self.assertEqual(sha256(raw).hexdigest(),'463fce9e49e41dadb38dd70caa612871e95062e165ff494d67db43df00bba229')

    def test_private_queue_and_liveness_tables_have_no_shared_byte(self):
        intervals=sorted([*LAYOUT.values(),*PRIVATE_LAYOUT.values()])
        self.assertTrue(all(831072<=left<right<=1048576 for left,right in intervals))
        self.assertTrue(all(left[1]<=right[0] for left,right in zip(intervals,intervals[1:])))
        self.assertEqual(PRIVATE_LAYOUT['queue'][1]-PRIVATE_LAYOUT['queue'][0],64*8)

    def test_exact_complete_private_inverse_for_both_final_variants(self):
        parent=author.word_read_program();old=functions(parent)
        private_helpers={node.name for node in ast.parse(PRIVATE_HELPERS).body}
        for enabled,expected in ((True,scalar_liveness_direct_edge_program(parent)),(False,direct_edge_program(parent,profile='endian-shift'))):
            current=ast.parse(composed_seed_program(parent,liveness=enabled))
            current=undo_addresses(current)
            current.body=[copy.deepcopy(old['instruction']) if node.name=='instruction' else node for node in current.body if node.name not in private_helpers]
            generate=next(node for node in current.body if node.name=='generate')
            entry=next(node for node in ast.walk(generate) if isinstance(node,ast.If) and ast.unparse(node.test)=='at == get(w, 272 + owner * 32)')
            self.assertEqual([ast.unparse(node) for node in entry.body[:3]],['stop = get(w, 48)','if owner + 1 < get(w, 72):\n    stop = get(w, 304 + owner * 32)','put(w, 850000, stop)'])
            del entry.body[:3]
            self.assertEqual(ast.dump(current),ast.dump(ast.parse(expected)))

    def test_all_other_functions_equal_original_parent(self):
        old=functions(author.word_read_program());new=functions(author.program())
        for name in set(old)-{'generate','instruction','scalar','edge'}:
            self.assertEqual(ast.dump(old[name]),ast.dump(new[name]),name)
        allowed={node.name for node in ast.parse(PRIVATE_HELPERS).body}|{node.name for node in ast.parse(LIVE_HELPERS).body}|{'copy_injective_edge'}
        self.assertEqual(set(new)-set(old),allowed)

    def test_changed_parent_and_reapplication_fail_closed(self):
        parent=author.word_read_program()
        for value in (parent+'\n',author.program(),parent.replace('registers > 2048','registers > 4096')):
            for build in (composed_seed_program,private_edge_program):
                with self.assertRaises(ValueError):build(value)
        with self.assertRaises(ValueError):composed_seed_program(parent,liveness=1)

    def test_original_component_receipt_cannot_qualify_final_rolling_backend(self):
        from tools.qualify_hia_seed_composed_sha import qualify
        for profile in ('original-liveness-direct','original-private-literal'):
            with tempfile.TemporaryDirectory() as directory:
                root=Path(directory);component=root/'component';component.mkdir()
                (component/'qualification.json').write_text(json.dumps({'profile':profile,'passed':True,'cases':921,'alias_controls':439,'refusals':10}))
                with self.assertRaises(AssertionError):qualify(root/'unused-roots',component,root/'output')
