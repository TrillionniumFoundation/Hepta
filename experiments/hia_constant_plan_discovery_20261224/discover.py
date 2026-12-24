"""Read-only explicit candidate schemas and verified examples; not active Agent catalog."""
from pathlib import Path
from hashlib import sha256
import json,sys,tempfile,subprocess
import jsonschema
D=Path(__file__).resolve().parent
ROOT=Path(sys.argv[1]).resolve(strict=True)
REPO=Path(sys.argv[2]).resolve(strict=True)
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_x64_constant_division_plan import PLAN_SCHEMA as X1,build_verified_constant_division_object as x1
from hepta.hia_x64_constant_division_v2_plan import PLAN_SCHEMA as X2,build_verified_constant_division_v2_object as x2
from hepta.hia_arm64_constant_division_plan import PLAN_SCHEMA as A1,build_verified_arm64_constant_division_object as a1
M=(1<<64)-1
def obj(props):return {'type':'object','properties':props,'required':list(props),'additionalProperties':False}
def u(lo,hi):return {'type':'integer','minimum':lo,'maximum':hi}
def const(v):return {'const':v}
base={'core_sha256':{'type':'string','pattern':'^[0-9a-f]{64}$'},'function':{'type':'string','pattern':'^[A-Za-z_][A-Za-z_0-9]{0,127}$'},'divisor':u(2,M),'shift':u(0,63)}
schemas={
 X1:obj({'schema':const(X1),**base,'magic':u(1,M)}),
 X2:{'oneOf':[obj({'schema':const(X2),**base,'variant':const('power_shift')}),obj({'schema':const(X2),**base,'variant':const('mulhi_add_shift'),'magic':u(1,M)})]},
 A1:obj({'schema':const(A1),'target':{'enum':['arm64-apple-macos13','aarch64-linux-android']},**base,'magic':u(1,M)}),
}
for schema in schemas.values():jsonschema.Draft202012Validator.check_schema(schema)
# Bind implementation source bytes to the actual published independent commits.
pairs={
 X1:('f4098b06769a157df2dfe02cd0509e54367e4fb8',['hepta/hia_x64_constant_division_plan.py','hepta/hia_x64_constant_division_validation.py']),
 X2:('bd90516e488799e376243f6eb6dbe71e68438f67',['hepta/hia_x64_constant_division_v2_plan.py','hepta/hia_x64_constant_division_v2_validation.py']),
 A1:('f0a1730c06490b7554d7689e27842285cac3fed7',['hepta/hia_arm64_constant_division_plan.py','hepta/hia_arm64_constant_division_validation.py'])
}
source_identity={}
for name,(commit,paths) in pairs.items():
 files={}
 for path in paths:
  raw=subprocess.check_output(['git','-C',str(REPO),'show',commit+':'+path])
  assert (ROOT/path).read_bytes()==raw
  files[path]={'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
 source_identity[name]={'commit':commit,'files':files}
def source(d):
 return (f'hia-asm.v1 hepta.hia.program.v8 constant_division\nfn divide(v0:u64) -> (u64) effects(trap) entry(b0)\nblock b0(v0:u64)\n  v1:u64 = const() {{"value":{d}}}\n  v2:u64 = int.div.checked(v0,v1)\n  ret(v2)\nend\n').encode()
specs={
 X1:[(2,1<<63,0),(3,12297829382473034411,1),(5,14757395258967641293,2),(10,14757395258967641293,3),(16,1<<63,3)],
 X2:[(2,'power_shift',None,1),(4,'power_shift',None,2),(32,'power_shift',None,5),(1<<63,'power_shift',None,63),(7,'mulhi_add_shift',2635249153387078803,2),(14,'mulhi_add_shift',2635249153387078803,3),(19,'mulhi_add_shift',12621456471485482685,4),(31,'mulhi_add_shift',595056260442243601,4),(63,'mulhi_add_shift',292805461487453201,5),(65535,'mulhi_add_shift',281479271743490,15)],
}
rows=[];checked_schema_negatives=0;semantic_refusals=0
with tempfile.TemporaryDirectory(prefix='hia-plan-discovery-') as t:
 t=Path(t)
 for schema,samples in ((X1,specs[X1]),(X2,specs[X2]),(A1,specs[X1])):
  targets=['arm64-apple-macos13','aarch64-linux-android'] if schema==A1 else ['x86_64-linux-gnu']
  for target in targets:
   for sample in samples:
    d=sample[0];program=assemble_program(source(d));p={'schema':schema,'core_sha256':program.sha256,'function':'divide','divisor':d,'shift':sample[-1]}
    if schema==X2:
     p['variant']=sample[1]
     if sample[2] is not None:p['magic']=sample[2]
    else:p['magic']=sample[1]
    if schema==A1:p['target']=target
    jsonschema.Draft202012Validator(schemas[schema]).validate(p)
    raw=json.dumps(p,sort_keys=True,separators=(',',':')).encode()
    out=t/(str(len(rows))+'.o')
    result=(x1(program,out,machine_plan=raw) if schema==X1 else x2(program,out,machine_plan=raw) if schema==X2 else a1(program,out,target=target,machine_plan=raw))
    assert result['ok'] and not result['production_activated'] and result['status']=='verified_object_published_not_executed'
    rows.append({'schema':schema,'target':target,'divisor':d,'core_sha256':program.sha256,'canonical_source':source(d).decode(),'plan':p,'artifact_sha256':sha256(out.read_bytes()).hexdigest(),'artifact_bytes':len(out.read_bytes()),'proof_ok':result['proof']['ok'],'execution_authorized':False})
    validator=jsonschema.Draft202012Validator(schemas[schema])
    bad=[{**p,'shift':64},{**p,'divisor':0},{**p,'core_sha256':'0'*63},{**p,'unexpected':1}]
    for x in bad:assert not validator.is_valid(x);checked_schema_negatives+=1
    # JSON schema alone cannot ensure semantic identity. A well-shaped wrong
    # source digest must be refused by the actual candidate API, not merely schema.
    wrong={**p,'core_sha256':'f'*64};assert validator.is_valid(wrong)
    try:
     dest=t/(str(len(rows))+'-wrong.o');encoded=json.dumps(wrong).encode()
     if schema==X1:x1(program,dest,machine_plan=encoded)
     elif schema==X2:x2(program,dest,machine_plan=encoded)
     else:a1(program,dest,target=target,machine_plan=encoded)
    except ValueError:
     assert not dest.exists();semantic_refusals+=1
    else:raise RuntimeError('wrong bound source could publish')
manifest={'schema':'hepta.hia.experimental.explicit-plan-discovery.v1','scope':'read-only selected candidate discovery, separate from current f8db catalog, no ordinary route','authority':{'default':False,'installed':False,'execution':False,'production':False},'source_contract':{'schema':'hepta.hia.program.v8','shape':'one public u64 argument; one const u64 divisor >=2; int.div.checked; exact single u64 return; trap effect','untrusted_plan':'schema shape alone never establishes source equivalence. Independent full supplied object proof required before publication.'},'profiles':schemas,'source_identity':source_identity,'verified_examples':rows,'actual_tests':{'verified_create_only_objects':len(rows),'schema_invalid_refusals':checked_schema_negatives,'valid_schema_wrong_source_actual_refusals':semantic_refusals}}
(D/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
print(manifest['actual_tests'])
