# Hosted direct AArch64 main Core profile

The explicit `aarch64-direct` backend accepts reverified primitive Core
v1 through v9 and directly writes A64 instructions and Linux ELF64 objects.
It supports scalar functions, typed control flow, calls, byte ownership,
borrowed bytes, recursive chains and returned loans within the current
checker's admitted domain. Structured/nominal input must be lowered by its
separate owner before this profile. Core v9 adds bounded u64 LE/BE loads and
stores. Optional layout
choices use the independent AArch64 plan described below.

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
| `aarch64-direct` | `aarch64-unknown-linux-gnu` | Primitive v1-v9, admitted scalar/control/resource operations and u64 LE/BE memory | ELF64 |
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
The initial port omitted that branch's Core-v9 word-memory path and absent
loaded-source/input-execution framework. The current hosted profile implements
the four v9 word operations directly, retaining its declared source identity
and execution boundaries.

The pure ELF writer is shared verbatim with the Android candidate
`03f5536aaf6d393cebcf47c9ff1959731b39360d`, including its source provenance.
The original Mac/Android narrow scalar lowerer remains intact. Sharing the
writer does not extend those targets to Linux control flow, resource or loan
features. Repository licensing is unchanged.

## Independent finite qualification

The source gate checks all nine schema selections, direct object/public API/CLI
behavior, immutable publication, the x86 default, explicit borrowed export
selection, and a fresh process that forbids LLVM/x64 imports and any external
process launch during object construction.

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_aarch64_main tests.test_hia_aarch64_word_memory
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

## Core v9 word-memory qualification

The four additional operations are `buffer.load.u64.le`, `buffer.load.u64.be`,
`buffer.store.u64.le` and `buffer.store.u64.be`. Every operation checks the
full-width unsigned offset against the buffer length before subtraction, then
requires at least eight remaining bytes. Address formation and the single word
load or store occur after both checks. Big-endian operations use the existing
64-bit byte-reversal instruction. Ordinary byte allocations and the existing
synchronous borrowed-buffer lifetime and exclusivity rules remain required.

The independent word qualifier retains the original 34 encoding controls and
467-call corpus, then adds four assembler comparisons, 186 owned-buffer calls,
240 borrowed-buffer calls and 40 expected bounds traps. Its callers compare all
source, target and result bytes, including bytes outside the logical range and
surrounding guards. Cases cover every byte alignment, both byte orders, complete
u64 values and invalid offsets at 2^32, 2^63 and 2^64-1. A bounds-trap caller
accepts only the expected abort after confirming that every caller buffer is
unchanged; a normal return or partial write fails the case.

```sh
python -B tools/qualify_hia_aarch64_word_memory.py \
  --clang clang-20 --linker ld.lld --qemu qemu-aarch64 \
  --output /absolute/new/a64-word-evidence
```

Use `--execution native` on an actual Linux AArch64 host. The report identifies
the selected mode and retains the complete original corpus separately from the
word cases. Adding the command or CI step alone is not an execution result.

The native-platform CI job selects the combined original and word-memory
corpus through the existing source-bound wrapper:

```sh
python -B tools/hia_platform_evidence.py \
  --mode linux-aarch64-native --expected-commit "$HIA_PLATFORM_SOURCE_SHA" \
  --word-memory --clang clang --linker ld.lld \
  --output /absolute/new/a64-native-word-evidence
```

The wrapper checks every tracked source byte and mode before and after the
run, retains original command limits and raw terminal artifacts, and requires
both corpus results. It rejects `--word-memory` for the narrower scalar
profiles; it cannot substitute QEMU for a native runner.

## Explicit AArch64 layout plans

The existing Python object API also accepts the independent
`hepta.hia.agent.aarch64-machine-plan.v1` schema through its `machine_plan`
argument. It selects layout within this Linux AArch64 producer. The default
`None` keeps the original object and text bytes. This is separate from the
x86 machine-plan schemas; it adds no source-language syntax, register
assignment, instruction-selection policy, automatic optimization or fallback.

Every plan has exactly these fields:

```python
from hepta.hia_core_api import build_core, verify_core

checked = verify_core(source)
functions = checked.as_dict()["functions"]
plan = {
    "schema": "hepta.hia.agent.aarch64-machine-plan.v1",
    "target": "aarch64-unknown-linux-gnu",
    "core_sha256": checked.sha256,
    "function_order": [fn["name"] for fn in reversed(functions)],
    "block_order": {
        fn["name"]: [block["id"] for block in reversed(fn["blocks"])]
        for fn in functions
    },
    "function_alignment": 64,
}
receipt = build_core(source, "new-object.o", backend="aarch64-direct",
                     machine_plan=plan)
```

The target and freshly verified Core digest must match. Function order is a
complete permutation, and the block map must contain every function with a
complete permutation of its blocks. Unknown fields, x86 plan schemas,
duplicate or omitted members, custom JSON objects and cyclic values refuse.
Only the exact integer alignments 4, 16, 32 and 64 are accepted; the detached
canonical plan has a separate 1 MiB bound. Existing text, artifact and stack
bounds remain unchanged. The CLI does not add a plan option in this version.
Discovery advertises this API-only selection without granting execution.

Entry and block transfers remain explicit. Private function symbols retain
their Core identity when layout changes. Padding contains only A64 NOPs
outside function extents; the AAPCS64 stack and register rules are unchanged.
The producer checks B26 destinations against the final padded text and checks
internal CALL26 distances. External CALL26 relocations retain their original
closed runtime imports and remain the linker's range/resolution obligation.

A planned image retains immutable canonical plan bytes and their digest.
Publication re-verifies the complete Core, re-emits the same plan, and compares
the whole image and layout before using the existing new-path-only publisher.
The receipt's `machine_layout` binds the actual object and text hashes to
function, primitive-block and padding extents in **text-section-relative byte
coordinates**. Those extents partition the text at function/padding level;
block extents exclude synthetic prologue and trap code. This does not claim
source-byte or per-operation positions, composite origins, linked addresses,
loaded addresses, or backend refinement.

The existing finite AArch64 qualifier has an explicit
`--machine-plan-layout reverse-64` control. It runs the original complete
instruction, resource, scalar ABI and borrowed-byte corpus with reversed
function/block order and 64-byte alignment. All original per-command limits
and expected traces remain in force. `--execution native` still requires an
actual Linux AArch64 host; default QEMU evidence remains emulation only.
Neither result qualifies macOS/Android installation, restart, upgrade or
rollback, and no prior platform observation is inherited.
