"""Frozen module pairs and an independent ELF entry contract. No program loading."""
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack_from
import sys

HERE = Path(__file__).resolve().parent
START = HERE.parent/"native-link-start"
PREVIOUS = {
    "inputs.py":"ae3e579a243741e602d29694681a82adb551bf107faa543cf14cb0fb2e1a0901",
    "build_start.py":"18b0e1aba174d54d452bfe947ed135e5ad1a1c07b67c3dd89e1d2961f22bfdb4",
    "start.hepta":"487fdfe04befbd17ff20eb3beb0adae2bf8052a2f83a225b18236290fe2d87f0",
    "review.json":"887c6da8dd1f7035e993719f7ba504cd78d71b949b224e8338cdee922dcaccaf"}
for filename,expected in PREVIOUS.items():
    path = START/filename
    if not path.is_file() or path.is_symlink() or path.stat().st_size>2**20 or sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError("frozen predecessor changed")
sys.path.insert(0,str(START))
from inputs import (PAIR,PAIRS,INPUTS,bundle,capture,decode,declare,digest,manual,paired_cases,prior,read,require)
from binding import BASE,ENTRY,PAGE,FIXED,REGS,ARGS,artifacts
from build_start import CHECKOUT,CORE as PREV_CORE
from structure import split
from run import STEPS,HEAP,checkout,setup
CAP,TEXT,CALL,RETURN,EXIT,SYSCALL,TRAP,REJECT,END = 16384,336,301,306,309,314,316,318,325
TARGETS = dict(one=255,spread=64,weighted=255,weighted_limit=2,pricing=32,six=255)
SOURCE = "2787b6d9f73a823e94c6a58497ac166a19dafc873999e924352a66616168f44a"
CORE = "1a855a9a7395e2c57ee45dbdb2c197deb0f2d0efc4663695761d0a09a3cc4c3c"
COMPOSED = "adf6726ec3a456d68b57818dd893bf79ab3b59f907155883f36f4bdddc0f54e3"


def subjects():
    prior()
    old = decode(read(PAIR/"controlled.json",FIXED["controlled.json"]))
    previous = {r["name"]:bytes.fromhex(r["packet_hex"]) for r in old["records"] if r["core_status"]==0}
    return {meta["name"]:(meta,body,image,proof,previous[meta["name"]]) for meta,body,image,proof in artifacts()}


def declaration(limit,constants):
    require(type(limit) is int and 1<=limit<=255,"argc upper bound")
    return pack("<8sQQ",b"HARGC001",limit,0)+declare([0,*constants])


def corpus():
    cases = {r["name"]:r for r in paired_cases(capture())}
    suite = []
    for name,limit in TARGETS.items():
        module = "weighted" if name=="weighted_limit" else name
        constants = INPUTS[module][1:]
        require(PAIRS[module][0]==1+len(constants),"source arity")
        args = [*cases[module]["arguments"][:2],declaration(limit,constants),b"\xa5"*CAP]
        suite.append(dict(name=name,module=module,constants=constants,limit=limit,args=args,status=0))
    a,b,p,out = suite[2]["args"]
    def edit(src,offset,value):
        return src[:offset]+pack("<Q",value)+src[offset+8:]
    def bad(name,code,app=a,lib=b,plan=p,dest=out):
        suite.append(dict(name=name,module="weighted",constants=None,limit=None,args=[app,lib,plan,dest],status=code))
    bad("missing",10,plan=b"")
    bad("legacy_build_time_only",10,plan=declare([0,9,13]))
    bad("wrong_capacity",10,dest=out[:-1])
    bad("missing_marker",11,plan=edit(p,0,0))
    bad("zero_max",11,plan=edit(p,8,0))
    bad("too_high",11,plan=edit(p,8,256))
    bad("wrong_position",11,plan=edit(p,16,1))
    bad("ambiguous_first_value",11,plan=edit(p,48,7))
    bad("wrong_arity",11,plan=declaration(2,[9]))
    bad("wrong_first_tag",11,plan=edit(p,40,3))
    bad("inactive_argument",11,plan=edit(p,96,1))
    bad("wrong_import",11,app=edit(a,107,3))
    bad("wrong_return",11,app=edit(a,99,3))
    bad("wrong_source_type",12,app=a.replace(b"x:u64",b"x:u32"))
    bad("overlong_source",12,app=edit(a,40,len(a)+1))
    bad("provider_type",7,lib=cases["same_arity_wrong_type"]["arguments"][1])
    bad("cycle",8,lib=cases["cycle"]["arguments"][1])
    require(len(suite)==len({r["name"] for r in suite})==23,"suite")
    return suite


