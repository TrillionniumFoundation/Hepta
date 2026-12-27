# ARM64 supplied-object scalar validation v1

This independent consumer checks **the supplied object bytes** against supplied
primitive Core. It does not call the ARM producer, reconstruct reference machine
bytes, assemble, link, load, execute, adopt or roll back an artifact. Its result
is a bounded Python/Z3 argument, with the assumptions below. It does not prove
the complete Arm ISA or the correctness of its own trusted implementation.

This standalone entry does not select an Agent producer or enable target
execution. The Agent's separately selected supplied-object proof adapter invokes
this same bounded command only under its explicit administrator proof profile.
The command retains its exact inputs, host-owner observations and optional
installed import locations. A supplied-object result does not authorize linking,
loading, evaluation or adoption.
The Agent's object and supplied-object proof selections are documented in
[HIA_AGENT_ARM64_OBJECT_V1.md](HIA_AGENT_ARM64_OBJECT_V1.md) and
[HIA_AGENT_ARM64_OBJECT_PROOF_V1.md](HIA_AGENT_ARM64_OBJECT_PROOF_V1.md).
The separately selected x86-64 selfhost execution profiles retain their own rules.

## Public inputs and limits

The Python API is
`hepta.hia_arm64_object_validation.validate_arm64_scalar_object`.
Supply immutable Core JSON bytes and immutable object bytes, an explicit target,
and optionally a new query directory. The current Core checker re-admits the
input; an old receipt or a manually constructed verified value is not authority.

| Boundary | Admitted v1 scope |
| --- | --- |
| Core | Explicit primitive `hepta.hia.program.v8`; at most 128 KiB |
| Functions and blocks | One public ordinary C-named function, one straight-line block |
| Parameters and results | At most six unsigned `u8`, `u32`, or `u64` arguments; one unsigned result |
| Operations | At most 64; `const`, `int.add.wrap`, `int.sub.wrap`, `int.mul.wrap` |
| Effects | None; no calls, branches, loans, buffers, traps or foreign memory |
| Object | At most 64 KiB; one complete text symbol; no imports or relocations |
| Text | At most 4096 bytes; complete four-byte A64 instructions, all consumed |
| Stack | At most 560 local bytes plus a 16-byte saved FP/LR record |
| Solver | `z3-solver==4.15.4.0`, reporting Z3 `4.15.4`; actual binding/library files identified |
| Time | One default 15,000 ms deadline; explicit integer range 100–60,000 ms |
| Query retention | At most 16 MiB of original SMT2 across all obligations |

The standalone Python API and CLI accept `arm64-apple-macos13`,
`aarch64-linux-android`, `arm64-apple-ios16` and
`arm64-apple-ios16-simulator`. The registered Agent proof scope remains
limited to the first two targets. The mobile Apple bindings record
`standalone_only`, `apple_platform` and `apple_minimum_os` in the supplied-object
result. They add no app permissions or execution claims.
Native helper manifests or an active selected native helper scope are refused;
the consumer never clears an operator's selection to obtain a hosted fallback.

The Mach-O layout is closed: ARM64 `MH_OBJECT`, one `__TEXT,__text` section,
the exact target build-version command, one external function starting at text byte
zero, no relocation entries and exact symbol/string inventories. The segment's
object-file protection metadata is recorded; it is **not** runtime permission
evidence.

The independent reader matches all 24 bytes of the Apple build-version
command. Platform 1 requires macOS 13. Platform 2 requires iOS 16 and platform
7 requires iOS Simulator 16. Each layout uses SDK field zero and no tool entries.
The inputs under review are the original objects before linking. A linker can
record the requested output platform even if a member came from another target.

The ELF layout is closed: little-endian AArch64 `ET_REL`, seven exact sections,
one complete public `STT_FUNC`, a local `$x` mapping symbol, an empty relocation
section and an empty nonexecuting-stack note. Section links, symbol sizes,
visibility, names, offsets and alignment are checked. Both layouts reject
unknown sections/commands, extra trailing bytes, overlaps and nonzero padding.
No final executable or loaded image is inspected.

## Independent instruction and stack model

`hia_arm64_object_format.py` parses the supplied structure;
`hia_arm64_object_machine.py` decodes every supplied instruction word. Neither
module imports a producer or object writer. The independent Core expression
builder also does not import the ARM lowering implementation.

