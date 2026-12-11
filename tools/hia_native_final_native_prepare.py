"""Select the final native domain through unchanged original production gates."""
from __future__ import annotations
import ast
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
ROOT=Path(__file__).resolve().parents[1]
if __package__ in (None,''):sys.path.insert(0,str(ROOT))
from tools import hia_public_typed_native_prepare as previous
from tools import hia_native_final_source_profile as selected
from tools import hia_native_final_proof_consumer_prepare as release
from tools import hia_native_final_worker_sources as worker_sources
SELF='tools/hia_native_final_native_prepare.py'
EXECUTED_SOURCE=Path(__file__).read_bytes()
PREVIOUS_PIN=(7002,'7f0b5f19da4b70cb6d2ad9daa56b517a72433d10d3bebb8d3fdbc6bb4400d90e')
SCHEMA='hepta.hia.native-final-operator-preparation-selection.v1'
TYPED_SCHEMA='hepta.hia.native-final-source-selection.v1'
PROFILE=selected.OPERATOR_PROFILE
TYPED_RECORD='native_final_source_successor'
COMMON_RECORD='native_final_operator_source_successor'
require,pin,service=selected.require,selected.pin,selected.SERVICE
bridge=previous.bridge
TYPED_SOURCES=tuple(dict.fromkeys((*previous.TYPED_SOURCES,*selected.SOURCES,SELF,*selected.ADDITIONS,*release.PROOF_SOURCES,*worker_sources.SOURCES)))
SOURCES=tuple(dict.fromkeys((*previous.SOURCES,*selected.SOURCES,SELF,*release.PROOF_SOURCES,*worker_sources.SOURCES)))

def checked_previous():
    selected.checked_previous()
    require(pin(Path(previous.__file__).read_bytes())==PREVIOUS_PIN,'complete public/typed producer selector differs')
    require((ROOT/SELF).read_bytes()==EXECUTED_SOURCE,'executing final producer selector differs')

def checked_additions(source):
    checked_previous()
    public=selected.previous.previous
    capture=service.retained_function(public,'checked_additions',selected.previous.PREVIOUS_PIN,
        {'ROOT':ROOT,'ADDITIONS':selected.ADDITIONS,'checked_previous':checked_previous})
    rows=capture(source)
    require(rows=={n:dict(zip(('bytes','sha256'),selected.ADDITION_PINS[n]))
                   for n in selected.ADDITIONS},'final native additions differ from exact source pins')
    return rows

current=SimpleNamespace(**dict(vars(selected),checked_additions=checked_additions))

def function_program(name,replacements=()):
    checked_previous()
    nodes=[n for n in ast.parse(Path(previous.__file__).read_bytes()).body
           if isinstance(n,ast.FunctionDef) and n.name==name]
    require(len(nodes)==1,'complete original producer function differs: '+name)
    return service.replace_constants(ast.Module(body=nodes,type_ignores=[]),replacements)

def scope():
    common=release.common_native_view()
    return dict(vars(previous),ROOT=ROOT,SELF=SELF,EXECUTED_SOURCE=EXECUTED_SOURCE,
        previous=common,bridge=common.bridge,
        current=current,checked_previous=checked_previous,SCHEMA=SCHEMA,TYPED_SCHEMA=TYPED_SCHEMA,
        PROFILE=PROFILE,TYPED_SOURCES=TYPED_SOURCES,SOURCES=SOURCES,
        TYPED_RECORD=TYPED_RECORD,COMMON_RECORD=COMMON_RECORD)

def capture_typed(source):
    tree=function_program('capture_typed',(
        ('retained_1924_authority','retained_1876_authority',1),
        ('retained_1923_cold_catalog','retained_1875_cold_catalog',1)))
    namespace=scope()
    exec(compile(ast.fix_missing_locations(tree),'<final-complete-source-selection>','exec'),namespace)
    record=namespace['capture_typed'](source)
    record['explicit_retirement_relation']={'path':selected.previous.DOCUMENT,
        'bytes':selected.previous.DOCUMENT_PIN[0],'sha256':selected.previous.DOCUMENT_PIN[1],
        'retired_paths':list(selected.RETIRED),'historical_files_remain_physical':False}
    return record

def unchanged_typed(source,record):
    require(type(record)is dict and capture_typed(source)==record,'final physical source selection changed')

def capture_selection(source):
    return service.retained_function(previous,'capture_selection',PREVIOUS_PIN,scope())(source)

def unchanged(source,record):
    require(type(record)is dict and capture_selection(source)==record,'final operator source selection changed')

def select_main(raw):
    checked_previous()
    original=service.retained_function(previous,'select_main',PREVIOUS_PIN,scope())(raw)
    result=deepcopy(original)
    edits=(
        ('from tools.hia_public_typed_source_profile import generate',
         'from tools.hia_native_final_source_profile import generate',1),
        ('module("u64-c2-construction-check", "tools.hia_public_typed_source_profile", ["--source", str(source)])',
         'module("u64-c2-construction-check", "tools.hia_native_final_source_profile", ["--source", str(source)])',1),
        # The final domain admits exact canonical bytes, including key order.
        # Keep the original writer for every other preparation artifact.
        ('write_json(source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json", source_files)',
         'from tools.hia_native_final_source_profile import canonical as _final_cold_canonical, inverse_cold as _final_cold_inverse\n'
         '_final_cold_bytes = _final_cold_canonical(source_files)\n'
         '_final_cold_inverse(_final_cold_bytes)\n'
         'if (source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json").read_bytes() != _final_cold_bytes:\n'
         '    (source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json").write_bytes(_final_cold_bytes)',1),
        ('module("worker-native-authority", "tools.generate_hia_native_worker_sources", ["--native-source-authority", str(authority_path)])',
         'module("worker-native-authority", "tools.hia_native_final_worker_sources", ["--native-source-authority", str(authority_path)])',1),
        ('module("worker-native-authority-check", "tools.generate_hia_native_worker_sources", ["--native-source-authority", str(authority_path), "--check"])',
         'module("worker-native-authority-check", "tools.hia_native_final_worker_sources", ["--native-source-authority", str(authority_path), "--check"])',1))
    replace=previous.previous.previous.previous._replace_statements
    parsed=[(ast.parse(a).body,ast.parse(b).body,count) for a,b,count in edits]
    for before,after,count in parsed:replace(result,before,after,count)
    restored=deepcopy(result)
    for before,after,count in reversed(parsed):replace(restored,after,before,count)
    require(ast.dump(restored,include_attributes=False)==ast.dump(original,include_attributes=False),
            'complete original producer AST inverse differs')
    return result

def preparation_function():
    return service.retained_function(previous,'preparation_function',PREVIOUS_PIN,
        dict(scope(),select_main=select_main,capture_typed=capture_typed,
             unchanged_typed=unchanged_typed,capture_selection=capture_selection,unchanged=unchanged))()

def main():
    return preparation_function()()

if __name__=='__main__':main()
