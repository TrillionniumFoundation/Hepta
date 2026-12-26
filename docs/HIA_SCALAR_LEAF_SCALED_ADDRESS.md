# Explicit scaled-address leaf plans

The v3 scalar leaf plan lets an agent select address-calculation instructions
for two existing wrapping integer operations. The Core document and its hash
remain unchanged. The producer deterministically emits the requested form;
it does not search for a plan or infer a profitable rewrite.

The plan schema is `hepta.hia.scalar-leaf-plan.v3`, with profile
`hepta.hia.pure-u8-sysv-leaf.x86_64.v3`. It retains the v2 fields:
`schema`, `profile`, `core_sha256`, `value_registers`, `constant_forms`, and
`operation_forms`. All SSA values, constants and nonconstant operations need
explicit entries. The register set remains `r8`, `r9`, and `rdx`; the original
inclusive lifetime checks still reject overlapping assignments.

## Instruction choices

| Form | Core operation | Required operands | Emitted arithmetic |
| --- | --- | --- | --- |
| `register` | Existing supported leaf operation | Existing register operands | Existing register form |
| `rhs_simm8` | Existing supported immediate ALU operation | Actual RHS constant in 0–127 | Existing signed immediate form |
| `rhs_simm32` | Existing supported immediate ALU operation | Actual RHS constant in 0–255 | Existing signed immediate form |
| `sum_lea` | `int.add.wrap` | Two materialized register values | `base + index` |
| `rhs_scale_lea` | `int.mul.wrap` | Actual RHS constant equal to 3, 5 or 9 | `base + base * (constant - 1)` |

An `embedded_only` constant may serve a selected immediate form or
`rhs_scale_lea`. A register use, including `sum_lea`, requires materialization.
Requested materializations remain explicit. The producer does not fuse
adjacent operations, factor expressions or reassign registers.

For example, an agent can retain the Core calculation
`((x * x + x) * 5 + 7) mod 256`, select `register` for the square, `sum_lea`
for the following sum, `rhs_scale_lea` for multiplication by five, and
`rhs_simm8` for the final addition. This removes the second multiplication
instruction while preserving the original Core identity. A speed improvement
requires a new measurement on the intended machine.

## Independent supplied-byte validation

The new policy is `hia.safe-core.pure-u8-scalar-leaf.scaled-address.v1`.
Its artifact profile is
`hia.safe-core.pure-u8-scalar-leaf.scaled-address.supplied-elf.x86_64.v1`.
It requires the existing explicit scalar leaf ELF layout. Previous default,
immediate-only, self-hosted and word-memory profiles remain separate.

The independent decoder admits only 64-bit LEA with ModRM mode 00, an explicit
SIB byte, no displacement and operands in `rdx/r8/r9`. Scales are 1, 2, 4 or 8.
Other widths, address-size prefixes, indexed memory loads or stores, special
SIB bases/indices and truncated encodings are rejected. The semantic model
reads both old source registers and computes their 64-bit modular scaled sum.
It preserves flags and performs no memory access. It models instruction-level
aliasing even though the producer's SSA allocation rules are stricter.

The same five obligations apply to the actual object and final ELF bytes:
a nonempty caller contract, memory bounds, SysV preservation, terminal
execution and Core-to-machine return/abort/caller-byte refinement. The
verifier does not re-emit the producer's plan. Publication follows a successful
independent proof; actual execution also binds the sealed file and loaded
executable bytes before and after calls.

The scope remains one pure `u8` function, one block, at most 64 operations,
Linux x86-64 SysV, zero imports and no explicit stack or caller-memory access.
The ordinary backend, shared indexed-memory encoding API, MCP default
producer and selected native-helper composition profiles are unchanged.
This producer still has hosted dependencies. The decoder and semantics
remain in the proof's trust base; this change does not prove the entire ISA
or language.

## Source specifications

Intel's instruction reference specifies 64-bit LEA and unchanged flags.
AMD describes base-plus-scaled-index address calculation and scales 1, 2,
4 and 8. This profile uses a strict subset of those architectural forms.

- [Intel LEA encoding and operation sizes](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=627)
- [Intel LEA operation and flags](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=628)
- [AMD64 Volume 1, section 3.3.5](https://www.amd.com/content/dam/amd/en/documents/processor-tech-docs/programmer-references/24592.pdf#page=86)
- [AMD64 Volume 2, section 1.1.1](https://www.amd.com/content/dam/amd/en/documents/processor-tech-docs/programmer-references/24593.pdf#page=63)

## Qualification

Controls cover explicit plans, known instruction bytes, malformed encodings,
old-profile rejection, all three constant choices, the composite quadratic,
dirty high input bits, sealed loaded-byte identity and producer-independent
proof. A different Core multiplier must be refuted against the same supplied
bytes. The original leaf and immediate-form suites must also pass without
skips in the native qualification environment.

This document specifies candidate behavior. Execution and performance
results are recorded separately with their exact source, binary, proof,
input, host and run identities.
