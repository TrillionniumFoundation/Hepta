"""Produce the reviewed arm64 weighted AAR. --run adds a real Linux JVM control."""
import argparse
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from elftools.elf.elffile import ELFFile
import unicorn as uc
from unicorn import arm64_const as ar

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent / "six-targets"
if not INPUT.is_dir():
    INPUT = HERE.parent / "release-evidence" / "six-targets"
HEPTA = "3f622aba742181d329ff87e59e1868bad097c658"
SOURCE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
BUNDLE = "a5423c36b8d09df8de6a25e51a07ee9a677fdb1f85f55b3e505a0358ceccf7d7"
SIX = "5d38fa7b78fbbb9869ac4035d3773f6045b96738b8c583f8b3ba492aa45c09a4"
ARM_OBJ = "c0b48688bec2fa435e8d6a72fa866b1ca105914b5f6f47cd4682625873ea39ab"
ARM_TEXT = "81cd876eaebff8f713b0365efd0da3b36b4f9c3a9fd564325511a2800737c11e"
X86_OBJ = "33633e17df5689d8999dfd7551f2305e5c3c0a7bf2cd234d9b962a4e68d3d4ed"
ROWS = "e36f3402a6b7b2c3f5d2f34176f5fcbc427285edfd4180883fb50e8e76ab5ac5"
CLASS = "org/hepta/weighted/NativeWeighted.class"
JNI = "Java_org_hepta_weighted_NativeWeighted_weighted"
LIB = "libhia_weighted_jni.so"
SO = "jni/arm64-v8a/" + LIB
MASK = (1 << 64) - 1
ENV = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"}
# STP FP, LR. Establish FP. Move X2..X5 to X0..X3. BL weighted. Restore FP, LR. RET.
ARM = struct.pack("<9I", 0xa9bf7bfd,0x910003fd,0xaa0203e0,0xaa0303e1,0xaa0403e2,
                  0xaa0503e3,0x94000000,0xa8c17bfd,0xd65f03c0)
# Push RBP. Save RSP in RBP. Move RDX, RCX, R8, R9 to RDI, RSI, RDX, RCX.
# CALL weighted via PLT32. Pop RBP. RET.
X86 = bytes.fromhex("55 4889e5 4889d7 4889ce 4c89c2 4c89c9 e800000000 5d c3")


def digest(data):
    return sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def clean(root):
    def git(*args):
        return subprocess.check_output(["git","--no-optional-locks","--no-replace-objects",
                                        "-C",root,*args],timeout=15,text=True).strip()
    require(git("rev-parse","HEAD") == HEPTA and not git("status","--porcelain"),
            "clean pinned Hepta checkout required")


def inputs():
    raw, six = [(INPUT / name).read_bytes() for name in ("weighted-five.zip","six.json")]
    require(digest(raw) == BUNDLE and digest(six) == SIX, "different six-target inputs")
    with ZipFile(BytesIO(raw)) as z:
        require(z.read("source.hepta") == (INPUT/"weighted.hepta").read_bytes()
                and digest(z.read("source.hepta")) == SOURCE and
                digest(z.read("program.core.hepta")) == CORE, "source or Core mismatch")
        arm = z.read("aarch64-linux-android.o")
        host = z.read("x86_64-unknown-linux-gnu.o")
    require(digest(arm) == ARM_OBJ and digest(host) == X86_OBJ, "object identity mismatch")
    rows = []
    for case in json.loads(six)["five_target_emulation"]["matched_cases"]:
        x, gain, bias, charge = case["arguments"]
        require((x*gain+bias-charge) & MASK == case["result"], "retained integer reference")
        rows.append((x,gain,bias,charge))
    edges = (0,1,2,2**63-1,2**63,2**63+1,MASK-1,MASK)
    rows.extend(product(edges, repeat=4))
    require(len(rows) == 4139, "wrong case count")
    return arm, host, rows


def command(work, *args, data=b""):
    return subprocess.run(args, cwd=work, check=True, input=data, stdout=subprocess.PIPE,
                          env=ENV, timeout=30).stdout


def adapters(affine):
    outputs = []
    for writer, code, offset, typ, addend in (
            (affine.arm_elf, ARM, 24, 283, 0), (affine.x86_elf, X86, 17, 4, -4)):
        outputs.append(writer(code, [{"name":JNI, "global":True, "offset":0, "size":len(code)}],
                              [{"symbol":"weighted", "offset":offset, "type":typ, "addend":addend}]))
    return outputs


