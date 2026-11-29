"""Preserve current HTTP authoring while adding the reviewed native factoring."""
import ast
import copy
from hashlib import sha1
from pathlib import Path
import unittest
from tools import generate_hia_mcp_http_events as events
from tools import generate_hia_mcp_history_diagnostic as diagnostic
from tools.generate_hia_mcp_http_metadata_stream import events_source

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT/'tests/fixtures/hia_http_capacity_original'


def original(name, blob, actual):
    raw = (FIXTURE/name).read_bytes()
    if sha1(('blob '+str(len(raw))+'\0').encode()+raw).hexdigest() != blob:
        raise ValueError('complete original HTTP author fixture changed')
    namespace = {'__name__': 'fixed_original_http_author', '__file__': str(actual)}
    exec(compile(raw, str(FIXTURE/name), 'exec'), namespace)
    return raw, namespace


class CurrentHttpCapacitySourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_events_raw, cls.old_events = original(
            'events_author_v1.py.txt', 'd32fa803f9f97ba01162641efc13332a3f15baf3', Path(events.__file__))
        cls.old_diagnostic_raw, cls.old_diagnostic = original(
            'diagnostic_author_v1.py.txt', 'e98f20a522be8e3e9dccca20307a1f0cb11d135a', Path(diagnostic.__file__))

    def test_full_current_event_ast_restored_with_phase100_outline_preserved(self):
        tree = ast.parse(events.source())
        matches = [(i, node) for i, node in enumerate(tree.body) if node.name == 'event_replay']
        self.assertEqual(len(matches), 1)
        index, helper = matches[0]
        self.assertEqual([(a.arg, a.annotation.id) for a in helper.args.args],
                         [('o', 'mutbuf'), ('w', 'mutbuf'), ('phase', 'u64'), ('result', 'u64')])
        self.assertEqual(ast.dump(helper.body[-1]), ast.dump(ast.parse('return 0').body[0]))
        guard = ast.parse('if phase >= 200 and phase <= 227:\n return event_replay(o,w,phase,result)').body[0]
        spots = [i for i,n in enumerate(tree.body[0].body) if ast.dump(n)==ast.dump(guard)]
        self.assertEqual(len(spots), 1)
        tree.body[0].body[spots[0]:spots[0]+1] = helper.body[:-1]
        tree.body.pop(index)
        self.assertEqual(ast.dump(tree), ast.dump(ast.parse(self.old_events['source']())))
        self.assertEqual(events.SOURCE, self.old_events['SOURCE'])

    def test_phase100_outline_and_replay_factoring_commute_over_complete_source(self):
        combined = events.split_replay_phases(self.old_events['source']())
        self.assertEqual(ast.dump(ast.parse(combined)), ast.dump(ast.parse(events.source())))

    def test_missing_or_reordered_original_phase_is_refused(self):
        tree = ast.parse(events_source(events.SOURCE))
        body = tree.body[0].body
        candidates = [i for i,n in enumerate(body) if isinstance(n,ast.If)
                      and isinstance(n.test,ast.Compare) and isinstance(n.test.left,ast.Name)
                      and n.test.left.id=='phase' and isinstance(n.test.comparators[0],ast.Constant)
                      and n.test.comparators[0].value in (200,201)]
        self.assertEqual(len(candidates),2)
        missing=copy.deepcopy(tree);missing.body[0].body.pop(candidates[0])
        with self.assertRaisesRegex(ValueError,'phase group changed'):
            events.split_replay_phases(ast.unparse(missing))
        reversed_tree=copy.deepcopy(tree)
        first,second=candidates
        reversed_tree.body[0].body[first],reversed_tree.body[0].body[second]=(
            reversed_tree.body[0].body[second],reversed_tree.body[0].body[first])
        with self.assertRaisesRegex(ValueError,'phase group changed'):
            events.split_replay_phases(ast.unparse(reversed_tree))

    def test_new_else_branch_or_fallthrough_is_refused(self):
        source=events_source(events.SOURCE)
        for kind in ('else','fallthrough'):
            with self.subTest(kind=kind):
                tree=ast.parse(source)
                branch=next(n for n in tree.body[0].body if isinstance(n,ast.If)
                            and ast.dump(n.test)==ast.dump(ast.parse('phase == 200',mode='eval').body))
                if kind=='else':branch.orelse=ast.parse('return 0').body
                else:branch.body.append(ast.parse('phase = 201').body[0])
                with self.assertRaisesRegex(ValueError,'returns directly'):
                    events.split_replay_phases(ast.unparse(tree))

    def test_original_diagnostic_policy_and_lookup_are_complete_unchanged(self):
        current=Path(diagnostic.__file__).read_bytes()
        boundary=b'def source_program():'
        self.assertEqual(current.split(boundary)[0],self.old_diagnostic_raw.split(boundary)[0])
        before=ast.parse(self.old_diagnostic['source_program']())
        after=ast.parse(diagnostic.source_program())
        originals={n.name:ast.dump(n) for n in before.body
                   if n.name!='history_debug_init' and not n.name.startswith('history_debug_bank_')}
        actual={n.name:ast.dump(n) for n in after.body
                if n.name!='history_debug_init' and not n.name.startswith('history_debug_bank_')}
        self.assertEqual(actual,originals)
        self.assertEqual(diagnostic.RANGES_SHA256,'f44fa079024a38570608fd2701793896a19040ca575b7c2df4f9584313142588')


if __name__=='__main__':
    unittest.main()
