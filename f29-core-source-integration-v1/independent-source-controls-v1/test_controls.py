"""Independent current-source and retained-source boundary controls.

These tests execute only Python definitions and ordinary VM source paths. They
never construct a native image, execute a native helper or run blocked domains.
"""
import ast
from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch

BASE=Path(__file__).resolve().parents[1]
ROOT=BASE/'source'
sys.path.insert(0,str(ROOT))
from hepta import hia_vm_integer_divrem_runtime as selected
from hepta import hia_program_runtime as original
from tools import hia_current_source_generation as generation
from tools import hia_frozen_component_sources as engine

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def load_complete(name,path,raw=None):
    source=path.read_bytes() if raw is None else raw
    module=ModuleType(name)
    module.__file__=str(path)
    module.__package__=name.rpartition('.')[0]
    exec(compile(source,str(path),'exec',dont_inherit=True),module.__dict__)
    return module

class NeverExecute:
    def evaluate(self,*args):
        raise AssertionError('source derivation executed arithmetic')
    def guard(self,*args):
        raise AssertionError('source derivation executed a VM')
    def __call__(self,*args,**kwargs):
        raise AssertionError('source derivation constructed a VM')
    def check(self):
        raise AssertionError('source derivation executed its public wrapper')

class IntegerCurrentBoundaryTests(unittest.TestCase):
    def test_00_actual_whole_candidate_and_three_edit_inverse(self):
        name='hepta/hia_vm_integer_divrem_runtime.py'
        before=(BASE/'before'/name).read_bytes()
        after=(ROOT/name).read_bytes()
        self.assertEqual(digest(before),'56666814dd6d4f9aeacde18c33b8bd2d78d5472f792f1681d02bb1b37601b5fe')
        self.assertEqual(digest(after),'61578bf07cd75639b9dbee6f2b677dc3f8ce4d3c7ec2c26796303748b3c6b05b')
        changes=json.loads((BASE/'payload.json').read_bytes())['integer_edits']
        self.assertEqual(len(changes),3)
        restored=after
        for a,b in reversed(changes):
            self.assertEqual(restored.count(b.encode()),1)
            restored=restored.replace(b.encode(),a.encode())
        self.assertEqual(restored,before)
        self.assertEqual(Path(selected.__file__).resolve(),ROOT/name)
        self.assertEqual(digest((ROOT/'hepta/hia_program_runtime.py').read_bytes()),
                         selected.CURRENT_EXACT_COMPARISON_SHA256)

    def test_01_all_actual_profiles_keep_current_verified_body_and_positions(self):
        raw=(ROOT/'hepta/hia_program_runtime.py').read_bytes()
        current=ast.parse(raw)
        definition=next(n for n in current.body if isinstance(n,ast.FunctionDef) and n.name=='_execute_verified_program')
        before=(original._Machine.operation,original._Machine.invoke,original.execute_program,
                original._execute_verified_program)
        for arithmetic,scalar in ((False,False),(True,False),(True,True)):
            with self.subTest(arithmetic=arithmetic,scalar=scalar):
                op,invoke,public,helpers=selected._derive(raw,NeverExecute(),
                    integer_arithmetic=arithmetic,integer_scalar=scalar,return_helpers=True)
                self.assertEqual(len(helpers),1)
                helper=helpers[0]
                self.assertEqual(helper.__code__.co_firstlineno,definition.lineno)
                self.assertIn(digest(raw),helper.__code__.co_filename)
                for fn in (op,invoke,public,helper):
                    self.assertIs(fn.__globals__,original.__dict__)
                self.assertEqual(public.__kwdefaults__,original.execute_program.__kwdefaults__)
                self.assertEqual(helper.__kwdefaults__,original._execute_verified_program.__kwdefaults__)
                cells=dict(zip(public.__code__.co_freevars,public.__closure__))
                self.assertIs(cells['_hia_execute_verified'].cell_contents,helper)
        self.assertEqual(before,(original._Machine.operation,original._Machine.invoke,
                                 original.execute_program,original._execute_verified_program))

    def test_02_prior_source_and_incomplete_arithmetic_repair_reproduce_refusal(self):
        raw=(ROOT/'hepta/hia_program_runtime.py').read_bytes()
        prior=load_complete('hepta._integer_original_boundary',
                            BASE/'before/hepta/hia_vm_integer_divrem_runtime.py')
        with self.assertRaisesRegex(ValueError,'original public machine construction differs'):
            prior._derive(raw,NeverExecute())
        after=(ROOT/'hepta/hia_vm_integer_divrem_runtime.py').read_bytes()
        current=b'if digest in (OPCODE_MEMBERSHIP_SHA256, CURRENT_OPCODE_MEMBERSHIP_SHA256,\n                      CURRENT_EXACT_COMPARISON_SHA256)\n'
        prior_test=b'if digest in (OPCODE_MEMBERSHIP_SHA256, CURRENT_OPCODE_MEMBERSHIP_SHA256)\n'
        self.assertEqual(after.count(current),1)
        mutant=load_complete('hepta._integer_missing_membership_boundary',
                              ROOT/'hepta/hia_vm_integer_divrem_runtime.py',after.replace(current,prior_test))
        with self.assertRaisesRegex(ValueError,'original six-operation arithmetic branch differs'):
            mutant._derive(raw,NeverExecute(),integer_arithmetic=True)

    def test_03_unknown_whole_sources_refuse_before_any_factory_action(self):
        raw=(ROOT/'hepta/hia_program_runtime.py').read_bytes()
        for changed in (raw+b'\n',raw[:-1],raw.replace(b'a < b',b'a > b',1)):
            self.assertNotEqual(changed,raw)
            with self.subTest(sha256=digest(changed)):
                with self.assertRaises(ValueError):
                    selected._derive(changed,NeverExecute(),integer_arithmetic=True,integer_scalar=True)
        with self.assertRaises(ValueError):
            selected._derive(bytearray(raw),NeverExecute())

    def test_04_public_verification_precedes_current_factory_check(self):
        from tests.test_hia_program import arithmetic
        raw=(ROOT/'hepta/hia_program_runtime.py').read_bytes()
        token=RuntimeError('current factory check sentinel')
        class StopsAtCheck(NeverExecute):
            def __init__(self): self.checks=0
            def check(self):
                self.checks+=1
                raise token
        factory=StopsAtCheck()
        _,_,public=selected._derive(raw,factory)
        try:
            original.execute_program(None,'calculate',[1,2])
        except BaseException as exc:
            expected=(type(exc),exc.args)
        else:
            self.fail('original invalid program unexpectedly verified')
        try:
            public(None,'calculate',[1,2])
        except BaseException as exc:
            self.assertEqual((type(exc),exc.args),expected)
            self.assertIsNot(exc,token)
        else:
            self.fail('invalid program bypassed original verification')
        self.assertEqual(factory.checks,0)
        with self.assertRaises(RuntimeError) as caught:
            public(arithmetic('int.add.wrap','u8'),'calculate',[1,2])
        self.assertIs(caught.exception,token)
        self.assertEqual(factory.checks,1)

    def test_05_current_profile_flags_keep_original_rejection_contract(self):
        raw=(ROOT/'hepta/hia_program_runtime.py').read_bytes()
        for flags in ({'integer_arithmetic':1},{'integer_scalar':1},
                      {'integer_arithmetic':False,'integer_scalar':True},
                      {'return_helpers':1}):
            with self.subTest(flags=flags):
                with self.assertRaises(ValueError):
                    selected._derive(raw,NeverExecute(),**flags)

class PackagingPhysicalBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,history=generation.prepare(ROOT)
        cls.names=tuple(generation.UNIFIED393_CURRENT)
        cls.prior,cls.review=generation._unified393_sources(history,cls.names)
        generation.verify_unchanged(history)
        cls.captures=dict(history.captures)
        cls.resource=cls.captures[generation.RESOURCE_CALLER]
        cls.new_row=copy.deepcopy(generation.RESOURCE_PACKAGING_SOURCE_RELATIONS['cold_fixed_write_groups'])
        cls.original_current=engine.history_inverse(cls.resource,cls.new_row,
            generation.UNIFIED393_CURRENT[generation.RESOURCE_CALLER])

    @contextmanager
    def fixture(self):
        with tempfile.TemporaryDirectory(prefix='hia-f29-packaging-source-') as directory:
            root=Path(directory).resolve(strict=True)
            for name,raw in self.captures.items():
                target=root/name
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(raw)
                target.chmod(0o644)
            yield root

    def prepare(self,root,*,take=Path.read_bytes):
        _,history=generation.prepare(root,take=take)
        projected,review=generation._unified393_sources(history,self.names)
        return history,projected,review

    def test_10_exact_new_row_keeps_all_old_rows_and_test_bodies(self):
        before=(BASE/'before/tools/hia_current_source_generation.py').read_bytes()
        old_tree=ast.parse(before)
        declaration=next(n for n in old_tree.body if isinstance(n,ast.Assign) and
                         any(isinstance(t,ast.Name) and t.id=='RESOURCE_PACKAGING_SOURCE_RELATIONS' for t in n.targets))
        old=ast.literal_eval(declaration.value)
        self.assertEqual(set(generation.RESOURCE_PACKAGING_SOURCE_RELATIONS),set(old)|{'cold_fixed_write_groups'})
        for name,row in old.items():
            self.assertEqual(generation.RESOURCE_PACKAGING_SOURCE_RELATIONS[name],row)
        self.assertEqual(generation.pin(self.resource),{'bytes':105441,'sha256':'fe49c119f875fab4073bd75884b6d401a0aee647aa7fa40a1e0be1d8a7609d16'})
        self.assertEqual(generation.pin(self.original_current),generation.UNIFIED393_CURRENT[generation.RESOURCE_CALLER])
        self.assertEqual(generation._forward_source_relation(self.original_current,self.new_row,engine),self.resource)
        def functions(raw):
            return [(n.name,ast.dump(n,include_attributes=False)) for n in ast.walk(ast.parse(raw))
                    if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
        self.assertTrue(functions(self.resource))
        self.assertEqual(functions(self.resource),functions(self.original_current))

    def test_11_complete_current_group_keeps_physical_and_retained_views_separate(self):
        self.assertEqual({n:generation.pin(raw) for n,raw in self.prior.items()},generation.UNIFIED393_PRIOR)
        self.assertEqual(self.review['complete_current_sources'],
                         {n:generation.pin(self.captures[n]) for n in self.names})
        self.assertEqual(self.review['additive_packaging_source_history']['profile'],'cold_fixed_write_groups')
        for name in self.names:
            self.assertEqual((ROOT/name).read_bytes(),self.captures[name])
        self.assertFalse(self.review['physical_capture_rewritten'])
        self.assertFalse(self.review['original_fixed_authorities_changed'])
        self.assertFalse(self.review['original_test_methods_changed'])
        self.assertFalse(self.review['current_product_execution_qualified'])
        self.assertFalse(self.review['whole_native_stack_qualified'])

    def test_12_prior_generation_reproduces_original_physical_group_refusal(self):
        prior=load_complete('tools._original393_prior_generation',
                            BASE/'before/tools/hia_current_source_generation.py')
        _,history=generation.prepare(ROOT)
        with self.assertRaisesRegex(ValueError,'physical source group is mixed or unreviewed'):
            prior._unified393_sources(history,self.names)
        generation.verify_unchanged(history)

    def test_13_partial_groups_unknown_bytes_and_mixed_old_files_refuse(self):
        for name in self.names:
            for changed in (self.captures[name]+b'\n',self.prior[name]):
                with self.subTest(path=name,sha256=digest(changed)),self.fixture() as root:
                    (root/name).write_bytes(changed)
                    with self.assertRaises((ValueError,OSError)):
                        self.prepare(root)
        for names in (self.names[:-1],self.names[1:]):
            _,history=generation.prepare(ROOT)
            with self.assertRaisesRegex(ValueError,'omitted its complete group'):
                generation._unified393_sources(history,names)
            generation.verify_unchanged(history)

    def test_14_complete_older_packaging_views_and_original_group_remain_supported(self):
        rows=generation.RESOURCE_PACKAGING_SOURCE_RELATIONS
        older=[self.original_current]
        older.extend(generation._forward_source_relation(self.original_current,row,engine)
                     for name,row in rows.items() if name!='cold_fixed_write_groups')
        for raw in older:
            with self.subTest(sha256=digest(raw)),self.fixture() as root:
                (root/generation.RESOURCE_CALLER).write_bytes(raw)
                history,projected,review=self.prepare(root)
                self.assertEqual(projected,self.prior)
                generation.verify_unchanged(history)
        with self.fixture() as root:
            for name,raw in self.prior.items():
                (root/name).write_bytes(raw)
            history,projected,review=self.prepare(root)
            self.assertEqual(projected,{})
            self.assertIsNone(review)
            generation.verify_unchanged(history)

    def test_15_original_immutable_engine_and_fixture_are_still_required(self):
        for name in (generation.ENGINE,generation.UNIFIED393_FIXTURE):
            for missing in (False,True):
                with self.subTest(path=name,missing=missing),self.fixture() as root:
                    path=root/name
                    if missing:path.unlink()
                    else:path.write_bytes(path.read_bytes()+b'\n')
                    with self.assertRaises((ValueError,OSError)):
                        self.prepare(root)

    def test_16_current_physical_inputs_are_rechecked_after_successful_projection(self):
        for name in (*self.names,generation.ENGINE,generation.SELF):
            for change in ('bytes','mode'):
                with self.subTest(path=name,change=change),self.fixture() as root:
                    history,_,_=self.prepare(root)
                    path=root/name
                    if change=='bytes':path.write_bytes(path.read_bytes()+b'\n')
                    else:path.chmod(0o600)
                    with self.assertRaises((ValueError,OSError)):
                        generation.verify_unchanged(history)

    def test_17_forged_captures_and_tampered_hunks_cannot_borrow_current_identity(self):
        with self.fixture() as root:
            def forged(path):
                return self.original_current if path==root/generation.RESOURCE_CALLER else path.read_bytes()
            with self.assertRaises((ValueError,OSError)):
                self.prepare(root,take=forged)
        for index in range(len(self.new_row['hunks'])):
            mutated=copy.deepcopy(generation.RESOURCE_PACKAGING_SOURCE_RELATIONS)
            mutated['cold_fixed_write_groups']['hunks'][index]['old_offset']+=1
            with self.subTest(hunk=index),self.fixture() as root:
                with patch.object(generation,'RESOURCE_PACKAGING_SOURCE_RELATIONS',mutated):
                    with self.assertRaises(ValueError):
                        self.prepare(root)

if __name__=='__main__':
    unittest.main(verbosity=2)
