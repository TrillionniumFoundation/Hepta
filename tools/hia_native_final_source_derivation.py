"""Capture the final domain with unchanged source and product observers."""
from __future__ import annotations
from pathlib import Path
import ast,json,sys
from types import CodeType,FunctionType,SimpleNamespace
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
if __package__ in (None,''):sys.path.insert(0,str(ROOT))
from tools import hia_public_typed_source_derivation as previous
from tools import hia_native_final_source_profile as current
from tools import hia_native_final_native_prepare as preparation
from tools import hia_native_final_source_history as history
from tools import hia_native_final_proof_consumer_prepare as release
SELF='tools/hia_native_final_source_derivation.py'
EXECUTED_SOURCE=Path(__file__).read_bytes()
PREVIOUS_PIN=(6283,'f00a9a226e139de85bafd466045cde0fb5ea44c0c2d293785ef37d85a4ca23e2')
PROFILE=current.PROFILE
require,pin,service=current.require,current.pin,current.SERVICE

def checked_previous():
    current.checked_previous()
    require(pin(Path(previous.__file__).read_bytes())==PREVIOUS_PIN,'complete public observer differs')
    previous.checked_previous()
    require((ROOT/SELF).read_bytes()==EXECUTED_SOURCE,'executing final observer differs')

def function_program(name,replacements=()):
    return service.retained_function(previous,'function_program',PREVIOUS_PIN,
        {'checked_previous':checked_previous})(name,replacements)

def selected_authority_paths(raw,profile):
    require(profile==PROFILE,'final capture requires its explicit domain')
    retired=current.inverse_authority(raw)
    public=current.previous.inverse_authority(retired)
    old=previous.selected_authority_paths(public,previous.PROFILE)
    selected=json.loads(raw)['paths']
    expected=sorted([*[name for name in old if name not in current.RETIRED],*current.ADDITIONS])
    require(len(old)==1934 and set(current.RETIRED)<=set(old)
            and selected==expected and len(selected)==current.SOURCE_COUNT,
            'complete final capture domain differs')
    return selected

def scope():
    typed=SimpleNamespace(**dict(vars(previous.previous),bridge_derivation=release.bridge_derivation_view()))
    return dict(vars(previous),ROOT=ROOT,SELF=SELF,EXECUTED_SOURCE=EXECUTED_SOURCE,
        previous=typed,
        PROFILE=PROFILE,current=current,preparation=preparation,history=history,
        checked_previous=checked_previous,function_program=function_program,
        selected_authority_paths=selected_authority_paths,capture_function=capture_function,
        preparation_validator=preparation_validator,
        generation_preparation_validator=generation_preparation_validator,
        bridge_preparation_validator=bridge_preparation_validator,
        validate_preparation_selection=validate_preparation_selection,
        product_scope=product_scope,capture=capture,capture_products=capture_products)

def retained(name):
    checked_previous()
    return service.retained_function(previous,name,PREVIOUS_PIN,scope())

def capture_function():
    return retained('capture_function')()

def capture(source,expected_head,expected_tree,output,*,authority_profile):
    return retained('capture')(source,expected_head,expected_tree,output,authority_profile=authority_profile)

def preparation_validator():
    return retained('preparation_validator')()

def generation_preparation_validator():
    return retained('generation_preparation_validator')()

def bridge_preparation_validator():
    return retained('bridge_preparation_validator')()

def validate_preparation_selection(report,source):
    return retained('validate_preparation_selection')(report,source)

def product_code(products):
    """Authenticate complete-module code before retaining private callbacks."""
    raw=Path(products.__file__).read_bytes()
    require(pin(raw)==previous.previous.previous.PRODUCTS_PIN,
            'complete original service product observer differs')
    nodes=[node for node in ast.parse(raw).body if isinstance(node,ast.FunctionDef)]
    names={node.name for node in nodes}
    require(len(names)==len(nodes),'original product function inventory differs')
    program=compile(raw,str(Path(products.__file__).resolve()),'exec',
                    dont_inherit=True,optimize=sys.flags.optimize)
    code={value.co_name:value for value in program.co_consts
          if type(value)is CodeType and value.co_name in names}
    require(set(code)==names,'complete original product code inventory differs')
    for name in names:
        function=vars(products).get(name)
        require(type(function)is FunctionType and function.__globals__ is vars(products)
                and function.__code__==code[name],
                'original product function differs from complete source: '+name)
    return code


