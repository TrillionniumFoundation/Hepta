# Offline ARM64 scalar cross-check

Use a trusted Linux x86-64 checkout, a Python environment containing
`z3-solver==4.15.4.0`, LLVM 19.1.7 and the Rust 1.90.0 Linux x86-64 toolchain
with its bundled LLD 20.1.8. The script pins all three native tool files by
SHA-256 and stages private copies under `/tmp`. A different build with the same
version can fail the pin check. Use the standard Rust installation layout and
a clean environment without `LD_*` overrides.

From the repository root, run the following with a new external output path.

```sh
rust_root="$(rustc --print sysroot)"
work="$(mktemp -d)"
python3 -I -B tools/check_hia_arm64_scalar_cross.py \
    --llvm /usr/lib/x86_64-linux-gnu/libLLVM.so.19.1 \
    --lld "$rust_root/lib/rustlib/x86_64-unknown-linux-gnu/bin/rust-lld" \
    --output "$work/results"
```

Only the eleven frozen fixtures are accepted. The script generates fresh
macOS, iOS and Android ARM64 objects, checks each against Core with Z3, then
cross-links and compares the original and linked text using LLVM. It models
the disassembled integer functions twice, with zero and set upper bits for
narrow arguments. It also requires both Apple platform mismatches to fail.

Require exit zero and a fresh `SUMMARY.json`. The expected counts are 33
objects, 1,770 instructions per stage, 5,208 modeled comparisons and two
wrong-platform refusals. Keep the per-object reports for the original SMT
queries. Partial directories do not establish a successful run.

The Apple libraries are unsigned and omit UUIDs for reproducibility. Android
uses a freestanding AArch64 ELF shared object. No SDK, NDK, device, emulator
or native target execution participates. This local test provides no deployment
authority and adds no installed CLI or MCP action.
