"""Rebuild the fixed HIA emitter. Inspect every accepted object before testing it."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
X86, ARM, ANDROID, MAC, IOS = TARGETS = (
    "x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu", "aarch64-linux-android",
    "arm64-apple-macos13", "arm64-apple-ios16.0")
TAGS = dict(zip(TARGETS, ("x86_64g", "linux64", "android", "macos13", "ios16.0")))
SEED = "21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc"
EMITTER = "0d97e2299e13085f6684f19263312b5c740cf6fc4b30416847a75f90c145a4a6"
ORDINARY = "dad17aa3aa2c06b28ca89d37a70436404fbf0306754be66f9ff571c2e8e2aed7"
PINS = {
    "native.hepta": "847ba6b7db7f5e7376e8ed9db1b2a67bccbdfe11a55aae792d64016688f4750b",
    "scan.hepta": "00226eacc72933da08b0562669e3b70e6ee5fa152f9d5cb659b9fc8bc801a4b4",
    "oracle.S": "4586031754ecd696582a8adec6c810d3910b360bb50c64274eaa7e3b4d981839",
    "start.S": "955b17c003746a007a444a341abe022de2e1f9bb7a8d2aeec9705f7db3a1728f",
    "test.c": "08d95d2997f3b517601c9600003c52629066cf930d7dbe123257ce556dcd4dde",
    "variants.S": "c1ac23029d7a19bf7b55374483b3365a2e7337bb60047130a42b556b6df784d8",
}
ASSEMBLY = {
    X86: "f490cd81aa5bfa482bd1d7420de7c63978eb42735fe278f1ef656d8a67e33849",
    ARM: "fffcd59336addd68bd81a7ccc8b6f68254ce37cefefd8416a4987dccc454d23c",
}
RUNNERS = {
    X86: "e522edbc4d71a4d809edb29b6369bebe179c9dd4f6e14f87b7c0689397c91bfb",
    ARM: "d4131c1fd4fa5c30e1e4b03b64193d86224171c7cafc8c683bd41ad1e5524095",
    "ordinary_x86_64": "fa967447cd0528d4cc848083b665973b1df2515dbe5c5f04677aa93d3930e9c7",
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(b):
    return sha256(b).hexdigest()


def native(path, data, expected=0):
    r = subprocess.run([path], input=data, capture_output=True, env={}, timeout=40)
    require(r.returncode == expected and bool(r.stdout) == (expected == 0) and not r.stderr,
            (path.name, expected, r.returncode, len(r.stdout)))
    return r.stdout


def tag(t):
    return (TAGS[t] + "\n").encode()


def variant(template, k):
    raw = template.replace(b"723401728380766730", str(k * 0x0101010101010101).encode())
    return raw.replace(b"newline:u8 = const 10", b"newline:u8 = const " + str(k).encode())


def negatives(emitter, base):
    req = tag(ARM) + base
    cases = [b"", base, req[1:], req[:8], req + b" ", req[:-1], req + bytes(4097),
             b"ios17.0\n" + base, req.replace(b"program.v9", b"program.v8"),
             req.replace(b"readbuf", b"mutbuf"), req.replace(b"both", b"othr"),
             req.replace(b"compare.ne", b"compare.eq"), req.replace(b"int.add.wrap", b"int.sub.wrap"),
             req.replace(b"const 65536", b"const 65535"), req.replace(b"ret(answer)", b"ret(total)"),
             req.replace(b"const 8\n", b"const 16\n"),
             req.replace(b"723401728380766730", b"18446744073709551616"),
             req.replace(b"723401728380766730", b"723401728380766731"),
             req.replace(b"723401728380766730", b"0723401728380766730"),
             req.replace(b"newline:u8 = const 10", b"newline:u8 = const 010"),
             req.replace(b"newline:u8 = const 10", b"newline:u8 = const 256")]
    cases.extend(tag(t) + base.replace(b"buffer.load.u64.le", b"buffer.load.u64.be") for t in TARGETS)
    require(len(cases) == len(set(cases)) and req not in cases, "negative corpus")
    for raw in cases:
        native(emitter, raw, 2)
    return len(cases)


def sections(data, kind, machine):
    require(data[:7] == b"\x7fELF\x02\x01\x01" and struct.unpack_from("<HH", data, 16)
            == (kind, machine), "ELF identity")
    table, = struct.unpack_from("<Q", data, 40)
    size, count, names = struct.unpack_from("<HHH", data, 58)
    require(size == 64 and 1 < count <= 32 and table + count*size == len(data), "section inventory")
    rows = [struct.unpack_from("<IIQQQQIIQQ", data, table + 64*i) for i in range(count)]
    def label(row):
        return data[rows[names][4]+row[0]:].split(b"\0", 1)[0]
    require(all(row[1] not in (4, 9) for row in rows), "unexpected relocation section")
    index, = [i for i, row in enumerate(rows) if label(row) == b".text"]
    row = rows[index]
    require(row[1:3] == (1, 6) and row[4]+row[5] <= table, "text interval")
    if kind == 3:
        dyn, = [r for r in rows if r[1] == 11]
        require(dyn[5] == 48 and dyn[9] == 24, "single ELF export")
        key, typ, vis, n, va, length = struct.unpack_from("<IBBHQQ", data, dyn[4]+24)
        require((typ, vis, n, va, length) == (18, 0, index, row[3], row[5])
                and data[rows[dyn[6]][4]+key:].startswith(b"both\0"), "Android export")
    return data[row[4]:row[4]+row[5]]


def check_object(data, target, expected):
    from hepta.hia_arm64_object_format import _elf, bind_standalone_arm64_scalar_object
    from hepta.hia_machine_aarch64_elf import write_elf_object
    from hepta.hia_machine_aarch64_macho import write_macho_object
    from hepta.hia_safe_core_elf import _ELF
    if target == X86:
        elf = _ELF(data, 1)
        sec = elf.section(".text", 1)
        require((sec["offset"], sec["size"], sec["flags"]) == (64, 236, 6), "x86 text")
        require(elf.symbols(".symtab")[-1] == dict(name="both", info=18, other=0, shndx=1,
                                                     value=0, size=236), "SysV entry")
        require(digest(data[:64]+data[300:]) ==
                "1e8eeff494af5599eabe6bd8844c4c59762d43dc50b37e5b2a9c928eadfe045c", "x86 envelope")
        text = sec["data"]
    else:
        text = (_elf(data, "both")[0] if target == ARM
                else bind_standalone_arm64_scalar_object(data, "both", target).text)
        symbol = [{"name": "both", "offset": 0, "size": len(text), "global": True}]
        if target in (MAC, IOS):
            other = write_macho_object(text, symbol, [], platform="ios" if target == IOS else "macos")
        else:
            other = write_elf_object(text, symbol, [])
        require(other == data, "ARM object layout")
    require(text == expected, "instruction bytes")
    return text


def apple_text(data, t):
    def fields(fmt, pos):
        return struct.unpack_from("<" + fmt, data, pos)
    require(fields("IIII", 0) == (0xfeedfacf, 0x0100000c, 0, 6), "ARM64 dylib")
    commands = {}
    pos = 32
    for _ in range(fields("I", 16)[0]):
        kind, length = fields("II", pos)
        if kind == 0x19 and data[pos+8:pos+15] == b"__TEXT\0":
            require(fields("I", pos+64) == (1,) and data[pos+72:pos+79] == b"__text\0", "Mach-O text")
            address, size, offset = fields("QQI", pos+104)
        commands[kind] = pos
        pos += length
    platform = (2, 16 << 16) if t == IOS else (1, 13 << 16)
    require(fields("II", commands[0x32]+8) == platform and 0x1d not in commands, "platform")
    symbols, count, strings, _ = fields("IIII", commands[2]+8)
    require(count == 1, "Mach-O symbols")
    name, kind, sec, desc, va = fields("IBBHQ", symbols)
    require((kind, sec, desc, va) == (15, 1, 0, address)
            and data[strings+name:].startswith(b"_both\0"), "Mach-O export")
    return data[offset:offset+size]


def check(args, work):
    from hepta.hia_agent_assembly import assemble_program
    from model import prove
    llvm = args.llvm_bin.resolve()
    qemu = args.qemu.resolve()
    seed = args.seed.resolve()
    require(digest(seed.read_bytes()) == SEED, "hia-all identity")
    env = {"PATH": f"{llvm}:/usr/bin:/bin", "LC_ALL": "C", "TMPDIR": str(work),
           "LD_LIBRARY_PATH": os.environ.get("LD_LIBRARY_PATH", "")}

    def run(*cmd):
        return subprocess.run(cmd, check=True, cwd=work, env=env, stdout=subprocess.PIPE,
                              timeout=60).stdout

    for name, pin in PINS.items():
        raw = (HERE / name).read_bytes()
        require(digest(raw) == pin, name)
        (work / name).write_bytes(raw)
    for name in ("clang", "ld.lld", "ld64.lld"):
        require(b"20.1.8" in run(llvm / name, "--version"), "LLVM 20.1.8")
    program = (work / "native.hepta").read_bytes()
    base = (work / "scan.hepta").read_bytes()
    executable = native(seed, program)
    require(digest(executable) == EMITTER, "emitter identity")
    emitter = work / "native"
    emitter.write_bytes(executable)
    emitter.chmod(0o500)
    refusals = negatives(emitter, base)
    normal = native(seed, b"HBE1" + struct.pack("<I", 65535) + b"exports(both)\n" + base)
    require(digest(normal) == ORDINARY, "ordinary x86 reference")
    (work / "normal.o").write_bytes(normal)

    clang, ld = llvm / "clang", llvm / "ld.lld"
    refs, leaves = {}, {X86: [], ARM: []}
    for t, machine in ((X86, 62), (ARM, 183)):
        run(clang, "--target="+t, "-c", "oracle.S", "-o", "ref.o")
        ref = sections((work / "ref.o").read_bytes(), 1, machine)
        require(digest(ref) == ASSEMBLY[t], "reference text")
        refs[t] = ref

    def link(t, text):
        source = TAGS[t]+".o"
        if t == ANDROID:
            run(ld, "-shared", "-Bsymbolic-functions", "-z", "defs", "-z", "noexecstack", "-z",
                "now", "--build-id=none", "-o", "android.so", source)
            image = (work / "android.so").read_bytes()
            linked = sections(image, 3, 183)
        else:
            platform, version = ("ios", "16.0") if t == IOS else ("macos", "13.0")
            out = TAGS[t]+".dylib"
            run(llvm / "ld64.lld", "-dylib", "-arch", "arm64", "-platform_version", platform,
                version, version, "-no_adhoc_codesign", "-install_name", "@rpath/libscan.dylib",
                "-o", out, source)
            image = (work / out).read_bytes()
            linked = apple_text(image, t)
        require(linked == text, "cross-link changed HIA bytes")
        return digest(image)

    rows, samples = [], {}
    for k in range(256):
        raw = variant(base, k)
        checked = assemble_program(raw)
        common = {}
        for t in TARGETS:
            arch, width = (X86, 236) if t == X86 else (ARM, 188)
            obj = native(emitter, tag(t)+raw)
            text = check_object(obj, t, refs[arch][width*k:width*(k+1)])
            if t in leaves:
                leaves[t].append(text)
            else:
                require(text == leaves[ARM][k], "different ARM code")
            common[t] = obj
            image = None
            if t in (ANDROID, MAC, IOS):
                (work / (TAGS[t]+".o")).write_bytes(obj)
                image = link(t, text)
            rows.append([k, t, digest(raw), checked.sha256, digest(obj), digest(text), image])
            if k == 10:
                if t in leaves:
                    (work / (TAGS[t]+".o")).write_bytes(obj)
                samples[t] = dict(object_sha256=digest(obj), object_bytes=len(obj), text_bytes=len(text),
                                  text_sha256=digest(text), sdk_free_link_sha256=image)
        require(common[ARM] == common[ANDROID], "generic ARM ELF differs")
    require(len({r[2] for r in rows}) == len({r[3] for r in rows}) == 256, "distinct programs")
    ledger = digest(json.dumps(rows, separators=(",", ":")).encode())
    require(ledger == "074ac8cf85262404be6377ab31978b3332c5a0f41577a4da6d217569993112fe",
            "source, object or link ledger changed")
    proof = prove(leaves[ARM])
    for t, width in ((X86, 236), (ARM, 188)):
        batch = b"".join(leaves[t])
        require(batch == refs[t], "variant table")
        (work / "leaves.bin").write_bytes(batch)
        run(clang, "--target="+t, "-c", "-std=c11", "-O2", "-fno-vectorize", "-fno-slp-vectorize",
            "-ffreestanding", "-fno-stack-protector", "-fno-builtin", "-fno-ident",
            "-Wall", "-Wextra", "-Werror", "test.c", "-o", "test.o")
        run(clang, "--target="+t, "-c", "start.S", "-o", "start.o")
        run(clang, "--target="+t, "-DWIDTH="+str(width), "-c", "variants.S", "-o", "variants.o")
        pairs = [(t, TAGS[t]+".o")]
        if t == X86:
            pairs.append(("ordinary_x86_64", "normal.o"))
        for key, obj in pairs:
            run(ld, "-static", "--build-id=none", "-z", "noexecstack", "-e", "_start", "-o",
                "replay", "start.o", "test.o", "variants.o", obj)
            binary = (work / "replay").read_bytes()
            require(digest(binary) == RUNNERS[key] and binary.count(batch) == 1, "untrusted test image")
            cmd = ["./replay"] if t == X86 else [qemu, "./replay"]
            require(not run(*cmd), "unexpected test output")
    return dict(seed=SEED, emitter=EMITTER, inputs=PINS, positive_sources=256, rejected=refusals,
                objects=len(rows), sdk_free_links=sum(bool(r[-1]) for r in rows), sdk=False,
                device_execution=False, source_lf=samples, ordinary_lf_x86_64_sha256=ORDINARY,
                concatenated_leaf_sha256=ASSEMBLY, ledger=ledger,
                model=proof, linux_runners=RUNNERS, calls_per_runner=dict(
                    single_leaf=5+6*19*2, all_variants=256*(5+6*(65+1)+1)),
                qemu=run(qemu, "--version").decode().splitlines()[0])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, default=HERE.parents[1])
    for key in ("seed", "llvm-bin", "qemu"):
        parser.add_argument("--"+key, type=Path, required=True)
    args = parser.parse_args()
    sys.path[:0] = [str(HERE), str(args.hepta.resolve())]
    with TemporaryDirectory() as tmp:
        print(json.dumps(check(args, Path(tmp)), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
