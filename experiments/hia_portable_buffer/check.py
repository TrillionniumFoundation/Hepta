"""Differential checks on a closed corpus. The CLI accepts no test program paths."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import signal
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fixtures import corpus, negatives
from caller import caller, vm_cases
from bounds import prove
from oracle import assembly

X86, ARM, ANDROID, MAC, IOS = TARGETS = (
    "x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu", "aarch64-linux-android",
    "arm64-apple-macos13", "arm64-apple-ios16.0")
PINS = {
    "hia-buffer": "6aaaf091be2274308b8dea93ef5d8504ceb5fd6e809f88b8ebf764389be6e503",
    "frontend": "f9168f18f9f78a233fec648178f4a9d151c4ee6f8a5b52514c19ebab46597078",
    "buffer": "cf45fb70ec6286864d6ab8016eb1a8dbafe83345c3537184d48964ce2461f8fe",
}
RUNNERS = {
    X86: "5c6747c66feffe589de8935e0761dee7772280bca4a2cbb2fa7499257b8ef843",
    ARM: "618248cbd768223021a5a3786d685091667a1f31456860f39a6d7030390a047e",
}
LEDGER = "3a2a20a320b27b473cfee3e0eed22848cb0f816fc21424add89bc569f3f7c711"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return sha256(data).hexdigest()


def elf(image, machine, symbols=None):
    kind = 1 if symbols is None else 3
    require(image[:7] == b"\x7fELF\x02\x01\x01"
            and struct.unpack_from("<HH", image, 16) == (kind, machine), "ELF architecture")
    table, = struct.unpack_from("<Q", image, 40)
    stride, count, names = struct.unpack_from("<HHH", image, 58)
    require(stride == 64 and table+64*count == len(image), "ELF section inventory")
    rows = [struct.unpack_from("<IIQQQQIIQQ", image, table+64*i) for i in range(count)]
    require(all(r[1] not in (4, 9) or r[5] == 0 for r in rows), "unexpected relocation")
    i, = [j for j, row in enumerate(rows) if image[rows[names][4]+row[0]:].startswith(b".text\0")]
    sec = rows[i]
    require(sec[1:3] == (1, 6), "ELF text flags")
    data = image[sec[4]:sec[4]+sec[5]]
    if symbols is not None:
        dyn, = [r for r in rows if r[1] == 11]
        require(dyn[9] == 24 and dyn[5] == 24 * (1+len(symbols)), "Android export inventory")
        seen = set()
        for j in range(len(symbols)):
            key, kind, vis, idx, address, length = struct.unpack_from("<IBBHQQ", image, dyn[4]+24*(j+1))
            name = image[rows[dyn[6]][4]+key:].split(b"\0", 1)[0].decode()
            offset = address - sec[3]
            require((kind, vis, idx) == (18, 0, i) and offset >= 0 and length == len(symbols[name])
                    and data[offset:offset+length] == symbols[name], "Android linked function")
            seen.add(name)
        require(set(symbols) == seen, "Android symbols")
    return data


def apple(image, t, symbols):
    def fields(fmt, pos):
        return struct.unpack_from("<" + fmt, image, pos)
    require(fields("IIII", 0) == (0xfeedfacf, 0x0100000c, 0, 6), "Apple dylib")
    pos, commands = 32, {}
    for _ in range(fields("I", 16)[0]):
        kind, length = fields("II", pos)
        if kind == 0x19 and image[pos+8:pos+15] == b"__TEXT\0":
            require(image[pos+72:pos+79] == b"__text\0", "Apple text")
            address, size, offset = fields("QQI", pos+104)
        commands[kind] = pos
        pos += length
    platform = (2, 16 << 16) if t == IOS else (1, 13 << 16)
    require(fields("II", commands[0x32]+8) == platform and 0x1d not in commands, "platform")
    table, count, names, _ = fields("IIII", commands[2]+8)
    require(count == len(symbols), "Apple symbols")
    seen = set()
    for i in range(count):
        key, kind, sec, desc, va = fields("IBBHQ", table+16*i)
        raw = image[names+key:].split(b"\0", 1)[0]
        name = raw[1:].decode()
        pc = offset + va - address
        body = symbols[name]
        require(raw.startswith(b"_") and (kind, sec, desc) == (15, 1, 0)
                and offset <= pc and pc+len(body) <= offset+size
                and image[pc:pc+len(body)] == body, "Apple linked function")
        seen.add(name)
    require(set(symbols) == seen, "Apple entry names")


def bind(obj, target, name):
    from hepta.hia_arm64_object_format import _elf, bind_standalone_arm64_scalar_object
    from hepta.hia_machine_aarch64_elf import write_elf_object
    from hepta.hia_machine_aarch64_macho import write_macho_object
    from hepta.hia_safe_core_elf import _ELF
    if target == X86:
        text = elf(obj, 62)
        item = _ELF(obj, 1)
        symbols = item.symbols(".symtab")
        require(len(symbols) == 4 and symbols[-1] ==
                dict(name=name, info=18, other=0, shndx=1, value=0, size=len(text)), "x64 export")
        require(item.section(".note.GNU-stack")["flags"] == 0, "x64 stack")
        return text
    text = (_elf(obj, name)[0] if target == ARM
            else bind_standalone_arm64_scalar_object(obj, name, target).text)
    symbol = [{"name": name, "offset": 0, "size": len(text), "global": True}]
    if target in (MAC, IOS):
        reference = write_macho_object(text, symbol, [], platform="ios" if target == IOS else "macos")
    else:
        reference = write_elf_object(text, symbol, [])
    require(obj == reference, "ARM envelope")
    return text


def check(a, work):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    env = {"PATH": f"{a.llvm_bin}:/usr/bin:/bin", "LC_ALL": "C", "TMPDIR": str(work),
           "LD_LIBRARY_PATH": os.environ.get("LD_LIBRARY_PATH", "")}
    for name, pin in PINS.items():
        require(sha((a.install/name).read_bytes()) == pin, name)
    tool = a.install / "hia-buffer"
    clang, ld = a.llvm_bin/"clang", a.llvm_bin/"ld.lld"

    def run(*cmd, raw=b"", reject=False):
        answer = subprocess.run(cmd, input=raw, cwd=work, capture_output=True, env=env, timeout=70)
        if reject:
            require(answer.returncode in (2, 3, 64) and not answer.stdout and not answer.stderr,
                    ("unexpected output on rejection", answer.returncode, answer.stderr[:100]))
            return answer.returncode
        require(answer.returncode == 0 and not answer.stderr,
                (str(cmd[0]), answer.returncode, answer.stderr[:160]))
        return answer.stdout

    advertised = json.loads(run(tool, "--describe"))
    require(tuple(advertised["targets"]) == TARGETS, "target inventory")
    probes = {}
    controls = {}
    all_cases = []
    symbols = {}
    arities, ledger, operations = {}, [], set()
    files = {t: [] for t in TARGETS}
    for serial, raw in enumerate(corpus(a.hepta)):
        program = assemble_program(raw)
        doc = program.as_dict()
        fn, = doc["functions"]
        name = fn["name"]
        require(name.isascii() and name.isidentifier() and name not in symbols, "fixture name")
        expanded = render_assembly(doc).encode()
        require(assemble_program(expanded).sha256 == program.sha256 and raw != expanded, "v1 spelling")
        reference = {}
        for t in (ARM, X86):
            cmd = ([clang, "--target="+t, "-x", "assembler", "-c", "-", "-o", "ref.o"]
                   if t == ARM else ["/usr/bin/as", "--64", "-o", "ref.o", "-"])
            run(*cmd, raw=assembly(fn, t == ARM))
            reference[t] = elf((work/"ref.o").read_bytes(), 183 if t == ARM else 62)
        objects = {}
        for index, t in enumerate(TARGETS):
            obj = run(tool, t, raw=raw)
            require(run(tool, t, raw=expanded) == obj, "spelling changed output")
            text = bind(obj, t, name)
            require(text == reference[X86 if t == X86 else ARM], "assembly disagreement "+name)
            objects[t] = sha(obj)
            path = f"p{index}_{serial}.o"
            (work/path).write_bytes(obj)
            files[t].append(path)
            ledger.append([name, t, sha(raw), sha(expanded), program.sha256, sha(obj), sha(text)])
        require(objects[ANDROID] == objects[ARM] and objects[MAC] != objects[IOS], "ARM profiles")
        symbols[name] = reference[ARM]
        arities[name] = len(fn["params"])-1
        data = vm_cases(program, name)
        all_cases += data
        ops = [op["op"] for b in fn["blocks"] for op in b["ops"]]
        operations.update(ops)
        probes[name] = dict(arity=len(fn["params"]), blocks=len(fn["blocks"]), ops=len(ops),
                            cases=len(data), x86_bytes=len(reference[X86]), arm_bytes=len(reference[ARM]))
        if not serial:
            sample = objects

    for label, other in negatives():
        controls[label] = [run(tool, t, raw=other, reject=True) for t in (X86, ARM)]
    controls["unknown_target"] = [run(tool, "auto", raw=next(corpus(a.hepta)), reject=True)]
    controls["no_target"] = [run(tool, raw=next(corpus(a.hepta)), reject=True)]
    controls["bad_header"] = [run(a.install/"buffer", raw=b"unknown\n{}", reject=True)]
    require(len(operations) == 25 and len(probes) == 12, "coverage changed")
    signature = sha(json.dumps([ledger, all_cases], separators=(",", ":")).encode())

    require(signature == LEDGER, "changed input, output or expected value")
    arithmetic = prove()
    links = {}
    for t in (ANDROID, MAC, IOS):
        if t == ANDROID:
            run(ld, "-shared", "-Bsymbolic-functions", "-z", "defs", "-z", "noexecstack", "-z",
                "now", "--build-id=none", "-o", "buffer.so", *files[t])
            image = (work/"buffer.so").read_bytes()
            elf(image, 183, symbols)
        else:
            platform, v = ("ios", "16.0") if t == IOS else ("macos", "13.0")
            run(a.llvm_bin/"ld64.lld", "-dylib", "-arch", "arm64", "-platform_version", platform,
                v, v, "-no_adhoc_codesign", "-install_name", "@rpath/libbuffer.dylib",
                "-o", "buffer.dylib", *files[t])
            image = (work/"buffer.dylib").read_bytes()
            apple(image, t, symbols)
        links[t] = dict(sha256=sha(image), checked_exports=len(symbols))

    source_c, calls = caller(arities, all_cases)
    (work / "test.c").write_text(source_c)
    (work / "start.S").write_bytes((HERE / "start.S").read_bytes())
    runners = {}
    for t in (X86, ARM):
        run(clang, "--target="+t, "-c", "-std=c11", "-O1", "-ffreestanding",
            "-fno-stack-protector", "-fno-builtin", "-fno-ident", "-Wall", "-Wextra",
            "-Werror", "test.c", "-o", "test.o")
        run(clang, "--target="+t, "-c", "start.S", "-o", "start.o")
        run(ld, "-static", "--build-id=none", "-z", "noexecstack", "-e", "_start", "-o",
            "replay", "start.o", "test.o", *files[t])
        digest = sha((work/"replay").read_bytes())
        require(digest == RUNNERS[t], "changed Linux test image")
        cmd = ["./replay"] if t == X86 else [a.qemu, "./replay"]
        require(not run(*cmd, "0"), "unexpected test output")
        # Only the pinned test image is run, each trap in a new Linux process.
        for i, row in enumerate(calls["traps"], 1):
            result = subprocess.run([*cmd, str(i)], input=b"", cwd=work,
                                    capture_output=True, env=env, timeout=10)
            require(result.returncode == -signal.SIGILL and not result.stdout,
                    (row, result.returncode, result.stderr[:100]))
        runners[t] = dict(sha256=digest, calls=calls["total"], normal_exit=0,
                          isolated_SIGILL=len(calls["traps"]),
                          execution="Linux native" if t == X86 else "QEMU user Linux")
    return dict(images=PINS, bounds=arithmetic, programs=probes, operations=sorted(operations),
                source_object_call_sha256=signature, fold_objects_sha256=sample,
                v1_and_v2_object_generation_count=2*len(ledger), rejected=controls,
                per_runner=calls, linux=runners, sdk_free_cross_links=links,
                sdk=False, device_run=False, qemu=run(a.qemu, "--version").decode().splitlines()[0])


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hepta", type=Path, default=HERE.parents[1])
    for name in ("install", "llvm-bin", "qemu"):
        p.add_argument("--"+name, type=Path, required=True)
    a = p.parse_args()
    for k, path in vars(a).items():
        setattr(a, k, path.resolve(strict=True))
    sys.path.insert(1, str(a.hepta))
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(check(a, Path(tmp)), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
