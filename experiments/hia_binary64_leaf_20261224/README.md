# Explicit experimental binary64-add bitpattern leaf

This is an opt-in **bitpattern** machine experiment on Linux x86-64 SSE2,
not HIA Core v10, ordinary f64 syntax, typed FP native ABI, production
admission, optimizer selection or HIA self-host closure. The current v9
parser remains unchanged: the actual identity-function admission probe
accepts u64 and rejects f32/f64/vec4f32 with E_HIA_TYPE.

The original finite NDU recursive utility on corrected upstream
8e52e1187f47f6d4edc8d942fc7cb7eca4bc447d uses checked FixedQ32 arithmetic
and ties-even multiplication; typed FP is not a prerequisite to that integer
algorithm. Wider original NDU conditional moments, covariance, and Z
conversion use f64 (four implementation source files and two test files);
they require broader language semantics and operations, not merely this
single addition.

## Closed semantics and ABI

Two SysV LP64 integer-register u64 arguments are IEEE-754 binary64 encodings.
Export binary64_add_bits_v1 returns a two-u64 SysV aggregate {status,bits}
in RAX/RDX, **not** the standard native f64 XMM ABI.

* Any NaN (quiet or signaling, either sign/payload), +infinity or -infinity
  input: status 1, result bits 0. The machine guards both exponent fields
  before entering the FP operation; rejected inputs never touch MXCSR.
* Both inputs finite: status 0, exact binary64 addition using round to
  nearest, ties to even, including signed zero and gradual subnormals.
  A finite overflow rounds to signed infinity. No NaN result is possible
  for these admitted inputs.
* The private operation loads exactly MXCSR 0x1f80 (all exception masks,
  RNE, no DAZ/FTZ, no initial flags). Internal exceptions are masked; flags
  are not exposed as signals or result status. Restore **all 32 saved
  bits**, including previous rounding/flags/masks and host-supported
  extended bits. Caller-valid original MXCSR is assumed. The private
  16-byte stack frame is relinquished on return. Only caller-clobbered
  GPR/XMM registers and private frame are used.

The explicit direct emitter writes 105 physical instruction bytes to a
relocation-free ELF object. The existing independent single-export,
zero-import, no-hook ELF binder checks the identical text in the object and
shared library; its historical pure-u8 layout label is used **only** for
byte/loader layout custody, not FP semantics. A separate bounded decoder
models the exact actual instruction bytes, branch targets, register
transfers, private stack slots, one scalar ADDSD and restoration. Pinned Z3
4.15.4 discharges three return-path bitvector/FP equivalence queries and a
fourth complete/disjoint-return-partition query, all UNSAT. The model
assumes the disclosed SSE2 instruction semantics, valid initial MXCSR,
valid writable SysV stack, independent decoder/SMT/loader and no faults,
signals, hidden caller state transition or side channels. This is a
conditional all-input proof of this small model, not a complete x86 ISA,
whole-ABI, program safety or silicon theorem.

Eight malformed or semantic byte mutations reject; changing operand,
exponent guard, or removing restoration obtains actual SAT counterexamples
from the independent decoder/SMT model. Wrong rounding, stack, unknown
opcode, truncation and trailing bytes refuse structurally. A changed final
linked image separately refuses. No mutated code executes.

## Actual native execution and reproduction

Requires Linux x86-64 SSE2, GNU ld, C compiler for an independent **test
observer**, Python, and exact existing pinned z3-solver 4.15.4. Run with
ordinary Python (no optimized -O mode); use a new evidence directory:

    python -B experiments/hia_binary64_leaf_20261224/qualify.py /tmp/hia-binary64-leaf-new

The native experiment requires a sealed image with actual kernel seal and
byte readback, loads only the independently bound ELF, and calls it through
the test-only C observer. An independent exact integer oracle operates in
units of 2^-1074 and rounds by integer ties-even; no host floating-point
operation is used in its oracle. Thirteen explicitly specified literal IEEE
edge controls are separately checked. Actual canonical run: 4,109 input
cases (4,098 distinct pairs) × 10 prior MXCSR canaries = 41,090 actual
sealed native calls. All bits/status and exact incoming MXCSR restoration
match; 4,520 nonfinite refusals, 100 finite overflow cases, 800 native
subnormal results and 20 exact negative-zero results. Canaries include
different rounding, DAZ/FTZ, prior status flags, unmasked exceptions, and
actual host-supported bit17. All ten modes ran (no omitted canary).

Exact object SHA-256:
2fb7bde712cb64d2ed6620a98b53047bf0bbb05ba8d7bad5f87e8c040d7c5c13.
Linked image:
9b7ee273dd6b5dd2148bdeb6095cac1acae6fadb37c18736a19c3fe17c095c4a.
Linked text:
da7e9a4e623072f52ac5537b4b1f74ec4c38ac7282ab8578188e391012fe9696.
Actual raw observation SHA:
93c210700d89af9c11af5f181217872b1b0dc8328e32cb66b1d1c3976fa76c99.

The proof-queries.json retains the four actual SMT-LIB queries;
local-observation.json binds exact source/bytes, proof, mutant refusals and
measured host observations without shipping executable binaries. Timing is
not a speed benchmark or performance claim. The experiment does not change
the backend/default source profile, allow other FP opcodes or admit tensors,
vectors, normal typed FP Core, production publication or general exceptions.
