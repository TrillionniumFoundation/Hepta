# Native scalar leaf scaled-address producer v3

## Explicit producer and proof boundary

The v3 producer is a separately selected HIA program for one pure u8 function,
one basic block and at most 64 Core operations on Linux x86-64 SysV. It accepts
the complete explicit machine plan and writes the instruction stream and ELF
relocatable object itself. A current-source cold qualification is required to
build its flat image and syscall executable. Source declarations and successful
emission do not qualify an executable payload.

The host checks the public Core, serializes the selected plan and preserves
source, executable and manifest identity. The HIA program checks the wire frame,
operation forms, constant uses and inclusive register lifetimes. The independent
supplied-byte verifier checks the actual object and final linked ELF before any
payload is loaded. The existing loader binds the observed executable bytes to
that result before and after execution.

This component extends the explicit native leaf family. It does not introduce
an implicit profitability optimizer, register allocator or new default MCP
profile. The v1 and v2 producer sources, frame versions and manifests remain
separate. The current Agent integration must explicitly select a compatible
producer and carry the final-byte proof before execution.

## Versioned interface

| Item | Exact value |
| --- | --- |
| Wire magic | HIALFV03 |
| Frame version | 3 |
| Plan schema | hepta.hia.scalar-leaf-plan.v3 |
| Plan profile | hepta.hia.pure-u8-sysv-leaf.x86_64.v3 |
| Native producer | hepta.hia.native-pure-u8-leaf-producer.x86_64.v3 |
| Manifest schema | hepta.hia.native-scalar-leaf-producer.v3 |
| Instruction policy | hia.safe-core.pure-u8-scalar-leaf.scaled-address.v1 |
| Supplied-artifact policy | hia.safe-core.pure-u8-scalar-leaf.scaled-address.supplied-elf.x86_64.v1 |
| Physical value registers | r8, r9, rdx |
| Output and scratch capacity | 4096 bytes each |

All definitions, including embedded constants, retain an explicit register and
an inclusive SSA lifetime. A register cannot be reused by an output at the same
operation that last reads its previous definition. The returned definition
cannot be an embedded-only constant.

Every constant has an explicit materialize64 or embedded_only form. Every
nonconstant operation has one explicit form:

| Form | Accepted Core use | Native encoding |
| --- | --- | --- |
| register | Existing supported binary arithmetic, bit operations and bit.not | Existing register sequence |
| rhs_simm8 | add, sub, and, or, xor with an actual RHS constant in 0..127 | Sign-extended 8-bit immediate |
| rhs_simm32 | add, sub, and, or, xor with an actual RHS constant in 0..255 | Sign-extended 32-bit immediate |
| sum_lea | int.add.wrap with both operands materialized | 64-bit LEA of base plus index |
| rhs_scale_lea | int.mul.wrap with an actual RHS constant equal to 3, 5 or 9 | 64-bit LEA of base plus base times 2, 4 or 8 |

The scaled form may use a materialized or embedded-only RHS constant. Its exact
value is checked from the admitted earlier constant definition. The native
producer does not infer a factor, rewrite a Core expression or fuse operations.
The sum form cannot consume an embedded-only operand. Unary bit.not accepts
only register form.

Both LEA forms use a 64-bit REX prefix, ModRM mode 00, a SIB byte and no
displacement. The admitted register set excludes the special SIB base and
index encodings. LEA computes an integer address expression without accessing
memory and preserves flags. The independent decoder enables these bytes only
under the scaled-address instruction policy.

## Build and consume

Generate the committed HIA source using the author generator, then regenerate
the source support contract. Qualify that complete source inventory with the
existing cold-build workflow. The builder rejects a predecessor report or a
report whose complete current-source digests differ.

~~~sh
python -m tools.generate_hia_scalar_leaf_scaled_address_native
python -m tools.generate_hia_selfhost_contract
python -m tools.build_hia_scalar_leaf_scaled_address_native \
  --compiler /absolute/path/to/current-cold-compiler.image.bin \
  --cold-report /absolute/path/to/current-cold-report.json \
  --output /absolute/path/to/new-v3-producer-directory
~~~

Use the exact manifest SHA-256 and explicit plan with:

~~~python
from hepta.hia_scalar_leaf_scaled_address_native import (
    emit_native_scalar_leaf_scaled_address,
)

image = emit_native_scalar_leaf_scaled_address(
    core,
    machine_plan=plan,
    manifest=manifest_path,
    manifest_sha256=manifest_digest,
)
~~~

This returns an object and an emission receipt. Link through the reviewed
consumer, validate the supplied final bytes with the scaled-address policy,
and bind the loaded bytes before executing. Emission alone has not checked
the generated payload's correctness. The producer does not fall back to a
hosted emitter or accept a v1/v2 manifest.

## Required qualification evidence

The source tests compare the committed HIA text with deterministic generation,
preserve unchanged author ASTs for the shared object and encoding helpers, and
enforce the original 128-function, 1536-block, 8192-operation and per-function
SSA bounds.

The native suite requires a matching complete-source cold report. It builds
v1, v2 and v3 independently, then exercises the v3 HIA frame admission and
actual emitted objects. The suite covers all three scaled multipliers,
materialized and embedded constants, all six register permutations, a
quadratic composition, duplicate input operands, maximum-length programs,
old frame and manifest rejection, unsupported forms and constant factors,
and independent refutation of supplied bytes against a different multiplier.
Packaging qualification must emit, prove and execute a scaled LEA payload
using only installed package resources.

Each accepted payload is checked against the independent verifier and a full
u64 ABI observation: all 256 low-byte values at four high-bit patterns. The
positive tests compare emitted bytes with the separate hosted explicit-plan
implementation; the independent final-byte checker runs with producer
re-emission disabled.

Original failures, generated source identities, cold reports, native build
receipts, complete output streams, SMT query/result files and final-byte
bindings belong in the evidence bundle. A support-contract entry, a source
generation check or an unchanged predecessor test result is not a replacement
for this qualification.

## Scope of safety and performance claims

The current proof is conditional on the admitted Core and instruction model,
the verifier and solver, the selected ABI, and the actual loader/OS/hardware
behavior. It does not establish whole-language soundness or absolute safety.
This bounded family has no memory-access, concurrency, floating-point or SIMD
operations.

The published hosted v3 benchmark is evidence about the measured kernels,
plans, machine and final bytes. A native producer build must obtain its own
actual qualification. Reusing the same final instruction sequence does not
measure native build cost, Agent plan-search cost or end-to-end adoption cost.
No result here establishes a performance advantage over every Rust or C++
program.
