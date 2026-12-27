"""Fixed weighted HIA Android object, offline shared link and mapped AAPCS64 replay."""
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
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import elftools
from elftools.elf.elffile import ELFFile
import unicorn as uc
from unicorn import arm64_const as ar

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent / "six-targets"
if not INPUT.is_dir():
    INPUT = HERE.parent / "release-evidence" / "six-targets"
SOURCE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
SIX = "5d38fa7b78fbbb9869ac4035d3773f6045b96738b8c583f8b3ba492aa45c09a4"
BUNDLE = "a5423c36b8d09df8de6a25e51a07ee9a677fdb1f85f55b3e505a0358ceccf7d7"
OBJECT = "c0b48688bec2fa435e8d6a72fa866b1ca105914b5f6f47cd4682625873ea39ab"
TEXT = "81cd876eaebff8f713b0365efd0da3b36b4f9c3a9fd564325511a2800737c11e"
SHARED = "dc32bc81c34c3c805b306685ca7fff09045be793ab0108603832934b53c23150"
ROWS = "e36f3402a6b7b2c3f5d2f34176f5fcbc427285edfd4180883fb50e8e76ab5ac5"
TARGET = "aarch64-linux-android"
LIB = "libhia_weighted.so"
LINK = ("-flavor", "gnu", "-m", "aarch64elf", "-shared", "--no-undefined",
        "-z", "max-page-size=16384", "-z", "common-page-size=16384", "-z", "noexecstack",
        "-z", "now", "-z", "relro", "--hash-style=both", "-soname", LIB,
        "-o", LIB, "weighted.o")
BASE, STACK, STOP = 0x100000, 0x200000, 0x400000
MASK = (1 << 64) - 1


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def subject():
    receipt = (INPUT / "six.json").read_bytes()
    bundle = (INPUT / "weighted-five.zip").read_bytes()
    require(digest(receipt) == SIX and digest(bundle) == BUNDLE, "unexpected retained input")
    six = json.loads(receipt)
    with ZipFile(BytesIO(bundle)) as archive:
        require(archive.read("source.hepta") == (INPUT / "weighted.hepta").read_bytes()
                and digest(archive.read("source.hepta")) == six["source_sha256"] == SOURCE
                and digest(archive.read("program.core.hepta")) == six["core_sha256"] == CORE,
                "source or Core mismatch")
        obj = archive.read(TARGET + ".o")
    require(six["targets"][TARGET]["backend"] == "android-arm64-scalar-object-hosted"
            and digest(obj) == six["targets"][TARGET]["sha256"] == OBJECT,
            "wrong Android producer or object")
    original = ELFFile(BytesIO(obj)).get_section_by_name(".text").data()
    require(digest(original) == six["shared_arm64"]["sha256"] == TEXT, "wrong A64 body")
    vectors = []
    for row in six["five_target_emulation"]["matched_cases"]:
        x, g, b, c = row["arguments"]
        require((x*g+b-c) & MASK == row["result"], "retained oracle mismatch")
        vectors.append((x,g,b,c))
    require(len(vectors) == 43, "wrong retained sample")
    values = (0,1,2,2**63-1,2**63,2**63+1,MASK-1,MASK)
    vectors.extend(product(values, repeat=4))
    return obj, original, vectors