def link(work, affine, arm, host):
    require(digest(arm) == ARM_OBJ and digest(host) == X86_OBJ, "only fixed objects")
    tool = shutil.which(os.environ.get("HIA_LLD","lld"))
    require(tool, "set HIA_LLD to the local lld or rust-lld driver")
    linker = str(Path(tool).absolute())
    require(command(work,linker,"-flavor","gnu","--version").startswith(b"LLD 20.1.8 "),
            "reviewed LLD required")
    mobile_jni, host_jni = adapters(affine)
    for name, payload in (("arm.o",arm),("linux.o",host),
                          ("arm-jni.o",mobile_jni),("linux-jni.o",host_jni)):
        (work/name).write_bytes(payload)
    (work/"exports.map").write_text("{ global: "+JNI+"; local: *; };\n",encoding="ascii")
    common = ("-shared","--no-undefined","-z","noexecstack","-z","relro","-z","now",
              "--version-script=exports.map","-soname",LIB)
    command(work,linker,"-flavor","gnu","-m","aarch64elf",*common,
            "-z","max-page-size=16384","-z","common-page-size=16384",
            "--hash-style=both","-o","mobile.so","arm-jni.o","arm.o")
    command(work,"ld","--build-id=none",*common,"-o",LIB,"linux-jni.o","linux.o","-lc")
    return (work/"mobile.so").read_bytes(), (work/LIB).read_bytes()


def java_api(work, affine):
    javac = ("java","--module","jdk.compiler/com.sun.tools.javac.Main","-source","8","-target","8",
             "-Xlint:-options","-proc:none","-g:none")
    command(work,*javac,"-h","headers","-d","classes",HERE/"NativeWeighted.java")
    header = (work/"headers/org_hepta_weighted_NativeWeighted.h").read_text(encoding="ascii")
    expected = "JNIEXPORT jlong JNICALL "+JNI+" (JNIEnv *, jclass, jlong, jlong, jlong, jlong);"
    require(expected in " ".join(header.split()) and "Signature: (JJJJ)J" in header,
            "javac header or JNI signature mismatch")
    payload = (work/"classes"/CLASS).read_bytes()
    require(payload[:8] == bytes.fromhex("cafebabe00000034"), "Java 8 class required")
    jar = affine.archive({CLASS:payload})
    (work/"classes.jar").write_bytes(jar)
    command(work,*javac,"-cp","classes.jar","-d","host",HERE/"HostCheck.java")
    return jar


def package(affine, jar, mobile):
    return affine.archive({"AndroidManifest.xml":(HERE/"AndroidManifest.xml").read_bytes(),
                           "classes.jar":jar, SO:mobile,
                           "proguard.txt":b"-keep class org.hepta.weighted.NativeWeighted { *; }\n"})

AAR_PIN = "9d0e4dfdc05ee3205fbed3ae032d6c46e843d04721e70d8324f677374ca42da0"
ARM_LIB = "91d491eb3bc6b19bac26f2e355e03204a90da3842d4267f5e67c574b3db7a3a9"
X86_LIB = "0b4c5e5b6ae4544c76c939787a5625e1c9cf52c993431320a217d3fecc360da7"
JAR = "77225b35067c2ca688259590117acf27176f0eaff73015d7a0acb56fe3403462"
HOST = "85984c9a69ccc2ab75da31cbc93f6a303aefece280b20a61c058e88c34d2c8a3"


