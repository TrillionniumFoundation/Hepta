"""Exercise the ELF scan subjects on one previously bound Android arm64 device."""
import argparse
import json
from pathlib import Path
import secrets
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import a64
from a64 import digest, require
import measure


def artifacts():
    names = ("a64.py", "measure.py", "mobile.py", "observer.c")
    return {name: digest((HERE / name).read_bytes()) for name in names}


def compile_observer(root, work, tools, sizes, elf_function):
    header = [f"#define CHUNKS {len(sizes)}",
              "static const unsigned sizes[] = {" + ",".join(map(str, sizes)) + "};"]
    records, objects, rows, texts = {}, [], [], {}
    for profile in a64.PROFILES:
        obj, bodies, info = a64.build(measure.program(root, profile), profile, "elf")
        records[profile] = info
        objects.append(profile + ".o")
        (work / objects[-1]).write_bytes(obj)
        for kernel, text in bodies.items():
            name = f"hia_{profile}_{kernel}"
            require(elf_function(obj, name, len(text)) == text, "object bytes")
            texts[name] = text
            header.append(f"extern u64 {name}(const byte *, u64);")
            values = ",".join(map(str, text))
            header.append(f"static const byte {name}_text[] = {{{values}}};")
            rows.append(f"{{{name},{name}_text,{len(text)}}}")
    header.append("static const Function functions[8] = {" + ",".join(rows) + "};")
    (work / "inputs.inc").write_text("\n".join(header) + "\n")
    (work / "observer.c").write_bytes((HERE / "observer.c").read_bytes())
    (work / "link.ld").write_bytes((root / "tools/android_arm64_scalar_link.ld").read_bytes())
    cc = [tools["clang"]["invocation_path"], "--target=aarch64-linux-gnu",
          "-ffixed-x18", "-mgeneral-regs-only", "-ffreestanding", "-nostdinc",
          "-fno-builtin", "-fno-stack-protector", "-fno-pie", "-fno-asynchronous-unwind-tables",
          "-fno-unwind-tables", "-O2", "-Wall", "-Wextra", "-Werror", "-std=c11",
          "-c", "observer.c", "-o", "observer.o"]
    ld = [tools["linker"]["invocation_path"], "-m", "aarch64linux", "-static", "-z", "noexecstack",
          "-z", "max-page-size=65536", "-T", "link.ld", "observer.o", *objects, "-o", "observer.elf"]
    for command in (cc, ld):
        subprocess.run(command, check=True, timeout=45, cwd=work)
    image = (work / "observer.elf").read_bytes()
    for name, expected in texts.items():
        require(elf_function(image, name, len(expected), executable=True) == expected, "linked bytes")
    return dict(builds=records, symbols=list(texts), executable_sha256=digest(image),
                commands=[cc[1:], ld[1:]], include_sha256=digest((work / "inputs.inc").read_bytes()))


