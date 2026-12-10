"""Original duplicate refusal plus exact protocol-03 alias state controls."""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_worker_install_owner as owner
from tools.generate_hia_worker_install_recipes import WorkerRecipe
from tools.generate_hia_worker_install_mcp_profile import RELEASE_ALIASES
from tools.hia_worker_protocols import canonical_module, protocol
from tests.hia_worker_release_alias_controls import (
    ALIAS_PREFIX, ARGS, MAPPINGS, ORIGINAL_DAG_SHA256, ORIGINAL_PATH_SHA256,
    PAYLOAD, RETAINED, expected_alias, fixture, put, refusals, registry, vm, word,
    WORKSPACE_MAPPING, expected_destination, initial_rows, workspace_fixture,
    workspace_refusals,
)

ROOT = Path(__file__).resolve().parents[1]
# Exact current native source bytes at a2b18ab1. The legacy DAGs in this
# predecessor have 1539 blocks and are the actual release failure witnesses.
PREDECESSOR = {
    "worker_install_v1_owner": "3e04a79e766102a38060a1ea39df2d5345b4bab5dfd8a6483cc1b59cbc5a9a72",
    "worker_install_v1_dag": "1886f9e639236ac44a03cf900a7cd514841cc36dde1f5f8ce85787e79f8b143b",
    "worker_install_v2_owner": "f670f22df033096a51932da4d39b6e6e784cd88f72b62c0026fb9653761c61bc",
    "worker_install_v2_dag": "bb68509867f1f73fb9cbcdb47003a5bce78451c118f1759f826064350bf1ae72",
}


