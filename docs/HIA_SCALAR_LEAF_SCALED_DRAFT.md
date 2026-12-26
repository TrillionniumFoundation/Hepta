# Explicit scaled-address scalar leaf: isolated v3 draft

This candidate adds one opt-in nine-byte machine form for a pure unsigned u8
scalar function on Linux x86-64 System V. It is an agent-supplied instruction
plan. The producer does not search for an affine expression, infer a profitable
rewrite, allocate SSA registers, or change the ordinary backend.

## Exact instruction and ABI boundary

The admitted function consists of exactly:

1. REX.W LEA RAX,[RDI + RDI * scale + signed_disp8].
2. MOVZX EAX,AL, which normalizes all of RAX to the unsigned low byte.
3. RET.

The plan specifies scale in {1,2,4,8} and displacement in [-128,127]. It names
RDI as both input operands, RAX as destination and return, a 64-bit input word
and LEA width, an 8-bit displacement, and the exact final normalization. No
other registers, memory operation, branch, call, stack adjustment, prefix, or
extra instruction is admitted. The existing caller return-address read and
eight-byte stack advance at RET retain the original SysV model.

For scale=2 and displacement=1, the complete text is:

    48 8d 44 7f 01 0f b6 c0 c3

This is 9 bytes. The frozen earlier explicit affine leaf profiles emitted
47 bytes for v1 and 38 bytes for v2. These are text sizes; ELF metadata and
linker layout costs are separate. This draft contains no timing comparison or
claim of a stable speed advantage.

## Explicit proposal, then independent validation

The existing emit_scalar_leaf API accepts the new plan schema
hepta.hia.scalar-leaf-plan.v3 and profile
hepta.hia.pure-u8-sysv-scaled-leaf.x86_64.v3. Its exact top-level fields are
schema, profile, core_sha256, entry, lea, and return.

An example Python plan for an already verified single-block Core function is:

    plan = {
        "schema": "hepta.hia.scalar-leaf-plan.v3",
        "profile": "hepta.hia.pure-u8-sysv-scaled-leaf.x86_64.v3",
        "core_sha256": verify_program(core).sha256,
        "entry": {"value": "x", "register": "rdi", "word_bits": 64},
        "lea": {
            "width": 64, "destination": "rax", "base": "rdi", "index": "rdi",
            "scale": 2, "displacement": 1, "displacement_bits": 8,
        },
        "return": {
            "value": "answer", "register": "rax",
            "normalization": "movzx_eax_al", "result_bits": 8,
        },
    }

The entry/result names must be the actual Core parameter and returned SSA
definition. All fields are mandatory. Extra fields, bool or float values in
integer positions, unsupported registers, widths and ranges are rejected.
The existing single primitive u8 parameter/result, one block, bounded pure
wrapping/bitwise Core scope and selected-backend exclusions remain.

Emission alone does not assert that this machine proposal implements the Core.
For example, selecting 3*x+1 against a Core definition of 5*x+1 produces an
unverified candidate that build_verified_scalar_leaf must refuse to publish.
The build report therefore does not claim a complete materialized SSA register
assignment. It records the explicit entry/instruction/return plan instead.

build_verified_scalar_leaf links the generated object and independently
validates the exact final ELF before publication. The explicit instruction
policy is hia.safe-core.pure-u8-scalar-leaf.scaled-address.v1 and must be paired
with the existing zero-import leaf ELF layout. Ordinary, immediate-ALU,
self-host scalar and borrowed-memory policies do not acquire this instruction
grammar.

## Independent model and preserved proof obligations

The final-byte decoder does not read the machine plan or import the producer.
It reads REX, opcode, ModRM, SIB and signed displacement from the supplied bytes,
requires the complete closed shape, and models the effective-address arithmetic
modulo 2^64. LEA has no memory access and does not alter flags. The separate
MOVZX semantics extract the low byte and zero-extend to all 64 return bits.

The original Core model receives a symbolic arbitrary 64-bit ABI input word
and applies the u8 projection for the source parameter. The unchanged five
obligations check a nonvacuous caller contract, machine memory bounds, saved
registers and stack, terminal coverage, and exact Core-to-final-image
return/abort/caller-memory refinement. The last obligation compares all of
RAX; a narrow C uint8 observation cannot substitute for it.

Only the complete expected SAT/UNSAT inventory passes. A new instruction
policy does not prove the Python checker or its ISA model sound, remove Z3
from the trust base, prove loader or CPU correctness, establish timing or
side-channel properties, or establish whole-language safety.

## Candidate controls and status

The new regressions include:

- Exact old v1/v2 affine text vectors and default-policy rejection.
- Complete typed plans and invalid field/register/width/range controls.
- All four scales and signed displacement boundaries.
- Rejection of malformed SIB/REX/ModRM, wrong return normalization, truncated
  or extra bytes, and mixed instruction policies.
- Independent supplied-ELF validation with producer entry points mocked to
  raise if invoked.
- Semantic refutation for valid-but-wrong scale/displacement bytes and a
  mismatched explicit machine proposal before publication.
- Fresh proofs and actual sealed-file/live-RX observations before and after
  full uint64 argument/result calls for every low byte and four high-bit
  patterns, including negative displacements.

For audit custody, the test-only HEPTA_TEST_SCALED_LEAF_ARTIFACT_ROOT setting
selects a new empty evidence directory and retains objects, final images,
queries, reports and loaded-byte observations there. Without it, the tests use
a cleaned temporary directory.

This is an isolated draft based on ad73e2a6e6eedeb0f23d7fa95ef61e0455cf236c.
It is not a newly qualified release, has no inherited full118 result, and has
not changed a running service, a default compiler path, or a native self-hosted
producer. The source-identity contract includes this guide and the strict regression file;
both are source-distribution support files and do not expand installed discovery
resources. The native CI lane registers the new strict regression module.
Default MCP integration, a native self-hosted producer and complete native
qualification remain separate work; these registrations do not assert them.

The first isolated targeted run passed 40 strict tests with zero skips, failures
or errors: 15 new tests and the 25 existing v1/v2 tests. It retained 19 positive
final-image proofs, three semantic refutations, 110 SMT query files and 17
sealed/live-byte observations covering 17,408 full-width calls. Those original
results bind the tested code bytes and their original candidate tree; later
source registration checks are recorded separately. No timing benchmark was
performed for this candidate.
