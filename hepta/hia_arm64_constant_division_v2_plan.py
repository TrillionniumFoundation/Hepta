"""Separate opt-in ARM64 constant division v2 direct object plan and proof gate."""
from __future__ import annotations
from hashlib import sha256
import json,os,struct,tempfile
from pathlib import Path
from .artifact_publication import publish_verified,verify_published,withdraw_own_link
from .hia_arm64_object_validation import Budget,capture_regular,_solver_identity
from .hia_arm64_constant_division_validation import MASK,TARGETS,core_contract,selection,require
from .hia_arm64_constant_division_v2_validation import PROFILE,identity,validate_arm64_constant_division_v2_object
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from .hia_machine_aarch64_elf import write_elf_object
from .hia_machine_aarch64_macho import write_macho_object
from .hia_program import verify_program,_decode

PLAN_SCHEMA="hepta.hia.agent.arm64-constant-divide-leaf-plan.v2"


def producer_identity(budget):
    selection();root=Path(__file__).absolute().parent;files={}
    for name in (Path(__file__).name,"hia_arm64_constant_division_validation.py","hia_arm64_constant_division_v2_validation.py",
                 "hia_machine_aarch64_elf.py","hia_machine_aarch64_macho.py","artifact_publication.py","hia_arm64_scalar_module_validation.py"):
        path=root/name;require(not path.is_symlink(),"regular producer source required");files[name]=capture_regular(path,8*1024*1024,budget)
    return files


def emit_unverified_arm64_constant_division_v2_object(program,*,target,machine_plan,timeout_ms=15000):
    budget=Budget(timeout_ms);before=producer_identity(budget);require(type(target)is str and target in TARGETS,"explicit reviewed ARM64 target required")
    checked=verify_program(program);require(checked.structured_bytes is None,"primitive Core input required")
    canonical,name,d=core_contract(checked.canonical_bytes,budget);require(canonical.sha256==checked.sha256,"canonical source changed")
    require(type(machine_plan)is bytes and 0<len(machine_plan)<=4096,"bounded immutable explicit plan")
    plan,_=_decode(machine_plan);fields={"schema","target","core_sha256","function","divisor","variant","shift"}
    require(type(plan)is dict and fields.issubset(plan) and plan['schema']==PLAN_SCHEMA and plan['target']==target
            and plan['core_sha256']==checked.sha256 and plan['function']==name and type(plan['divisor'])is int and plan['divisor']==d,"exact source/target bound v2 plan")
    variant=plan['variant'];shift=plan['shift'];require(type(shift)is int and 0<=shift<=63,"explicit unmasked shift")
    words=[]
    if variant=='power_shift':require(set(plan)==fields,"power shift has no magic")
    elif variant=='mulhi_add_shift':
        require(set(plan)==fields|{'magic'} and type(plan['magic'])is int and 1<=plan['magic']<=MASK,"explicit bounded add-back magic")
        magic=plan['magic']
        for chunk in range(4):
            immediate=(magic>>(16*chunk))&0xffff
            if immediate:words.append((0xf2800009 if words else 0xd2800009)|(chunk<<21)|(immediate<<5))
        words.extend((0x9bc97c0a,0xcb0a0009,0x8b490540)) # UMULH; SUB; ADD shifted register
    else:require(False,"unreviewed v2 variant")
    words.extend((0xd340fc00|(shift<<16),0xd65f03c0));text=struct.pack('<'+'I'*len(words),*words)
    symbols=[{'name':name,'offset':0,'size':len(text),'global':True}]
    data=write_macho_object(text,symbols,[],platform='macos') if target=='arm64-apple-macos13' else write_elf_object(text,symbols,[])
    actual,binding=bind_arm64_scalar_module_object(data,(name,),target)
    require(actual==text and binding['exports'][name]['offset']==0,"independent complete object binding differs")
    require(producer_identity(budget)==before,"producer source changed")
    return {'core_sha256':checked.sha256,'plan_sha256':sha256(json.dumps(plan,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
            'object_bytes':data,'text_bytes':text,'producer':before}


def build_verified_arm64_constant_division_v2_object(program,output,*,target,machine_plan,timeout_ms=15000):
    import z3 as z
    budget=Budget(timeout_ms);destination=Path(output).absolute()
    require(not destination.exists() and not destination.is_symlink() and destination.parent.is_dir() and destination.parent.resolve()==destination.parent,"new ordinary confined output required")
    before=producer_identity(budget);checked=verify_program(program)
    image=emit_unverified_arm64_constant_division_v2_object(checked,target=target,machine_plan=machine_plan,timeout_ms=budget.remaining_ms())
    proof=validate_arm64_constant_division_v2_object(checked.canonical_bytes,image['object_bytes'],target=target,timeout_ms=budget.remaining_ms())
    require(proof['ok'] and proof['core_sha256']==image['core_sha256'] and proof['artifact_sha256']==sha256(image['object_bytes']).hexdigest()
            and proof['scope']['producer_used'] is False and proof['scope']['plan_used'] is False,"independent supplied object proof refused or unknown")
    require(producer_identity(budget)==before and identity(budget)==proof['checker'] and _solver_identity(z,budget)==proof['solver'],"identity changed before publication")
    with tempfile.TemporaryDirectory(prefix='.hia-arm64-constant-divide-v2-',dir=destination.parent) as directory:
        staged=Path(directory)/'module.o'
        with staged.open('xb') as stream:stream.write(image['object_bytes']);stream.flush();os.fsync(stream.fileno())
        published=False
        try:
            custody=publish_verified(staged,destination,image['object_bytes']);published=True
            require(producer_identity(budget)==before and identity(budget)==proof['checker'] and _solver_identity(z,budget)==proof['solver'],"identity changed during publication")
            verify_published(staged,destination,image['object_bytes']);budget.check()
        except BaseException:
            if published:withdraw_own_link(staged,destination)
            raise
    return {'schema':'hepta.hia.arm64-constant-divide-v2-verified-object.v1','profile':PROFILE,'target':target,'ok':True,
            'status':'verified_object_published_not_executed','core_sha256':image['core_sha256'],'machine_plan_sha256':image['plan_sha256'],
            'artifact_sha256':proof['artifact_sha256'],'artifact_bytes':len(image['object_bytes']),'text_bytes':len(image['text_bytes']),
            'proof':proof,'custody':custody,'production_activated':False}
