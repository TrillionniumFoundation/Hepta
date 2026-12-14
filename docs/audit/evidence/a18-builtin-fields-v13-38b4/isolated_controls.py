"""Exercise exact extracted pure comparator controls; not a repository/owner qualification."""
from pathlib import Path
from types import CodeType, FunctionType, ModuleType, SimpleNamespace
import ast, io, json, sys, unittest
ROOT=Path('/dev/shm/verification-platform-a18-recovery-v13')
GENERATION=Path('/dev/shm/verification-platform-a18-recovery-v12/generation.before.py')

def extract_function(raw, filename, name, namespace):
    nodes=[node for node in ast.parse(raw).body if isinstance(node,ast.FunctionDef) and node.name==name]
    assert len(nodes)==1
    exec(compile(ast.Module(body=nodes,type_ignores=[]),filename,'exec'),namespace)
    return namespace[name]

tools=ModuleType('tools'); tools.__path__=[]
generation=ModuleType('tools.hia_current_prepare_c6_source_generation')
generation.FunctionType=FunctionType
extract_function(GENERATION.read_bytes(),str(GENERATION),'_author_value',vars(generation))
binding=ModuleType('tools.hia_current_prepare_c6_source_generation_binding')
binding.FunctionType=FunctionType; binding.generation=generation
binding.__file__=str(ROOT/'binding.candidate.py')
binding.EXECUTED_SOURCE=Path(binding.__file__).read_bytes()
extract_function(binding.EXECUTED_SOURCE,binding.__file__,'_author_snapshot_matches',vars(binding))
tools.hia_current_prepare_c6_source_generation=generation
tools.hia_current_prepare_c6_source_generation_binding=binding
sys.modules['tools']=tools
sys.modules[generation.__name__]=generation
sys.modules[binding.__name__]=binding

def bridge_code(raw, filename, name):
    nodes=[node for node in ast.parse(raw).body if isinstance(node,ast.FunctionDef) and node.name==name]
    assert len(nodes)==1
    module=compile(ast.Module(body=nodes,type_ignores=[]),filename,'exec')
    return next(code for code in module.co_consts if type(code) is CodeType and code.co_name==name)

namespace={'unittest':unittest,'generation':generation,'current':SimpleNamespace(_bridge_code=bridge_code)}
tree=ast.parse((ROOT/'tests.candidate.py').read_bytes())
cls=next(node for node in tree.body if isinstance(node,ast.ClassDef) and node.name=='CurrentBuiltinFieldRepresentationSourceTests')
exec(compile(ast.Module(body=[cls],type_ignores=[]),str(ROOT/'tests.candidate.py'),'exec'),namespace)
case=namespace[cls.name]
names=[name for name in unittest.defaultTestLoader.getTestCaseNames(case)
       if name!='test_owner_rejects_synchronized_default_reflection_before_any_new_read']
assert len(names)==7
stream=io.StringIO()
result=unittest.TextTestRunner(verbosity=2,stream=stream).run(unittest.TestSuite(case(name) for name in names))
assert not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses
record={'scope':'isolated exact-function checks on local interpreter; real repository owner and source gate NOT executed',
        'tests':names,'count':result.testsRun,'passed':result.wasSuccessful(),'python':sys.version,
        'ordinary_qualified':False,'source_gate_qualified':False,'native_calls':0,'output':stream.getvalue()}
(ROOT/'ISOLATED_CONTROLS.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
raise SystemExit(0 if result.wasSuccessful() else 1)
