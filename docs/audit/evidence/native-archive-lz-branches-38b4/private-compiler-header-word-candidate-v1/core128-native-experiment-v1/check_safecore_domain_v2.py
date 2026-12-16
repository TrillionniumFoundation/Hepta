"""Describe the actual f127 bytes and the fixed SafeCore source admission boundary as data."""
from pathlib import Path
import ast,hashlib,json
P=Path(__file__).resolve().parent;D=P/'native-readback-v1'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
helper=json.loads((D/'F127_CODE_RELATION.json').read_bytes());b=(D/'F127.text.bin').read_bytes();assert pin(b)==helper['text'] and len(b)==227
source=P/'safecore-original/hepta/hia_safe_core.py';text=source.read_text();tree=ast.parse(text)
def function(name):
 n=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name);raw=''.join(text.splitlines(True)[n.lineno-1:n.end_lineno]).encode();return {'source':pin(source.read_bytes()),'function':name,'line':n.lineno,'pin':pin(raw)}
assert "fn[\"returns\"] == [\"u32\"]" in text
assert helper['core']['returns']==['u64'] and helper['source_borrow_parameters']==['mutbuf']
# Exact actual leading bytes encode the retained frame-plus16 debit; this does
# not run an instruction decoder or prove semantics of the complete function.
prefix=bytes.fromhex('f7c2ff01000074094881fa0100060073020f0b4881ea01000600')
assert b[:len(prefix)]==prefix
frame=bytes.fromhex('554889e54881ecf0020000')
assert b[len(prefix):len(prefix)+len(frame)]==frame
r={'schema':'hepta.audit.private-header128-f127-safecore-domain.v1',
 'status':'STATIC_ABI_BOUNDARY_IDENTIFIED','reviewed_source_commit':'4a53fcfef34719ba55cb6491a5e1b84117e1d40f',
 'helper_relation':pin((D/'F127_CODE_RELATION.json').read_bytes()),'actual_text':pin(b),
 'core_shape':{'functions':1,'blocks':1,'ordinary_operations':4,'calls':0,'borrowed_parameters':1,'scalar_parameters':1,'returns':['u64']},
 'actual_symbol':helper['symbol'],'object_file_offset':helper['object_file_offset'],'linked_image_offset':helper['linked_image_offset'],
 'object_relocations_inside_helper':helper['all_object_relocations_inside_function'],
 'incoming_external_relocations':len(helper['incoming_external_relocations']),
 'linked_helper_bytes_complete_equal':True,
 'fixed_safecore_guards':[function('_profile'),function('validate_safe_core_artifact')],
 'structural_one_function_acyclic_no_calls_one_borrow_conditions':True,
 'direct_existing_safecore_borrowed_abi_admission':False,
 'concrete_mismatches':[
  'The fixed _profile requires a one-borrow entry to return u32 using the packed foreign-result ABI; actual f127 has mutbuf,u64 -> u64.',
  'The actual module symbol is an internal slots ABI: RDI points to16-byte logical slots, RSI to result storage and RDX carries the remaining caller budget. The fixed public SafeCore contract uses the expanded foreign/SysV arguments.',
  'The actual227 bytes retain budget debit0x60001 and stack frame0x2f0. Its internal budget/trap/stack behavior is not established by the eleven local value/initialization lemmas.',
  'The supplied scalar layouts in validate_safe_core_artifact explicitly reject foreign-buffer exports; their scalar-only binder must not be relabeled as this borrowed internal symbol.',
  'Passing the full128-function program directly also violates the one-primitive-function guard; an explicit source-to-local-function and ABI/loader proof connection is still required.'
 ],
 'safe_next_step':'Keep this exact object/final-image byte relation and source preconditions; add a distinct formally checked internal-slots/budget ABI bridge or an explicit independently verified wrapper. Do not alter a pin, declared return type, or artifact layout to force old admission.',
 'native_validator_run':False,'target_executed':False,'project_imports':0,'machine_code_proof_claimed':False}
(D/'SAFECORE_DOMAIN.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r,sort_keys=True))