class WorkerReleaseAliasTests(unittest.TestCase):
    def test_only_the_exact_readonly_header_guards_are_locally_bound(self):
        original_source=owner.policy_source(stage=True,protocol='02',compact_header=False)
        original=next(node for node in ast.parse(original_source).body if node.name=='artifact_header')
        original_text=ast.get_source_segment(original_source,original)
        self.assertEqual(sha256(original_text.encode()).hexdigest(),
                         '2007c40558a935df0ea89ccc850549ecee2beff497fb5e9fead9b8d28c13ac9b')
        current_source=owner.policy_source(stage=True)
        current=next(node for node in ast.parse(current_source).body if node.name=='artifact_header')
        current_text=ast.get_source_segment(current_source,current)
        restored=copy.deepcopy(current);body=[];bindings={};reads=0
        for statement in restored.body:
            if isinstance(statement,ast.Assign):
                self.assertEqual(len(statement.targets),1)
                target=statement.targets[0]
                self.assertEqual(target.id,'artifact_field_'+str(reads));reads+=1
                call=statement.value
                self.assertIn(call.func.id,('get','getn'))
                self.assertEqual(call.args[0].id,'w')
                at=call.args[1].value;width=8 if call.func.id=='get' else call.args[2].value
                self.assertIn(width,(4,8));self.assertGreaterEqual(at,49176)
                self.assertLessEqual(at+width,49504)
                bindings[target.id]=call
                continue
            class Restore(ast.NodeTransformer):
                def visit_Name(self,node):
                    return copy.deepcopy(bindings[node.id]) if node.id in bindings else node
            if isinstance(statement,ast.If):
                statement.test=Restore().visit(statement.test)
                self.assertEqual({node.id for node in ast.walk(statement.test)
                    if isinstance(node,ast.Name)} & set(bindings),set())
            body.append(statement);bindings={}
        restored.body=body
        self.assertEqual(reads,25)
        self.assertEqual(ast.dump(restored,include_attributes=False),ast.dump(original,include_attributes=False))
        inverse=current_source.replace(current_text,original_text)
        self.assertEqual(owner.compact_artifact_header(inverse),current_source)
        with self.assertRaises(ValueError):
            owner.compact_artifact_header(inverse.replace('get(w, 49496) != 0','get(w, 49496) != 1'))

    def test_every_complete_protocol_dag_fits_all_original_compiler_bounds(self):
        from tools.hia_selfhost_limits import MAX_BLOCKS,MAX_FUNCTIONS,MAX_INSTRUCTIONS
        self.assertEqual((MAX_BLOCKS,MAX_FUNCTIONS,MAX_INSTRUCTIONS),(1536,128,8192))
        for number in ('01','02','03'):
            with self.subTest(protocol=number):
                name=protocol(number).install_stem+'_dag'
                current=document(owner.policy_source(stage=True,protocol=number),
                                 canonical_module(number,name))
                raw=render_assembly(current).encode()
                self.assertEqual(raw,(ROOT/'examples/hia_bootstrap'/(name+'.hepta')).read_bytes())
                self.assertLessEqual(len(current['functions']),MAX_FUNCTIONS)
                self.assertLessEqual(sum(len(function['blocks']) for function in current['functions']),MAX_BLOCKS)
                self.assertLessEqual(sum(len(block['ops']) for function in current['functions']
                                         for block in function['blocks']),MAX_INSTRUCTIONS)

    def test_original_publication_functions_are_retained_exactly(self):
        self.assertEqual(sha256(owner.WORKER_DAG.encode()).hexdigest(), ORIGINAL_DAG_SHA256)
        original = ast.parse(owner.WORKER_DAG).body[0]
        self.assertEqual(sha256(ast.get_source_segment(owner.WORKER_DAG, original).encode()).hexdigest(),
                         ORIGINAL_PATH_SHA256)
        current = owner.policy_source(stage=True)
        function = next(node for node in ast.parse(current).body if node.name == "worker_path")
        self.assertEqual(ast.get_source_segment(current, function),
                         ast.get_source_segment(owner.WORKER_DAG, original))

    def test_compatibility_policies_retain_the_complete_predecessor_except_header_binding(self):
        for number in ("01", "02"):
            selected = protocol(number)
            for stage in (False, True):
                name = selected.install_stem + ("_dag" if stage else "_owner")
                original=owner.policy_source(stage=stage,protocol=number,compact_header=False)
                predecessor=render_assembly(document(original,canonical_module(number,name))).encode()
                self.assertEqual(sha256(predecessor).hexdigest(),PREDECESSOR[name])
                current=owner.policy_source(stage=stage,protocol=number)
                self.assertEqual(current,owner.compact_artifact_header(original) if stage else original)
                generated = render_assembly(document(current,
                                                     canonical_module(number, name))).encode()
                self.assertEqual(generated, (ROOT/"examples/hia_bootstrap"/(name+".hepta")).read_bytes())
                if stage:
                    before=document(original,canonical_module(number,name))
                    after=document(current,canonical_module(number,name))
                    self.assertEqual(sum(len(f['blocks']) for f in before['functions']),1539)
                    self.assertEqual(sum(len(f['blocks']) for f in after['functions']),1503)

    def test_four_registered_mappings_equal_the_independent_specification(self):
        self.assertEqual(RELEASE_ALIASES, MAPPINGS)
        for source, destination, mode in MAPPINGS:
            self.assertNotIn("/", destination)
            self.assertLessEqual(len(ALIAS_PREFIX) + len(destination), 127)
            self.assertIn(mode, (0o400, 0o500))
            for number in ("01", "02"):
                with self.assertRaises(ValueError):
                    WorkerRecipe(number).publish_release_alias(source, destination, 1, mode, 2)
        with self.assertRaises(ValueError):
            WorkerRecipe().publish_release_alias("hia-mcp-service-jobs-v1", "other", 1, 0o500, 2)
        with self.assertRaises(ValueError):
            WorkerRecipe().publish_release_alias(*MAPPINGS[0][:2], 1, 0o500, 0)


    def test_workspace_initial_member_is_published_from_its_complete_import(self):
        from tools.generate_hia_worker_install_workspace import WORKSPACE_ALIASES
        self.assertEqual(WORKSPACE_ALIASES, (WORKSPACE_MAPPING,))
        state = workspace_fixture()
        self.assertEqual(word(state, 104), len(initial_rows()))
        self.assertNotIn(WORKSPACE_MAPPING[0], [row[0] for row in RETAINED])
        selected = next(row for row in initial_rows() if row[0] == WORKSPACE_MAPPING[0])
        code, output, after = vm("worker_release_alias", state)
        self.assertEqual((code, output), (1, bytes(128)))
        self.assertEqual(after, expected_destination(state, WORKSPACE_MAPPING[1]))
        self.assertEqual(after[294912:294912 + len(initial_rows()) * 32],
                         state[294912:294912 + len(initial_rows()) * 32])
        code, output, after = vm("stage", state)
        self.assertEqual((code, word(after, 0), word(output, 0)), (1, 1400, 319))
        self.assertEqual((word(after, 1072), word(after, 1184), word(after, 1080)),
                         (selected[1], 0, selected[2]))

    def test_workspace_refusals_preserve_complete_state_and_stage_exit65(self):
        cases = list(workspace_refusals())
        self.assertEqual(len(cases), 22)
        self.assertEqual(len({label for label, _ in cases}), len(cases))
        for label, state in cases:
            with self.subTest(case=label):
                self.assertEqual(vm("worker_release_alias", state),
                                 (0, bytes(128), bytes(state)))
                code, output, after = vm("stage", state)
                self.assertEqual((code, word(after, 0), word(output, 0), word(output, 8)),
                                 (1, 99999, 60, 65))

    def test_original_same_name_failure_is_reproduced_and_not_relaxed(self):
        for index, destination in enumerate(("hia-mcp-service", "hia-mcp-service-legacy14")):
            state = fixture()
            state[PAYLOAD:PAYLOAD+len(destination)] = destination.encode()
            put(state, 1500080, len(destination))
            before = bytes(state)
            code, output, after = vm("worker_path", state)
            self.assertEqual(code, index)
            self.assertEqual(output, bytes(128))
            if not code:
                self.assertEqual(after, before)
        state = fixture()
        destination = b"hia-mcp-service"
        state[PAYLOAD:PAYLOAD+len(destination)] = destination
        put(state, 1500080, len(destination))
        registry(state, ())
        self.assertEqual(vm("worker_path", state)[0], 1)

    def test_each_alias_changes_only_the_two_names_and_publication_cursors(self):
        for index in range(4):
            with self.subTest(index=index):
                state = fixture(index)
                code, output, after = vm("worker_release_alias", state)
                self.assertEqual((code, output), (1, bytes(128)))
                self.assertEqual(after, expected_alias(state, index))
                # The original retained release rows are byte-for-byte untouched.
                self.assertEqual(after[1600000:1600000+len(RETAINED)*160],
                                 state[1600000:1600000+len(RETAINED)*160])

    def test_wrong_source_extent_digest_destination_and_duplicate_leave_all_state_unchanged(self):
        count = 0
        for label, state in refusals():
            count += 1
            with self.subTest(case=label):
                self.assertEqual(vm("worker_release_alias", state), (0, bytes(128), bytes(state)))
        self.assertEqual(count, 29)

    def test_actual_stage_refuses_old_duplicate_and_admits_only_registered_alias(self):
        state = fixture()
        code, output, after = vm("stage", state)
        self.assertEqual(code, 1)
        self.assertEqual((word(after, 0), word(output, 0)), (1400, 319))
        self.assertEqual((word(after, 1072), word(after, 1184), word(after, 1080)),
                         (102, 0, 9839443))
        state = fixture()
        put(state, 1500048, 20)
        destination = b"hia-mcp-service"
        state[PAYLOAD:PAYLOAD+len(destination)] = destination
        put(state, 1500080, len(destination))
        code, output, after = vm("stage", state)
        self.assertEqual((code, word(after, 0), word(output, 0), word(output, 8)),
                         (1, 99999, 60, 65))

    def test_alias_commit_preserves_both_old_import_and_explicit_new_identity(self):
        state = fixture()
        next_at = word(state, 1500088)
        next_name = b"hia-mcp-service"
        next_node = struct.pack("<4Q", 11, 3, 0, len(next_name)) + next_name
        state[next_at:next_at+len(next_node)] = next_node
        put(state, 1500008, next_at + len(next_node) - (2 << 20))
        put(state, 1500016, 2)
        _, _, admitted = vm("worker_release_alias", state)
        state = bytearray(admitted)
        put(state, 0, 5917)
        put(state, 1820016, 1002)
        put(state, 1820024, 9839443)
        code, _, committed = vm("stage", state)
        self.assertEqual(code, 4)
        self.assertEqual(word(committed, 1599904), 5)
        self.assertEqual(word(committed, 1500032), next_at)
        code, _, advanced = vm("stage", committed)
        self.assertEqual((code, word(advanced, 1500040), word(advanced, 1500032)),
                         (4, 2, next_at + len(next_node)))
        self.assertEqual((word(advanced, 1048576 + 3 * 64),
                          word(advanced, 1048576 + 3 * 64 + 16)), (101, 9415990))
        for name, fd, size in (
            ("hia-mcp-service", 101, 9415990),
            ("hia-mcp-service-jobs-v1", 102, 9839443),
            ("@mcp-file/hia-mcp-service", 1002, 9839443),
        ):
            current = bytearray(committed)
            raw = name.encode()
            current[PAYLOAD:PAYLOAD+len(raw)] = raw
            put(current, 1500072, PAYLOAD)
            put(current, 1500080, len(raw))
            code, _, after = vm("dag_import", current)
            self.assertEqual((code, word(after, 144), word(after, 152)), (1, fd, size))

    def test_actual_hash_comparison_and_no_replace_link_operation_are_retained(self):
        state = fixture()
        put(state, 0, 5921)
        state[1820200:1820232] = bytes(range(32))
        state[4096:4128] = bytes(reversed(range(32)))
        code, output, after = vm("stage", state)
        self.assertEqual((code, word(after, 0), word(output, 0), word(output, 8)),
                         (1, 99999, 60, 65))
        state = fixture()
        put(state, 0, 5913)
        put(state, 1820064, 777)
        put(state, 1820008, 888)
        code, output, after = vm("stage", state)
        self.assertEqual((code, word(after, 0), word(output, 0), word(output, 8),
                          word(output, 24), word(output, 32), word(output, 40),
                          word(output, 56)), (1, 5914, 265, 777, 888, 1820600, 4096, 204))
        refused = bytearray(after)
        put(refused, 8, (1 << 64) - 17)  # actual Linux EEXIST return
        code, output, after = vm("stage", refused)
        self.assertEqual((code, word(after, 0), word(output, 0), word(output, 8)),
                         (1, 99999, 60, 74))


if __name__ == "__main__":
    unittest.main()

