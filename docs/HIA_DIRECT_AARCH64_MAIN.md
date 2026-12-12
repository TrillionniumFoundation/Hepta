# Hosted direct AArch64 main Core profile

The explicit `aarch64-direct` backend accepts reverified primitive Core
v1 through v8 and directly writes A64 instructions and Linux ELF64 objects.
It supports scalar functions, typed control flow, calls, byte ownership,
borrowed bytes, recursive chains and returned loans within the current
checker's admitted domain. Structured/nominal input must be lowered by its
separate owner before this profile; Core v9 and machine plans are excluded.

This is a hosted Python producer. Object construction invokes no LLVM,
external assembler, C/Rust compiler, linker or target executable. The source
profile is `hepta.hia.program.direct-linux-aarch64-main-reference.v1`; explicit
borrowed exports use
`hepta.hia.program.direct-linux-aarch64-borrowed-bytes-main-reference.v1`.

## Explicit public selection

```python
from hepta.hia_core_api import build_core
receipt = build_core(core_bytes, "/absolute/new/program.o",
                     backend="aarch64-direct",
                     target="aarch64-unknown-linux-gnu")
```

```sh
hia build program.core.hepta --backend aarch64-direct \
  --target aarch64-unknown-linux-gnu --output /absolute/new/program.o
```

The native x86-64 default and existing selfhost route retain their contracts.
The hosted CLI and Core API also expose the two existing narrower routes:

| Explicit backend | Target | Current input domain | Object |
| --- | --- | --- | --- |
| `aarch64-direct` | `aarch64-unknown-linux-gnu` | Primitive v1-v8, admitted scalar/control/resource operations | ELF64 |
| `macos-arm64-scalar-object-hosted` | `arm64-apple-macos13` | Primitive v8, one function/block, u8/u32/u64, at most six parameters, const/wrapping add/sub/mul | Mach-O |
| `android-arm64-scalar-object-hosted` | `aarch64-linux-android` | Same bounded scalar input as the Mac route | ELF64 |

Each selection has its own receipt and limits. No route falls back to another
producer. A caller must select a supported target explicitly at the CLI.
All three are object-only through these public entry points. Installed MCP,
native helper selections, selfhosting, linked/loaded proof and common release
qualification are separate gates.

## Linux ABI and source identity

The Linux producer uses AAPCS64: x0-x7 and incoming stack arguments, aligned
frames, saved/restored x29/x30, no x18 or x19-x28 allocation, and CALL26
relocations for its closed imports. The text bound is 16 MiB, object bound
64 MiB, and each function frame is bounded to 64 KiB. Those construction
bounds do not establish a global stack/heap/runtime bound for recursive input.

Scalar widths are normalized at the public boundary and in Core operations.
Multi-result and resource values use the internal Core array convention.
With an explicit immutable `foreign_buffer_exports=((name, extent), ...)`
manifest, a loan expands to (pointer, length), and the u64 result packs
`(ABI status << 32) | Core u32 result`. Live correctly sized caller allocations,
exclusive mutable access and the synchronous lifetime remain caller obligations.
Numeric guards cannot prove pointer provenance or physical liveness.

The producer re-verifies the exact immutable Core and checks declared verifier,
emitter and publication source hashes before/after construction and publication.
Nonempty native-helper manifest selections are rejected. The source scope is
`main-declared-source-bytes.v1`: a trusted fresh CPython process and the
relationship between loaded code and source files remain assumptions.
These hashes are not a proof of Python/checker soundness, ISA refinement,
linker/loader correctness or final executed machine bytes.

## Provenance and shared components

The Linux instruction encoder, Core lowerer and borrowed-byte boundary derive
from this repository at `589b7f63c4d0942660a85b42ebb1c3e651b4519b`.
The port removes that branch's Core-v9 word-memory path and absent loaded-source/
input-execution framework. It supplies an explicit new hosted reference profile;
no stubs pretend to restore the stronger branch-specific framework.

The pure ELF writer is shared verbatim with the Android candidate
`03f5536aaf6d393cebcf47c9ff1959731b39360d`, including its source provenance.
The original Mac/Android narrow scalar lowerer remains intact. Sharing the
writer does not extend those targets to Linux control flow, resource or loan
features. Repository licensing is unchanged.

## Independent finite qualification

The source gate checks all eight schema selections, direct object/public API/CLI
behavior, immutable publication, the x86 default, explicit borrowed export
selection, and a fresh process that forbids LLVM/x64 imports and any external
process launch during object construction.

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_aarch64_main
```

The 34 frozen instruction/fixup/relocation vectors were independently assembled
with Clang 20. The separate qualification command assembles them again and
compares exact bytes and relocations. It then links direct HIA objects to
independent finite C callers and executes the resulting AArch64 ELF with QEMU:

```sh
python -B tools/qualify_hia_aarch64_main.py \
  --clang clang-20 --linker ld.lld --qemu qemu-aarch64 \
  --output /absolute/new/a64-evidence
```

The six groups contain 467 accepted calls: 27 scalar ABI calls with each of
two independently observed finite allocators, 336 arithmetic/width/ownership
calls, 38 recursive-chain calls, 28 returned-loan calls, and 11 live borrowed
buffer observations including a twelve-word boundary. Nine-argument scalar
entry, internal calls, block-edge permutations, ordinary allocator refusal
handling, and exact allocation/release/live counters are observed.
Expected scalar behavior comes from fixed arithmetic cases or the pre-existing
Core interpreter; the new producer does not generate the expected answers.

The report preserves source/object/final-ELF hashes, exact command arguments,
tool versions/hashes and actual stdout/stderr. A successful run establishes
finite Linux AArch64 emulation behavior. It does not establish physical-device
execution, Android/Bionic/JNI/App behavior, macOS resource support, performance
superiority, termination, whole-language safety or all-input backend refinement.
Physical Mac and Android scalar qualifiers keep their own exact source/device
binding and original acceptance budgets.
