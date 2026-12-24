"""Explicit negative signed i64 direct ARM64 object; checked -1 exception branch."""
from __future__ import annotations
from hashlib import sha256
import json,os,struct,tempfile
from pathlib import Path
from .artifact_publication import publish_verified,verify_published,withdraw_own_link
from .hia_arm64_object_validation import Budget,capture_regular,_solver_identity
from .hia_arm64_constant_division_validation import TARGETS,selection,require
from .hia_arm64_signed_constant_division_validation import U64
from .hia_arm64_negative_constant_division_validation import PROFILE,BRK_IMMEDIATE,NEG,RET,core_contract,identity,validate_arm64_negative_constant_division_object
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from .hia_machine_aarch64_elf import write_elf_object
from .hia_machine_aarch64_macho import write_macho_object
from .hia_program import verify_program,_decode
PLAN_SCHEMA='hepta.hia.agent.arm64-negative-constant-divide-leaf-plan.v1'


def producer_identity(budget):
    selection();root=Path(__file__).absolute().parent;files={}
    for name in (Path(__file__).name,'hia_arm64_negative_constant_division_validation.py','hia_arm64_signed_constant_division_validation.py','hia_arm64_constant_division_validation.py','hia_arm64_scalar_module_validation.py','hia_machine_aarch64_elf.py','hia_machine_aarch64_macho.py','artifact_publication.py'):
        p=root/name;require(not p.is_symlink(),'ordinary negative producer source');files[name]=capture_regular(p,8*1024*1024,budget)
    return files

def emit_unverified_arm64_negative_constant_division_object(program,*,target,machine_plan,timeout_ms=15000):
    budget=Budget(timeout_ms);before=producer_identity(budget);require(type(target)is str and target in TARGETS,'explicit reviewed ARM64 target')
    checked=verify_program(program);require(checked.structured_bytes is None,'primitive canonical Core');canonical,name,d=core_contract(checked.canonical_bytes,budget);require(canonical.sha256==checked.sha256,'canonical source changed')
    require(type(machine_plan)is bytes and 0<len(machine_plan)<=4096,'bounded explicit plan');plan,_=_decode(machine_plan);fields={'schema','target','core_sha256','function','divisor','variant'}
    require(type(plan)is dict and fields.issubset(plan) and plan['schema']==PLAN_SCHEMA and plan['target']==target and plan['core_sha256']==checked.sha256 and plan['function']==name and type(plan['divisor'])is int and plan['divisor']==d,'source/target bound explicit negative plan')
    variant=plan['variant'];require((d==-1)==(variant=='checked_negate_minus_one'),'only -1 exact checked overflow branch; other variants d<=-2')
    if variant=='checked_negate_minus_one':
        require(set(plan)==fields,'checked negate has fixed explicit overflow branch, no magic or shift');words=[0xd2f00009,0xca090009,0xb4000069,NEG,RET,0xd4200000|(BRK_IMMEDIATE<<5)]
    elif variant=='negated_power_bias_shift':
        require(set(plan)==fields|{'shift','bias_shift'} and type(plan['shift'])is int and 1<=plan['shift']<=63 and type(plan['bias_shift'])is int and 1<=plan['bias_shift']<=63,'explicit bounded power shifts')
        words=[0x937ffc09,0xd340fd29|(plan['bias_shift']<<16),0x8b090000,0x9340fc00|(plan['shift']<<16),NEG,RET]
    elif variant in ('negated_abs_mulhi_shift','negated_abs_mulhi_add_shift'):
        require(set(plan)==fields|{'magic','shift'} and type(plan['magic'])is int and 1<=plan['magic']<=U64 and type(plan['shift'])is int and 0<=plan['shift']<=63,'explicit nonzero magnitude magic and shift')
        magic=plan['magic'];words=[0x937ffc0b,0xca0b0000,0xcb0b0000];literals=[]
        for lane in range(4):
            imm=(magic>>(16*lane))&0xffff
            if imm:literals.append((0xf2800009 if literals else 0xd2800009)|(lane<<21)|(imm<<5))
        words+=literals
        if variant=='negated_abs_mulhi_shift':words.append(0x9bc97c00)
        else:words.extend((0x9bc97c0a,0xcb0a0009,0x8b490540))
        words.extend((0xd340fc00|(plan['shift']<<16),0xca0b0000,0xcb0b0000,NEG,RET))
    else:require(False,'unreviewed negative variant')
    text=struct.pack('<'+'I'*len(words),*words);symbols=[{'name':name,'offset':0,'size':len(text),'global':True}]
    obj=write_macho_object(text,symbols,[],platform='macos') if target=='arm64-apple-macos13' else write_elf_object(text,symbols,[])
    actual,binding=bind_arm64_scalar_module_object(obj,(name,),target);require(actual==text and binding['exports'][name]['offset']==0,'exact independent complete object');require(producer_identity(budget)==before,'producer changed')
    return {'core_sha256':checked.sha256,'plan_sha256':sha256(json.dumps(plan,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'object_bytes':obj,'text_bytes':text,'producer':before}

def build_verified_arm64_negative_constant_division_object(program,output,*,target,machine_plan,timeout_ms=15000):
    import z3 as z
    budget=Budget(timeout_ms);destination=Path(output).absolute();require(not destination.exists() and not destination.is_symlink() and destination.parent.is_dir() and destination.parent.resolve()==destination.parent,'new ordinary path only')
    before=producer_identity(budget);checked=verify_program(program);image=emit_unverified_arm64_negative_constant_division_object(checked,target=target,machine_plan=machine_plan,timeout_ms=budget.remaining_ms())
    proof=validate_arm64_negative_constant_division_object(checked.canonical_bytes,image['object_bytes'],target=target,timeout_ms=budget.remaining_ms())
    require(proof['ok'] and proof['core_sha256']==image['core_sha256'] and proof['artifact_sha256']==sha256(image['object_bytes']).hexdigest() and proof['scope']['producer_used'] is False and proof['scope']['plan_used'] is False,'independent supplied proof refused/unknown')
    require(producer_identity(budget)==before and identity(budget)==proof['checker'] and _solver_identity(z,budget)==proof['solver'],'checker/solver changed before publication')
    with tempfile.TemporaryDirectory(prefix='.hia-arm64-negative-constant-divide-',dir=destination.parent) as directory:
        staged=Path(directory)/'leaf.o'
        with staged.open('xb') as f:f.write(image['object_bytes']);f.flush();os.fsync(f.fileno())
        published=False
        try:
            custody=publish_verified(staged,destination,image['object_bytes']);published=True
            require(producer_identity(budget)==before and identity(budget)==proof['checker'] and _solver_identity(z,budget)==proof['solver'],'identity changed during publication')
            verify_published(staged,destination,image['object_bytes']);budget.check()
        except BaseException:
            if published:withdraw_own_link(staged,destination)
            raise
    return {'schema':'hepta.hia.arm64-negative-constant-divide-verified-object.v1','profile':PROFILE,'target':target,'ok':True,'status':'verified_object_published_not_executed',
            'core_sha256':image['core_sha256'],'machine_plan_sha256':image['plan_sha256'],'artifact_sha256':proof['artifact_sha256'],'artifact_bytes':len(image['object_bytes']),
            'text_bytes':len(image['text_bytes']),'proof':proof,'custody':custody,'production_activated':False}
