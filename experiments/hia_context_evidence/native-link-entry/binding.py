"""Bind all bytes to the preceding six frozen HIA-only pair publications."""
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack_from
import sys

HERE = Path(__file__).resolve().parent
PAIR = HERE.parent/"native-link-pair"
FIXED = {
    "controlled.json":"fa287a6d781bfe6b2c3108abdebb7e2869c175e5bf38be6659ab1a883e6eb11f",
    "vm.json":"4bdcc29575f5ec7a525d3f34fcf5d8b54bc7525a34a5d597e8d8d811f9414544",
    "owners.json":"f8670d4b48888ca6771f6191f2857a76455bbdf354b01952b84a4389dd42d4c1",
    "audit.json":"f90b85aaf994bdad48cc6067c592abd3663ded2a7281968bef78e35cfbf2c603",
    "reconciled.json":"4a326e79804c97192784e82b46ae7458ce9245d5ea0dd173c4726b2ae4cd8f8a",
    "cases.py":"927fd7df3dc975cf18fc4be6f96012a953e299de0c801c4a575a87d2b42150ec",
    "structure.py":"8d088977f3ff9f1ab2c55bbc9fdcea8402281d9b1274567e110b592c92dbe94b",
    "run.py":"c3e1254b26e9d8e0a3380e0a5b4ee7c6d7351c571f9b01d5d600cfbf6412ba36",
    "audit.py":"2b0c73775fc50087b770ab63849fe9e8d40cda79cfaf47dc4cb19758baa779eb",
    "reconcile.py":"a2114475e7303747ec7e0b8dd35b041f8448c93356777b4a41383d92dec602ea"}

for name,pin in FIXED.items():
    path = PAIR/name
    if path.is_symlink() or not path.is_file() or path.stat().st_size>2**20 or sha256(path.read_bytes()).hexdigest()!=pin:
        raise ValueError("frozen predecessor differs: "+name)
sys.path.insert(0,str(PAIR))
from cases import PAIRS,bundle,capture,digest,read,require
from reconcile import check,decode
from structure import resolve
from run import CHECKOUT
BASE,PAGE,TEXT = 0x400000,4096,256
ENTRY,RETURN,SYSCALL,FAIL = 232,243,251,253
REGS = ("rax","rcx","rdx","rbx","rsp","rbp","rsi","rdi","r8","r9","r10","r11","r12","r13","r14","r15")
ARGS = ("rdi","rsi","rdx","rcx","r8","r9")


def artifacts():
    files = {k:read(PAIR/k,FIXED[k]) for k in ("controlled.json","vm.json","audit.json","owners.json")}
    native,vm,audit,owners = [decode(raw) for raw in files.values()]
    record = check(native,vm,audit,owners)
    record["reports"] = {k:digest(v) for k,v in files.items()}
    require(bundle(record)==read(PAIR/"reconciled.json",FIXED["reconciled.json"]),"predecessor child transcripts")
    outputs = [r for r in native["records"] if r["core_status"]==0]
    rows = []
    for name,r,checked in zip(PAIRS,outputs,audit["records"],strict=True):
        require(name==r["name"]==checked["name"],"pair identity")
        packet,image = bytes.fromhex(r["packet_hex"]),bytes.fromhex(r["image_hex"])
        meta,body = resolve(name,packet,image)
        require({k:checked[k] for k in meta}==meta and digest(body)==checked["gnu"]["text_sha256"],
                "original body and GNU bytes")
        rows.append((meta,body,image,checked["proof"]))
    return rows


def layout(meta,body,image):
    """Reconstruct the complete single-page image from the independently bound body."""
    require(len(image)==PAGE and 0<len(body)<PAGE-TEXT,"image extent")
    end = TEXT+len(body)
    header = pack("<16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01"+bytes(9),2,62,1,BASE+ENTRY,
                  64,0,0,64,56,3,0,0,0)
    ph = [(1,5,0,BASE,BASE,end,end,PAGE),(1,6,PAGE,BASE+PAGE,BASE+PAGE,0,0,PAGE),
          (0x6474e551,6,0,0,0,0,0,16)]
    table = b"".join(pack("<IIQQQQQQ",*row) for row in ph)
    require(image[:64]==header and image[64:ENTRY]==table,"ET_EXEC header or segments")
    require(image[ENTRY:239]==bytes.fromhex("31ed4883e4f0e8"),"startup alignment")
    disp, = unpack_from("<i",image,239)
    require(RETURN+disp==TEXT+meta["entry"],"startup target")
    require(image[RETURN:FAIL]==bytes.fromhex("4889c7b83c0000000f05"),"return handoff")
    require(image[FAIL:255]==bytes.fromhex("0f0b"),"returned syscall trap")
    require(image[255]==0 and image[TEXT:end]==body and not any(image[end:]),"body or padding")
    return [dict(role=label,begin=lo,end=hi,sha256=digest(image[lo:hi])) for label,lo,hi in (
        ("ELF64",0,64),("program_headers",64,ENTRY),("startup_through_syscall",ENTRY,FAIL),
        ("returned_syscall_ud2",FAIL,255),("alignment",255,TEXT),("linked_instructions",TEXT,end),
        ("trailing_zeroes",end,PAGE))]


def controls(meta,body,image):
    """Changed bytes remain Python data. Never feed them to any disassembler or executable loader."""
    results = []
    for label,at,value in (
        ("truncated",4095,b""),("unexpected_suffix",4096,b"!"),("wrong_class",4,b"\x01"),
        ("entry_skips_setup",24,pack("<Q",BASE+TEXT+meta["entry"])),
        ("rx_wrong_extent",96,pack("<Q",TEXT+len(body)-1)),("executable_stack",180,pack("<I",7)),
        ("wrong_alignment",237,b"\xf8"),("wrong_call",239,pack("<i",TEXT-RETURN)),
        ("wrong_argument",245,b"\xc6"),("wrong_number",247,b"\xe7"),("no_syscall",251,b"\x90\x90"),
        ("missing_failure_trap",253,b"\x90\x90"),("alignment_byte",255,b"\x90"),
        ("changed_body",TEXT+meta["entry"],b"\x00"),("changed_tail",4095,b"\x01")):
        updated = image[:at]+value+image[at+max(len(value),1):]
        require(updated!=image,"unchanged case")
        try:
            layout(meta,body,updated)
        except ValueError as error:
            results.append(dict(case=label,reason=str(error)))
        else:
            raise ValueError("invalid layout accepted")
    return results