def native_record_program(products):
    """Retain all original capture checks and one existing native publication."""
    product_code(products)
    raw=Path(products.__file__).read_bytes()
    nodes=[node for node in ast.parse(raw).body if isinstance(node,ast.FunctionDef)
           and node.name=='_capture_record']
    require(len(nodes)==1,'complete original record capture inventory differs')
    original=ast.Module(body=nodes,type_ignores=[])
    selected=deepcopy(original)
    changes=(
        ('raw, info = reader.read(DEVELOPMENT_RECORD)',
         'raw, info = reader.read(DEVELOPMENT_RECORD)\n'
         'current.require(DEVELOPMENT_RECORD in observed and DEVELOPMENT_RECORD in states '
         'and prior.pin(raw) == observed[DEVELOPMENT_RECORD] '
         'and prior.file_identity(info) == states[DEVELOPMENT_RECORD], '
         '"default Worker record differs from its complete native capture")'),
        ('if record["changed"] or record["mode_changed"]:\n'
         '    member = f"product-{len(payloads):06d}.bin"\n'
         '    payloads[DEVELOPMENT_RECORD] = (member, raw)\n'
         '    record["member"] = member\n'
         '    result["files"].append(record)',
         'native_rows = [item for item in result["files"] if item.get("path") == DEVELOPMENT_RECORD]\n'
         'if record["changed"] or record["mode_changed"]:\n'
         '    current.require(len(native_rows) == 1 and native_rows[0].get("kind") == "native" '
         'and DEVELOPMENT_RECORD in payloads, "default Worker record lacks its unique native publication")\n'
         '    native = native_rows[0]\n'
         '    member, content = payloads[DEVELOPMENT_RECORD]\n'
         '    current.require(content == raw and native.get("member") == member '
         'and all(native.get(key) == record[key] for key in '
         '("path", "before", "bytes", "sha256", "mode", "git_mode", "git_blob", "changed", "mode_changed")), '
         '"default Worker native publication differs from the complete record")\n'
         '    record["member"] = member\n'
         'else:\n'
         '    current.require(not native_rows and DEVELOPMENT_RECORD not in payloads, '
         '"unchanged default Worker record has an extra publication")'),
    )
    replace=preparation.previous.previous.previous.previous._replace_statements
    parsed=[(ast.parse(before).body,ast.parse(after).body) for before,after in changes]
    for before,after in parsed:replace(selected,before,after,1)
    constants=(('development_record','native_record_relation',1),
               ('development_records','native_record_relations',1))
    selected=service.replace_constants(selected,constants)
    def membership(tree,before,after):
        found=[]
        for node in ast.walk(tree):
            if isinstance(node,ast.Dict):
                for key,value in zip(node.keys,node.values):
                    if isinstance(key,ast.Constant) and key.value=='native_authority_member':
                        require(isinstance(value,ast.Constant) and value.value is before,
                                'original record membership declaration differs')
                        found.append(value)
        require(len(found)==1,'one explicit native record membership declaration required')
        found[0].value=after
    membership(selected,False,True)
    restored=deepcopy(selected)
    membership(restored,True,False)
    restored=service.replace_constants(restored,tuple((b,a,n) for a,b,n in constants))
    for before,after in reversed(parsed):replace(restored,after,before,1)
    require(ast.dump(restored,include_attributes=False)==ast.dump(original,include_attributes=False),
            'complete original record capture AST inverse differs')
    return selected

def native_record_capture(original,products):
    namespace=dict(original.__globals__)
    tree=native_record_program(products)
    exec(compile(ast.fix_missing_locations(tree),'<native-final-record-relation>','exec'),namespace)
    return namespace['_capture_record']

def product_observer_view():
    """Bind the unchanged full record observer to the one published protocol."""
    checked_previous()
    typed=previous.previous
    retained_current=typed.previous
    products=retained_current.previous_products
    require(history.WORKER_PROTOCOL=='03','only the native default Worker is published')
    require(pin(Path(products.__file__).read_bytes())==retained_current.PRODUCTS_PIN,
            'complete original service product observer differs')
    bindings={'DEVELOPMENT_RECORD':history.WORKER_PATHS['record'],
              'TABLE':history.WORKER_PATHS['table'],'POLICY':history.WORKER_PATHS['policy']}
    authority=(ROOT/current.AUTHORITY).read_bytes()
    current.inverse_authority(authority)
    require(set(bindings.values())<=set(json.loads(authority)['paths'])
            and set(bindings.values()).isdisjoint(current.RETIRED),
            'default Worker record/table/policy must be actual native authority members')
    namespace=dict(vars(products),**bindings)
    code=product_code(products)
    namespace['_verify_record']=FunctionType(code['_verify_record'],namespace,'_verify_record')
    view=SimpleNamespace(**namespace)
    current_view=SimpleNamespace(**dict(vars(retained_current),previous_products=view))
    return SimpleNamespace(**dict(vars(typed),previous=current_view))

def product_scope(namespace=None):
    checked_previous()
    selected=service.retained_function(previous,'product_scope',PREVIOUS_PIN,
        dict(scope(),previous=product_observer_view()))(namespace)
    # The protocol 03 record is already in the original native capture. The
    # explicit full inverse preserves all old checks and reuses that publication.
    products=previous.previous.previous.previous_products
    code=product_code(products)
    selected['_service_record_capture']=native_record_capture(selected['_service_record_capture'],products)
    require(selected['_service_record_verify'].__code__==code['_verify_record'],
            'complete original terminal record verifier differs')
    return selected

def capture_products(source,preparation_path,source_input,expected_head,output):
    return retained('capture_products')(source,preparation_path,source_input,expected_head,output)

def main():
    return retained('main')()

if __name__=='__main__':main()
