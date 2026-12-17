# Explicit supplied-ELF scalar-call proof profile

The supplied-artifact verifier now has an explicit bounded cross-function
profile:
`hia.safe-core.unsigned-straight-line-acyclic-calls.supplied-elf.x86_64.v1`.
Select the artifact layout `hia.scalar-calls.elf.v1` together with unsigned
`profile_version=2`. The existing single-function v1, v2 and v3 defaults retain
their original admission boundaries.

## Admitted source and final artifact

| Boundary | Admitted scope |
| --- | --- |
| Source | Primitive Core v8 or v9 with exactly one explicit exported entry |
| Function graph | Two to four reachable functions, no recursive cycle |
| Function bodies | Exactly one block per function; return or trap terminator |
| Values | `u8`, `u16`, `u32`, `u64`, `usize`, `bool`; one scalar result |
| Effects | Pure computation and explicit trap only |
| Arguments | Up to six scalar arguments per function |
| Source budget | At most 64 operations, including at most 32 call sites |
| Expanded reference | At most 256 scalar operations and 128 call expansions |
| Machine image | Closed x86-64 ELF shared library, exact function and relocation inventory, one exported wrapper and the reviewed nonreturning abort import |

The verifier constructs an independent call-by-value source meaning. Each
invocation receives a fresh lexical environment. All arguments are resolved
before parameter binding; every result receives a new private name. Repeated
calls to the same helper and names that resemble verifier-generated identifiers
remain independent. A callee trap terminates its complete caller invocation.
This source expansion is part of the trusted checker implementation. It is not
invoked by the assembler, and the checker does not call the producer to decide
whether supplied bytes are correct.

The ELF binder extends the existing closed loader profile only for this explicit
layout. Every internal function and the entry wrapper must partition the whole
text exactly, object relocations must be resolved to the same final bytes, and
all calls must target reviewed internal symbols or the same immediate-bound
abort slot. Existing loader, dynamic lookup, memory permission and RELRO checks
still apply.

The independent machine model tracks the stack of actual call sites. A repeated
helper call is distinguished by its active call context. A return must restore
the exact active return address; recursion, an invalid return, or a cycle within
the same context is rejected. All stack accesses and final SysV preservation
remain subject to the original obligations. If every machine path faults, the
checker retains empty terminal coverage and reports the failing obligation with
a counterexample instead of manufacturing a terminal result.

## Proof meaning

The original five obligations remain: a satisfiable caller contract, no machine
memory-bound violation, SysV stack alignment and saved-register preservation,
terminal-model coverage for all inputs, and Core-to-final-image return/abort and
caller-byte equivalence. Scalar ABI input words are symbolic 64-bit values,
including arbitrary high bits for narrower source types. Passing reports bind
the original Core, supplied object, final image, checker source and solver
identities.

The checked property is for the complete exported invocation. It does not create
independent reusable proofs for arbitrary external callers of an internal
function. It excludes source branches, loops, recursive calls, multiple results,
borrowed and owned memory, signed integers, floating point, SIMD and concurrency.
The Python source-call expansion, machine and ELF models, Core verifier and
pinned Z3 implementation remain trusted. Hardware, loader and live-stack
assumptions remain. The profile does not prove those implementations correct and
does not authorize loading, execution or adoption.

## Explicit use

Supply a Core source and its already-produced object and final ELF bytes:

```sh
python3 -B tools/check_hia_safe_core.py \
  --source source.hepta --object candidate.o --image candidate.so \
  --profile-version 2 --artifact-layout hia.scalar-calls.elf.v1 \
  --output /tmp/hia-scalar-calls-proof-new
```

The output must be a new directory. The command captures immutable inputs,
retains SMT queries and the final report, and returns
`smt_validated_not_executed` only after all obligations pass. No compiler,
linker or generated machine code is invoked by this check command.

The library entry point takes the same exact supplied bytes:

```python
from hepta.hia_safe_core import SCALAR_CALL_LAYOUT, validate_safe_core_artifact

proof = validate_safe_core_artifact(
    core, object_bytes, final_bytes,
    profile_version=2, artifact_layout=SCALAR_CALL_LAYOUT,
)
```

## Agent discovery and the remaining tool boundary

`hia_describe` publishes this guide and a separate machine-readable
`scalar_call_validation` resource in the manifest and backend section. Read the
server-issued artifact references with `hia_read`. The metadata binds the actual
checker source, profile, limits, solver requirement, explicit Python arguments
and source-checkout CLI command. Discovery does not run the solver or candidate.

The metadata explicitly reports `available_via_hia_verify=false`. The current
Agent `hia_verify` service still accepts its original single-function native
proof profile. It cannot select this scalar-call layout or consume its standalone
reports for evaluation or adoption. A separate request selection, true exported
entry binding and independent receipt consumer remain required for that service
integration. Publishing this resource does not change the tool wire catalog,
deploy a runtime, or grant loading, execution or adoption authority. An Agent
with separately authorized Python or command execution can use the standalone
checker through the explicit interface above.

## Adversarial controls and CI

`tests.test_hia_safe_core_calls` covers repeated helpers at every admitted scalar
width, four nested functions with an entry last in source order, six permuted
arguments, checked narrowing and unconditional callee traps. It compares 256
source inputs against the independent ordinary Core VM and exercises identifier
capture and empty-callee expansion limits.
The pre-existing direct-call symbolic encoder is also exercised in a unit-level
all-input source-expansion comparison for seven examples; a mutated expansion
must yield a replayed counterexample. That encoder interprets original calls
directly and does not use this expansion as its source meaning. Its older public
v1-v7 proof contract remains unchanged and still refuses the original v8/v9
sources; this internal formula crosscheck does not grant that public profile a
new source-version qualification.

Joint mutations of both object and final image change a shared callee's add into
subtraction and redirect a stack store beyond the available caller stack. They
must fail semantic or memory obligations with a counterexample, after exact ELF
binding. A separately relocated recursive machine call passes object/image
identity and is then rejected by the machine call-context model. Default-profile,
source-recursion, extra-function and branching-source controls remain negative.
The formal workflow retains successful supplied artifacts, refuted artifacts,
queries, counterexamples and structural rejections.

```sh
python3 -B tools/run_hia_unittest_gate.py tests.test_hia_safe_core_calls
```
