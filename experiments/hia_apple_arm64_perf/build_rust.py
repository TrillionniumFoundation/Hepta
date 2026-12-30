# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build a standalone Rust Apple M5 object from an installed rustc and rust-src."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = ["rustc", "--target", "aarch64-apple-darwin", "--edition", "2024",
        "--crate-type=rlib", "-Cpanic=abort", "-Ctarget-cpu=apple-m5"]


def main(output):
    os.umask(0o077)
    output.mkdir()
    os.chdir(output)
    os.environ.update(MACOSX_DEPLOYMENT_TARGET="13.0", TMPDIR=str(output),
                      CARGO_NET_OFFLINE="true", RUSTUP_AUTO_INSTALL="0")
    os.environ.pop("RUSTC_BOOTSTRAP", None)
    root = Path(subprocess.check_output(["rustc", "--print", "sysroot"]).decode().strip())
    lib = root/"lib/rustlib/src/rust/library"
    sources = {"core": lib/"core/src/lib.rs", "compiler_builtins": lib/"compiler-builtins/compiler-builtins/src/lib.rs"}
    for name, src in sources.items():
        # Scoped to the two standard library source crates requiring compiler features.
        flags = ["-Copt-level=2"] if name == "core" else [
            "-Copt-level=3", "--extern", "core=libcore.rlib", "--cfg", 'feature="compiler-builtins"',
            "--cfg", 'feature="unmangled-names"', "--cfg", 'feature="arch"']
        subprocess.run(BASE+flags+["--crate-name", name, src, "-o", "lib"+name+".rlib"],
                       env=dict(os.environ, RUSTC_BOOTSTRAP=name), timeout=180, check=True)
    source = (HERE/"arithmetic.rs").read_bytes()
    Path("arithmetic.rs").write_bytes(source)
    subprocess.run(BASE+["-Copt-level=3", "-Ccodegen-units=1", "--extern", "core=libcore.rlib",
                         "--extern", "compiler_builtins=libcompiler_builtins.rlib",
                         "--emit=obj", "arithmetic.rs", "-o", "rust.o"], check=True)
    info = subprocess.check_output(["rustc", "--version", "--verbose"]).decode()
    print(json.dumps(dict(rustc=info, object=sha256(Path("rust.o").read_bytes()).hexdigest(),
                          source=sha256(source).hexdigest()), sort_keys=True, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
