# Opt-in finite binary64 div/sqrt, Core v11

Prepared against Hepta 1b70fd8ba2f1aac10aea72fc137688b08e877724.
This source preparation has not generated or executed any project artifact.

## Semantics

The default Core remains v9. Explicit v10 retains its four existing bitcast,
RNE add and RNE multiply instructions. Explicit v11 adds:

| Operation | Inputs | Result | Effect |
| --- | --- | --- | --- |
| f64.div.rne.checked | f64, f64 | f64 | trap |
| f64.sqrt.rne.checked | f64 | f64 | trap |

Both use nearest, ties-to-even with gradual underflow. Nonfinite inputs,
division by either zero, square root of a negative nonzero input, and rounded
nonfinite results refuse under the existing finite overflow trap category.
Square root preserves negative zero. Division uses XOR signs, including zero.

No public floating C ABI, float literal, implicit cast, FMA, allocation or
generic float comparison is added. The existing selected classic lowering
owner rejects this unsupported profile. LLVM and AArch64 remain unsupported.
Runtime schemas, explicit weight-owned authority and OwnedSlot are unchanged.

## Two independent implementations

The VM reference uses exact integer dyadic decoding, quotient/remainder and
integer Newton square root. It uses no host float, libm or environmental mode.

Direct x86-64 adds DIVSD/SQRTSD to the original ADDSD/MULSD frame. It requires
masked RNE, DAZ=0, FTZ=0; saves/restores all caller MXCSR flags and controls
before result publication/nonfinite refusal. The original private slot is
reused. The explicit selfhost helper preserves its original 16-byte frame.
Its two HIA functions remain f64_operation and f64_finite.

The unchanged keyword table has 103 records / 5536 bytes. New words use
out-of-line IDs 409, 410 and 411; existing IDs and table bytes stay unchanged.
Schema and exact operand/result/effect checks reject new operations in v10.

## Distinct author and build

The new source author is tools.generate_hia_selfhost_f64_divsqrt. Its output:
examples/hia_bootstrap/selfhost_keyword_f64_divsqrt_v11.hepta.
The new catalog output is docs/hia-opcode-catalog.v11.json.
Both generated outputs are absent from this prepared source package.

The old measured v10 author counts 128 / 1530 / 7882 are not v11 results.
Original limits remain 128 functions / 1536 blocks / 8192 operations,
256 blocks and 2048 SSA names per function, 1 MiB semantic source.
New generation can fail; no source estimate relaxes these gates.

The independent author-only input contains the original first40 source
closure with three current overlays plus the two new author/helper files:
42 files / 41 Python files. This stdlib-only route needs no Clang, VM,
native checker, NumPy, Torch or model data. A new CPython 3.13 observation is
development capacity evidence only; original CI remains 3.14.10.

The new source contract/build/qualifier are:
- tools.hia_finite_f64_divsqrt_contract
- tools/build_hia_selfhost_f64_divsqrt.py
- tools/qualify_hia_finite_f64_divsqrt.py

They require current complete generated closure and the original source-bound
cold predecessor. A historical v10/default receipt is not inherited. The
initializer/packer and all nine original build observations are retained.

## Verification scope

Original v10 source/VM and direct-native tests stay unchanged.
New tests.test_hia_finite_f64_divsqrt has five methods;
new tests.test_hia_finite_f64_divsqrt_native has two.
Skips are not native qualification.

The new selfhost qualifier retains all 63 original observations and adds
2 compiles, 22 returned div/sqrt cases, 3 traps, 6 compiler refusals:
96 total = 6 compile + 60 returned + 9 trap + 21 refusal.
All old copy/add/mul/readout fixture source bytes stay v10.
The count is a static control-flow inventory, not an execution result.

Direct controls need the original Linux x86-64/LP64/SSE2/MXCSR conditions,
GNU ld and a C compiler for the original control-word observer.
The original cold loader and 180+3 second contract remain.
Full CI's Clang20, Python3.14.10 and other original dependencies/gates remain;
the minimal author dependency set does not replace them.

## Remaining HCSN boundary

This is not the full 166-parameter native HCSN producer. Exact finite sign,
abs, ordering, subtraction and floor can use integer Core and bitcasts.
This compiler extension supplies no general exp/expm1/log1p library.
Separate domain-specific sources retain their own proof and execution scope.
A native approximation profile needs fixed constants, operation order,
domains and error evidence. Rust std/library math is not
silently treated as cross-platform bit-equivalent.

Original complete model/golden/pairing checks, state/feature computation,
typed transport, authority and durable paired producer receipts remain
distinct. Readout-only native equality does not establish them.

## Existing workflow integration

The existing research/typed-finite-f64-v124-5177 push trigger is retained.
Its original finite-f64 job, A--G commands, 45-minute outer limit, original
51/3 tests, cold 180+3-second contract, nine builds and ordered63 native
observations remain unchanged.

The same workflow has a separate finite-f64-v11 job after that job succeeds.
It downloads only this workflow run/attempt/head's artifact, checks the
consumed files against the original OUTPUT_MANIFEST, compares the complete
fresh checkout to SOURCE_BEFORE and restores the original eight generated
leaves. The complete resulting tree must equal SOURCE_AFTER_B and
SOURCE_AFTER_ALL. Artifact transport does not preserve POSIX modes: source
modes are explicitly restored from those original pinned snapshots.
The current cold report and B3 binary remain original bytes. The v11 builder
still calls the unmodified require_cold source/eleven-check/180+3 validator;
a copied file path does not waive it.

Catalog generation retains its old default outputs. Only --include-v11
requests the new catalog. The v11 author then generates the explicit semantic
source under the same 128/1536/8192 and per-function limits. No v11 counts
are supplied in advance. The new job runs five div/sqrt VM/source methods
and seven law_step VM methods, two direct-native methods, all nine native
build observations and the exact ordered96 selfhost observations. It uses
the original run-original shell limiter and creates a distinct evidence
artifact. Its 30-minute job limit and observed command-CPU ceilings
200+160+160 seconds are additional; they are not a cgroup/provider total.

The new law_step source is examples/hia_f64/hcsn_law_step_v1.hepta.
It implements one eight-cell Euler/FPT step on the 400-word state and eight
velocities, including FIFO age bins, new-boundary cubic B3 deposit and the
escape ledger. It uses an explicit 3296-byte input, 3264-byte output and
3584-byte private workspace. The test module compares its complete word
output and refusal publication behavior through the VM. These seven tests
do not qualify the law_step image in the native backend, its complete
166-parameter model, libm/feature phases or a paired producer.

The separate existing Core/formal workflows retain their original checks.
Their clean generated-tree/support-contract requirements are not waived by
this lane. A subsequent generated-source commit must use actual retained
outputs; source-only preparation does not invent those bytes or count a
pending job as qualification.
