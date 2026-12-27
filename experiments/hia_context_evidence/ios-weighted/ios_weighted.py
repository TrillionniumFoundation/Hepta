"""Package one pinned iOS device HIA object, check its archive and a local link probe."""
import argparse
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import caller

SIX = HERE.parent / "six-targets"
if not SIX.is_dir():
    SIX = HERE.parent / "release-evidence" / "six-targets"
SOURCE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
BUNDLE = "a5423c36b8d09df8de6a25e51a07ee9a677fdb1f85f55b3e505a0358ceccf7d7"
RECEIPT = "5d38fa7b78fbbb9869ac4035d3773f6045b96738b8c583f8b3ba492aa45c09a4"
TARGETS = {
    "ios": (2,16,"6d1c42db72a308c3fdb891e05dd268c755432da2fe66eef0c99d3eb00949f92b"),
    "macos": (1,13,"ad4280073362ff0cb1c2a1e86c10dd76d4eeea03a0e1e0f20943419658359505"),
    "ios-simulator": (7,16,"7e35e20fa9de3df7b119222e140fd1defddbdd69a2611075fe4f7c5747442de4"),
}
TEXT = "81cd876eaebff8f713b0365efd0da3b36b4f9c3a9fd564325511a2800737c11e"
ROWS = "e36f3402a6b7b2c3f5d2f34176f5fcbc427285edfd4180883fb50e8e76ab5ac5"
ARCHIVE = "d7811e1ec6c8d52972afa4b0e23fa9715fb316d90ef6c2b77ebc131df7aa5d3c"
SIM_ARCHIVE = "93cf27922915995e04f1d2c6c182af800cd9efeae4a87e7e2210c23bc6ba864e"
SIM_LINK = "312576e1ed008204a16a82e3b7f1c70ac8122c0e8ae5044251e515d77ba8259f"
CALLER = "9bc06e2f7bcbb043b4cd8b4c653520037147e445e813f0e8a95c153cbe1b89ea"
DYLIB = "6074301ba2b26a5f34dc839045b6607ae9d7a5da9ff98c9ba8381b04e35933a5"
LIB = "libHIAWeighted.a"
SOURCE_PINS = {
    "Probe.c":"e010ec844cda3055487bf89fec09a0f510250757bd64b73a9fdfb7184c85830a",
    "HIAWeighted.h":"e2619b5ec6564764a9eeb1488dee673200a09da0a0f1b09778e05f06dfd8805b",
    "module.modulemap":"2f1eae5954f0da70c2f32c7f702a62e1cba3a36fbaa6021cf9684426b354eac5",
    "probe.ll":"d284eed18c02f326e8de5311d1c19f87a7741ec898cb0c18ea43df4a6e15ecd6",
    "Probe.swift":"bee2cea585ed6ae5db14f2f8e139abe877903aba728927c2eea2f9d8b640eead",
}


def digest(b):
    return sha256(b).hexdigest()


def need(ok, why):
    if not ok:
        raise ValueError(why)


def subject(o, platform):
    p, minimum, pin = TARGETS[platform]
    need(type(o) is bytes and len(o) == 515
         and struct.unpack_from("<6I",o) == (0xfeedfacf,0x100000c,0,1,4,280), "arm64 MH_OBJECT")
    need(struct.unpack_from("<6I",o,184) == (0x32,24,p,minimum<<16,0,0), "Apple platform mismatch")
    need(struct.unpack_from("<II",o,32) == (0x19,152)
         and struct.unpack_from("<16s16s",o,104) == (b"__text".ljust(16,b"\0"),b"__TEXT".ljust(16,b"\0"))
         and struct.unpack_from("<2Q4I",o,136) == (0,164,320,4,488,0)
         and struct.unpack_from("<6I",o,208) == (2,24,488,1,504,11)
         and struct.unpack_from("<IBBHQ",o,488) == (1,15,1,0,0)
         and o[504:] == b"\0_weighted\0", "section, relocation or symbol mismatch")
    need(digest(o[320:484]) == TEXT and digest(o) == pin, "unreviewed object")
    return o[320:484]