def inspect(raw):
    require(type(raw) is bytes and len(raw) == 2000, "unexpected ELF length")
    elf = ELFFile(BytesIO(raw))
    require((elf.elfclass, elf.little_endian, elf["e_type"], elf["e_machine"], elf["e_entry"])
            == (64, True, "ET_DYN", "EM_AARCH64", 0), "expected AArch64 shared library")
    loads = list(elf.iter_segments(type="PT_LOAD"))
    require([s["p_flags"] for s in loads] == [4,5,6] and
            [s["p_flags"] for s in elf.iter_segments(type="PT_GNU_STACK")] == [6],
            "unexpected segment permissions")
    for s in loads:
        require(s["p_align"] == 16384 and (s["p_vaddr"] - s["p_offset"]) % 16384 == 0
                and 0 < s["p_filesz"] <= s["p_memsz"]
                and s["p_offset"] + s["p_filesz"] <= len(raw), "page or load extent mismatch")
    relro, = elf.iter_segments(type="PT_GNU_RELRO")
    require(all(relro[k] == loads[2][k] for k in ("p_vaddr","p_offset","p_filesz","p_memsz")),
            "RELRO does not cover all writable data")
    code = elf.get_section_by_name(".text")
    require(code["sh_addr"] == loads[1]["p_vaddr"] and code.data() == loads[1].data()
            and len(code.data()) == 164 and digest(code.data()) == TEXT, "linked code mismatch")
    dynamic = elf.get_section_by_name(".dynamic")
    require([t.soname for t in dynamic.iter_tags("DT_SONAME")] == [LIB], "SONAME changed")
    allowed = {"DT_SONAME","DT_FLAGS","DT_FLAGS_1","DT_SYMTAB","DT_SYMENT","DT_STRTAB",
               "DT_STRSZ","DT_GNU_HASH","DT_HASH","DT_NULL"}
    require(sorted(t.entry.d_tag for t in dynamic.iter_tags()) == sorted(allowed)
            and not any(s["sh_type"] in ("SHT_REL","SHT_RELA") for s in elf.iter_sections()),
            "unexpected dependency, initialization or relocation")
    symbols = elf.get_section_by_name(".dynsym")
    require(symbols.num_symbols() == 2 and symbols.get_symbol(1).name == "weighted",
            "expected one named export")
    for name in (".hash",".gnu.hash"):
        table = elf.get_section_by_name(name)
        symbol = table.get_symbol("weighted")
        require(table.get_number_of_symbols() == 2 and symbol is not None
                and symbol["st_value"] == code["sh_addr"] and symbol["st_size"] == 164
                and symbol["st_info"]["bind"] == "STB_GLOBAL"
                and symbol["st_info"]["type"] == "STT_FUNC", "hash lookup mismatch")
    require(digest(raw) == SHARED, "unexpected shared ELF bytes")
    return elf


def link(obj):
    require(type(obj) is bytes and digest(obj) == OBJECT, "only reviewed A64 ELF accepted")
    path = shutil.which(os.environ.get("HIA_LLD", "lld"))
    require(path, "set HIA_LLD to lld or rust-lld")
    linker = str(Path(path).absolute())
    with TemporaryDirectory() as temp:
        work = Path(temp)
        env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
        version = subprocess.check_output([linker, "-flavor", "gnu", "--version"],
                                          cwd=work, env=env, timeout=15)
        require(version.startswith(b"LLD 20.1.8 "), "reviewed LLD 20.1.8 required")
        (work / "weighted.o").write_bytes(obj)
        subprocess.run([linker, *LINK], cwd=work, env=env, check=True, timeout=15)
        raw = (work / LIB).read_bytes()
    inspect(raw)
    return raw


def mapped_entry(vm, dynamic):
    """Resolve symbol 1 directly from mapped PT_DYNAMIC, without section offsets."""
    values = bytes(vm.mem_read(BASE + dynamic["p_vaddr"], dynamic["p_filesz"]))
    entries = list(struct.iter_unpack("<qQ", values))
    tags = dict(entries)
    require(len(entries) == len(tags) == 10 and entries[-1] == (0,0)
            and tags[11] == 24 and tags[30] & 8, "mapped dynamic table")
    strings = bytes(vm.mem_read(BASE + tags[5], tags[10]))
    name, info, visibility, section, rva, size = struct.unpack(
        "<IBBHQQ", vm.mem_read(BASE + tags[6] + tags[11], tags[11]))
    require(info == 18 and visibility == 0 and section != 0 and size == 164
            and strings[name:].split(b"\0",1)[0] == b"weighted", "mapped symbol binding")
    return rva