def inspect_mobile(raw):
    elf = ELFFile(BytesIO(raw))
    require((elf["e_machine"], elf["e_type"], elf.elfclass, elf.little_endian)
            == ("EM_AARCH64","ET_DYN",64,True), "wrong architecture")
    loads = list(elf.iter_segments(type="PT_LOAD"))
    require([s["p_flags"] for s in loads] == [4,5,6] and
            [s["p_flags"] for s in elf.iter_segments(type="PT_GNU_STACK")] == [6],
            "unexpected memory permissions")
    for load in loads:
        require(load["p_align"] == 16384 and
                (load["p_vaddr"]-load["p_offset"]) % 16384 == 0, "16 KiB page layout")
    relro, = elf.iter_segments(type="PT_GNU_RELRO")
    require(all(relro[key] == loads[2][key] for key in ("p_vaddr","p_memsz")), "RELRO extent")
    dynamic = elf.get_section_by_name(".dynamic")
    require([t.soname for t in dynamic.iter_tags("DT_SONAME")] == [LIB]
            and not any(t.entry.d_tag in ("DT_NEEDED","DT_RELA","DT_JMPREL","DT_INIT",
                "DT_INIT_ARRAY","DT_TEXTREL") for t in dynamic.iter_tags()), "unexpected runtime ABI")
    symbols = list(elf.get_section_by_name(".dynsym").iter_symbols())[1:]
    require(len(symbols) == 1 and symbols[0].name == JNI, "JNI name or export count")
    entry = symbols[0]
    require(entry["st_info"]["type"] == "STT_FUNC" and entry["st_info"]["bind"] == "STB_GLOBAL"
            and entry["st_other"]["visibility"] == "STV_DEFAULT" and entry["st_size"] == len(ARM)
            and entry["st_value"] == loads[1]["p_vaddr"]
            and entry["st_shndx"] == elf.get_section_index(".text"), "JNI entry binding")
    code = loads[1].data()
    # BL at offset 24 reaches the aligned HIA body at offset 48. The twelve
    # padding bytes after the JNI return are outside both function extents.
    require(code == elf.get_section_by_name(".text").data()
            and code[:48] == ARM[:24]+struct.pack("<I",0x94000006)+ARM[28:]+bytes(12),
            "unexpected JNI register moves, call or padding")
    require(len(code[48:]) == 164 and digest(code[48:]) == ARM_TEXT, "different HIA body")
    require(digest(raw) == ARM_LIB, "different shared image")
    return elf, entry["st_value"]


def packaged(archive):
    require(digest(archive) == AAR_PIN, "AAR identity mismatch")
    with ZipFile(BytesIO(archive)) as z:
        require(sorted(z.namelist()) == ["AndroidManifest.xml","classes.jar",SO,"proguard.txt"]
                and digest(z.read("classes.jar")) == JAR, "AAR inventory")
        raw = z.read(SO)
    inspect_mobile(raw)
    return raw


def check_rows(rows, outputs):
    packed = bytearray()
    for args, result in zip(rows, outputs, strict=True):
        x, gain, bias, charge = args
        require((x*gain+bias-charge) & MASK == result, "integer reference disagreement")
        packed.extend(struct.pack("<5Q", *args, result))
    require(len(rows) == 4139 and digest(packed) == ROWS, "vector digest mismatch")
    return {"calls": len(rows), "packed_sha256": digest(packed)}


