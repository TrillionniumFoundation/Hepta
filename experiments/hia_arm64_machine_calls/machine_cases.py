# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Drive machine controls through their reviewed, in-memory HIA protocols."""
from collections import Counter
from hashlib import sha256
from struct import pack

PINS = {
    "hia_machine_encoding_native": "8082a182bcbca9cb6f2e1e6801fead2bbd5a313dc6e840cec7a84c543a01afc1",
    "hia_machine_instructions_native": "de132b5e62707ab39e3d29b1124fbe685b49277a9d5500b33271cf5e97a75bc0",
    "hia_machine_state_native": "f6bbe9de37c6a70b841fe236bf4e4a3f28b6dde77aef661d33690f82cb9155a1",
    "hia_machine_plan_native": "1b4cf4a136bdf6a25cdc929e189c7df98dd3fab92cf7b1a53efe056f69f9f87e",
    "hia_machine_x64": "8f0ee4e739c56c2465594e49f2da0f007a57236c06a1a70832af99e5d6aae875",
    "hia_json_wire_native": "3838d2a5efddefd07f6f526f9e84637fbae7b210dc0a4046b30dbd66fd41180d",
    "hia_instruction_policy_native": "73e771f4819199849f2d6148ec9d6e6c1ad9e90c847e6f95c7f32214e5e30e23",
    "hia_machine_plan": "9d79d2a80d474af87b1ba77fb1087b92b7e0f5167e3ffe9e633fdcb873cd95b1"
}
SCALAR=b"""hia-asm.v1 hepta.hia.program.v9 arithmetic
fn add(x:i32,y:i32) -> (i32) effects(trap) entry(b0)
block b0(x:i32,y:i32)
  s:i32 = int.add.checked(x,y)
  d:i32 = int.div.checked(s,y)
  c:bool = compare.lt(d,x)
  z:i32 = select(c,d,x)
  ret(z)
end
"""
IDS = (355,356,370,371)


def check(value,detail):
    if not value:
        raise ValueError(detail)


class Control:
    """Bridge an explicit finite set of host protocol steps to QEMU."""
    def __init__(self,t):
        self.t = t
        self.trace = {i:sha256() for i in IDS}
        self.reports = {i:dict(calls=0,nonempty=0,steps=0,changed=0,bytes=0,status=Counter()) for i in IDS}
        self.programs = {}
        self.stage = ""

    def entry(self,i,source,size,output,o,workspace,w):
        t = self.t
        report = self.reports[i]
        check(0 <= size <= 65536 and report["calls"] < 4096 and len(output) == o and len(workspace) == w,"extent")
        if i == 355:
            check((size,o,w) == (64,80,8),"encoding")
        elif i == 370:
            check(o == 128 and 8192 <= w <= 131072,"plan")
        else:
            check((size,o,w) == (80,8,2048),"continuation")
        given = [bytes(source[:size]),bytes(output),bytes(workspace)]
        check(len(given[0]) == size,"read-only buffer")
        executable = t.tmp/("control-"+str(i))
        if i not in self.programs:
            program,src = t.load(i)
            self.programs[i] = program
            t.program = program
            t.package(i,src)
            (t.tmp/"sample").rename(executable)
        n,out,work,_,steps,_ = t.exec.reference(self.programs[i],"h"+str(i),given)
        request = t.a.packet(*given)
        expected = t.a.packet(given[0],out,work,n)
        t.c.pin(executable,t.records[i]["linked"])
        got = t.c.guest(executable,request)
        check(got == expected,(i,self.stage,n,"full packet"))
        start = 64+size
        output[:] = got[start:start+o]
        workspace[:] = got[start+o+16:-16]
        report["calls"] += 1
        report["changed"] += int(bytes(workspace) != given[2] or bytes(output) != given[1])
        report["steps"] += steps
        report["nonempty"] += int(size != 0)
        report["bytes"] += len(got)
        report["status"][n] += 1
        self.trace[i].update(pack("<2Q",len(request),len(got))+request+got)
        return n

    def owner(self,i,cls):
        value = cls.__new__(cls)
        value.calls = Counter()
        value.transitions = Counter()
        value.observations = Counter()
        value._entry = lambda *args:self.entry(i,*args)
        return value

    def finish(self):
        for i,row in self.reports.items():
            check(row["nonempty"] and row["changed"],"control traffic")
            row["trace"] = self.trace[i].hexdigest()
            self.t.records[i]["control"] = row
        check(self.reports[370]["status"][0x80000000+14] == 1,"alignment rejection")


