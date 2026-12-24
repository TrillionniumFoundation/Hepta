"""Explicit versioned Win64 direct constant-divide COFF plan, proof before publication."""
from __future__ import annotations
from hashlib import sha256
import json,os,struct,tempfile
from pathlib import Path
from .artifact_publication import publish_verified,verify_published,withdraw_own_link
from .hia_arm64_object_validation import Budget,capture_regular,_solver_identity
from .hia_arm64_constant_division_validation import MASK,selection,require
from .hia_windows_x64_constant_division_validation import PROFILES,core_contract,identity,validate_windows_x64_constant_division_object
from .hia_windows_x64_scalar_validation import TARGET,bind_windows_x64_scalar_object
from .hia_windows_x64_scalar import _coff
from .hia_program import verify_program,_decode

PLAN_SCHEMAS={v:'hepta.hia.agent.windows-x64-coff-constant-divide-leaf-plan.v'+str(v) for v in PROFILES}


def producer_identity(budget):
    selection();root=Path(__file__).absolute().parent;files={}
    for name in (Path(__file__).name,'hia_windows_x64_constant_division_validation.py','hia_windows_x64_scalar.py','hia_windows_x64_scalar_validation.py',
                 'hia_arm64_constant_division_validation.py','artifact_publication.py'):
        p=root/name;require(not p.is_symlink(),'ordinary producer source required');files[name]=capture_regular(p,8*1024*1024,budget)
    return files


def emit_unverified_windows_x64_constant_division_object(program,*,target,version,machine_plan,timeout_ms=15000):
    budget=Budget(timeout_ms);before=producer_identity(budget);require(type(target)is str and target==TARGET and type(version)is int and version in PLAN_SCHEMAS,'explicit Win64 target and version required')
    checked=verify_program(program);require(checked.structured_bytes is None,'primitive Core input required')
    canonical,name,d=core_contract(checked.canonical_bytes,budget);require(canonical.sha256==checked.sha256,'canonical Core changed')
    require(type(machine_plan)is bytes and 0<len(machine_plan)<=4096,'bounded immutable explicit plan');plan,_=_decode(machine_plan)
    required={'schema','target','core_sha256','function','divisor','shift'}
    require(type(plan)is dict and required.issubset(plan) and plan['schema']==PLAN_SCHEMAS[version] and plan['target']==target and plan['core_sha256']==checked.sha256 and plan['function']==name and type(plan['divisor'])is int and plan['divisor']==d,'exact source/target/version plan binding')
    shift=plan['shift'];require(type(shift)is int and 0<=shift<=63,'unmasked shift required')
    def magic_bytes():
        magic=plan.get('magic');require(type(magic)is int and 1<=magic<=MASK,'bounded explicit nonzero magic required');return struct.pack('<Q',magic)
    if version==1:
        require(set(plan)==required|{'magic'},'v1 exact reciprocal fields')
        text=b'\x48\xb8'+magic_bytes()+b'\x48\xf7\xe1\x48\x89\xd0\x48\xc1\xe8'+bytes((shift,))+b'\xc3'
    else:
        required=required|{'variant'};variant=plan.get('variant')
        if variant=='power_shift':
            require(set(plan)==required,'power variant no magic');text=b'\x48\x89\xc8\x48\xc1\xe8'+bytes((shift,))+b'\xc3'
        elif variant=='mulhi_add_shift':
            require(set(plan)==required|{'magic'},'exact add-back variant fields')
            text=b'\x48\xb8'+magic_bytes()+b'\x48\xf7\xe1\x48\x29\xd1\x48\xd1\xe9\x48\x8d\x04\x0a\x48\xc1\xe8'+bytes((shift,))+b'\xc3'
        else:require(False,'unreviewed Win64 v2 variant')
    obj=_coff(text,name);actual,binding=bind_windows_x64_scalar_object(obj,export=name,target=target)
    require(actual==text and binding['exports'][name]['offset']==0,'complete independent COFF object binding')
    require(producer_identity(budget)==before,'producer changed')
    return {'core_sha256':checked.sha256,'plan_sha256':sha256(json.dumps(plan,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
            'object_bytes':obj,'text_bytes':text,'producer':before}


def build_verified_windows_x64_constant_division_object(program,output,*,target,version,machine_plan,timeout_ms=15000):
    import z3 as z
    budget=Budget(timeout_ms);destination=Path(output).absolute()
    require(not destination.exists() and not destination.is_symlink() and destination.parent.is_dir() and destination.parent.resolve()==destination.parent,'new ordinary confined output')
    before=producer_identity(budget);checked=verify_program(program);image=emit_unverified_windows_x64_constant_division_object(checked,target=target,version=version,machine_plan=machine_plan,timeout_ms=budget.remaining_ms())
    proof=validate_windows_x64_constant_division_object(checked.canonical_bytes,image['object_bytes'],target=target,version=version,timeout_ms=budget.remaining_ms())
    require(proof['ok'] and proof['core_sha256']==image['core_sha256'] and proof['artifact_sha256']==sha256(image['object_bytes']).hexdigest()
            and proof['scope']['producer_used'] is False and proof['scope']['plan_used'] is False,'independent proof refused or unknown')
    require(producer_identity(budget)==before and identity(budget)==proof['checker'] and _solver_identity(z,budget)==proof['solver'],'source/solver changed before publication')
    with tempfile.TemporaryDirectory(prefix='.hia-win64-constant-divide-',dir=destination.parent) as tmp:
        staged=Path(tmp)/'leaf.obj'
        with staged.open('xb') as f:f.write(image['object_bytes']);f.flush();os.fsync(f.fileno())
        published=False
        try:
            custody=publish_verified(staged,destination,image['object_bytes']);published=True
            require(producer_identity(budget)==before and identity(budget)==proof['checker'] and _solver_identity(z,budget)==proof['solver'],'identity changed during publication')
            verify_published(staged,destination,image['object_bytes']);budget.check()
        except BaseException:
            if published:withdraw_own_link(staged,destination)
            raise
    return {'schema':'hepta.hia.windows-x64-constant-divide-verified-object.v'+str(version),'profile':PROFILES[version],'target':target,'version':version,
            'ok':True,'status':'verified_object_published_not_executed','core_sha256':image['core_sha256'],'machine_plan_sha256':image['plan_sha256'],
            'artifact_sha256':proof['artifact_sha256'],'artifact_bytes':len(image['object_bytes']),'text_bytes':len(image['text_bytes']),
            'proof':proof,'custody':custody,'native_windows_execution_observed':False,'production_activated':False}
