"""One HIA source, one verified Core, six object profiles from two clean checkouts."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PRIMARY = "3f622aba742181d329ff87e59e1868bad097c658"
WINDOWS = "d3782be7dde0e1c78ed29db37a18d029c1b0dac0"
SOURCE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
OBJECT = "788807824f24576ba52e645ce58807fb802a021758f41b759b147bab83b950ed"
CODE = bytes.fromhex("4889c8480fafc24989c24d01c24d89d34d29cb4c89d8c3")
FIVE = "a5423c36b8d09df8de6a25e51a07ee9a677fdb1f85f55b3e505a0358ceccf7d7"


def digest(raw):
    return sha256(raw).hexdigest()


def clean(root, expected):
    def git(*args):
        return subprocess.check_output(["git","--no-optional-locks","--no-replace-objects",
                                        "-C",root,*args],text=True,timeout=20).strip()
    assert git("rev-parse","HEAD") == expected and not git("status","--porcelain")


def win_call(code, args, wrong=False):
    import unicorn as u
    import unicorn.x86_const as r
    assert code == CODE and len(args) == 4
    vm = u.Uc(u.UC_ARCH_X86, u.UC_MODE_64)
    base, stack, end = 0x100000, 0x200000, 0x100800
    vm.mem_map(base,4096,u.UC_PROT_READ | u.UC_PROT_EXEC)
    vm.mem_write(base,code)
    sp = stack+2048-8
    region = bytearray(4096)
    region[2040:2048] = end.to_bytes(8,"little")
    vm.mem_map(stack,4096,u.UC_PROT_READ)
    vm.mem_write(stack,bytes(region))
    vm.reg_write(r.UC_X86_REG_RSP,sp)
    saved = [r.UC_X86_REG_RBP,r.UC_X86_REG_RBX,r.UC_X86_REG_RSI,r.UC_X86_REG_RDI,
             r.UC_X86_REG_R12,r.UC_X86_REG_R13,r.UC_X86_REG_R14,r.UC_X86_REG_R15]
    for i, reg in enumerate(saved):
        vm.reg_write(reg,0x98765000+i)
    before = [vm.reg_read(reg) for reg in saved]
    order = [r.UC_X86_REG_RCX,r.UC_X86_REG_RDX,r.UC_X86_REG_R8,r.UC_X86_REG_R9]
    if wrong:
        order[2],order[3] = order[3],order[2]
    for reg, value in zip(order,args,strict=True):
        vm.reg_write(reg,value)
    reads, offsets = [], []
    vm.hook_add(u.UC_HOOK_MEM_READ, lambda v,t,a,n,x,d: reads.append((a,n)))
    vm.hook_add(u.UC_HOOK_CODE, lambda v,a,n,d: offsets.append(a-base))
    vm.emu_start(base,end,count=12)
    assert offsets == [0,3,7,10,13,16,19,22]
    assert reads == [(sp,8)] and bytes(vm.mem_read(stack,4096)) == bytes(region)
    assert vm.reg_read(r.UC_X86_REG_RIP) == end and vm.reg_read(r.UC_X86_REG_RSP) == sp+8
    assert before == [vm.reg_read(reg) for reg in saved]
    return vm.reg_read(r.UC_X86_REG_RAX)


def run(primary, windows):
    clean(primary,PRIMARY)
    clean(windows,WINDOWS)
    source = HERE/"weighted.hepta"
    assert digest(source.read_bytes()) == SOURCE
    with TemporaryDirectory() as tmp:
        package = Path(tmp)/"five.zip"
        argv = [sys.executable,"-I","-B",primary/"tools/build_hia_portable_scalar.py",
                source,"--output",package,"--emulate"]
        receipt = json.loads(subprocess.check_output(argv,timeout=90))
        bundle = package.read_bytes()
    assert digest(bundle) == FIVE == receipt["bundle"]["sha256"]
    assert receipt["core_sha256"] == CORE and len(receipt["objects"]) == 5
    with ZipFile(BytesIO(bundle)) as z:
        assert len(z.infolist()) == 8 and z.testzip() is None
        assert z.read("source.hepta") == source.read_bytes()
        core = z.read("program.core.hepta")
        assert digest(core) == CORE
        for row in receipt["objects"].values():
            assert digest(z.read(row["path"])) == row["sha256"]
    sys.path.insert(0,str(windows))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_core_api import validate_windows_x64_scalar_object
    from hepta.hia_windows_x64_scalar import TARGET, emit_windows_x64_scalar_object
    from hepta.hia_windows_x64_scalar_validation import bind_windows_x64_scalar_object
    assert assemble_program(source.read_bytes()).canonical_bytes == core
    image = emit_windows_x64_scalar_object(core)
    obj = image.object_bytes
    assert digest(obj) == OBJECT and emit_windows_x64_scalar_object(core).object_bytes == obj
    proof = validate_windows_x64_scalar_object(core,obj)
    assert proof["ok"] and proof["status"] == "smt_validated_not_executed"
    assert proof["object_sha256"] == OBJECT and proof["input_sha256"] == CORE
    assert not proof["scope"]["execution_authorized"]
    assert [r["result"] for r in proof["obligations"]] == ["unsat","unsat"]
    for row in proof["obligations"]:
        assert digest(row["smt2"].encode()) == row["smt2_sha256"]
    text, binding = bind_windows_x64_scalar_object(obj,export="weighted")
    assert text == image.text_bytes == CODE and binding == proof["object_binding"]
    trials = receipt["emulation"]["matched_cases"]
    assert len(trials) == 43 and receipt["emulation"]["calls"] == 129
    for row in trials:
        x, gain, bias, charge = row["arguments"]
        expected = (x*gain+bias-charge) % (1 << 64)
        assert row["result"] == expected == win_call(text,row["arguments"])
    wrong = win_call(text,[7,6,9,2],wrong=True)
    assert wrong == 35 and win_call(text,[7,6,9,2]) == 49
    clean(primary,PRIMARY)
    clean(windows,WINDOWS)
    return dict(hepta=PRIMARY,windows_source=WINDOWS,source_sha256=SOURCE,core_sha256=CORE,
                five_bundle_sha256=FIVE,targets={**receipt["objects"],
                TARGET:dict(format="COFF",sha256=OBJECT,bytes=len(obj),text_bytes=len(text),
                            text_sha256=digest(text),object_hex=obj.hex())},
                windows_unsat=[r["smt2_sha256"] for r in proof["obligations"]],
                windows_control={"arguments":[7,6,9,2],"expected":49,"r8_r9_swapped":wrong},
                windows_emulated_cases=len(trials),five_target_emulation=receipt["emulation"],
                shared_arm64=receipt["common_text"],distinct_instruction_images=4,
                total_matched_calls=172,hardware_execution=False,network_test=False,
                signed_installation=False,one_release_toolchain=False)


if __name__ == "__main__":
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise ValueError("use -I -B without -O")
    print(json.dumps(run(*(Path(x).resolve() for x in sys.argv[1:])),sort_keys=True,indent=2))