def plan_cases(plan):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_machine_plan import MACHINE_V2,_reference_register_assignment_witness,MachinePlanRejected
    program = assemble_program(SCALAR)
    assignment = {"add":{"x":"r12"}}
    witness = plan.witness(program,assignment)
    check(witness == _reference_register_assignment_witness(program,assignment),"register witness")
    request = dict(schema=MACHINE_V2,core_sha256=program.sha256,block_order={},function_order=["add"],
                   scratch_registers={"r10":"r10","r11":"r11"},
                   instruction_selection={"move_immediate":"movabs","alu_immediate":"imm32"},
                   function_alignment=1)
    check(plan.validate(program,request,plan.witness) == request,"admission")
    try:
        plan.validate(program,dict(request,function_alignment=7),plan.witness)
    except MachinePlanRejected as err:
        check("alignment" in str(err),"expected alignment rejection")
    else:
        raise ValueError("accepted alignment 7")
    return dict(core=program.sha256,assigned=assignment,alignment=[1,7])


def arithmetic(cls,mode,k):
    code = cls(move_immediate=mode)
    code.mov_rr("rax","rdi")
    code.add("rax","rsi")
    code.mov_imm("r10",k)
    code.imul("rax","r10")
    code.ret()
    return code.finalize()


def conditional(cls):
    code = cls()
    code.mov_rr("rax","rdi")
    code.test("rax","rax")
    code.jcc("e","zero")
    code.add("rax","rsi")
    code.label("zero")
    code.ret()
    return code.finalize()


def run(t):
    for name,key in PINS.items():
        t.c.pin(t.root/"hepta"/(name+".py"),key)
    from hepta.hia_machine_encoding_native import NativeMachineEncoding
    from hepta.hia_machine_state_native import NativeMachineState
    from hepta.hia_machine_instructions_native import NativeMachineInstructions,selected_instruction_code_class
    from hepta.hia_machine_plan_native import NativeMachinePlan
    from hepta.hia_machine_x64 import Code
    driver = Control(t)
    owners = [driver.owner(i,cls) for i,cls in ((355,NativeMachineEncoding),(371,NativeMachineState),
                                               (356,NativeMachineInstructions))]
    actual = selected_instruction_code_class(*owners)
    driver.stage = "plan"
    plan = plan_cases(driver.owner(370,NativeMachinePlan))
    cases = []
    for k in (37,(1<<32)+1301):
        for mode in ("movabs","mov32_if_exact"):
            driver.stage = mode
            narrow = mode == "mov32_if_exact" and k < 1<<32
            immediate = (b"\x41\xba"+pack("<I",k)) if narrow else (b"\x49\xba"+pack("<Q",k))
            expected = bytes.fromhex("4889f84801f0")+immediate+bytes.fromhex("490fafc2c3")
            check(arithmetic(actual,mode,k) == arithmetic(Code,mode,k) == (expected,[]),"multiply-add bytes")
            cases.append(dict(mode=mode,constant=k,bytes=len(expected),data=expected.hex()))
    driver.stage = "branch"
    expected = bytes.fromhex("4889f84885c00f84030000004801f0c3")
    check(conditional(actual) == conditional(Code) == (expected,[]),"forward label")
    driver.finish()
    return dict(plan=plan,cases=cases,branch=expected.hex(),methods=[dict(o.calls) for o in owners])