def inputs():
    raw = (SIX/"weighted-five.zip").read_bytes()
    record = (SIX/"six.json").read_bytes()
    need(digest(raw) == BUNDLE and digest(record) == RECEIPT, "six-target evidence")
    with ZipFile(BytesIO(raw)) as z:
        need(z.read("source.hepta") == (SIX/"weighted.hepta").read_bytes()
             and digest(z.read("source.hepta")) == SOURCE and digest(z.read("program.core.hepta")) == CORE,
             "HIA source or Core")
        obj = z.read("arm64-apple-ios16.o")
        mac = z.read("arm64-apple-macos13.o")
    need(subject(obj,"ios") == subject(mac,"macos")
         and obj[:184]+obj[208:] == mac[:184]+mac[208:], "unexpected Apple difference")
    rows = []
    for trial in json.loads(record)["five_target_emulation"]["matched_cases"]:
        x,g,b,c = trial["arguments"]
        need((x*g+b-c) % 2**64 == trial["result"], "retained integer check")
        rows.append((x,g,b,c))
    h, m = 1<<63, (1<<64)-1
    rows.extend(product((0,1,2,h-1,h,h+1,m-1,m),repeat=4))
    need(len(rows) == 4139 and len(set(rows)) == 4128, "wrong vector count")
    return obj, rows


def archive(obj, platform="ios"):
    need(platform in ("ios","ios-simulator"),"not iOS")
    subject(obj,platform)
    def member(name, data):
        payload = name.ljust(12,b"\0")+data
        header = f"{'#1/12':<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(payload):<10}"
        return header.encode()+b"\x60\n"+payload+b"\n"*(len(payload)%2)
    # BSD ranlib table. The symbol indexes the second member's header at file offset 112.
    index = struct.pack("<4I",8,0,112,10)+b"_weighted\0"+bytes(6)
    return b"!<arch>\n"+member(b"__.SYMDEF",index)+member(b"weighted.o",obj)


def check_archive(data,platform="ios"):
    need(data[:8] == b"!<arch>\n" and len(data) == 700, "archive size or magic")
    def member(at):
        h = data[at:at+60]
        need(h[:16].strip() == b"#1/12" and h[58:] == b"\x60\n", "BSD member header")
        end = at+60+int(h[48:58])
        return data[at+60:at+72].rstrip(b"\0"), data[at+72:end], end+end%2
    key, table, nxt = member(8)
    need(key == b"__.SYMDEF" and struct.unpack_from("<4I",table) == (8,0,nxt,10)
         and table[16:26] == b"_weighted\0", "invalid archive index")
    key, obj, end = member(nxt)
    need(key == b"weighted.o" and end == len(data), "archive member")
    subject(obj,platform)
    need(digest(data) == {"ios":ARCHIVE,"ios-simulator":SIM_ARCHIVE}[platform], "unreviewed archive")
    return obj


def commands(a, kind):
    magic, cpu, sub, filetype, count, size = struct.unpack_from("<6I",a)
    need((magic,cpu,sub,filetype) == (0xfeedfacf,0x100000c,0,kind), "Mach-O type")
    out, at = [],32
    for _ in range(count):
        cmd, n = struct.unpack_from("<2I",a,at)
        need(8 <= n <= len(a)-at, "command size")
        out.append((cmd,at))
        at += n
    need(at == 32+size and 0x1d not in dict(out), "load command extent or signature")
    return out


def target(a,kind,platform):
    cmds = commands(a,kind)
    tags = [struct.unpack_from("<3I",a,off+8) for cmd,off in cmds if cmd == 0x32]
    p, minimum, _ = TARGETS[platform]
    need(tags == [(p,minimum<<16,0)], "linked platform, minimum OS or SDK")
    return cmds


def check_caller(a):
    target(a,1,"ios")
    need(struct.unpack_from("<5I",a,312) == (0xa9bf7bfd,0x910003fd,0x94000000,0xa8c17bfd,0xd65f03c0)
         and struct.unpack_from("<II",a,336) == (8,0x2d000002)
         and digest(a) == CALLER, "caller or BRANCH26 relocation")


def inspect_link(a, obj):
    code = subject(obj,"ios")
    cmds = target(a,6,"ios")
    need([k for k,_ in cmds] == [0x19,0x19,0x80000034,0x80000033,2,11,44,13,27,50,38,41],
         "unexpected dependencies or commands")
    first, second = cmds[0][1],cmds[1][1]
    need(struct.unpack_from("<III",a,first+56) == (5,5,1)
         and struct.unpack_from("<III",a,second+56) == (1,1,0), "segment permissions")
    need(struct.unpack_from("<QQI",a,first+104) == (16384,196,16384), "text range")
    table,n,st,size = struct.unpack_from("<4I",a,dict(cmds)[2]+8)
    symbols = []
    for i in range(n):
        name,t,s,d,v = struct.unpack_from("<IBBHQ",a,table+16*i)
        symbols.append((a[st+name:st+size].split(b"\0",1)[0],t,s,d,v))
    need(symbols == [(b"_weighted",30,1,0,16416),(b"_hia_probe",15,1,0,16384)], "linked symbols")
    rx = a[16384:16384+196]
    need(struct.unpack_from("<5I",rx) == (0xa9bf7bfd,0x910003fd,0x94000006,0xa8c17bfd,0xd65f03c0)
         and rx[20:32] == bytes(12) and rx[32:] == code, "linked call, padding or HIA code")
    need(digest(a) == DYLIB,"unreviewed probe")
    return rx


