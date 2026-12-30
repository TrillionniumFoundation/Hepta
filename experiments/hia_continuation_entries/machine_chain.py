"""Run HIA machine-level control, assembly, wrapping and ELF generation together."""
from collections import Counter
from copy import copy
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import ctypes
import json
import struct
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import replay_states as rs
from replay_states import pin,digest,need
import author_pair

MODULES={
    'hia_machine_encoding_native':'8082a182bcbca9cb6f2e1e6801fead2bbd5a313dc6e840cec7a84c543a01afc1',
    'hia_machine_instructions_native':'de132b5e62707ab39e3d29b1124fbe685b49277a9d5500b33271cf5e97a75bc0',
    'hia_machine_state_native':'f6bbe9de37c6a70b841fe236bf4e4a3f28b6dde77aef661d33690f82cb9155a1',
    'hia_machine_plan_native':'1b4cf4a136bdf6a25cdc929e189c7df98dd3fab92cf7b1a53efe056f69f9f87e',
    'hia_machine_x64':'8f0ee4e739c56c2465594e49f2da0f007a57236c06a1a70832af99e5d6aae875',
    'hia_json_wire_native':'3838d2a5efddefd07f6f526f9e84637fbae7b210dc0a4046b30dbd66fd41180d',
    'hia_instruction_policy_native':'73e771f4819199849f2d6148ec9d6e6c1ad9e90c847e6f95c7f32214e5e30e23'
}
PAIR='0955d86947072cd632d7adac5cfe476c6f5cac38cfb34a8d113c739c8cc631d3'
PAIR_ELF='fea45594c9c3a66ac5b25107ed763f7f298bd10bc57202b5615ce64ed8601956'


def adapter():
    for name,sha in MODULES.items():
        pin(rs.root/'hepta'/(name+'.py'),sha)
    source=pin(HERE/'pair.hepta',PAIR)
    need(source==author_pair.source().encode(),'pair author')
    data=rs.e.build(rs.e.COMPILER_PATH,source)
    need(digest(data)==PAIR_ELF,'pair image')
    rs.e.private(rs.e.SCRATCH/'pair',data)


def vm(image,packet,out,work):
    from hepta.hia_program_runtime import _Owner,_View
    machine=copy(rs.decoded(image))
    machine.owners={}
    machine.chains={}
    s=_Owner(-1,bytearray(packet))
    o=_Owner(-2,bytearray(out))
    w=_Owner(-3,bytearray(work))
    result,=machine.invoke(next(iter(machine.functions.values())),[_View(s,False),_View(o,True),_View(w,True)])
    need(s.data==packet and not any(machine.resources().values()),'resources or readonly packet')
    return bytes(o.data)+bytes(w.data)+struct.pack('<I',result),machine.steps


class Paired(rs.Image):
    def __init__(self,*args):
        super().__init__(*args)
        self.frames={}
        self.nonempty=0

    @lru_cache(maxsize=300)
    def prepare(self,o,w):
        e=rs.e
        source=pin(rs.root/self.path,self.pair['v1_sha256'])
        ordinary,raw=e.package(self.pair,source,self.pair['command']==['exec-wide'])
        need(digest(ordinary)==self.original,'ELF mismatch')
        frame=struct.pack('<6Q',w,o,w,o,w,w+o+4)+raw
        code=e.build(e.SCRATCH/'pair',frame)
        need(code==author_pair.assemble(w,o,w,o,w)+raw,'caller buffer adapter')
        image=e.filtered(code)
        target=e.private(e.SCRATCH/f'{self.name}-{o}-{w}',image)
        self.frames[f'{o}/{w}']=digest(image)
        pin(target,digest(image))
        return target

    def _entry(self,source,size,output,o,workspace,w):
        need(0<=size<=65536 and 0<o<=8192 and 0<=w<=131072,'profile')
        if self.name.startswith('machine_') and self.name in ('machine_instructions','machine_encoding','machine_state'):
            need((size,o,w)==((64,80,8) if self.name=='machine_encoding' else (80,8,2048)),'machine ABI')
        elif self.name=='machine_plan':
            need(o==128 and w>=8192,'plan ABI')
        else:
            need((size,o,w)==((128 if self.work else 0),self.out,self.work),'owner ABI')
        packet=ctypes.string_at(source,size)
        saved=ctypes.string_at(output,o)
        state=ctypes.string_at(workspace,w)
        expected,ticks=vm(self,packet,saved,state)
        request=saved+state+packet
        response=rs.e.limited_entry(self.prepare(o,w),request,False)
        need(response.returncode==0 and not response.stderr and response.stdout==expected,
             ('machine differs',self.name,self.calls,response.returncode))
        data=response.stdout
        status,=struct.unpack_from('<I',data,o+w)
        ctypes.memmove(output,data[:o],o)
        if w:
            ctypes.memmove(workspace,data[o:-4],w)
        self.steps+=ticks
        self.nonempty+=int(bool(size))
        self.results[status]+=1
        self.calls+=1
        self.labels[rs.fixture]+=1
        self.trace.update(struct.pack('<3Q',size,o,w)+request+data)
        return status

    def report(self):
        return dict(path=self.path,object=self.pair['sha256'],elf=self.original,adapters=self.frames,
                    vm_steps=self.steps,calls=self.calls,nonempty=self.nonempty,results=dict(self.results),
                    fixtures=dict(self.labels),trace=self.trace.hexdigest())


