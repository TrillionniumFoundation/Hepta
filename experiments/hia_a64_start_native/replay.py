"""Rebuild the ARM64 observer's start.o using checked HIA source on both architectures."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from struct import pack, unpack_from
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from generate import generate

SOURCE = "1b4c1e54ff6d9b659020d9a1c122a2e46231ece2d71f4642684dbad5ee802f54"
NATIVE = "4e24190bbe68e2bd6a4d33bfe8913b77f7d7c25f6a06add6bd917db67c3485e5"
PREPARED = "43db552f2fc23b8a32fac4b6a7f525bf5a0017c436f8597d768e42b61fa4067b"
RUNTIME = "d33bfe13950185e7dfbdb751b5c3e7f670ed99e5bb4a470ed34231df711040ce"
QEMU = "73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"
COMMANDS = {
    "cold": "c7d6d207ad689465c1d33e811c1cc4cff9efbaef90092ad18d2d5f76bcd6bea5",
    "native": "c2ff7e4603c9ba44e18cd186b90a2ef52b748e2429eb55c3955089ba3bf63eda",
    "host_emitter": "9c6fddbfb29bcf73d72e38f68dd4e5f440fa40127cd742fe1d37b3e53358d7e1",
    "start.x86": "1ba8ed06d3ef3546dcac52d61ce61bb119bdc2166fcb3367cd021b655f79fa96",
    "cold.arm64.executable": "4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f",
    "start.cold": "931d1ebd9d56d5240b89f2e3bf71aab6b5e89575aeb2ee881a8cb8db26f1bee6",
    "native.guest": "cb3d940eb32cac8c45768108b7e923438edb3e4e0e8e31fda464806e1585152f",
    "start.linked": "1511e93b0afc38a1d0d1f5edc094becd5d528d93d7dac56ce88c0d603f43d30a",
    "qemu-aarch64": QEMU,
}
LIMIT = 1 << 20
INVALID = 0xffffffff
NO_SPACE = 0xfffffffe
NORMAL = pack("<8sQ", b"HIA64ST1", 0x2468)
EDIT = pack("<8sQ", b"HIA64ST1", 0x2469)


def need(test, why):
    if not test:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def inventory(data):
    return {"bytes": len(data), "sha256": digest(data)}


def pinned(path, witness):
    data = path.read_bytes()
    need(digest(data) == witness, "input mismatch at " + path.name)
    return data


def install(work, name, raw):
    need(digest(raw) == COMMANDS[name], "unrecognized command " + name)
    path = work / name
    with path.open("xb") as f:
        f.write(raw)
    path.chmod(0o500)
    need(pinned(path, COMMANDS[name]) == raw, "command copy")


def run(work, name, data, *, refuse=False, arm=False):
    cmd = [work / name]
    if arm:
        cmd[:0] = [work / "qemu-aarch64", "-L", work / "empty"]
    proc = subprocess.run(cmd, input=data, capture_output=True, cwd=work,
                          env={"PATH": "", "LC_ALL": "C"}, timeout=20)
    need(not proc.stderr and proc.returncode == (2 if refuse else 0) and bool(proc.stdout) != refuse,
         f"{name} status {proc.returncode}, stdout {len(proc.stdout)}, stderr {len(proc.stderr)}")
    return proc.stdout


def case(label, frame, expected, cap=LIMIT, area=LIMIT):
    rc, data = (expected, b"") if isinstance(expected, int) else (len(expected), expected)
    return label, frame, rc, data, cap, area


def observe(work, name, code, requests, log):
    wire = pack("<I", len(requests))
    for _, frame, _, _, cap, area in requests:
        wire += pack("<5I", len(frame), cap, area, 165, 0) + frame
    reply = run(work, name, wire, arm=True)
    need(reply.startswith(code) and reply.endswith(code), "loaded HIA code before or after")
    pos, observed, rows = len(code), {}, {}
    for label, _, expected, data, _, _ in requests:
        rc, ns, unchanged = unpack_from("<3Q", reply, pos)
        pos += 24
        need(rc == expected and 0 < ns <= 20_000_000_000 and unchanged == int(not data),
             f"{name} {label} rc={rc} expected={expected}")
        value = reply[pos:pos+len(data)]
        need(value == data, f"{name} {label} payload")
        observed[label] = value
        rows[label] = {"rc": rc, "unchanged": bool(unchanged)}
        if data:
            rows[label]["sha256"] = digest(value)
        pos += len(data)
    need(pos + len(code) == len(reply), "trailing or truncated observer output")
    log[name] = {"loaded_before_and_after": digest(code), "wire_sha256": digest(wire), "cases": rows}
    return observed


def cold_request(mode, source):
    return pack("<8s4Q", b"HIA64CF1", mode, 0, 0, len(source)) + source


def native_request(start, runtime, source):
    return (pack("<8s4Q", b"HIA64BN1", 0, len(start), len(runtime), len(source))
            + start + runtime + source)


def check_edit(start, edited):
    changes = []
    for i, (a, b) in enumerate(zip(start, edited, strict=True)):
        if a != b:
            changes.append(i)
    need(changes == [88 + 56 + i*16 for i in range(11)], "unexpected instruction changed")
    for i, offset in enumerate(changes):
        for image, value in ((start, 0x2468), (edited, 0x2469)):
            word, = unpack_from("<I", image, offset)
            need(word == 0xf2a00000 + (value << 5) + 19 + i, "MOVK sentinel")
    return changes


def runtime_only(root, work, llvm, prepared):
    # Build the remaining C dependency separately. This path never reads
    # observer.S, invokes an assembler on it, or consumes a saved start.o.
    clang = llvm / "llvm-20/bin/clang"
    libs = llvm / "x86_64-linux-gnu"
    pinned(clang, "7e4d6422313004d3652ce436fc7fcf3a0fa0e5a3f5da4ecc350af6b51448824b")
    pinned(libs / "libclang-cpp.so.20.1", "f2559505d04450877c9c2834b6fdcb99c70f502009a090d5c01a772530ce9584")
    pinned(libs / "libLLVM.so.20.1", "ab246317c277c0442232efac81fe58c85f684e820a24f9f884a0636612bbfebb")
    prefix, _ = (root / "experiments/hia_compiler_android/observer.c").read_bytes().split(b"int observer_main(void) {")
    observer = prefix + (root / "experiments/hia_a64_self/observe.c").read_bytes()
    old = b"code((u64)f0 - OFFSET, BYTES);"
    new = (b"extern const byte __hia_begin[], __hia_end[]; "
           b"code((u64)__hia_begin, (u64)__hia_end - (u64)__hia_begin);")
    source = observer.replace(old, new)
    need(digest(source) == prepared["observers"]["runtime"], "runtime source")
    header = pinned(root / "tools/hia_linux_proc_maps.h",
                    "233825843ad9a2d6975239442671b4c4b30c2931fb2a447da9ca6a0a1bacde4f")
    (work / "hia_linux_proc_maps.h").write_bytes(header)
    (work / "runtime.c").write_bytes(source)
    env = {"LC_ALL": "C", "PATH": "", "LD_LIBRARY_PATH": str(libs), "TMPDIR": str(work)}
    p = subprocess.run([clang, *prepared["runtime_commands"][0]], cwd=work, env=env,
                       stdin=subprocess.DEVNULL, capture_output=True, timeout=20, check=True)
    need(not p.stderr and not p.stdout, "unexpected compiler output")
    return pinned(work / "runtime.o", RUNTIME)


def replay(args, work):
    root = args.root.resolve(strict=True)
    tree = root / "experiments"
    raw = pinned(HERE / "start.hepta", SOURCE)
    need(generate(root) == raw, "HIA authoring drift")
    # Several older experiments use the top-level module name qualify.
    # Load the v9 profile first so the native reference uses its own imports.
    sys.path[:0] = [str(tree / name) for name in
                    ("hia_v9_arm64", "hia_a64_self", "hia_a64_cold", "hia_a64_native")]
    import qualify
    import wide
    import encoding
    import layout
    import evaluate
    import reference
    from hepta.hia_machine_aarch64_elf import write_elf_object

    unit = wide.admit(raw)
    prepared = json.loads(pinned(tree / "hia_a64_static/prepared.json", PREPARED))
    start_digest = prepared["files"]["start.o"]
    text = encoding.reference(unit)
    executable, _ = layout.expected(text)
    obj = write_elf_object(text, [{"name": "f0", "offset": 0, "size": len(text), "global": True}], [])
    for name in ("host_emitter", "cold", "cold.arm64.executable"):
        install(work, name, (args.products / name).read_bytes())
    install(work, "qemu-aarch64", args.qemu.read_bytes())
    (work / "empty").mkdir(mode=0o700)
    for mode, expected in ((1, unit.packet), (2, text), (3, obj), (0, executable)):
        need(run(work, "cold", cold_request(mode, raw)) == expected, f"cold output mode {mode}")

    # Original source -> flat code. Only the wrapper request changes the module name.
    flat = run(work, "host_emitter", raw)
    host = run(work, "host_emitter", raw.replace(b" native64_start\n", b" selfhost_exec\n", 1))
    need(host[542:] == flat, "x86-64 command body")
    install(work, "start.x86", host)
    start = run(work, "start.x86", NORMAL)
    need(digest(start) == start_digest, "historical startup object")
    edited = run(work, "start.x86", EDIT)
    changed = check_edit(start, edited)
    cases = [case("startup", NORMAL, start), case("exact_fit", NORMAL, start, 1416, 120),
             case("edited_sentinel", EDIT, edited), case("truncated", NORMAL[:-1], INVALID),
             case("trailing", NORMAL + b"x", INVALID), case("wrong_tag", b"X" + NORMAL[1:], INVALID),
             case("unsupported_sentinel", NORMAL[:8] + bytes(8), INVALID),
             case("short_output", NORMAL, NO_SPACE, 1415, 120), case("short_work", NORMAL, NO_SPACE, 1416, 119)]
    for label, frame, rc, data, cap, area in cases:
        evaluated = evaluate.evaluate(unit, frame, cap=cap, area=area, fill=165)
        need(evaluated[:2] == (rc, data), "Core evaluation " + label)
        if rc == INVALID:
            run(work, "start.x86", frame, refuse=True)

    log = {}
    cold_text = pinned(args.products / "cold.arm64.text",
                       "168a4239f086073ab1831590b0f070f92fe20653d65a1c4afc1025a473c783d5")
    first = observe(work, "cold.arm64.executable", cold_text,
                    [case("build", cold_request(0, raw), executable)], log)
    install(work, "start.cold", first["build"])
    generated = observe(work, "start.cold", text, cases, log)["startup"]
    need(generated == start, "cross-target startup mismatch")

    report = {"schema": "hia.a64.start.v1", "source": inventory(raw), "core_sha256": unit.core,
              "prepared_sha256": PREPARED, "start": inventory(generated), "edited": inventory(edited),
              "changed_offsets": changed, "aarch64_text": inventory(text), "x86_64_flat": inventory(flat),
              "qemu": log, "physical_device": False, "timeout_seconds": 20}
    if args.runtime or args.llvm_lib:
        runtime = (pinned(args.runtime, RUNTIME) if args.runtime else
                   runtime_only(root, work, args.llvm_lib.resolve(strict=True), prepared))
        install(work, "native", (args.products / "native").read_bytes())
        compiler = pinned(tree / "hia_a64_native/native.hepta", NATIVE)
        native_object = pinned(args.products / "native.arm64.object",
                               "72a5de14bfcfad8472f76753fca31e4c95d19dbafb83e6ccfc922383d9b2e59f")
        native_image, native_text, native_layout = reference.expected(generated, runtime, native_object)
        native_frame = native_request(generated, runtime, compiler)
        observed_native = run(work, "native", native_frame)
        need(observed_native == native_image, "native complete link")
        install(work, "native.guest", observed_native)
        linked, linked_text, linked_layout = reference.expected(generated, runtime, obj)
        need(linked_text == text and digest(linked) == COMMANDS["start.linked"], "linked reference")
        requests = [case("self", native_frame, native_image),
                    case("link_start", native_request(generated, runtime, raw), linked)]
        next_images = observe(work, "native.guest", native_text, requests, log)
        install(work, "start.linked", next_images["link_start"])
        result = observe(work, "start.linked", text, [case("startup", NORMAL, generated)], log)
        need(result["startup"] == generated, "startup output from its own caller")
        report["links"] = {"runtime": inventory(runtime), "native_layout": native_layout,
                           "start_layout": linked_layout, "reproduced_object": inventory(result["startup"])}
    report["commands_sha256"] = {k: v for k, v in COMMANDS.items() if (work / k).exists()}
    return report, generated


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "products", "qemu", "scratch"):
        cli.add_argument("--" + key, type=Path, required=True)
    support = cli.add_mutually_exclusive_group()
    support.add_argument("--runtime", type=Path, help="also test linking with the pinned Debian runtime.o")
    support.add_argument("--llvm-lib", type=Path, help="build the C runtime from source and test linking")
    cli.add_argument("--output", type=Path, help="save the verified ARM64-produced object to a new file")
    args = cli.parse_args()
    need(platform.machine() == "x86_64" and sys.platform == "linux", "requires Linux x86-64")
    parent = args.scratch.resolve(strict=True)
    for path in (args.root, args.products, HERE):
        need(not parent.is_relative_to(path.resolve(strict=True)), "use a separate scratch parent")
    with tempfile.TemporaryDirectory(dir=parent, prefix="hia-start-") as temp:
        result, generated = replay(args, Path(temp))
    receipt = "results.json" if args.runtime or args.llvm_lib else "startup.json"
    need(result == json.loads((HERE / receipt).read_bytes()), "replay differs from " + receipt)
    if args.output:
        with args.output.open("xb") as f:
            f.write(generated)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