def replay(raw, rows, page):
    elf = inspect(raw)
    vm = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
    vm.ctl_set_page_size(page)
    require(vm.ctl_get_page_size() == page, "wrong emulator page size")
    pages = []
    for load in elf.iter_segments(type="PT_LOAD"):
        va, off = load["p_vaddr"], load["p_offset"]
        start, first = va & -page, off & -page
        length = (va + load["p_memsz"] - start + page-1) & -page
        access = {4:uc.UC_PROT_READ, 5:uc.UC_PROT_READ | uc.UC_PROT_EXEC,
                  6:uc.UC_PROT_READ | uc.UC_PROT_WRITE}[load["p_flags"]]
        vm.mem_map(BASE+start, length, access)
        vm.mem_write(BASE+start, raw[first:off+load["p_filesz"]])
        pages.append((start,length))
    # The only RW load equals PT_GNU_RELRO and there are no relocation writes.
    vm.mem_protect(BASE + pages[2][0], pages[2][1], uc.UC_PROT_READ)
    protections = sorted(vm.mem_regions())
    require(protections == [(BASE+s, BASE+s+n-1, flags)
                            for (s,n), flags in zip(pages,(1,5,1),strict=True)],
            "unexpected page protection after applying RELRO")
    dynamic, = elf.iter_segments(type="PT_DYNAMIC")
    entry = mapped_entry(vm, dynamic)
    require(entry == elf.get_section_by_name(".text")["sh_addr"] and
            digest(vm.mem_read(BASE+entry,164)) == TEXT, "mapped entry or bytes differ")
    top = STACK + page
    vm.mem_map(STACK, page, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    regs = [getattr(ar, f"UC_ARM64_REG_X{i}") for i in range(31)]
    saved = regs[18:30] + [getattr(ar, f"UC_ARM64_REG_D{i}") for i in range(8,16)]
    initial = {r: 0x1234567800000000 + i for i,r in enumerate(saved)}
    initial.update({ar.UC_ARM64_REG_SP:top, regs[30]:STOP})
    for reg, value in initial.items():
        vm.reg_write(reg,value)
    trace, accesses = [], []
    vm.hook_add(uc.UC_HOOK_CODE, lambda v,a,n,d: trace.append(a))
    vm.hook_add(uc.UC_HOOK_MEM_READ | uc.UC_HOOK_MEM_WRITE,
                lambda v,t,a,n,x,d: accesses.append((t, a-top, n)))
    path = list(range(BASE+entry,BASE+entry+164,4))
    expected_accesses = None
    packed = bytearray()
    for args in rows:
        for reg, value in zip(regs[:4], args, strict=True):
            vm.reg_write(reg, value)
        trace.clear()
        accesses.clear()
        vm.emu_start(BASE+entry, STOP, count=42)
        require(trace == path and vm.reg_read(ar.UC_ARM64_REG_PC) == STOP, "control flow differs")
        require(all(vm.reg_read(r) == value for r,value in initial.items()), "register clobber")
        if expected_accesses is None:
            require(len(accesses) == 18 and all(-80 <= delta and delta+n <= 0 for _,delta,n in accesses),
                    "unexpected memory access")
            expected_accesses = list(accesses)
        require(accesses == expected_accesses, "memory trace differs")
        x,g,b,c = args
        actual = vm.reg_read(regs[0])
        require(actual == (x*g+b-c) % (1 << 64), "wrong AAPCS64 result")
        packed.extend(struct.pack("<5Q", *args, actual))
    require(len(rows) == 4139 and digest(packed) == ROWS, "different packed rows")
    require(digest(vm.mem_read(BASE+entry,164)) == TEXT, "mapped code changed")
    return {"protected_loads":["R","RX","R"], "page_bytes":page, "mapped_pages":sum(n//page for _,n in pages), "entry_rva":entry,
            "instructions_per_call":len(path), "stack_accesses_per_call":len(expected_accesses),
            "preserved":["SP","LR","X18-X29","D8-D15"], "matched":len(rows),
            "packed_sha256":digest(packed)}


def run(output=None):
    require(uc.__version__ == "2.1.4" and elftools.__version__ == "0.32", "use pinned packages")
    obj, original, rows = subject()
    raw = link(obj)
    require(raw == link(obj) and original == inspect(raw).get_section_by_name(".text").data(),
            "link or text not reproducible")
    runs = [replay(raw, rows, page) for page in (4096,16384)]
    if output:
        require(output.name == LIB, "new libhia_weighted.so path required")
        with output.open("xb") as f:
            f.write(raw)
    return {"schema":"hia.weighted.android-arm64-offline.v1", "source_sha256":SOURCE,
            "core_sha256":CORE, "target":TARGET, "object_sha256":OBJECT, "text_sha256":TEXT,
            "text_bytes":len(original), "shared_bytes":len(raw), "shared_sha256":digest(raw),
            "linker":"LLD 20.1.8", "link_arguments":LINK, "export":"weighted", "abi":"AAPCS64",
            "unicorn":uc.__version__, "pyelftools":elftools.__version__, "vector_count":len(rows),
            "distinct_inputs":len(set(rows)), "runs":runs, "matched_total":sum(r["matched"] for r in runs),
            "ndk_used":False, "bionic_loader_checked":False, "jni":False,
            "native_execution":False, "android_app_delivery":False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emit", type=Path, help="optional new libhia_weighted.so")
    print(json.dumps(run(parser.parse_args().emit), indent=2, sort_keys=True))