def bind(inventory,images):
    from hepta.hia_machine_encoding_native import NativeMachineEncoding
    from hepta.hia_machine_state_native import NativeMachineState
    from hepta.hia_machine_instructions_native import NativeMachineInstructions,selected_instruction_code_class
    from hepta.hia_machine_plan_native import NativeMachinePlan

    def owner(name,cls):
        image=Paired(name,None,None,inventory)
        # Only the protocol methods are used. All native calls run in separate, restricted processes.
        control=cls.__new__(cls)
        control.calls=Counter()
        control.observations=Counter()
        control.transitions=Counter()
        control._entry=image._entry
        images.append(image)
        return control

    codec=owner('machine_encoding',NativeMachineEncoding)
    state=owner('machine_state',NativeMachineState)
    ins=owner('machine_instructions',NativeMachineInstructions)
    plan=owner('machine_plan',NativeMachinePlan)
    return selected_instruction_code_class(codec,state,ins),plan,(codec,state,ins)


def emit(row):
    print(json.dumps(row,sort_keys=True,separators=(',',':')),flush=True)


def plans(plan):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_machine_plan import MACHINE_V2,_reference_register_assignment_witness,MachinePlanRejected
    program=assemble_program(rs.SCALAR)
    assignment={'add':{'x':'r12'}}
    witness=plan.witness(program,assignment)
    need(witness==_reference_register_assignment_witness(program,assignment),'register assignment')
    request=dict(schema=MACHINE_V2,core_sha256=program.sha256,block_order={},function_order=['add'],
                 scratch_registers={'r10':'r10','r11':'r11'},
                 instruction_selection={'move_immediate':'movabs','alu_immediate':'imm32'},
                 function_alignment=1)
    need(plan.validate(program,request,plan.witness)==request,'plan admission')
    try:
        plan.validate(program,dict(request,function_alignment=7),plan.witness)
    except MachinePlanRejected as err:
        need('alignment' in str(err),'plan error precedence')
    else:
        raise ValueError('wrong alignment admitted')
    emit(dict(name='plan',admitted=request,refused_alignment=7,witness=witness))


def run(args):
    with rs.setup(args) as inventory:
        adapter()
        images=[]
        with patch.object(rs,'Image',Paired):
            owners=rs.owners(inventory,images)
        code,plan,controls=bind(inventory,images)
        owners['core_emitter'].namespace['Code']=code
        rs.fixture='plan'
        plans(plan)
        for name,source,manifest in [('scalar',rs.SCALAR,()),('bytes',rs.BYTES,(('copy',256),)),('chain',rs.CHAIN,())]:
            rs.fixture=name
            emit(rs.render(owners,source,manifest))
            print(name,sum(im.calls for im in images),file=sys.stderr,flush=True)
        emit(dict(name='controls',calls=[dict(owner.calls) for owner in controls]))
        need(all(im.nonempty for im in images[-4:]),'no nonempty machine traffic')
        for image in images:
            if image.calls:
                emit(image.report())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for option in ('root','compiler','allocator','ledger','entries','tests','scratch'):
        parser.add_argument('--'+option,type=lambda n:Path(n).resolve(strict=True),required=True)
    run(parser.parse_args())
