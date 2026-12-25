"""Source-only provenance and unchanged public AST readback."""
from pathlib import Path
import ast,hashlib,json,sys
W=Path(__file__).resolve().parent;R=Path('/tmp/hia-wave41-extracted/hia_core-0.3.0');O=W/'overlay';H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
delta=json.loads((W/'DELTA-PINS.json').read_bytes())
for row in delta['overlay_rows']:
    src=R/row['path'];assert (H(src) if src.exists() else None)==row['base_sha256'] and H(O/row['path'])==row['overlay_sha256']
def top(path):return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(path.read_bytes()).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
for path,changed,added in [('hepta/hia_author_statement_action_native.py',{'make_statement_action_author_builder'},set()),('hepta/hia_original_author_source_envelope_native.py',{'_document_original_source_layout_envelope'},{'document_original_source_layout_envelope_operation_json_verify_bytes_return_v2'}),('tools/generate_hia_selfhost.py',set(),{'document_native_original_author_source_envelope_operation_json_verify_bytes_return_v2'})]:
    b=top(R/path);a=top(O/path);assert set(a)-set(b)==added and not set(b)-set(a) and {n for n in b if a[n]!=b[n]}==changed
assert H(R/'docs/HIA_SELFHOST_CORE_SUPPORT.json')==delta['w41_base_support_sha256']
sys.path[:0]=[str(R),str(R)];import hepta,tools
hepta.__path__.insert(0,str(O/'hepta'));tools.__path__=[str(O/'tools'),*tools.__path__]
from hepta import hia_author_expression_plan_v2_native as v2
from tools import generate_hia_selfhost as gen
assert Path(v2.__file__).resolve()==O/'hepta/hia_author_expression_plan_v2_native.py' and Path(gen.__file__).resolve()==O/'tools/generate_hia_selfhost.py'
assert callable(gen.document_native_original_author_source_envelope_operation_json_verify_bytes_return_v2)
raw,image=v2._admit(W/'selection/manifest.json',delta['existing_owner_v2_selection_manifest_sha256'])
assert hashlib.sha256(image).hexdigest()==v2.IMAGE_SHA256 and len(image)==74099
r={'status':'SOURCE_ONLY_EXACT_V2_DELTA_ADMISSION_WITHOUT_MAPPING_EXECUTION','base_support_sha256':delta['w41_base_support_sha256'],'actual_prior_v2_image_sha256':v2.IMAGE_SHA256,'actual_prior_v2_image_bytes':len(image),'expression_v2_manifest_sha256':hashlib.sha256(raw).hexdigest(),'old_public_generator_and_envelope_wrappers_ast_exact':True,'old_statement_classes_ast_exact':True,'only_internal_optional_callback_and_explicit_new_route':True,'qualifier_source_sha256':H(W/'qualify-live-v2.py'),'runner_source_sha256':H(W/'run-live-v2.py'),'native_image_mapped':False,'native_execution':False,'current_source_changed':False,'default_changed':False}
(W/'SOURCE-STATIC-READBACK.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r,sort_keys=True))
