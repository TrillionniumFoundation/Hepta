#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Separately selected, local source-only x64 constant plan tool worker.

One request on stdin; this is not an ordinary MCP transport or catalog. The
administrator supplies clean exact source and pinned solver directories. No
caller chooses a path, executable, provider, execution or adoption authority.
"""
from __future__ import annotations
import argparse,base64,binascii,hashlib,json,os,re,stat,subprocess,sys,tempfile
from pathlib import Path

PROFILE='hepta.hia.experimental.agent.x86_64-constant-divide-object.v1'
CATALOG_SCHEMA='hepta.hia.experimental.agent.constant-divide-tool-catalog.v1'
REQUEST_SCHEMA='hepta.hia.experimental.agent.constant-divide-tool-request.v1'
RESULT_SCHEMA='hepta.hia.experimental.agent.constant-divide-tool-result.v1'
MANIFEST_SCHEMA='hepta.hia.experimental.agent.constant-divide-source-installation.v1'
WIRE='hepta.hia.experimental.explicit-plan-exact-wire.v1'
X1='hepta.hia.agent.x86_64-constant-divide-leaf-plan.v1'
X2='hepta.hia.agent.x86_64-constant-divide-leaf-plan.v2'
TARGET='x86_64-linux-gnu'
CORE_COMMIT='bd90516e488799e376243f6eb6dbe71e68438f67'
CORE_TREE='cb98231900b55e029547f388f99922d989b5e46b'
SOURCE_PREDECESSOR='f4098b06769a157df2dfe02cd0509e54367e4fb8'
DIRECT_SOURCE_PINS={
 'hia_x64_constant_division_plan.py':{'bytes':6145,'sha256':'956cb5059697a1d4332bbc2abb0648c0661dc4eb5a16ae40c88cf8c6c90e3e8d'},
 'hia_x64_constant_division_validation.py':{'bytes':7368,'sha256':'879f6e4365bf5535091378c3a3071cd19ec57c3ccfe2acc513576e8c3c9971c3'},
 'hia_x64_constant_division_v2_plan.py':{'bytes':6449,'sha256':'5cfc0a029a56ff8d3ba8a580ce303f8e7d5a98f15440a485fa81e94c11746320'},
 'hia_x64_constant_division_v2_validation.py':{'bytes':5420,'sha256':'3c38a0b82552b57f68020ddbc366c865d61f6398d6ca43bbeb0e1184e239951e'},
}
MAX_U64=(1<<64)-1;MAX_REQUEST=1048576;MAX_SOURCE=131072;MAX_OBJECT=65536;MAX_RESPONSE=1048576
TIMEOUT_MS=15000
AUTHORITY={'ordinary_mcp_registered':False,'ordinary_catalog_changed':False,'default_selected':False,
 'installed_service_qualified':False,'native_execution_observed':False,'execution_authorized':False,
 'adoption_authorized':False,'production_activated':False,'durable_owner_available':False}
DECIMAL=re.compile(r'(?:0|[1-9][0-9]{0,19})',re.ASCII)
HEX=re.compile(r'[0-9a-f]{64}',re.ASCII)
FUNCTION=re.compile(r'[A-Za-z_][A-Za-z_0-9]{0,127}',re.ASCII)

class Refused(ValueError):
    def __init__(self,code,message):self.code=code;super().__init__(message)

def require(ok,code,message):
    if not ok:raise Refused(code,message)

def canonical(value):return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(raw):return {'bytes':len(raw),'sha256':sha(raw)}
def obj(fields):return {'type':'object','properties':fields,'required':list(fields),'additionalProperties':False}
def constant(value):return {'const':value}

HASH_SCHEMA={'type':'string','pattern':'^[0-9a-f]{64}$'}
DECIMAL_SCHEMA={'type':'string','pattern':'^(?:0|[1-9][0-9]{0,19})$','minLength':1,'maxLength':20,
                'description':'Canonical ASCII decimal unsigned 64-bit; exact range and semantic source binding checked by receiver.'}
COMMON={'transport':constant(WIRE),'core_sha256':HASH_SCHEMA,'function':{'type':'string','pattern':'^[A-Za-z_][A-Za-z_0-9]{0,127}$'},
        'divisor':DECIMAL_SCHEMA,'shift':{'type':'integer','minimum':0,'maximum':63}}
PLAN_SCHEMA={'oneOf':[obj({'schema':constant(X1),**COMMON,'magic':DECIMAL_SCHEMA}),
    obj({'schema':constant(X2),**COMMON,'variant':constant('power_shift')}),
    obj({'schema':constant(X2),**COMMON,'variant':constant('mulhi_add_shift'),'magic':DECIMAL_SCHEMA})]}
COMMON_ARGS={'catalog_sha256':HASH_SCHEMA,'target':constant(TARGET),'core_asm':{'type':'string','minLength':1,'maxLength':MAX_SOURCE,
    'description':'ASCII HIA Core v8 assembly source; exact source bytes plus independently canonical Core digest are bound.'}}
TOOLS=(
 {'name':'hia_constant_plan_describe','description':'Discover the explicit auxiliary x64-only constant-division tool contracts and exact source/proof identity. No ordinary MCP route.','inputSchema':obj({})},
 {'name':'hia_constant_plan_emit','description':'Supply an explicit exact-wire v1/v2 constant-division machine plan for one Core leaf. The independent supplied-byte proof must pass before create-only object publication. Return immutable inline object bytes; never execute or adopt.','inputSchema':obj({**COMMON_ARGS,'machine_plan':PLAN_SCHEMA})},
 {'name':'hia_constant_plan_verify','description':'Independently verify supplied object bytes with the explicitly selected v1/v2 checker against independently allocated canonical Core. Never invoke the producer, linker, execution or adoption.','inputSchema':obj({**COMMON_ARGS,'plan_schema':{'enum':[X1,X2]},'object_base64':{'type':'string','minLength':4,'maxLength':((MAX_OBJECT+2)//3)*4,'description':'Canonical standard base64 of immutable supplied ELF64 object bytes.'}})},
)
# Independent exact result envelopes. Proof JSON bytes retain the original
# canonical checker report; inspectable wide numeric outputs are decimal strings.
BASE64_SCHEMA={'type':'string','minLength':4,'maxLength':MAX_RESPONSE,
    'description':'Canonical standard base64 of exact immutable bytes.'}
ID_SCHEMA={'type':'object','properties':{'bytes':{'type':'integer','minimum':1},'sha256':HASH_SCHEMA},'required':['bytes','sha256'],'additionalProperties':False}
AUTHORITY_SCHEMA=obj({k:constant(v) for k,v in AUTHORITY.items()})
OBLIGATION_SCHEMA={'type':'object','properties':{'name':{'type':'string'},'expected':{'enum':['sat','unsat']},
    'result':{'enum':['sat','unsat','unknown']},'smt2_sha256':HASH_SCHEMA,'counterexample':DECIMAL_SCHEMA,'reason':{'type':'string'}},
    'required':['name','expected','result','smt2_sha256'],'additionalProperties':False}
PROOF_FIELDS={'ok':{'type':'boolean'},'target':constant(TARGET),'plan_schema':{'enum':[X1,X2]},
    'proof_profile':{'enum':['hepta.hia.program.x86_64-constant-divide-leaf-explicit.v1','hepta.hia.program.x86_64-constant-divide-leaf-explicit.v2']},
    'source_sha256':HASH_SCHEMA,'core_sha256':HASH_SCHEMA,'canonical_core_bytes':{'type':'integer','minimum':1,'maximum':MAX_SOURCE},
    'artifact_sha256':HASH_SCHEMA,'artifact_bytes':{'type':'integer','minimum':1,'maximum':MAX_OBJECT},'proof_sha256':HASH_SCHEMA,
    'proof_json_base64':BASE64_SCHEMA,'divisor_decimal':DECIMAL_SCHEMA,'decoded_magic_decimal':{'oneOf':[DECIMAL_SCHEMA,{'type':'null'}]},
    'decoded_shift':{'type':'integer','minimum':0,'maximum':63},'decoded_variant':{'enum':['mulhi_shift','power_shift','mulhi_add_shift']},
    'obligations':{'type':'array','minItems':3,'maxItems':3,'items':OBLIGATION_SCHEMA},
    'execution_authorized':constant(False),'production_activated':constant(False),'linker_used':constant(False),'adopted':constant(False)}
VERIFY_RESULT=obj({**PROOF_FIELDS,'status':{'enum':['verified_object_not_executed','refuted_or_unknown']},'publication_performed':constant(False),'object_base64':{'type':'null'}})
EMIT_RESULT=obj({**PROOF_FIELDS,'ok':constant(True),'status':constant('verified_object_published_not_executed'),'publication_performed':constant(True),
    'publication_scope':constant('worker_owned_ephemeral_create_only_then_inline_bytes'),'machine_plan_sha256':HASH_SCHEMA,
    'exact_machine_plan_json_base64':BASE64_SCHEMA,'object_base64':BASE64_SCHEMA})
BACKEND_SCHEMA=obj({'source_commit':constant(CORE_COMMIT),'source_tree':constant(CORE_TREE),
    'plan_sources':obj({name:constant(value) for name,value in DIRECT_SOURCE_PINS.items()}),
    'producers':obj({X1:{'type':'object'},X2:{'type':'object'}}),'checkers':obj({X1:{'type':'object'},X2:{'type':'object'}}),'solver':{'type':'object'}})
CATALOG_SHAPE=obj({'schema':constant(CATALOG_SCHEMA),'profile':constant(PROFILE),'target':constant(TARGET),'object_format':constant('ELF64'),
    'transport':constant(WIRE),'worker_envelope':constant(REQUEST_SCHEMA),'tools':{'type':'array','minItems':3,'maxItems':3,'items':{'type':'object'}},
    'source_contract':{'type':'object'},'authority':AUTHORITY_SCHEMA})
DESCRIBE_RESULT=obj({'schema':constant(MANIFEST_SCHEMA),'profile':constant(PROFILE),'target':constant(TARGET),'catalog':CATALOG_SHAPE,
    'catalog_sha256':HASH_SCHEMA,'worker_sha256':HASH_SCHEMA,'backend_sha256':HASH_SCHEMA,'backend':BACKEND_SCHEMA,'authority':AUTHORITY_SCHEMA})
RESULTS={'hia_constant_plan_describe':DESCRIBE_RESULT,'hia_constant_plan_emit':EMIT_RESULT,'hia_constant_plan_verify':VERIFY_RESULT}
ERROR_SCHEMA=obj({'code':{'type':'string'},'message':{'type':'string'}})
def output_schema(name):
    schema=RESULTS[name]
    out=obj({'schema':constant(RESULT_SCHEMA),'profile':constant(PROFILE),'tool':constant(name),'status':{'enum':['completed','rejected']},
        'catalog_sha256':HASH_SCHEMA,'worker_sha256':HASH_SCHEMA,'backend_sha256':HASH_SCHEMA,
        'result':{'oneOf':[schema,{'type':'null'}]},'error':{'oneOf':[ERROR_SCHEMA,{'type':'null'}]},'authority':AUTHORITY_SCHEMA})
    out['allOf']=[{'if':{'properties':{'status':constant('completed')}},'then':{'properties':{'result':schema,'error':{'type':'null'}}},
        'else':{'properties':{'error':ERROR_SCHEMA,'result':{'oneOf':[schema,{'type':'null'}]} if name.endswith('_verify') else {'type':'null'}}}}]
    return out
CATALOG={'schema':CATALOG_SCHEMA,'profile':PROFILE,'target':TARGET,'object_format':'ELF64','transport':WIRE,
 'worker_envelope':REQUEST_SCHEMA,'tools':[{**x,'outputSchema':output_schema(x['name'])} for x in TOOLS],
 'source_contract':{'core_schema':'hepta.hia.program.v8','shape':'single exported function; one u64 argument; one u64 literal divisor >=2; checked unsigned quotient; one u64 return; trap effect',
 'plan_provenance':'No implicit plan selection or arithmetic optimization; exact plan is supplied by agent, then independently proved against complete object bytes.'},
 'authority':AUTHORITY}
CATALOG_SHA=sha(canonical(CATALOG))

def unique_pairs(pairs):
    result={}
    for key,value in pairs:
        require(key not in result,'E_HIA_CONSTANT_TOOL_WIRE','duplicate JSON member')
        result[key]=value
    return result

def reject_float(_):raise Refused('E_HIA_CONSTANT_TOOL_WIRE','noninteger or nonfinite JSON number refused')

def exact_request(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_REQUEST,'E_HIA_CONSTANT_TOOL_WIRE','bounded immutable request required')
    try:return json.loads(raw.decode('ascii'),object_pairs_hook=unique_pairs,parse_float=reject_float,parse_constant=reject_float)
    except (UnicodeError,json.JSONDecodeError,RecursionError,ValueError) as exc:
        if isinstance(exc,Refused):raise
        raise Refused('E_HIA_CONSTANT_TOOL_WIRE','invalid bounded ASCII JSON request') from None

def keys(value,names):
    require(type(value) is dict and set(value)==set(names),'E_HIA_CONSTANT_TOOL_WIRE','closed exact request fields required')

def decimal(value,minimum):
    require(type(value) is str and DECIMAL.fullmatch(value) is not None,'E_HIA_CONSTANT_TOOL_WIRE','canonical ASCII decimal string required')
    number=int(value)
    require(minimum<=number<=MAX_U64,'E_HIA_CONSTANT_TOOL_WIRE','unsigned 64-bit integer range refused')
    return number

def plan_from_wire(value):
    require(type(value) is dict,'E_HIA_CONSTANT_TOOL_WIRE','closed plan object required')
    schema=value.get('schema');variant=value.get('variant')
    fields={'schema','transport','core_sha256','function','divisor','shift'}
    if schema==X1:fields.add('magic')
    elif schema==X2:
        fields.add('variant');require(variant in ('power_shift','mulhi_add_shift'),'E_HIA_CONSTANT_TOOL_WIRE','explicit supported v2 variant required')
        if variant=='mulhi_add_shift':fields.add('magic')
    else:raise Refused('E_HIA_CONSTANT_TOOL_WIRE','explicit x64 v1 or v2 plan schema required')
    keys(value,fields)
    require(value['transport']==WIRE and type(value['core_sha256']) is str and HEX.fullmatch(value['core_sha256']) is not None
           and type(value['function']) is str and FUNCTION.fullmatch(value['function']) is not None
           and type(value['shift']) is int and 0<=value['shift']<=63,'E_HIA_CONSTANT_TOOL_WIRE','exact-wire plan identity or bounded shift refused')
    result=dict(value);del result['transport'];result['divisor']=decimal(value['divisor'],2)
    if 'magic' in result:result['magic']=decimal(value['magic'],1)
    return result

def decode_object(value):
    require(type(value) is str and 4<=len(value)<=((MAX_OBJECT+2)//3)*4,'E_HIA_CONSTANT_TOOL_WIRE','bounded canonical object base64 required')
    try:raw=base64.b64decode(value.encode('ascii'),validate=True)
    except (UnicodeError,binascii.Error,ValueError):raise Refused('E_HIA_CONSTANT_TOOL_WIRE','invalid object base64') from None
    require(0<len(raw)<=MAX_OBJECT and base64.b64encode(raw).decode('ascii')==value,'E_HIA_CONSTANT_TOOL_WIRE','noncanonical or oversized object base64')
    return raw

def safe_dir(path):
    p=Path(path)
    require(p.is_absolute() and p.resolve(strict=True)==p and p.is_dir(),'E_HIA_CONSTANT_TOOL_SELECTION','explicit existing ordinary administrator directory required')
    return p

def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.PIPE,timeout=15,
                                    env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'})

def clean_source(root):
    require(git(root,'rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[CORE_COMMIT,CORE_TREE],
            'E_HIA_CONSTANT_TOOL_SOURCE','exact reviewed source commit/tree refused')
    require(git(root,'status','--porcelain','--untracked-files=all')==b'',
            'E_HIA_CONSTANT_TOOL_SOURCE','reviewed source must be clean')
    for name,expected in DIRECT_SOURCE_PINS.items():
        p=root/'hepta'/name
        require(p.resolve(strict=True)==p and p.is_file() and pin(p.read_bytes())==expected,
                'E_HIA_CONSTANT_TOOL_SOURCE','direct plan or checker source pin differs')

def verify_loaded(root):
    # Bounded source-only witness: every loaded hepta file is the physical
    # source from the exact reviewed checkout. Do not claim loaded code/file
    # equivalence beyond the original checker/solver trust assumptions.
    tree={}
    for row in git(root,'ls-tree','-r','HEAD','hepta').decode().splitlines():
        header,name=row.split('\t',1);mode,kind,digest=header.split();
        if mode=='100644' and kind=='blob':tree[name]=digest
    for name,module in tuple(sys.modules.items()):
        if name=='hepta' or name.startswith('hepta.'):
            p=Path(module.__file__)
            require(p.is_absolute() and p.resolve(strict=True)==p and p.is_relative_to(root) and p.suffix=='.py',
                    'E_HIA_CONSTANT_TOOL_SOURCE','loaded source origin differs')
            rel=p.relative_to(root).as_posix();raw=p.read_bytes();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
            require(tree.get(rel)==blob,'E_HIA_CONSTANT_TOOL_SOURCE','loaded source bytes differ from reviewed Git tree')

def backend(root):
    from hepta.hia_arm64_object_validation import Budget,_solver_identity
    from hepta.hia_x64_constant_division_plan import producer_identity as p1
    from hepta.hia_x64_constant_division_v2_plan import producer_identity as p2
    from hepta.hia_x64_constant_division_validation import identity as c1
    from hepta.hia_x64_constant_division_v2_validation import identity as c2
    import z3
    budget=Budget(TIMEOUT_MS)
    identities={'source_commit':CORE_COMMIT,'source_tree':CORE_TREE,'plan_sources':DIRECT_SOURCE_PINS,
                'producers':{X1:p1(budget),X2:p2(budget)},'checkers':{X1:c1(budget),X2:c2(budget)},'solver':_solver_identity(z3,budget)}
    verify_loaded(root)
    return identities

def manifest(root):
    b=backend(root)
    return {'schema':MANIFEST_SCHEMA,'profile':PROFILE,'target':TARGET,'catalog':CATALOG,'catalog_sha256':CATALOG_SHA,
            'worker_sha256':sha(Path(__file__).read_bytes()),'backend_sha256':sha(canonical(b)),'backend':b,'authority':AUTHORITY}

def proof_payload(proof,checked,source,object_bytes,schema,b):
    require(proof['core_sha256']==checked.sha256 and proof['artifact_sha256']==sha(object_bytes)
            and proof['checker']==b['checkers'][schema] and proof['solver']==b['solver'] and proof['scope']['producer_used'] is False
            and proof['scope']['execution_authorized'] is False and proof['scope']['production_activated'] is False,
            'E_HIA_CONSTANT_TOOL_PROOF','independent supplied-byte proof identity differs')
    require(proof['scope']['supplied_object_only'] is True and proof['scope']['native_execution_observed'] is False
            and proof['profile']==('hepta.hia.program.x86_64-constant-divide-leaf-explicit.v1' if schema==X1 else 'hepta.hia.program.x86_64-constant-divide-leaf-explicit.v2'),
            'E_HIA_CONSTANT_TOOL_PROOF','proof scope or selected profile differs')
    obligations=proof['obligations'];require(type(obligations) is list and len(obligations)==3 and [x['expected'] for x in obligations]==['sat','unsat','unsat']
            and all(type(x['smt2_sha256']) is str and HEX.fullmatch(x['smt2_sha256']) for x in obligations),
            'E_HIA_CONSTANT_TOOL_PROOF','complete independent proof obligations missing')
    ok=all(x['result']==x['expected'] for x in obligations)
    require(proof['ok'] is ok,'E_HIA_CONSTANT_TOOL_PROOF','proof status differs from actual obligations')
    exact=canonical(proof)
    # Expose full original proof bytes through base64; the concise readable
    # numerical fields are exact decimal strings, avoiding JS uint64 loss.
    return {'ok':ok,'target':TARGET,'plan_schema':schema,'proof_profile':proof['profile'],'source_sha256':sha(source),
        'core_sha256':checked.sha256,'canonical_core_bytes':len(checked.canonical_bytes),
        'artifact_sha256':sha(object_bytes),'artifact_bytes':len(object_bytes),'proof_sha256':sha(exact),'proof_json_base64':base64.b64encode(exact).decode('ascii'),
        'divisor_decimal':str(proof['divisor']),'decoded_magic_decimal':None if proof['decoded_magic'] is None else str(proof['decoded_magic']),
        'decoded_shift':proof['decoded_shift'],'decoded_variant':proof.get('decoded_variant','mulhi_shift'),
        'obligations':obligations,'execution_authorized':False,'production_activated':False,'linker_used':False,'adopted':False}

def handle(request,m,scratch):
    keys(request,('schema','tool','arguments'))
    require(request['schema']==REQUEST_SCHEMA and type(request['tool']) is str,'E_HIA_CONSTANT_TOOL_WIRE','explicit auxiliary request schema required')
    tool=request['tool'];args=request['arguments']
    if tool=='hia_constant_plan_describe':keys(args,());return m
    require(tool in ('hia_constant_plan_emit','hia_constant_plan_verify'),'E_HIA_CONSTANT_TOOL_SELECTION','tool is not in the separate object-only catalog')
    keys(args,('catalog_sha256','target','core_asm','machine_plan') if tool.endswith('_emit') else ('catalog_sha256','target','core_asm','plan_schema','object_base64'))
    require(args['catalog_sha256']==m['catalog_sha256'] and args['target']==TARGET,'E_HIA_CONSTANT_TOOL_SELECTION','catalog or target pin differs')
    require(type(args['core_asm']) is str,'E_HIA_CONSTANT_TOOL_WIRE','bounded ASCII Core source required')
    try:source=args['core_asm'].encode('ascii')
    except UnicodeError:raise Refused('E_HIA_CONSTANT_TOOL_WIRE','ASCII Core source required') from None
    require(0<len(source)<=MAX_SOURCE,'E_HIA_CONSTANT_TOOL_WIRE','bounded Core source extent refused')
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_arm64_object_validation import Budget
    from hepta.hia_x64_constant_division_validation import core_contract,validate_constant_division_object
    from hepta.hia_x64_constant_division_v2_validation import validate_constant_division_v2_object
    try:
        checked=assemble_program(source)
        canonical_core,name,divisor=core_contract(checked.canonical_bytes,Budget(TIMEOUT_MS))
        require(canonical_core.sha256==checked.sha256,'E_HIA_CONSTANT_TOOL_SOURCE','canonical Core identity differs')
    except Refused:raise
    except (ValueError,RuntimeError,TimeoutError):raise Refused('E_HIA_CONSTANT_TOOL_SOURCE','source is not the exact admitted constant-division Core shape') from None
    b=m['backend']
    if tool.endswith('_verify'):
        schema=args['plan_schema'];require(schema in (X1,X2),'E_HIA_CONSTANT_TOOL_SELECTION','explicit independent proof schema refused')
        object_bytes=decode_object(args['object_base64'])
        try:proof=(validate_constant_division_object if schema==X1 else validate_constant_division_v2_object)(checked.canonical_bytes,object_bytes,timeout_ms=TIMEOUT_MS)
        except (ValueError,RuntimeError,TimeoutError):raise Refused('E_HIA_CONSTANT_TOOL_PROOF','supplied object rejected by independent checker') from None
        result=proof_payload(proof,checked,source,object_bytes,schema,b)
        result.update({'status':'verified_object_not_executed' if result['ok'] else 'refuted_or_unknown','publication_performed':False,'object_base64':None})
        return result
    plan=plan_from_wire(args['machine_plan']);schema=plan['schema'];encoded_plan=canonical(plan)
    # Do not replace the original producer's exact source/function/divisor
    # binding with schema validation; the original producer still checks it.
    from hepta.hia_x64_constant_division_plan import build_verified_constant_division_object as build_v1
    from hepta.hia_x64_constant_division_v2_plan import build_verified_constant_division_v2_object as build_v2
    with tempfile.TemporaryDirectory(prefix='hia-constant-plan-object-',dir=scratch) as folder:
        output=Path(folder)/'result.o'
        try:receipt=(build_v1 if schema==X1 else build_v2)(checked,output,machine_plan=encoded_plan,timeout_ms=TIMEOUT_MS)
        except (ValueError,RuntimeError,TimeoutError,OSError):
            require(not output.exists(),'E_HIA_CONSTANT_TOOL_PROOF','original producer failed after publication')
            raise Refused('E_HIA_CONSTANT_TOOL_PROOF','original source-bound producer or supplied-byte proof refused') from None
        object_bytes=output.read_bytes()
        require(receipt['ok'] is True and receipt['status']=='verified_object_published_not_executed'
                 and receipt['production_activated'] is False and receipt['machine_plan_sha256']==sha(encoded_plan)
                 and receipt['artifact_sha256']==sha(object_bytes) and receipt['artifact_bytes']==len(object_bytes)
                 and len(object_bytes)<=MAX_OBJECT,'E_HIA_CONSTANT_TOOL_PROOF','create-only object receipt differs')
        result=proof_payload(receipt['proof'],checked,source,object_bytes,schema,b)
        require(result['ok'] is True,'E_HIA_CONSTANT_TOOL_PROOF','independent proof refused')
        result.update({'status':'verified_object_published_not_executed','publication_performed':True,'publication_scope':'worker_owned_ephemeral_create_only_then_inline_bytes',
            'machine_plan_sha256':sha(encoded_plan),'exact_machine_plan_json_base64':base64.b64encode(encoded_plan).decode('ascii'),
            'object_base64':base64.b64encode(object_bytes).decode('ascii')})
        return result

def response(m,tool,status,result=None,error=None):
    out={'schema':RESULT_SCHEMA,'profile':PROFILE,'tool':tool,'status':status,'catalog_sha256':m['catalog_sha256'],
         'worker_sha256':m['worker_sha256'],'backend_sha256':m['backend_sha256'],'result':result,'error':error,'authority':AUTHORITY}
    raw=canonical(out);require(len(raw)<=MAX_RESPONSE,'E_HIA_CONSTANT_TOOL_WIRE','bounded result extent refused');return raw

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--profile',required=True,choices=(PROFILE,));p.add_argument('--source-root',type=Path,required=True);p.add_argument('--solver-root',type=Path,required=True);p.add_argument('--scratch-root',type=Path,required=True)
    mode=p.add_mutually_exclusive_group(required=True);mode.add_argument('--installation-manifest',action='store_true');mode.add_argument('--request-json-stdin',action='store_true')
    for key in ('worker','catalog','backend'):p.add_argument('--expected-'+key+'-sha256')
    a=p.parse_args()
    try:
        require(sys.flags.isolated and sys.dont_write_bytecode and __debug__,'E_HIA_CONSTANT_TOOL_SELECTION','isolated nonoptimized python -I -B required')
        require(not any(k.startswith(('HEPTA_HIA_','HIA_')) for k in os.environ),'E_HIA_CONSTANT_TOOL_SELECTION','ambient owner/selection fields refused')
        root=safe_dir(a.source_root);solver=safe_dir(a.solver_root);scratch=safe_dir(a.scratch_root)
        st=scratch.stat();require(st.st_uid==os.geteuid() and stat.S_IMODE(st.st_mode)==0o700 and scratch!=root and not scratch.is_relative_to(root),
            'E_HIA_CONSTANT_TOOL_SELECTION','private worker-owned scratch directory required')
        clean_source(root)
        require(not any(k=='hepta' or k.startswith('hepta.') or k=='z3' or k.startswith('z3.') for k in sys.modules),
                'E_HIA_CONSTANT_TOOL_SELECTION','ambient producer/solver import refused')
        # No bytecode reuse from a reviewed checkout. -B forbids writes; the
        # isolated path points to a fresh owner path, not an existing cache.
        with tempfile.TemporaryDirectory(prefix='hia-constant-import-',dir=scratch) as pycache:
            sys.pycache_prefix=pycache;sys.path[:0]=[str(root),str(solver)]
            m=manifest(root)
            import z3
            require(Path(z3.__file__).resolve(strict=True).is_relative_to(solver),'E_HIA_CONSTANT_TOOL_SOURCE','explicit pinned solver origin differs')
            if a.installation_manifest:
                require(all(x is None for x in (a.expected_worker_sha256,a.expected_catalog_sha256,a.expected_backend_sha256)),
                        'E_HIA_CONSTANT_TOOL_SELECTION','manifest discovery cannot also choose expected runtime pins')
                print(canonical(m).decode('ascii'));return 0
            require((a.expected_worker_sha256,a.expected_catalog_sha256,a.expected_backend_sha256)==(m['worker_sha256'],m['catalog_sha256'],m['backend_sha256']),
                    'E_HIA_CONSTANT_TOOL_SELECTION','explicit expected worker/catalog/backend identity differs')
            tool='unknown'
            try:
                raw=sys.stdin.buffer.read(MAX_REQUEST+1);request=exact_request(raw)
                if type(request) is dict and type(request.get('tool')) is str and request['tool'] in {x['name'] for x in TOOLS}:tool=request['tool']
                result=handle(request,m,scratch)
                clean_source(root);require(manifest(root)==m,'E_HIA_CONSTANT_TOOL_SOURCE','source, catalog or backend identity changed')
                if tool=='hia_constant_plan_verify' and not result.get('ok'):
                    out=response(m,tool,'rejected',result,{'code':'E_HIA_CONSTANT_TOOL_PROOF','message':'independent supplied-byte proof refuted or unknown'})
                else:out=response(m,tool,'completed',result)
            except Refused as err:
                out=response(m,tool,'rejected',error={'code':err.code,'message':str(err)})
            print(out.decode('ascii'));return 0
    except Refused as err:
        print(err.code+': '+str(err),file=sys.stderr);return 2
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,TimeoutError):
        print('E_HIA_CONSTANT_TOOL_SELECTION: explicit source/solver/owner startup refused',file=sys.stderr);return 2

if __name__=='__main__':raise SystemExit(main())