def link(data, probe, simulator=None):
    obj = check_archive(data)
    check_caller(probe)
    driver = shutil.which(os.environ.get("HIA_LLD","lld"))
    need(driver, "set HIA_LLD to the LLD 20.1.8 driver")
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work/LIB).write_bytes(data)
        (work/"probe.o").write_bytes(probe)
        def run(*args):
            return subprocess.run(args,cwd=work,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},
                                  capture_output=True,timeout=20)
        need(run("ar","p",LIB,"weighted.o").stdout == obj, "independent member extraction")
        lld = (str(Path(driver).absolute()),"-flavor","darwin")
        need(run(*lld,"--version").stdout.startswith(b"LLD 20.1.8 "),"Darwin LLD version")
        def invoke(platform, *args):
            return run(*lld,"-arch","arm64","-dylib","-platform_version",platform,"16.0","0.0",
                       "-Z","-no_adhoc_codesign","-fatal_warnings","-undefined","error",*args)
        p = invoke("ios","-exported_symbol","_hia_probe","-why_load","probe.o",LIB,"-o","check.dylib")
        need(p.returncode == 0 and p.stderr == b""
             and p.stdout == b"_weighted forced load of libHIAWeighted.a(weighted.o)\n",
             "expected indexed extraction for _weighted")
        linked = (work/"check.dylib").read_bytes()
        inspect_link(linked,obj)
        # Keep mismatched links wholly in this temporary directory. Never call them.
        def control(platform):
            return invoke(platform,"-u","_weighted","-exported_symbol","_weighted",LIB,"-o","wrong.dylib")
        mac = control("macos")
        need(mac.returncode and b"has platform iOS" in mac.stderr, "macOS control")
        sim = control("ios-simulator")
        need(sim.returncode == 0, "expected observed LLD 20.1.8 simulator behavior")
        mismatch = (work/"wrong.dylib").read_bytes()
        target(mismatch,6,"ios-simulator")
        need(digest(mismatch) == SIM_LINK and mismatch[560:724] == subject(obj,"ios"),
             "unexpected simulator probe")
        if simulator is not None:
            sim_obj = check_archive(simulator,"ios-simulator")
            need(subject(sim_obj,"ios-simulator") == subject(obj,"ios"), "different simulator body")
            (work/LIB).write_bytes(simulator)
            (work/"wrong.dylib").unlink()
            clean = control("ios-simulator")
            need(clean.returncode == 0 and (work/"wrong.dylib").read_bytes() == mismatch,
                 "same simulator link did not reproduce from the correct input")
        try:
            target(mismatch,6,"ios")
        except ValueError:
            return linked
        raise ValueError("mixed platform output accepted")