The admitted forms are 64-bit STP pre-index and LDP post-index for the exact
entry/exit frame record; ADD/SUB unshifted immediate; ORR's unshifted MOV alias;
MOVZ/MOVK; UBFM restricted to explicit LSL/LSR aliases; unshifted ADDS/SUBS;
MUL with zero addend; unsigned-offset 64-bit LDR/STR; and the restored-LR RET.
Other forms, including unused unsupported instructions, return `unsupported`.

Register field 31 is interpreted separately for each instruction class: SP for
the admitted immediate-address and memory-base forms; XZR for integer data
operands. Body writes are limited to x0–x17. x18 and x19–x30 cannot be altered by
the body; x29 is usable only for frame addressing. NZCV is neither observed nor
preserved. FP/SIMD and pointer authentication are outside this profile.

The model uses exact offsets relative to the entry SP. Every body memory access
must be an aligned eight-byte access inside the allocated local frame, excluding
the saved FP/LR area. Loads require a preceding initialization of that exact
cell. The prologue and epilogue are consumed decoded instructions, and every
text offset must occur exactly once on the straight-line path. This structural
argument is implemented in trusted Python, not supplied by a producer slot map.

All initial x0–x29 values are arbitrary 64-bit bitvectors. Core parameters use
only their declared low bits; Core arithmetic wraps after **each** operation.
The final comparison uses the complete 64-bit x0 against the zero-extended Core
result. It does not assume that incoming u8/u32 argument high bits are already
normalized. Every SAT witness records x0–x30 and SP, including nonparameter
caller-saved inputs read by an admitted noncanonical instruction sequence.

The first obligation requires a satisfiable caller precondition. Four further
queries search for a stack-bound fault, a preserved-integer/SP fault, a failure
of the complete decoded return path, or a full-x0/Core mismatch. The return-path
query records the structural path and restored-LR model; it is not a separate
hardware termination theorem. All original queries, expected answers, actual
answers, durations, unknown reasons and available witnesses are retained.

### Stack-fault normalization checked on every validation

The decoder retains every actual access and checks each concrete distance
`d = -offset`: eight-byte words require `8 <= d <= 576` and `d % 8 == 0`.
These bounds follow from the decoded frame-record operations and the original
local-frame checks. They do not change the admitted instructions or frame size.

Let `s` be the arbitrary 64-bit entry SP, with all additions and subtractions
below interpreted modulo `2^64`. The original fault for one word is

```text
a = s - d; e = a + 8
F(s,d) = (a <u s - 576) or (e >u s) or (e <u a) or (a & 7 != 0)
N(s)   = (s <u 576) or (s & 7 != 0)
```

For every admitted distance, `F(s,d) = N(s)` for **all** SP values, including
underflowing and unaligned values. The second obligation now searches for either
an error in that identity at an arbitrary admitted symbolic distance, or the
normalized stack fault under the unchanged caller precondition `A(s)`:

```text
(8 <=u d <=u 576 and d & 7 == 0 and F(s,d) != N(s))
or (A(s) and N(s))
```

An UNSAT answer therefore re-establishes both the normalization identity and
the original actual-access property during the current validation. The identity
branch has no caller precondition. Every actual access is checked against its
distance domain before this query is made; the full access record, initialization
checks, original per-access fault expression and decoded instruction count remain
available in the machine model. This avoids solving a large disjunction of
equivalent 64-bit offset comparisons at maximum frame size. There are still five
obligations, one shared deadline and the same pinned solver. An unknown answer or
a normalization counterexample prevents acceptance. An identity counterexample
is recorded as a validator-normalization failure with status `unknown`, including
its symbolic distance; it is not reported as a refutation of the supplied Core.

The source controls include a five-instruction u64 identity object with no
local slots, which the canonical ARM producer does not emit. Its acceptance
tests the consumer's semantic reasoning rather than byte equality. The same
words for a u8/u32 identity are refuted when arbitrary high bits reach x0.

## Captured evidence and terminal result

From a source checkout, with the pinned solver installed:

```sh
python -B tools/check_hia_arm64_scalar_object.py \
  --source program.core.json --object supplied.o \
  --target aarch64-linux-android --output new-validation-directory
```

The validator's **host OS** and the supplied object's **target OS** are separate.
The command uses the existing Linux direct-process owner or macOS Darwin
guardian; macOS requires CPython 3.13+ with working waitid(WNOWAIT) and the
default SIGCHLD disposition. It inherits the caller's environment unchanged,
so an active HEPTA_HIA_*_MANIFEST selection still reaches the worker and is
refused. It does not sanitize that selection away or select a producer.
The selected Darwin owner source file is captured before and after the owned
lifecycle, alongside the dispatcher and validation helpers. Windows host
qualification is not claimed here.