def observe(work, tools, device, features, hashes):
    adb = tools["adb"]["invocation_path"]
    transport = device["transport_id"]
    require(type(transport) is int and transport > 0, "explicit pre-observed transport")
    prefix = [adb, "-t", str(transport)]

    def run(*cmd, timeout=10):
        return subprocess.check_output([*prefix, *cmd], timeout=timeout)

    def bind():
        raw = subprocess.check_output([adb, "devices", "-l"], text=True, timeout=10)
        online = [line.split() for line in raw.splitlines()
                  if len(line.split()) >= 2 and line.split()[1] == "device"]
        require(len(online) == 1 and f"transport_id:{transport}" in online[0], "unique transport")
        boot = run("shell", "cat", "/proc/sys/kernel/random/boot_id").decode().strip()
        fingerprint = run("shell", "getprop", "ro.build.fingerprint").decode().strip()
        require(digest("\0".join((online[0][0], boot, fingerprint)).encode()) == device["binding_sha256"],
                "device binding changed")

    bind()
    features(run("features").decode())
    abi = run("shell", "getprop", "ro.product.cpu.abi").decode().strip()
    api = run("shell", "getprop", "ro.build.version.sdk").decode().strip()
    require(abi == "arm64-v8a" and api.isdigit(), "native arm64")
    require(run("shell", "getprop", "ro.kernel.qemu").strip() != b"1", "unexpected emulator")
    folder = "/data/local/tmp/hia-scan-" + secrets.token_hex(12)

    def verify():
        for name, expected in hashes.items():
            got = run("shell", "sha256sum", folder + "/" + name, timeout=25).split()[0]
            require(got.decode() == expected, "device artifact " + name)

    run("shell", "mkdir", "-m", "700", folder)
    try:
        for name in hashes:
            run("push", str(work / name), folder + "/" + name, timeout=75)
        run("shell", "chmod", "700", folder + "/observer.elf")
        verify()
        # Both paths are generated below a newly created, owned directory.
        output = run("shell", "-T", folder + "/observer.elf < " + folder + "/corpus.bin", timeout=40)
        verify()
    finally:
        bind()
        for name in hashes:
            run("shell", "rm", "-f", folder + "/" + name)
        run("shell", "rmdir", folder)
    return output, dict(abi=abi, api=int(api), binding_stable=True, cleanup_confirmed=True,
                        shell_v2=True, terminal_status=0, hashes_checked_before_and_after=True)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--source", type=Path, required=True)
    args.add_argument("--tool-device-manifest", type=Path, required=True)
    args.add_argument("--out", type=Path, required=True)
    args = args.parse_args()
    root, work = args.source.resolve(), args.out.resolve()
    require(not work.is_relative_to(root), "external output")
    work.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root))
    from benchmarks.hia_source_scan import run as base
    from tools.qualify_hia_android_arm64_scalar import elf_function, pinned_tools, require_shell_v2_feature
    require(base.HERE == root / "benchmarks/hia_source_scan", "driver")
    manifest = json.loads(args.tool_device_manifest.read_bytes())
    tools = pinned_tools(manifest)
    drivers = artifacts()
    files, tree = base.snapshot(root, a64.ROOT)
    corpora, sizes, answers = {}, [], []
    path = work / "corpus.bin"
    with path.open("xb") as stream:
        for name, suffixes in (("hia", [".hepta"]), ("other_text", [".py", ".md", ".json"])):
            count, raw = base.corpus(root, files, suffixes)
            stream.write(raw)
            start = len(sizes)
            for i in range(0, len(raw), a64.LIMIT):
                chunk = raw[i:i+a64.LIMIT]
                sizes.append(len(chunk))
                answers.append([base.oracle(chunk, kernel) for kernel in a64.KERNELS])
            require([sum(values) for values in zip(*answers[start:])] ==
                    [raw.count(b"\n"), len(raw.decode("utf-8"))], "aggregate oracle")
            corpora[name] = dict(files=count, bytes=len(raw), sha256=digest(raw),
                                 first_chunk=start, chunks=len(sizes)-start)
    build = compile_observer(root, work, tools, sizes, elf_function)
    hashes = {"corpus.bin": digest(path.read_bytes()), "observer.elf": build["executable_sha256"]}
    print("checked ELF and input", len(sizes), hashes, flush=True)
    raw, device = observe(work, tools, manifest["device"], require_shell_v2_feature, hashes)
    require(len(raw) == len(sizes) * 64, "eight results per chunk")
    observed = [list(row) for row in struct.iter_unpack("<8Q", raw)]
    require(observed == [pair * 4 for pair in answers], "device counters")
    require(pinned_tools(manifest) == tools and artifacts() == drivers, "tool or driver changed")
    require(base.snapshot(root, a64.ROOT) == (files, tree), "source changed")
    require(all(digest((work / name).read_bytes()) == value for name, value in hashes.items()), "artifact")
    report = dict(schema="hepta.scan.arm64.android.v1", commit=a64.ROOT, tree=tree, files=len(files),
                  sources=drivers, tool_hashes={k: v["sha256"] for k, v in tools.items()},
                  hardware=device, corpora=corpora, sizes=sizes, hashes=hashes, build=build,
                  stdout_sha256=digest(raw), results=observed, controls=160,
                  loaded_text_checked_before_and_after=True)
    (work / "android.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")
    print("checked", len(sizes)*8, "device counts, 160 controls and cleanup", flush=True)


if __name__ == "__main__":
    main()
