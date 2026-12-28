"""Build the isolated AArch64 JNI caller, DEX entrypoint and native reopen probe."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ARM = HERE.parent / "hia_source_scan_arm64"
sys.path.insert(0, str(ARM))
import a64
from a64 import digest, require
import measure

FILES = ("libheptascan.so", "classes.dex", "reopen")
ARMS = (*a64.PROFILES, "cpp", "cpp_neon")


def sources():
    paths = [HERE / x for x in ("build.py", "observe.c", "HiaRun.java", "reopen.c")]
    return {p.name: digest(p.read_bytes()) for p in [*paths, ARM / "simd.cpp", ARM / "a64.py"]}


def prepare(root, work):
    header, rows, decls, records, calls = [], [], [], {}, []
    for profile in a64.PROFILES:
        obj, bodies, info = a64.build(measure.program(root, profile), profile, "elf")
        records[profile] = info
        (work / (profile + ".o")).write_bytes(obj)
        pair = []
        for key, text in bodies.items():
            name = f"hia_{profile}_{key}"
            decls.append(name)
            pair.append(name)
            header.append(f"static const uint8_t {name}_text[] = {{" + ",".join(map(str, text)) + "};")
            rows.append(f"{{{name},{name}_text,{len(text)}}}")
        calls.append(pair)
    for label in ("cpp", "cpp_neon"):
        pair = [f"{label}_{key}" for key in a64.KERNELS]
        decls.extend(pair)
        calls.append(pair)
    for name in decls:
        header.append(f"extern uint64_t {name}(const uint8_t *, uint64_t);")
    header.append("static const Function functions[8] = {" + ",".join(rows) + "};")
    body = ",".join("{" + ",".join(pair) + "}" for pair in calls)
    header.append("static const Counter calls[6][2] = {" + body + "};")
    (work / "subjects.inc").write_text("\n".join(header) + "\n")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--ndk", type=Path, required=True, help="Linux x86-64 NDK root")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    work, root = args.out.resolve(), args.source.resolve()
    require(not work.is_relative_to(root), "external output")
    work.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root))
    from benchmarks.hia_source_scan import run as base
    require(base.HERE == root / "benchmarks/hia_source_scan", "driver provenance")
    files, tree = base.snapshot(root, a64.ROOT)
    src = sources()
    objects = prepare(root, work)
    prefix = str(args.ndk.resolve() / "toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android26-clang")
    versions = {tool: base.command(value, "--version", cwd=work).decode().splitlines()[0]
                for tool, value in (("clang", prefix), ("javac", "javac"), ("d8", "d8"))}
    commands = []

    def run(*cmd):
        subprocess.run(cmd, cwd=work, timeout=90, check=True)
        commands.append([Path(str(arg)).name for arg in cmd])

    for name, path in (("cpp", base.HERE / "scan.cpp"), ("cpp_neon", ARM / "simd.cpp")):
        run(prefix + "++", "-std=c++17", "-O3", "-fPIC", "-fno-exceptions", "-fno-rtti",
            "-Dcount_lf=" + name + "_count_lf", "-Dcount_starts=" + name + "_count_starts",
            "-c", path, "-o", name + ".o")
    flags = ["-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-Wl,-z,relro,-z,now,-z,noexecstack",
             "-Wl,-z,max-page-size=16384"]
    run(prefix, *flags, "-fPIC", "-shared", "-Wl,-Bsymbolic", "-I.", HERE / "observe.c",
        *(name + ".o" for name in ARMS), "-o", FILES[0])
    run(prefix, *flags, "-fPIE", "-pie", HERE / "reopen.c", "-ldl", "-o", "reopen")
    run("javac", "--release", "8", "-g:none", "-d", ".", HERE / "HiaRun.java")
    run("d8", "--min-api", "26", "--output", ".", "HiaRun.class")
    require(base.snapshot(root, a64.ROOT) == (files, tree) and src == sources(), "changed input")
    data = dict(commit=a64.ROOT, tree=tree, sources=src, objects=objects, commands=commands, versions=versions,
                binaries={name: digest((work / name).read_bytes()) for name in FILES})
    (work / "build.json").write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    print("build.json", digest((work / "build.json").read_bytes()))


if __name__ == "__main__":
    main()
