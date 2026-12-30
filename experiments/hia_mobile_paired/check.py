"""Check the fixed scan2 source through five explicit HIA targets. No device I/O."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
X64, ARM, ANDROID, MAC, IOS = TARGETS = (
    "x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu", "aarch64-linux-android",
    "arm64-apple-macos13", "arm64-apple-ios16.0")
SOURCE = "8b4f081ebccadfb0c77eb09d4aeab83b7cacc9ab59bf4f8f24bf9ba094d9ea73"
BUFFER = "00226eacc72933da08b0562669e3b70e6ee5fa152f9d5cb659b9fc8bc801a4b4"
BUNDLE = "7519440507ff8a4968fec7da693f26c9aedf5a65b298f757c64a5e41acffcbb5"
TOOLS = {
    "assembly": "c965416f8f2d5aaba08a43005183f4dee59b057f1fab07fdc00d24265bc97aee",
    "command": "2c8a62155e0b6ebf1a92ac7dc04b8ff128a31741de2dce1497374f27b28fe5ef",
    "elf": "856609eaee76c54f2e11013c2853db5398c25b3525ae1d5f90a3d8e0fcef71ec",
    "hia-assemble": "165ff55d801276405c635b0ebf4861f81aebe2c9ba6c46dbb4788e2b53599e76",
}
CALLER = {
    "fold.c": "928ad51c8025f7ead2744cdaed3e9abb21b03054917a5b09052aa6f0bad54236",
    "start.S": "607997a73cd78cf9be7a8298ffc9cbabb8eb0e9d454ec22392b3cdba314cacc1",
    "test.c": "ab3d5198bfa867e1bce8f6f826eb0086a8cc7a2ad34cb0182e774ca3fa22530f",
}
ARM_ELF = "d1518d3d0353a7d01e0b77cf9a2fc464013f7bbf99863f89bf828f5e100bb599"
OBJECTS = {ARM: ARM_ELF, ANDROID: ARM_ELF,
           X64: "d5bfbfdcaf45eed32648ebe70805ace54a6b1a87ca0b2b1149b0056e1027cccc",
           MAC: "757b761143a35e41cc76699807e043e33010b6bf96f5daff5a4e396a0bd079fd",
           IOS: "ab351f1ae58b79d5b81b387ba09e4c0792ab0464331f38373bf9659a43ae297c"}
APPLE_TEXT = "6d7babf1d476e0fd95755e01cde2902db47e67961a1fe8c3e2aec0148fc9e610"
FOREIGN = {MAC: APPLE_TEXT, IOS: APPLE_TEXT,
           ANDROID: "dc731f0202f9ec5be92f9d89504badb3c2880da9afe132b90632189ebc057829"}


# The allowed executable set is exactly the five re-assembled static test images.
APPLE_REPLAY = "509adf72d1d051dbc8800013b34c7bbfd9654e81d862272b3946f3ac93564e70"
RUNNERS = {MAC: APPLE_REPLAY, IOS: APPLE_REPLAY,
           X64: "4918a7a19362c440a317372e4da4d7df4d6b1a77395ac00573ff2fb5525d996f",
           ARM: "5c5981c05fdfbdac921fd0b6006872609ae724d6475a4d409f0b3d99e24ce484",
           ANDROID: "2e6b71076701f459413060e4356b6960a843c87f9b3ac93f96aba9acbf64df8d"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return sha256(data).hexdigest()


def read(path, expected):
    data = path.read_bytes()
    require(sha(data) == expected, f"changed file {path.name}")
    return data


def assemble(session, work, source, readbuf):
    from tools.hia_agent_native_transport import MCPStdio

    home = work / "private"
    (home / "bin").mkdir(parents=True)
    (home / "scratch").mkdir(mode=0o700)
    server = home / "server"
    server.write_bytes((session / "server").read_bytes())
    server.chmod(0o500)
    for name, pin in TOOLS.items():
        dest = home / "bin" / name
        dest.write_bytes(read(session / "bin" / name, pin))
        dest.chmod(0o500)
    (home / "bin").chmod(0o500)
    home.chmod(0o500)
    objects = {}
    claims = {}
    refused = {}
    try:
        with MCPStdio([str(server)], cwd=work, env={"PATH": ""}, timeout=55) as client:
            require(client.initialized["protocolVersion"] == "2025-03-26", "protocol")
            require([t["name"] for t in client.list_tools()] ==
                    ["hia_portable_describe", "hia_portable_assemble"], "unexpected tools")

            def call(name, args, error=False):
                reply = client.rpc("tools/call", {"name": name, "arguments": args})
                value = reply["structuredContent"]
                require(reply["isError"] is error and json.loads(reply["content"][0]["text"]) == value,
                        "inconsistent MCP reply")
                return value

            desc = call("hia_portable_describe", {})
            targets = [{"target": t} for t in TARGETS]
            require(desc["toolchain_sha256"] == BUNDLE and desc["example"]["targets"] == targets,
                    "discovery changed")
            raw = source.decode()
            result = call("hia_portable_assemble", {"source": raw, "targets": targets})
            require(result["source_sha256"] == SOURCE and result["toolchain_sha256"] == BUNDLE
                    and result["export"] == "scan2" and result["status"] == "assembled", "binding")
            require(result["deployability"] == "unknown" and all(result[k] is False for k in
                    ("executed", "linked", "execution_authorized", "device_verified", "proof_included")),
                    "unexpected MCP scope")
            for t, record in zip(TARGETS, result["objects"], strict=True):
                obj = bytes.fromhex(record["bytes_hex"])
                require(record["target"] == t and record["emitter_sha256"] == TOOLS[
                        "elf" if t == X64 else "command"], "target or emitter")
                require(sha(obj) == record["sha256"] == OBJECTS[t] and record["size"] == len(obj),
                        f"object {t}")
                objects[t] = obj
                claims[t] = (record["text_bytes"], record["text_sha256"])
            for case, other in {
                    "v9_readbuf_p1": readbuf.decode(),
                    "seventh_parameter": raw.replace("f:u32) ->", "f:u32,g:u32) ->"),
                    "65_operations": raw.replace("  ret(pair)", "  m:u32 = const 3\n"
                                                "  n:u32 = const 4\n  z:u32 = const 5\n  ret(pair)"),
                    "bitwise": raw.replace("int.add.wrap(low,high)", "bit.or(low,high)"),
            }.items():
                require(other != raw, "missing negative control")
                denial = call("hia_portable_assemble", {"source": other, "targets": targets}, True)
                require(denial == {"reason": "outside_portable_subset", "status": "rejected",
                                   "target": None}, "unexpected rejection")
                refused[case] = sha(other.encode())
        for t, obj in objects.items():
            direct = subprocess.run([home / "bin/hia-assemble", t], cwd=work, check=True,
                                    capture_output=True, input=source, timeout=45,
                                    env={"LC_ALL": "C", "TMPDIR": str(work)})
            require(not direct.stderr and direct.stdout == obj, "MCP/CLI object disagreement")
    finally:
        home.chmod(0o700)
        (home / "bin").chmod(0o700)
    return objects, claims, {"server_sha256": sha(server.read_bytes()), "toolchain_sha256": BUNDLE,
                             "outside_portable_subset": refused, "mcp_cli_equal": len(objects)}


def interpret(text, entry, count):
    """Bind this fixed 1465-byte fixture with a strict wrapper and the existing inner decoder."""
    import z3
    from experiments.hia_portable_x64_check.machine import MOVES, REGS, Region, body, low32, require
    require((len(text), entry, count) == (1465, 1352, 6), "exact six-argument leaf")
    outer, inner = Region(text, entry, len(text)), Region(text, 0, entry)
    regs = [z3.BitVec(name, 64) for name in REGS]
    slots = {}
    for i, move in enumerate(MOVES):
        outer.expect(move + " 89 c0 48 89 85")
        require(outer.slot() == -160 + 16 * i, "argument slot")
        slots[i * 16] = low32(regs[i])
    outer.expect("48 8d bd 60 ff ff ff 48 8d b5 c0 ff ff ff e8")
    rel = outer.disp()
    require(entry + outer.pc + rel == 0, "CALL to private function")
    result = body(inner, slots)
    outer.expect("48 8b 85 c0 ff ff ff 89 c0")
    outer.finish()
    return regs, low32(result), outer.frame + inner.frame + 24


def validate(source, objects, claims):
    import z3
    from experiments.hia_arm64_scalar_command.audit import bind, canonical
    from experiments.hia_portable_x64_check.rebuild import link_object
    from experiments.hia_portable_x64_check.verify import query, reference
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_arm64_object_validation import validate_arm64_scalar_object
    from hepta.hia_safe_core_leaf_elf import _bind_zero_import_scalar_artifact

    checked = assemble_program(source)
    doc = checked.as_dict()
    fn, = doc["functions"]
    require(len(fn["blocks"][0]["ops"]) == 62 and doc["exports"] == ["scan2"], "fixture")
    obj = objects[X64]
    bound = _bind_zero_import_scalar_artifact(obj, link_object(obj), "scan2",
                                             layout="experiment.mobile-paired.v1", internal_prefix=True)
    regs, machine, stack = interpret(bound["text"], bound["entry"], len(fn["params"]))
    expression = reference(fn, regs)
    native = query(regs, machine, expression)[0]
    require(native["counterexample"] == "unsat", "SysV result differs from Core")

    def digits(b):
        return [z3.ZeroExt(64 - (hi - lo + 1), z3.Extract(hi, lo, b))
                for hi, lo in ((2, 0), (5, 3), (7, 6))]

    def contribution(b):
        line = z3.If(b == 10, z3.BitVecVal(1, 64), 0)
        head = z3.If(b & 192 != 128, z3.BitVecVal(65536, 64), 0)
        return line + head

    x, y = z3.BitVecs("x y", 8)
    pair = z3.substitute(expression, *zip(regs, digits(x) + digits(y), strict=True))
    spec = (contribution(x) + contribution(y)) << 9
    theorem = query([x, y], pair, spec)[0]
    require(theorem["counterexample"] == "unsat", "classification differs")
    wrong = query([x, y], pair, z3.LShR(spec, 1), witness=[10, 128])[0]
    require(wrong["counterexample"] == "sat", "missing wrong-scale counterexample")
    require(z3.simplify(contribution(z3.BitVecVal(128, 8))).as_long() == 0, "odd padding")
    n, a, b, k, c, d = z3.Ints("n lf starts k add_lf add_starts")
    total = (a + b * 65536) + (c + d * 65536)
    solver = z3.Solver()
    solver.add(0 <= n, k >= 1, k <= 2, n + k <= 65535,
               0 <= a, a <= n, 0 <= b, b <= n, 0 <= c, c <= k, 0 <= d, d <= k)
    require(solver.check() == z3.sat, "empty fold invariant")
    solver.add(z3.Or(total < 0, total >= 2**32, total % 65536 != a+c, total / 65536 != b+d))
    require(solver.check() == z3.unsat, "carry across packed counters")

    bodies = {X64: bound["text"]}
    arm = {}
    for t in (ARM, ANDROID, MAC, IOS):
        bodies[t] = bind(objects[t], "scan2", t)
        if t == ARM:
            continue
        report = validate_arm64_scalar_object(canonical(doc), objects[t], target=t)
        require(report["ok"] and report["status"] == "smt_validated_not_executed"
                and report["object_binding"]["object_sha256"] == OBJECTS[t], f"ARM validation {t}")
        results = [o["result"] for o in report["obligations"]]
        require(results == ["sat"] + ["unsat"] * 4, "ARM obligations")
        arm[t] = results
    require(objects[ARM] == objects[ANDROID] and len(set(bodies.values())) == 2
            and all(bodies[t] == bodies[ARM] for t in TARGETS[1:]), "different ARM text")
    for t, text in bodies.items():
        require((len(text), sha(text)) == claims[t], f"incorrect MCP text range {t}")
    return bodies, {"core_sha256": checked.sha256, "z3": z3.get_version_string(),
                    "sysv_to_core": native, "sysv_stack_below_entry": stack,
                    "core_to_scaled_pair": theorem, "wrong_scale_control": wrong,
                    "odd_pad_contribution": 0, "packed_add_counterexample": "unsat",
                    "arm_validation_obligations": arm, "arm_linux_equals_android_object": True}


def foreign_code(data, target, leaf):
    """Read the two exports and executable interval from each SDK-free cross-link."""
    def fields(fmt, pos):
        return struct.unpack_from("<" + fmt, data, pos)

    def name(base, idx):
        return data[base+idx:].split(b"\0", 1)[0]

    exports = {}
    if target == ANDROID:
        require(data[:7] == b"\x7fELF\x02\x01\x01" and fields("HH", 16) == (3, 183), "Android")
        table, = fields("Q", 40)
        stride, count, names = fields("HHH", 58)
        sections = [fields("IIQQQQIIQQ", table+i*stride) for i in range(count)]
        names_off = sections[names][4]
        index, = [i for i, s in enumerate(sections) if name(names_off, s[0]) == b".text"]
        section = sections[index]
        require(section[1:3] == (1, 6) and all(s[1] not in (4, 9) for s in sections), "ELF text")
        address, offset, size = section[3:6]
        dyn, = [s for s in sections if s[1] == 11]
        require(dyn[9] == 24 and dyn[5] == 72, "ELF dynsym")
        for i in (1, 2):
            key, kind, vis, sec, va, _ = fields("IBBHQQ", dyn[4]+24*i)
            require((kind, vis, sec) == (18, 0, index), "ELF export")
            exports[name(sections[dyn[6]][4], key)] = va - address
    else:
        require(fields("IIII", 0) == (0xfeedfacf, 0x0100000c, 0, 6), "Apple ARM64 dylib")
        commands = {}
        pos = 32
        for _ in range(fields("I", 16)[0]):
            kind, length = fields("II", pos)
            if kind == 0x19 and name(pos, 8) == b"__TEXT":
                require(fields("I", pos+64) == (1,) and name(pos, 72) == b"__text", "Mach-O text")
                address, size, offset = fields("QQI", pos+104)
            commands[kind] = pos
            pos += length
        platform = (2, 16 << 16) if target == IOS else (1, 13 << 16)
        require(fields("II", commands[0x32]+8) == platform and 0x1d not in commands, "Apple platform")
        symbols, count, strings, _ = fields("IIII", commands[2]+8)
        require(count == 2, "Mach-O symbols")
        for i in range(count):
            key, kind, sec, _, va = fields("IBBHQ", symbols+16*i)
            sym = name(strings, key)
            require((kind, sec) == (15, 1) and sym.startswith(b"_"), "Mach-O export")
            exports[sym[1:]] = va - address
    text = data[offset:offset+size]
    require(exports == {b"hia_count": 0, b"scan2": 192} and text[192:] == leaf,
            "linked HIA bytes or entry point")
    calls = [(p, p + 4*((w & 0x1ffffff) - (w & 0x2000000))) for p in range(0, 192, 4)
             for w, in [struct.unpack_from("<I", text, p)] if w >> 26 == 37]
    require(calls == [(116, 192)] and sha(text) == FOREIGN[target], "linked code changed")
    return text


def exercise(work, llvm, qemu, objects, bodies):
    env = {"PATH": f"{llvm}:/usr/bin:/bin", "LC_ALL": "C", "TMPDIR": str(work),
           "LD_LIBRARY_PATH": os.environ.get("LD_LIBRARY_PATH", "")}

    def run(*command):
        return subprocess.run(command, cwd=work, env=env, timeout=60, check=True,
                              stdout=subprocess.PIPE).stdout

    for tool in ("clang", "ld.lld", "ld64.lld"):
        require(b"20.1.8" in run(llvm / tool, "--version"), "LLVM 20.1.8 required")
    for name, pin in CALLER.items():
        (work / name).write_bytes(read(HERE / name, pin))

    def cc(target, file, *flags):
        run(llvm / "clang", "--target="+target, "-c", *flags, file, "-o", file[:-2]+".o")

    options = ("-std=c11", "-O2", "-ffreestanding", "-fno-stack-protector", "-fno-builtin",
               "-fno-ident", "-Wall", "-Wextra", "-Werror")
    ld = llvm / "ld.lld"
    runners = {}
    for t in TARGETS:
        obj = t + ".o"
        (work / obj).write_bytes(objects[t])
        cc(t, "fold.c", *options, "-fPIC")
        if t in (X64, ARM):
            cc(t, "test.c", *options)
            cc(t, "start.S")
            leaves = ["fold.o", obj]
            method = "native Linux SysV" if t == X64 else "QEMU Linux AArch64"
            aux = {}
        else:
            if t == ANDROID:
                run(ld, "-shared", "-Bsymbolic-functions", "-z", "defs", "-z", "noexecstack",
                    "-z", "now", "--build-id=none", "-o", t, "fold.o", obj)
            else:
                platform, v = ("ios", "16.0") if t == IOS else ("macos", "13.0")
                run(llvm / "ld64.lld", "-dylib", "-arch", "arm64", "-platform_version", platform,
                    v, v, "-no_adhoc_codesign", "-install_name", "@rpath/libpaired.dylib",
                    "-o", t, "fold.o", obj)
            image = (work / t).read_bytes()
            text = foreign_code(image, t, bodies[t])
            (work / "linked.bin").write_bytes(text)
            (work / "linked.S").write_text('.text\n.p2align 4\n.global hia_count\n.global scan2\n'
                                            'hia_count:\n.incbin "linked.bin"\n.set scan2, hia_count + 192\n')
            cc(ARM, "linked.S")
            leaves = ["linked.o"]
            method = "SDK-free linked text in QEMU Linux AArch64"
            aux = {"cross_link_sha256": sha(image), "cross_link_text_sha256": sha(text),
                   "cross_link_text_bytes": len(text), "scan2_offset": 192}
        # The Linux test objects used by the three foreign replays are the ARM runner's.
        run(ld, "-static", "--build-id=none", "-z", "noexecstack", "-e", "_start", "-o",
            "replay", "start.o", "test.o", *leaves)
        replay = read(work / "replay", RUNNERS[t])
        require(replay.count(bodies[t]) == 1, "missing or duplicated HIA text in runner")
        if t in FOREIGN:
            require(replay.count(text) == 1, "foreign linked code changed")
        command = ["./replay"] if t == X64 else [qemu, "./replay"]
        require(run(*command) == b"", "unexpected output")
        runners[t] = {"object_sha256": sha(objects[t]), "object_bytes": len(objects[t]),
                      "text_sha256": sha(bodies[t]), "text_bytes": len(bodies[t]),
                      "method": method, "runner_sha256": sha(replay), "exit": 0, **aux}
    return {"targets": runners, "caller_inputs": CALLER,
            "each_runner": {"raw_pairs": 65536, "folded_pairs": 65536, "odd_singletons": 256,
                            "stream_lengths": 16, "stream_patterns": 6, "rejected_calls": 3,
                            "empty_null_input": True},
            "toolchain": {"clang": run(llvm / "clang", "--version").decode().splitlines()[0],
                          "qemu": run(qemu, "--version").decode().splitlines()[0]}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, default=HERE.parents[1], help="trusted Hepta checkout")
    parser.add_argument("--session", type=Path, required=True, help="trusted portable MCP session directory")
    parser.add_argument("--llvm-bin", type=Path, required=True, help="LLVM 20.1.8 bin directory")
    parser.add_argument("--qemu", type=Path, required=True, help="qemu-aarch64")
    parser.add_argument("--readbuf", type=Path, help="fixed p1.hepta, defaults to sibling proposal")
    args = parser.parse_args()
    sys.path.insert(0, str(args.hepta.resolve()))
    if args.readbuf:
        readbuf = read(args.readbuf, BUFFER)
    else:
        from experiments.hia_agent_scan.propose import candidate
        readbuf = candidate(1).encode()
        require(sha(readbuf) == BUFFER, "changed p1 control")
    source = read(HERE / "scan2.hepta", SOURCE)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        objects, claims, transport = assemble(args.session.resolve(), work, source, readbuf)
        bodies, proof = validate(source, objects, claims)
        result = exercise(work, args.llvm_bin.resolve(), args.qemu.resolve(), objects, bodies)
        result.update(source_sha256=SOURCE, mcp=transport, validation=proof, sdk=False,
                      native_apple=False, native_android=False, deployed=False)
        print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