Running this command on a Mac proves only the declared supplied-object
obligations with a Mac-hosted Python/Z3 process. It does not execute ARM code,
link or load the object, or qualify an Android runtime.

`--source-sha256` and `--object-sha256` optionally require exact input identities.
`--timeout-ms` controls the original total deadline. The command requires a new
directory under an existing ordinary parent. It captures bounded opened regular
files, records their SHA256 and retains the actual immutable Core/object bytes.

One owned Python child performs capture and validation. The existing
`clang_capture.run_bounded` lifecycle supervises that child; a three-second
cleanup reservation and a 0.25-second owner publication reservation are deducted
from the **same** deadline, not appended to it. A request too short for those
reservations fails without starting a solver. Queries receive only the remaining
time; no per-query reset occurs. The API checks the same cooperative deadline;
the command additionally supervises the child process. Filesystem, OS, Python
and solver behavior remain part of the trusted execution environment.
Parent-side file capture and publication use cooperative deadline checks. The
hard owned-process lifecycle applies to the child, not to every possible block
of the parent's filesystem I/O; a blocked filesystem can delay an error return.
The parent identifies its tool, lifecycle helper and actual validation module
containing the shared budget/capture/publication helpers before and after work.

`queries/validation.json` is always a **nonterminal diagnostic** with `ok=false`.
Its computed status and original partial obligations may survive a timeout or
hard termination. A successful API return is not a durable command terminal.
The owned worker's `worker.json` also requires its outer owner's terminal.

For the command, accept a result only when the actual command has a confirmed
zero exit status, stdout reports `ok=true`, and stdout's `receipt_sha256` matches
the exact `attempt.json` bytes. That receipt must bind the captured Core/object,
all completed obligations, stable checker/solver identities and the successful
owned child lifecycle. An isolated file, a partial output stream, unknown process
state or a nonzero exit status does not establish success. A crash can prevent a
last diagnostic rewrite; no claim is made that every killed process can rewrite
its evidence. Capture failures retain available bounded prefixes and original
total lengths without inventing a confirmed reap or descendant containment.

`unsupported`, `rejected`, `refuted`, unavailable-solver, identity-change,
inconclusive and late attempts all have `ok=false`. None grants execution or
activation authority. Original failures are retained rather than retried by this
command.

## Trust and unproved boundaries

The caller supplies a live private 576-byte stack range below aligned SP and a
valid aligned caller continuation in LR. The exact inspected text must be mapped
unchanged at a suitable aligned code address. These are assumptions, not object
file proofs. Returning to that continuation is the modeled function boundary;
it is not a proof that the surrounding process halts.

The independent object, decoder, integer/stack and Core models, canonical Core
admission, CPython, standard libraries, OS and identified Z3 are trusted. Source
and solver file snapshots do not attest their loaded-memory correspondence.
There is no Lean-kernel ISA refinement theorem here. There is no proof of final
linking, relocations, loader permissions, process isolation, all platform ABI
rules, concurrency, signals, faults, stack exhaustion or side channels. A bounded
SMT result cannot be promoted to “absolute safety” or blanket superiority over
another language.

Primary references used for the independent subset:

- [Arm AAPCS64](https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst): argument/result registers, preserved integer registers and stack alignment.
- [Arm AAELF64](https://github.com/ARM-software/abi-aa/blob/main/aaelf64/aaelf64.rst): AArch64 symbols, literal ELF names and `$x` mapping symbols.
- [Apple Arm64 conventions](https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms) and [Android arm64-v8a ABI](https://developer.android.com/ndk/guides/abis#arm64-v8a): platform-specific x18 reservation and calling conventions.
- [Apple Mach-O loader declarations](https://github.com/apple-oss-distributions/cctools/blob/main/include/mach-o/loader.h): object commands and fields.
- [Arm A64 register encoding index](https://support.arm.com/documentation/ddi0602/2025-09/Index-by-Encoding/Data-Processing----Register), [MOVZ](https://support.arm.com/documentation/111108/2026-03/Base-Instructions/MOVZ--Move-wide-with-zero-), [LDP](https://support.arm.com/documentation/ddi0602/2024-03/Base-Instructions/LDP--Load-Pair-of-Registers-), [UBFIZ](https://support.arm.com/documentation/dui0801/l/A64-General-Instructions/UBFIZ--A64-) and [UBFX](https://support.arm.com/documentation/dui0802/b/A64-General-Instructions/UBFX): admitted instruction encodings and explicit alias semantics.