def prefix(meta,limit,constants):
    """Independent byte specification. This is only a comparison, never an emitter input."""
    require(meta["arity"]==len(constants)+1<=6 and 1<=limit<=255,"typed profile")
    fixed = list(constants)+[0]*(5-len(constants))
    start = (bytes.fromhex("31ed 488b3c24 4881ff")+pack("<I",limit)+b"\x77"+pack("<b",REJECT-247)
             +bytes.fromhex("4883e4f0"))
    start += b"".join(bytes.fromhex(op)+pack("<Q",arg) for op,arg in
                      zip(("48be","48ba","48b9","49b8","49b9"),fixed,strict=True))
    require(ENTRY+len(start)==CALL,"dynamic stub width")
    start += b"\xe8"+pack("<i",TEXT+meta["entry"]-RETURN)+bytes.fromhex("4889c7 b83c000000 0f05 0f0b")
    start += bytes.fromhex("bf7d000000 eb")+pack("<b",EXIT-END)
    require(ENTRY+len(start)==END,"terminal extent")
    return start


def layout(c,subject,image):
    meta,body,_,_,packet = subject
    end = TEXT+len(body)
    header = pack("<16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01"+bytes(9),2,62,1,BASE+ENTRY,
                  64,0,0,64,56,3,0,0,0)
    ph = [(1,5,0,BASE,BASE,end,end,PAGE),(1,6,PAGE,BASE+PAGE,BASE+PAGE,0,0,PAGE),
          (0x6474e551,6,0,0,0,0,0,16)]
    require(len(image)==PAGE and end<=PAGE and image[:64]==header and image[64:ENTRY]==
            b"".join(pack("<IIQQQQQQ",*r) for r in ph),"ELF entry/segments")
    require(image[ENTRY:END]==prefix(meta,c["limit"],c["constants"]),"argc startup")
    require(not any(image[END:TEXT]) and image[TEXT:end]==body and not any(image[end:]),"linked body or fill")
    return dict(name=c["name"],module=c["module"],limit=c["limit"],constants=c["constants"],
                image_sha256=digest(image),entry_sha256=digest(image[ENTRY:END]),packet_sha256=digest(packet),
                objects_sha256=list(map(digest,split(packet))),body_sha256=digest(body),body_bytes=len(body),
                wrapper_at=TEXT+meta["entry"],rx_end=end)


def negatives(c,subject,image):
    checks = []
    for name,offset,value in (("wrong_entry",24,0),("short_rx",96,image[96]^1),("wrong_stack_base",237,0x25),
              ("narrow_load",234,0x40),("signed_compare",245,0x7f),("bound_mismatch",241,0),
              ("branch_target",246,0),("no_align",250,0xff),("wrong_slot",253,image[253]^1),
              ("call_target",302,image[302]^1),("return_register",308,0xc6),("syscall_number",310,61),
              ("no_syscall",314,0x90),("no_trap",316,0x90),("failed_status",319,0),("bad_jump",324,0),
              ("padding",325,1),("alter_body",TEXT,0),("alter_tail",4095,1)):
        changed = image[:offset]+bytes([value])+image[offset+1:]
        require(changed!=image,"unchanged negative")
        try:
            layout(c,subject,changed)
        except ValueError:
            checks.append(name)
        else:
            raise ValueError("changed image accepted")
    return checks
