# Cross-linked iOS 16 integer calls

[This run](result.json) used an x86-64 Linux host. HIA produced eleven
[iOS scalar objects](../../docs/HIA_DIRECT_IOS_ARM64_SCALAR.md). An independent
Clang 19.1.7 translation unit called the exported functions through ordinary
unsigned C prototypes. LLD 20.1.8 linked the twelve objects into one ARM64
Mach-O dynamic library. The resulting 22 exports include eleven C callers.
A [second toolchain](llvm20.json) with Debian Clang and LLD 20.1.8
reproduced the same linked text digest and the same 868 results.

LIEF read the objects and the linked library. It checked the iOS build
version, the ARM64 CPU and subtype, every HIA export and the complete
instruction bytes at each linked address. Unicorn emulated the linked
`__TEXT,__text` section. All 868 calls reached their intended HIA entry
with an aligned stack, returned the expected integer in x0 and preserved
x18–x29 and SP across the C call. This includes all byte inputs for three
functions, boundary cases for wider types, six-argument calls and a constant
function.

The test uses no system libraries or Apple SDK. Both version arguments to
LLD are explicit metadata. A recorded SDK version in this library therefore
carries no SDK qualification. The experiment does not exercise dyld,
code signing, installation, UIKit, an Apple simulator or a physical device.
The [standalone SMT checker](../../docs/HIA_ARM64_SUPPLIED_OBJECT_VALIDATION.md)
separately validates a supplied object within its finite model.

## Reproduce on Linux

Use a clean Python environment, Clang and Darwin-capable LLD.

```sh
python -m pip install lief==0.17.6 unicorn==2.1.4
python -B experiments/hia_ios_scalar_abi/check.py \
  --clang "$(command -v clang)" --linker "$(command -v ld64.lld)"
```

To repeat the first toolchain run, use Zig's Clang and the LLD shipped
with Linux x86-64 Rust 1.90.0. No Rust compiler runs during the probe.

```sh
python -m pip install ziglang==0.14.1
zig=$(python -c 'import pathlib, ziglang; print(pathlib.Path(ziglang.__file__).parent / "zig")')
sysroot=$(rustc --print sysroot)
LD_LIBRARY_PATH="$sysroot/lib" python -B experiments/hia_ios_scalar_abi/check.py \
  --zig "$zig" --linker "$sysroot/lib/rustlib/x86_64-unknown-linux-gnu/bin/rust-lld"
```

Only the compact result is retained. The script creates and removes its
own temporary object files. Other compiler and linker versions can change
the C code and linked section digest. The checks compare each HIA body
to the bytes emitted in the same run.
