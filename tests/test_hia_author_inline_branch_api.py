"""Structural scope only; actual branch frame/live proof is developer qualification."""
import unittest
from tools.generate_hia_selfhost import Builder
from hepta.hia_author_layout_native import make_branch_layout_author_builder
class InlineBranchTests(unittest.TestCase):
    def test_default_host_shape_and_order(self):
        b=Builder.__new__(Builder)
        env={'z':('v2','readbuf'),'a':('v2','readbuf'),'x':('v7','bool')}
        then={'id':'b9'};other={'id':'b4'}
        term=b.branch_term('v7',then,other,env)
        self.assertEqual(term,{'op':'branch','cond':'v7','then':{'target':'b9','args':['v2','v2','v7']},
            'else':{'target':'b4','args':['v2','v2','v7']}})
        self.assertEqual(list(env),['z','a','x'])
        self.assertIsNot(term['then']['args'],term['else']['args'])
    def test_selected_subclass_only_extends_branch_helper(self):
        class Base:
            def unrelated(self):return 'original'
        branch=make_branch_layout_author_builder(Base,object())
        self.assertEqual(set(branch.__dict__)-{'__module__','__doc__','__dict__','__weakref__'},{'branch_term'})
        self.assertEqual(branch().unrelated(),'original')
