"""Check the pinned Java bytecode through dynamic JNI symbol resolution and AAPCS64."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from class_contract import CLASS, require, parse, evaluate

AAR = "9d0e4dfdc05ee3205fbed3ae032d6c46e843d04721e70d8324f677374ca42da0"
JAR = "77225b35067c2ca688259590117acf27176f0eaff73015d7a0acb56fe3403462"
BYTECODE = "3e885f90e6f364cf7afdd0e900499ccd6a29d9b1c65afc1070e6cd1d207c3232"
LIB = "91d491eb3bc6b19bac26f2e355e03204a90da3842d4267f5e67c574b3db7a3a9"
BODY = "81cd876eaebff8f713b0365efd0da3b36b4f9c3a9fd564325511a2800737c11e"
SOURCE = "18cb14b9d0eac56ee69406623295f5d25a2bde70e941b5016813fa31889f06ea"
MASK = (1 << 64)-1


def digest(data):
    return sha256(data).hexdigest()


def unpack(raw):
    require(len(raw) == 3766 and digest(raw) == AAR, "AAR identity")
    with ZipFile(BytesIO(raw)) as z:
        jar = z.read("classes.jar")
        require(digest(jar) == JAR, "jar identity")
        with ZipFile(BytesIO(jar)) as j:
            require(j.namelist() == [CLASS+".class"], "class inventory")
            code = j.read(CLASS+".class")
        require(digest(code) == BYTECODE, "class identity")
        java = parse(code)
        lib = "lib" + java["load_library"] + ".so"
        member = "jni/arm64-v8a/" + lib
        require(sorted(z.namelist()) == ["AndroidManifest.xml","classes.jar",member,"proguard.txt"],
                "arm64 library or inventory")
        keep = "-keep class "+java["owner"].replace("/",".")+" { *; }\n"
        require(z.read("proguard.txt") == keep.encode(), "class preservation rule")
        manifest = ElementTree.fromstring(z.read("AndroidManifest.xml"))
        attr = "{http://schemas.android.com/apk/res/android}minSdkVersion"
        require(manifest.get("package") == java["owner"].rsplit("/",1)[0].replace("/",".")
                and manifest.find("uses-sdk").get(attr) == "23", "package or minSdk")
        so = z.read(member)
    require(digest(so) == LIB, "native library identity")
    return java, lib, so


def resolve(so, java, library):
    """Use PT_DYNAMIC and virtual addresses. No section table or nm output needed."""
    require(so[:7] == b"\x7fELF\2\1\1" and struct.unpack_from("<HH",so,16) == (3,183)
            and struct.unpack_from("<Q",so,32) == (64,)
            and struct.unpack_from("<HH",so,54) == (56,7), "AArch64 ET_DYN")
    ph = [struct.unpack_from("<II6Q",so,64+i*56) for i in range(7)]
    require([(p[0],p[1]) for p in ph] ==
            [(6,4),(1,4),(1,5),(1,6),(2,6),(0x6474e552,4),(0x6474e551,6)], "segment permissions")
    loads = ph[1:4]
    ends = {}
    for _,_,file,va,_,size,mem,align in loads:
        require(align == 16384 and 0 < size <= mem and file+size <= len(so)
                and (file-va)%align == 0, "load congruence")
        for page in (4096,16384):
            require(va & -page >= ends.get(page,0), "overlapping load pages")
            ends[page] = (va+mem+page-1)&-page
    require(ph[3][2:7] == ph[5][2:7], "incomplete RELRO")

    def read(va, n, flags=4):
        matches = [p for p in loads if p[1] == flags and p[3] <= va <= p[3]+p[5]-n]
        require(len(matches) == 1, "invalid dynamic address")
        at = va - matches[0][3] + matches[0][2]
        return so[at:at+n]

    def get(va, fmt):
        size = struct.calcsize("<"+fmt)
        return struct.unpack("<"+fmt,read(va,size))

    _,_,off,va,_,size,_,_ = ph[4]
    dynamic = read(va,size,6)
    require(dynamic == so[off:off+size] and size == 160, "dynamic location")
    tags = list(struct.iter_unpack("<QQ",dynamic))
    d = dict(tags)
    require(tags[-1] == (0,0) and len(d) == len(tags)
            and set(d) == {14,30,0x6ffffffb,6,11,5,10,0x6ffffef5,4,0}
            and (d[30],d[0x6ffffffb],d[11]) == (8,1,24), "dynamic tags")
    strings = read(d[5],d[10])
    def string(at):
        require(0 < at < len(strings) and 0 in strings[at:], "missing name")
        return strings[at:strings.index(0,at)].decode("ascii")
    require(string(d[14]) == library, "SONAME")

    # The one declaration has no overload or escapable characters.
    name = "Java_"+java["owner"].replace("/","_")+"_"+java["method"]
    g, s = 5381, 0
    for byte in name.encode("ascii"):
        g = (33*g+byte)&0xffffffff
        s = (s<<4)+byte
        high = s & 0xf0000000
        s = (s ^ (high>>24)) & ~high
    # Independently resolve this tiny library's sole global using each hash style.
    buckets, symbols, b0, b1, c0, c1 = get(d[4],"6I")
    require((buckets,symbols,c0,c1) == (2,2,0,0), "SysV table")
    sysv = (b0,b1)[s%buckets]
    require(sysv == 1 and (b0,b1)[1-s%buckets] == 0, "SysV bucket")
    nb, sym0, bloom_n, shift, bloom, bucket, chain = get(d[0x6ffffef5],"4IQ2I")
    require((nb,sym0,bloom_n,shift) == (1,1,1,26), "GNU table")
    require(bloom == ((1<<(g%64)) | (1<<((g>>shift)%64))), "GNU bloom")
    require(bucket == sysv == sym0 and chain == (g|1), "GNU bucket or chain")
    idx, typ, visibility, section, entry, n = get(d[6]+sysv*d[11],"IBBHQQ")
    require(string(idx) == name and (typ,visibility,section,n) == (18,0,5,36),
            "JNI name, binding, visibility or size")
    require((entry,loads[1][5]) == (loads[1][3],212), "JNI entry offset")
    code = read(entry,212,5)
    words = struct.unpack_from("<9I",code)
    require(words[:2] == (0xa9bf7bfd,0x910003fd) and words[7:] == (0xa8c17bfd,0xd65f03c0),
            "frame or return")
    sources = [(word>>16)&31 for word in words[2:6]]
    require(sources == [2,3,4,5] and all(words[2+i] == 0xaa0003e0 | (src<<16) | i
                                      for i,src in enumerate(sources)), "jlong argument moves")
    require(words[6] == 0x94000006 and code[36:48] == bytes(12)
            and digest(code[48:]) == BODY, "BL, padding or weighted body")
    return dict(soname=library, export=name, sysv_index=sysv, gnu_index=bucket,
                entry=entry, jlong_sources=sources, text_offset=loads[1][2])


def signed(x):
    return ((x+(1<<63)) & MASK)-(1<<63)


def emulate(so, java, binding):
    """Run only the exact class-derived test tuples on the pinned ARM instructions."""
    require(digest(so) == LIB and resolve(so,java,binding["soname"]) == binding, "emulation input")
    import unicorn as u
    from unicorn import arm64_const as ar
    require(u.__version__ == "2.1.4", "Unicorn 2.1.4 required")
    vm = u.Uc(u.UC_ARCH_ARM64,u.UC_MODE_ARM)
    base, entry, stack, stop = 0x100000, binding["entry"], 0x200000, 0x300000
    vm.mem_map(base+(entry&-4096),4096,u.UC_PROT_READ|u.UC_PROT_EXEC)
    at = binding["text_offset"]
    vm.mem_write(base+entry,so[at:at+212])
    vm.mem_map(stack-4096,4096,u.UC_PROT_READ|u.UC_PROT_WRITE)
    preserve = {getattr(ar, f"UC_ARM64_REG_X{i}"): 0xaab00000+i for i in range(18,30)}
    preserve.update({ar.UC_ARM64_REG_SP:stack,ar.UC_ARM64_REG_LR:stop})
    pc = []
    vm.hook_add(u.UC_HOOK_CODE,lambda _,addr,n,data: pc.append(addr-base-entry))
    values = []
    for args, expected in java["cases"]:
        for r,v in preserve.items():
            vm.reg_write(r,v)
        for i,v in enumerate((0x44440000,0x55550000,*args)):
            vm.reg_write(getattr(ar,f"UC_ARM64_REG_X{i}"),v&MASK)
        pc.clear()
        vm.emu_start(base+entry,stop,count=51)
        require(pc == [*range(0,28,4),*range(48,212,4),28,32]
                and vm.reg_read(ar.UC_ARM64_REG_PC) == stop
                and all(vm.reg_read(r) == v for r,v in preserve.items()), "unexpected AAPCS64 path")
        got = signed(vm.reg_read(ar.UC_ARM64_REG_X0))
        x,g,b,c = args
        require(got == expected == signed(x*g+b-c), "Java long mismatch")
        values.append(got)
    require(evaluate(java,values) == ("returned",49), "smoke result")
    for i in range(4):
        wrong = values[:]
        wrong[i] ^= 1
        require(evaluate(java,wrong) == ("AssertionError",i), "missing error branch")
    return dict(unicorn=u.__version__, signed_results=values, modeled_smoke_return=49,
                modeled_single_wrong_result_rejections=4, instructions_per_call=50)


def review(path, run):
    require(digest((HERE.parent/"weighted-jni"/"NativeWeighted.java").read_bytes()) == SOURCE,
            "Java source pin")
    with path.open("rb") as f:
        raw = f.read(3767)
    java, name, so = unpack(raw)
    binding = resolve(so,java,name)
    return dict(schema="hia.weighted.class-to-jni.v1", aar_sha256=AAR,
                jar_sha256=JAR, java_source_sha256=SOURCE, class_sha256=BYTECODE, class_major=52,
                class_contract=java, elf_sha256=LIB, body_sha256=BODY, elf_contract=binding,
                min_sdk=23, abi="arm64-v8a", load_alignment_bytes=16384,
                modeled_calls=emulate(so,java,binding) if run else None,
                android_runtime=False, dex_tested=False, apk_tested=False,
                bionic_loader=False, device_tested=False, network_test=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("aar",type=Path)
    p.add_argument("--emulate",action="store_true")
    a = p.parse_args()
    print(json.dumps(review(a.aar,a.emulate),indent=2,sort_keys=True))