def emulate(a, obj, rows):
    import unicorn as u
    from unicorn import arm64_const as ar
    rx = inspect_link(a,obj)
    need(u.__version__ == "2.1.4","requires Unicorn 2.1.4")
    vm = u.Uc(u.UC_ARCH_ARM64,u.UC_MODE_ARM)
    vm.ctl_set_page_size(16384)
    need(vm.ctl_get_page_size() == 16384,"incorrect simulated page size")
    start, top, stop = 0x104000,0x204000,0x300000
    vm.mem_map(start,16384,u.UC_PROT_READ|u.UC_PROT_EXEC)
    vm.mem_write(start,rx)
    vm.mem_map(top-16384,16384,u.UC_PROT_READ|u.UC_PROT_WRITE)
    x = [getattr(ar,"UC_ARM64_REG_X%d"%i) for i in range(31)]
    preserve = x[18:30]+[getattr(ar,"UC_ARM64_REG_D%d"%i) for i in range(8,16)]
    saved = {reg:0x7777000000000000+i for i,reg in enumerate(preserve)}
    saved.update({ar.UC_ARM64_REG_SP:top,x[30]:stop})
    for reg,v in saved.items():
        vm.reg_write(reg,v)
    expected = [0,4,8,*range(32,196,4),12,16]
    trace, accesses, stack_offsets = [],[],[]
    def step(v,pc,n,d):
        trace.append(pc-start)
        stack_offsets.append(v.reg_read(ar.UC_ARM64_REG_SP)-top)
    vm.hook_add(u.UC_HOOK_CODE,step)
    vm.hook_add(u.UC_HOOK_MEM_READ|u.UC_HOOK_MEM_WRITE,
                lambda v,k,addr,n,w,d: accesses.append((addr-top,n)))
    def call(args):
        for reg,v in zip(x[:4],args,strict=True):
            vm.reg_write(reg,v)
        trace.clear()
        accesses.clear()
        stack_offsets.clear()
        vm.emu_start(start,stop,count=47)
        need(trace == expected and vm.reg_read(ar.UC_ARM64_REG_PC)==stop
             and all(vm.reg_read(reg)==v for reg,v in saved.items()),"Apple ABI control flow")
        need(set(stack_offsets) == {0,-16,-32,-96} and len(accesses) == 22
             and min(offset for offset,_ in accesses) == -88
             and all(-96 <= off and off+n <= 0 for off,n in accesses), "stack bounds")
        return vm.reg_read(x[0])
    packed = sha256()
    for args in rows:
        a0,g,b,c = args
        value = call(args)
        need(value == (a0*g+b-c) % (1<<64), "weighted disagreement")
        packed.update(struct.pack("<5Q",*args,value))
    controls = [call((7,6,9,2)),call((7,6,2,9))]
    need(packed.hexdigest() == ROWS and controls == [49,35]
         and bytes(vm.mem_read(start,len(rx))) == rx, "row digest, order or code")
    return dict(matched=len(rows),distinct=len(set(rows)),packed_sha256=ROWS,controls=controls,
                instructions_per_call=len(expected),stack_bytes=96,deepest_access=-88,page_bytes=16384,
                x18_preserved=True,unicorn=u.__version__)


def review(sim_obj=None):
    need(all(digest((HERE/name).read_bytes()) == pin for name,pin in SOURCE_PINS.items()),
         "different caller source or header")
    obj, rows = inputs()
    data = archive(obj)
    checks = {t:caller.syntax(t) for t in
              (caller.DEVICE,caller.SIM,"arm64-apple-macos13","arm64-apple-ios15.0.0")}
    need(checks[caller.DEVICE] and sum(checks.values()) == 1,"device-only header contract")
    probe,version = caller.emit()
    sim = archive(sim_obj,"ios-simulator") if sim_obj is not None else None
    linked = link(data,probe,sim)
    extra = None if sim is None else dict(object_sha256=digest(sim_obj),platform="ios-simulator",
                                         platform_id=7,archive_sha256=digest(sim),
                                         link_equals_mixed_input_control=True)
    result = dict(schema="hia.weighted.ios-link.v1",source_sha256=SOURCE,core_sha256=CORE,
                  bundle_sha256=BUNDLE, object_sha256=digest(obj), text_sha256=TEXT,
                  platform_id=2,minimum_ios="16.0",sdk_version_field=0,
                  archive_sha256=digest(data),archive_bytes=len(data),archive_member_offset=112,
                  syntax_accepted=checks,caller_source_sha256=SOURCE_PINS, llvm=version,
                  caller_object_sha256=digest(probe), lld="20.1.8", indexed_member_loaded=True,
                  unsigned_link_sha256=digest(linked), unsigned_link_bytes=len(linked),
                  probe_entry=16384,weighted_entry=16416,emulation=emulate(linked,obj,rows),
                  lld_macos_refused=True,lld_simulator_accepted_device_member=True,
                  mixed_link_refused_by_review=True, simulator_control_link_sha256=SIM_LINK,
                  separate_simulator_input=extra, swift_typechecked_here=False,
                  apple_sdk=False,device_execution=False,simulator_execution=False,signing=False)
    return result,data,sim


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,help="new device archive path")
    p.add_argument("--simulator-object",type=Path,help="optional reviewed HIA simulator object")
    p.add_argument("--simulator-output",type=Path,help="new simulator archive path")
    args = p.parse_args()
    need(not args.simulator_output or args.simulator_object, "simulator input required")
    sim_input = args.simulator_object.read_bytes() if args.simulator_object else None
    result,device,simulator = review(sim_input)
    for dest,payload in ((args.output,device),(args.simulator_output,simulator)):
        if dest:
            with dest.open("xb") as f:
                f.write(payload)
    print(json.dumps(result,indent=2,sort_keys=True))
