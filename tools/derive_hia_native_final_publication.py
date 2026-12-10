"""Run original production and nine-stage derivation for the final native domain."""
from __future__ import annotations
import ast
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if __package__ in (None,''):sys.path.insert(0,str(ROOT))
from tools import derive_hia_public_typed_publication as previous
from tools import hia_native_final_source_profile as current
from tools import hia_native_final_source_derivation as selected
from tools import hia_native_final_source_history as history
from tools import export_hia_native_final_bootstrap as export
SELF='tools/derive_hia_native_final_publication.py'
EXECUTED_SOURCE=Path(__file__).read_bytes()
PREVIOUS_PIN=(8426,'9e1ce53e022eca35f79dd5cce7bde34375bfe58e65cd07ead37536c6f68510f6')
SCHEMA='hepta.hia.native-final-publication-observation.v1'
FRONTEND_AUTHOR='tools/author_hia_native_final_distribution_frontend.py'
SUPPORT=(current.SELF,selected.preparation.SELF,selected.SELF,history.SELF,history.AUTHOR,
    history.PROFILE,SELF,export.SELF,FRONTEND_AUTHOR,'tests/test_hia_native_final_publication.py',
    current.DOCUMENT,current.AUTHOR,current.previous.SELF,current.previous.DOCUMENT,
    'tools/hia_native_final_release_prepare.py','tests/test_hia_native_final_release_prepare.py')
service=current.SERVICE
need,pin,encoded,original=previous.need,previous.pin,previous.encoded,previous.original

def checked_previous():
    current.checked_previous()
    need(current.pin(Path(previous.__file__).read_bytes())==PREVIOUS_PIN,
         'complete public native publication reader differs')
    previous.checked_previous()
    need((ROOT/SELF).read_bytes()==EXECUTED_SOURCE,'executing final publication reader differs')

def scope():
    return dict(vars(previous),ROOT=ROOT,SELF=SELF,EXECUTED_SOURCE=EXECUTED_SOURCE,
        SCHEMA=SCHEMA,FRONTEND_AUTHOR=FRONTEND_AUTHOR,SUPPORT=SUPPORT,
        current=current,selected=selected,history=history,export=export,
        checked_previous=checked_previous,typed_function_program=typed_function_program,
        retained_initializer=retained_initializer,retained_preparation_reader=retained_preparation_reader,
        check_producer_input=check_producer_input,observation_classes=observation_classes,
        preparation_program=preparation_program,derivation_program=derivation_program,
        prepare=prepare,derivation_function=derivation_function)

def function(name,replacements=()):
    checked_previous()
    if not replacements:
        return service.retained_function(previous,name,PREVIOUS_PIN,scope())
    nodes=[n for n in ast.parse(Path(previous.__file__).read_bytes()).body
           if isinstance(n,ast.FunctionDef) and n.name==name]
    need(len(nodes)==1,'complete public publication function differs: '+name)
    tree=service.replace_constants(ast.Module(body=nodes,type_ignores=[]),replacements)
    namespace=scope()
    exec(compile(ast.fix_missing_locations(tree),'<native-final-complete-publication-function>','exec'),namespace)
    return namespace[name]

def typed_function_program(name,replacements=()):
    return function('typed_function_program')(name,replacements)

def retained_initializer():
    return function('retained_initializer',
        (('public_typed_source_selection','native_final_source_selection',1),))()

def retained_preparation_reader(manifest_pin,contract_pin):
    return function('retained_preparation_reader')(manifest_pin,contract_pin)

def check_producer_input(raw,metadata,before,after):
    return function('check_producer_input')(raw,metadata,before,after)

def observation_classes():
    return function('observation_classes')()

def preparation_program():
    return function('preparation_program')()

def derivation_program():
    return function('derivation_program',
        (('PUBLIC_TYPED_THIRTEEN_PRODUCTS_PASS','NATIVE_FINAL_THIRTEEN_PRODUCTS_PASS',1),))()

def prepare(source,expected_head,output,root_git_source):
    return function('prepare')(source,expected_head,output,root_git_source)

def derivation_function(manifest_pin,contract_pin):
    return function('derivation_function')(manifest_pin,contract_pin)

def main():
    return function('main')()

if __name__=='__main__':main()