def mapped(archive, rows, page):
    raw = packaged(archive)
    elf, rva = inspect_mobile(raw)
    vm = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
    vm.ctl_set_page_size(page)
    require(vm.ctl_get_page_size() == page, "page size mismatch")
    base, stack, stop = 0x100000, 0x200000, 0x400000
    for seg in elf.iter_segments(type="PT_LOAD"):
        va, off = seg["p_vaddr"], seg["p_offset"]
        start, file_start = va & -page, off & -page
        length = (va+seg["p_memsz"]-start+page-1) & -page
        vm.mem_map(base+start, length, {4:1,5:5,6:3}[seg["p_flags"]])
        vm.mem_write(base+start, raw[file_start:off+seg["p_filesz"]])
        if seg["p_flags"] == 6:
            vm.mem_protect(base+start, length, uc.UC_PROT_READ)
    require([flags for _,_,flags in sorted(vm.mem_regions())] == [1,5,1], "page permissions")
    entry, top = base+rva, stack+page
    code = elf.get_section_by_name(".text").data()
    require(vm.mem_read(entry,len(code)) == code, "mapped code differs")
    vm.mem_map(stack,page,uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    x = [getattr(ar,f"UC_ARM64_REG_X{i}") for i in range(31)]
    preserve = x[18:30]+[getattr(ar,f"UC_ARM64_REG_D{i}") for i in range(8,16)]
    initial = {reg:0x9999000000000000+i for i,reg in enumerate(preserve)}
    initial.update({ar.UC_ARM64_REG_SP:top, x[30]:stop})
    for reg,value in initial.items():
        vm.reg_write(reg,value)
    trace, memory = [], []
    vm.hook_add(uc.UC_HOOK_CODE, lambda v,a,n,d: trace.append(a-entry))
    vm.hook_add(uc.UC_HOOK_MEM_READ | uc.UC_HOOK_MEM_WRITE,
                lambda v,t,a,n,w,d: memory.append((a-top,n)))
    expected = [*range(0,28,4),*range(48,212,4),28,32]

    def call(regs):
        for reg, value in zip(x[:6],regs,strict=True):
            vm.reg_write(reg,value)
        trace.clear()
        memory.clear()
        vm.emu_start(entry,stop,count=51)
        require(trace == expected and vm.reg_read(ar.UC_ARM64_REG_PC) == stop, "incorrect JNI trace")
        require(all(vm.reg_read(r) == v for r,v in initial.items()), "caller state changed")
        require(len(memory) == 22 and all(-96 <= off and off+n <= 0 for off,n in memory),
                "unexpected stack or handle access")
        return vm.reg_read(x[0])

    # Non-null, unmapped stand-ins. Java static native arguments start in X2.
    handles = (0x1111222233334444,0x5555666677778888)
    result = check_rows(rows,(call((*handles,*args)) for args in rows))
    normal = call((*handles,7,6,9,2))
    shifted = call((7,6,9,2,0,0))
    swapped = call((*handles,7,6,2,9))
    require((normal,shifted,swapped) == (49,18,35), "JNI offset controls")
    require(vm.mem_read(entry,len(code)) == code, "mapped code changed")
    return dict(result,page_bytes=page, instructions_per_call=len(expected),
                controls={"normal":normal,"omitted_handles":shifted,"last_two_swapped":swapped})


def java_control(work, rows):
    # No caller-supplied binaries. Check the full host class, JAR and Linux
    # library in the private build directory immediately before starting Java.
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    pins = {LIB:X86_LIB, "host/HostCheck.class":HOST, "classes.jar":JAR}
    require(all(digest((work/k).read_bytes()) == v for k,v in pins.items()), "JVM input changed")
    data = b"".join(struct.pack(">4Q",*args) for args in rows)
    output = command(work,"java","-Xcheck:jni","-Djava.library.path=.","-cp","classes.jar:host",
                     "HostCheck",data=data)
    require(len(output) == len(rows)*8, "JVM result count")
    results = check_rows(rows,(n for n, in struct.iter_unpack(">Q",output)))
    require(all(digest((work/k).read_bytes()) == v for k,v in pins.items()), "JVM input changed")
    return dict(results,platform="linux-x86_64",extra_smoke_calls=4)


def build(root, output=None, execute=False):
    require(sys.flags.isolated and sys.dont_write_bytecode and uc.__version__ == "2.1.4",
            "use Python -I -B and Unicorn 2.1.4")
    clean(root)
    sys.path.insert(0,str(root))
    from experiments.hia_android_affine import aar as affine
    from hepta.artifact_publication import publish_verified
    arm, host, rows = inputs()
    if output:
        output = output.absolute()
        require(output.suffix == ".aar" and not output.exists() and not output.is_symlink(),
                "new AAR output required")
    with TemporaryDirectory(dir=output.parent if output else None) as temp:
        work = Path(temp).resolve()
        mobile, linux = link(work,affine,arm,host)
        require(digest(linux) == X86_LIB, "unexpected Linux linkage")
        jar = java_api(work, affine)
        archive = package(affine,jar,mobile)
        raw = packaged(archive)
        require(inspect_mobile(raw)[0].get_section_by_name(".text").data()[48:] ==
                ELFFile(BytesIO(arm)).get_section_by_name(".text").data(), "object text changed")
        jvm = java_control(work,rows) if execute else None
        runs = [mapped(archive,rows,p) for p in (4096,16384)]
        clean(root)
        if output:
            stage = work/"checked.aar"
            stage.write_bytes(archive)
            publish_verified(stage,output,archive)
    return {"schema":"hia.weighted-jni-aar.v1","hepta":HEPTA,"source_sha256":SOURCE,
            "core_sha256":CORE,"aar_sha256":digest(archive),"aar_bytes":len(archive),
            "jar_sha256":digest(jar),"android_library_sha256":digest(raw),
            "android_library_bytes":len(raw),"android_object_sha256":ARM_OBJ,
            "linux_object_sha256":X86_OBJ,"linux_library_sha256":digest(linux),
            "jni_export":JNI,"descriptor":"(JJJJ)J","mobile_bridge_bytes":36,
            "padding_bytes":12,"hia_body_sha256":ARM_TEXT,"hia_body_bytes":164,
            "distinct_inputs":len(set(rows)), "jvm":jvm,"arm64_emulation":runs,
            "android_execution":False,"android_loader_checked":False,"apk_built":False,
            "device_delivery":False,"lan_tested":False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hepta",type=Path)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--run",action="store_true",help="also execute the fixed Linux JVM control")
    args = parser.parse_args()
    print(json.dumps(build(args.hepta.resolve(),args.output,args.run),sort_keys=True,indent=2))
