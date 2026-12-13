# Native scalar leaf components

The explicit-register leaf producer from `c271329db27263c88711a39ddb7a81c616d58ca6`
is retained as HIA source. It accepts the original `HIALFV01` wire contract: one
pure u8 parameter and result, at most 64 straight-line operations, an explicit
register for every SSA value, and inclusive live intervals. Registers remain
rdx, r8 and r9. The generated single-function ET_REL object has no imports,
relocations, calls or stack frame. No plan is inferred.

`scalar_leaf_shared.hepta` is a separate HIA owner for the final ET_DYN bytes.
It accepts only the complete object envelope emitted by that producer, including
all seven object sections, the three original symbols, reserved export-name
refusals, zero padding and exact section-name bytes. All input admission occurs
before any output byte is written. An invalid input returns `0xffffffff`.
Output or workspace buffers below 16384 or 4096 bytes return `0xfffffffd`
before inspecting the input or changing output/workspace. Larger private buffer
tails remain unchanged.

The new owner preserves the existing `LEAF_LAYOUT` contract in
`hepta/hia_safe_core_leaf_elf.py`. Its eleven sections and seven program headers
bind one exact RX text extent, no dynamic imports or relocations, the sole
export in both symbol tables, exact SysV/GNU lookup tables, a nonexecutable
stack and a dynamic table ending at an effective RELRO page boundary. The
checker and its semantic obligations are unchanged. Object layout acceptance
alone is not an instruction or behavior proof.

## Components and authors

| Native source | Author | Responsibility |
| --- | --- | --- |
| `examples/hia_bootstrap/scalar_leaf_native.hepta` | `tools/generate_hia_scalar_leaf_native.py` and `tools/hia_scalar_leaf_native_policy.py` | Frame admission, register liveness, instruction bytes, ET_REL bytes |
| `examples/hia_bootstrap/scalar_leaf_shared.hepta` | `tools/generate_hia_scalar_leaf_shared.py` | Complete leaf object admission and strict ET_DYN layout |

The source construction driver is `tools/build_hia_scalar_leaf_native.py`.
It requires a matching current cold report, checks the full current source
inventory before and after both compiler invocations, and lets the HIA compiler
produce flat and syscall-only executable images. Its host work is limited to
input custody, file publication and recording the actual compilation results.
There is no external linker command or hosted leaf instruction emitter.

From a source checkout whose current cold report captures these components:

    python -B tools/build_hia_scalar_leaf_native.py --compiler B3.flat \
        --cold-report current-cold.json --output leaf-producer --kind producer
    python -B tools/build_hia_scalar_leaf_native.py --compiler B3.flat \
        --cold-report current-cold.json --output leaf-linker --kind shared

## Controls and evidence scope

The original file `tests/test_hia_scalar_leaf_frame_native.py` is unchanged.
Its author test and eight frame tests retain their assertions and original
matching-cold fixture. `tests/test_hia_scalar_leaf_linker_native.py` also runs
the same eight frame method bodies under an explicit component fixture. That
fixture requires `HEPTA_HIA_LEAF_COMPONENT_COMPILER` and its exact
`HEPTA_HIA_LEAF_COMPONENT_COMPILER_SHA256`; an optional
`HEPTA_HIA_LEAF_COMPONENT_EVIDENCE` names a new evidence directory.

The additional controls inspect native output with the unchanged independent
ELF checker, require the five original SMT outcomes for every admitted leaf
operation, and call each proved final image with all 256 logical inputs and
four distinct upper-word patterns while observing complete u64 RAX. They also
retain independent wrong-Core refutation, object-envelope and loader-authority
negative controls, buffer-tail checks, and maximum operation/name boundaries.
These ordinary component calls do not claim the Agent's same-child loaded-RX
binding or its proof/lease lifecycle.

The explicit component fixture records
`current_aggregate_source_qualified=false`,
`whole_native_delivery_qualified=false`, and
`agent_leaf_lifecycle_qualified=false`. A previously qualified compiler can
exercise a changed-source component; it cannot qualify that changed aggregate.
Full source preparation, cold construction, distribution and installed
acceptance must run again after integration.

## Remaining production integration

The typed workspace's existing slot/stack ABI is separate from this explicit
register leaf ABI. The current Agent still needs native Core-plus-plan
projection and admission, independent supplied-byte leaf proof, execution
subject custody, evaluate/adopt/rollback/lease integration and the original
eleven Agent controls. This change does not activate a profile or substitute
serialized receipts for fresh proof. The historical Python/GNU ld Agent
implementation is not restored. Native release/install wiring and whole-system
qualification remain explicit work after these component owners are integrated.
