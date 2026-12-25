"""Pure compile-time reference boundary. Supplied graph is synthetic; no native call."""
from pathlib import Path
import sys
import os
import json
import hashlib

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from hepta.hia_module_import_scope import select_repository_namespaces, check_repository_imports
select_repository_namespaces()
from experiments.hia_compiler_modules_v5.scale_fixture import program
from experiments.hia_compiler_modules_v5_workspace.test_workspace_protocol import synthetic_result
from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import capture_workspace, bind_graph_result, wire, WorkspaceRejected
from hepta.hia_native_helpers import native_helpers_scope_active

def workspace(n):
    doc = program(n+1, 1)
    funcs = doc['functions']
    provider = funcs[-1]
    return {'schema':'hepta.hia.core-workspace.v1','entry':'entry_module',
            'modules':[{'core':{'schema':doc['schema'],'module':'entry_module','functions':funcs[:-1]},
                        'imports':[{'alias':provider['name'],'module':'provider_module','symbol':provider['name']}],
                        'exports':['f0']},
                       {'core':{'schema':doc['schema'],'module':'provider_module','functions':[provider]},
                        'imports':[],'exports':[provider['name']]}]}
def sha(raw): return hashlib.sha256(raw).hexdigest()
assert not native_helpers_scope_active()
assert not any(k.startswith('HEPTA_HIA_') for k in os.environ)
assert sys.flags.optimize == 0
w=workspace(127)
raw=wire(w)
cap=capture_workspace(raw,entry='f0')
budgets=json.loads(cap.budgets_json)
assert budgets[0]['functions']==127 and budgets[0]['imports']==1 and budgets[0]['function_records_including_imports']==128
assert budgets[1]['functions']==1 and budgets[1]['imports']==0
graph=synthetic_result(w,[1,0])
plan=bind_graph_result(cap,graph)
assert [m.module for m in plan.modules]==['provider_module','entry_module']
actual=json.loads(plan.modules[1].wire)
assert actual['core']['functions']==w['modules'][0]['core']['functions']
assert actual['imports']==[dict(w['modules'][0]['imports'][0],params=['mutbuf','u64'],returns=['u64'],effects=['read','write','trap'])]
binding=json.loads(plan.binding_json)
assert binding['whole_Core_admitted_before_module_inputs'] is True
assert binding['supplied_result_binding_is_native_execution_evidence'] is False
assert binding['native_operation_and_output_admission_pending'] is True
negative=workspace(128)
assert len(negative['modules'][0]['core']['functions'])+len(negative['modules'][0]['imports'])==129
negative_raw=wire(negative)
try:
    capture_workspace(negative_raw,entry='f0')
except WorkspaceRejected as e:
    assert str(e)=='module definitions plus typed imports exceed unchanged 128 records'
    refusal=str(e)
else:
    raise AssertionError('129 records unexpectedly admitted')
check_repository_imports()
assert not native_helpers_scope_active()
assert not any(k.startswith('HEPTA_HIA_') for k in os.environ)
print(json.dumps({'scope':'pure reference compile-time workspace metadata; graph supplied synthetic, no native evidence','positive':{'workspace_sha256':sha(raw),'budgets':budgets,'graph_sha256':sha(graph),'binding':binding,'typed_import':actual['imports'],'module_order':[m.module for m in plan.modules]},'negative':{'workspace_sha256':sha(negative_raw),'local':128,'imports':1,'records':129,'refusal':refusal}},sort_keys=True))
