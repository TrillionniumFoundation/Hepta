"""Offline Android build and physical Apple arm64 object recheck."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from suite import (ANDROID, ARM, HERE, LIFE, MACOS, PROFILES, ROOT, base_driver, digest,
                   produce, require, sources)

FILES = ("libheptascan.so", "classes.dex", "reopen")
CONTROLS = ("cpp", "rust", "cpp_neon", "rust_neon")


def rust_source(raw, arm):
    # Only library namespace, no_std selection and C symbol names change.
    require(raw.count("fn count_") == 2, "Rust comparator exports")
    return "#![no_std]\n" + raw.replace("std::", "core::").replace("fn count_", "fn " + arm + "_count_")


def rust_objects(run, base, tmp, llvm):
    src = Path(subprocess.check_output(["rustc", "--print", "sysroot"], text=True).strip())
    lib = src / "lib/rustlib/src/rust/library"
    target = ["--target=" + ANDROID, "-Copt-level=3", "-Cpanic=abort", "-Crelocation-model=pic"]
    externs = []
    # Rebuild the compiler's own two crates from the installed Rust sources.
    # No Cargo index, network, target installation or global option changes.
    for crate, path in (("core", "core"), ("compiler_builtins", "compiler-builtins/compiler-builtins")):
        filename = "lib" + crate + ".rlib"
        cfg = ["--cfg", 'feature="compiler-builtins"'] if crate == "compiler_builtins" else []
        run("rustc", "--edition=2024", "--crate-type=rlib", *target, "--crate-name=" + crate,
            *externs, *cfg, lib / path / "src/lib.rs", "-o", filename, bootstrap=crate)
        externs.extend(["--extern", crate + "=" + filename])

    hashes = {}
    for arm, original in (("rust", base.HERE / "scan.rs"), ("rust_neon", ARM / "simd.rs")):
        source = rust_source(original.read_text(), arm)
        hashes[arm] = digest(source.encode())
        (tmp / (arm + ".rs")).write_text(source)
        obj = arm + ".o"
        run("rustc", "--edition=2021", "--crate-type=lib", "--emit=obj", *target, *externs,
            arm + ".rs", "-o", obj)
        rows = subprocess.check_output([llvm / "llvm-nm", "-g", obj], cwd=tmp, text=True).splitlines()
        require(len(rows) == 2 and all(row.split()[-2] == "T" for row in rows) and
                {row.split()[-1] for row in rows} == {arm + "_count_lf", arm + "_count_starts"},
                "standalone Rust comparison functions")
    return hashes


def build(root, work, tmp, ndk, d8):
    require(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple arm64 build host")
    base = base_driver(root)
    fixed, tree = base.snapshot(root, ROOT)
    source = sources()
    records = {}
    commands = []

    def run(*args, bootstrap=None):
        env = dict(os.environ)
        env.pop("RUSTC_BOOTSTRAP", None)
        if bootstrap:
            env["RUSTC_BOOTSTRAP"] = bootstrap
        subprocess.run(args, cwd=tmp, env=env, check=True, timeout=120)
        commands.append(dict(argv=[Path(str(a)).name for a in args], bootstrap=bootstrap))

    llvm = ndk / "toolchains/llvm/prebuilt/darwin-x86_64/bin"
    cc = str(llvm / "aarch64-linux-android26-clang")
    versions = {tool: base.command(cmd, "--version", cwd=tmp).decode().splitlines()[0]
                for tool, cmd in (("apple", "clang"), ("ndk", cc), ("javac", "javac"),
                                  ("d8", d8), ("rustc", "rustc"))}
    with tempfile.TemporaryDirectory(dir=tmp) as directory:
        mac = Path(directory)
        records["mac"] = produce(root, mac, MACOS)
        build_mac = ["clang", "-std=gnu11", "-O2", "-Wall", "-Wextra", "-Werror", "-I.", "-I", HERE,
                     HERE / "mac.c", "varied.o", "neon128.o", "-o", "probe"]
        subprocess.run(build_mac, cwd=mac, check=True, timeout=60)
        probe = subprocess.run(["./probe"], cwd=mac, check=True, capture_output=True, timeout=60)
        require(not probe.stdout and probe.stderr == b"ASIMD 16384 2 2298 16 14992\n", "Mac guard checks")
        records["mac"].update(guard=probe.stderr.decode().strip(),
                              cpu=base.command("sysctl", "-n", "machdep.cpu.brand_string", cwd=mac).decode().strip(),
                              os=platform.mac_ver()[0], binary_sha256=digest((mac / "probe").read_bytes()),
                              command=[Path(str(arg)).name for arg in build_mac])
    records["android"] = produce(root, tmp, ANDROID)
    for key in ("neon128", "varied"):
        require(records["mac"]["receipts"][key]["functions"] ==
                records["android"]["receipts"][key]["functions"], "exact cross-format code")
    rust = rust_objects(run, base, tmp, llvm)
    for name, path in (("cpp", base.HERE / "scan.cpp"), ("cpp_neon", ARM / "simd.cpp")):
        run(cc + "++", "-std=c++17", "-O3", "-fPIC", "-fno-exceptions", "-fno-rtti",
            "-Dcount_lf=" + name + "_count_lf", "-Dcount_starts=" + name + "_count_starts",
            "-c", path, "-o", name + ".o")
    controls = {name: digest((tmp / (name + ".o")).read_bytes()) for name in CONTROLS}
    flags = ["-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-Wl,-z,relro,-z,now,-z,noexecstack",
             "-Wl,-z,max-page-size=16384"]
    run(cc, *flags, "-fPIC", "-shared", "-Wl,-Bsymbolic", "-I.", "-I", HERE, LIFE / "observe.c",
        *(name + ".o" for name in (*PROFILES, "varied", *CONTROLS)), "-o", FILES[0])
    run(cc, *flags, "-fPIE", "-pie", LIFE / "reopen.c", "-ldl", "-o", FILES[2])
    run("javac", "--release", "8", "-g:none", "-d", ".", LIFE / "HiaRun.java")
    run(d8, "--min-api", "26", "--output", ".", "HiaRun.class")
    require(sources() == source and base.snapshot(root, ROOT) == (fixed, tree), "changed build inputs")
    files = {}
    for name in FILES:
        raw = (tmp / name).read_bytes()
        (work / name).write_bytes(raw)
        files[name] = digest(raw)
    return dict(commit=ROOT, tree=tree, sources=source, commands=commands, versions=versions,
                binaries=files, rust_sources=rust, controls=controls, **records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "out", "ndk", "d8"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    root, out = args.source.resolve(), args.out.resolve()
    require(not out.is_relative_to(root), "external build")
    out.mkdir(mode=0o700, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=out) as scratch:
        record = build(root, out, Path(scratch), args.ndk.resolve(), args.d8.resolve())
    raw = (json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n").encode()
    (out / "build.json").write_bytes(raw)
    print("build.json", digest(raw))
