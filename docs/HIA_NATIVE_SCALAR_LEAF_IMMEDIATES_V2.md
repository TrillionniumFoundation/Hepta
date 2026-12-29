# HIA-owned scalar leaf immediate forms v2

This is a separate, explicitly selected native producer for the already defined
`hepta.hia.scalar-leaf-plan.v2` semantics. The HIA program checks the complete
frame, register lifetimes and immediate choices before writing the instructions
and ELF object. The original v1 API, frame, manifest and output behavior remain
separate. No new MCP profile or default compiler selection is introduced.

## Candidate status and required qualification

**HOLD:** the implementation remains an unqualified candidate until the full
current-source cold gate and all native/installed consumer gates below pass.
The source controls do not grant an executable producer any authority.

The first local pre-publication snapshot, tested on 2026-12-13 with CPython
3.12.16, passed its nine source controls but reached the unchanged 180-second
cold deadline. Its process owner reported `QUALIFICATION_TIMEOUT`; cleanup
completed within the original three-second limit and observed `ECHILD`.
The phase index had 36 of 38 phases completed, zero recorded exceptions and
the final explicit-trap pair not yet collected. This is a failed cold attempt,
not partial qualification. No native v2 builder, payload execution or installed
consumer result is claimed from it. The retained failed report has SHA256
`fbacadb56833a4a08fe3a04d346ee08e6e9ad8b335b2170ad3612c8acaffc049`;
its source-manifest digest is
`f5f953250310232a5c0bdb271edceb3ca3b9a726da7fe8942707881a7c69180b`.
The latter identifies that attempt, before this status paragraph was added.

This change does not add cold-qualification families or change their cases,
budgets, workers or compiler sources. It enrolls the new files in the source
inventory and adds a separate post-cold native leaf gate. The timeout alone
does not identify its performance cause. A fresh CI run with the declared
CPython 3.14.10 environment must qualify the exact submitted source; a previous
revision's passing report cannot substitute for that result.

## Accepted source and choices

The input has the same finite Core scope as the standalone v1 leaf: one u8
parameter and result, no effects, one straight-line block and at most 64
operations. Constants, wrapping add/subtract/multiply, bitwise and/or/xor/not
remain the complete operation set. The caller assigns r8, r9 or rdx to every
SSA definition. Inclusive liveness still includes embedded constants; this
producer does not allocate registers or discover profitable rewrites.

Every constant explicitly chooses `materialize64` or `embedded_only`. Every
nonconstant operation explicitly chooses `register`, `rhs_simm8` or
`rhs_simm32`. Immediate forms are accepted only for add/subtract/and/or/xor
with an actual earlier constant as the right operand. The exact literal range
is 0..127 for the signed 8-bit form and 0..255 for the signed 32-bit form.
High u8 values are never silently reinterpreted as negative 8-bit immediates.

An embedded constant may be unused, or used solely as an explicitly selected
immediate right operand. It cannot be returned, used on the left, or consumed
by a register-form instruction. These rules are checked by HIA from the frame;
the host serializer does not supply a liveness or constant-use certificate.

Register-only v2 choices produce the same instruction/object bytes as v1.
Immediate forms may reduce those bytes. That fact does not establish a runtime
speedup, net Agent benefit, or superiority over C++ or Rust.

## Explicit construction and call

The builder requires the original successful cold qualification for the exact
current source closure and its actual B3 compiler. A predecessor source report
or development-only compiler is refused. The original 180-second qualification
and 3-second cleanup limits remain unchanged.

```sh
python -B -m tools.generate_hia_scalar_leaf_immediates_native --check
python -B tools/replay_hia_selfhost_cold.py --output /new/cold.json
python -B tools/build_hia_scalar_leaf_immediates_native.py \
  --compiler /new/cold.cold/qualification.evidence/B3.image.bin \
  --cold-report /new/cold.json --output /new/leaf-v2-producer
```

Both the flat producer and syscall-only executable are emitted by HIA from
the committed HIA source. The source's explicit delivery header is the only
change for executable construction; the host does not encode the object.

```python
from hepta.hia_scalar_leaf_immediates_native import emit_native_scalar_leaf_immediates

image = emit_native_scalar_leaf_immediates(
    core,
    machine_plan=explicit_v2_plan,
    manifest="/new/leaf-v2-producer/producer-manifest.json",
    manifest_sha256=operator_selected_manifest_sha256,
    timeout_seconds=10.0,
)
```

The manifest schema is `hepta.hia.native-scalar-leaf-producer.v2`; the producer
profile is `hepta.hia.native-pure-u8-leaf-producer.x86_64.v2`. Passing the v1
manifest to this API, or the v2 manifest to the v1 API, is refused. There is no
fallback. The sole original deadline covers Core admission, source/executable
capture, native execution, output inspection and final source readback.
The v1 API and wire semantics remain unchanged; source custody is still exact.
Upgrading to changed adapter sources invalidates older source-bound manifests.
Both v1 and v2 producers must be rebuilt and pinned against successful cold
evidence for the final installed source, rather than reusing a predecessor pin.

## Build a verified Linux x86-64 shared object

For one public primitive Core v8 leaf, supply the v2 plan and producer pin
explicitly. Use a new output path in an existing directory. The standalone
builder rejects ambient HIA producer manifests and active compiler selections.

```python
from hepta.hia_scalar_leaf_native_shared import build_verified_native_scalar_leaf_immediates

receipt = build_verified_native_scalar_leaf_immediates(
    core, "/new/leaf.so",
    machine_plan=explicit_v2_plan,
    manifest="/new/leaf-v2-producer/producer-manifest.json",
    manifest_sha256=operator_selected_manifest_sha256,
    query_directory="/new/leaf-queries",
)
```

GNU ld links the native HIA object once. The independent checker reads the
actual object and final ELF with the immediate instruction profile. The
builder checks the Core, plan, producer capture, image and five proof results
before and after publication. When a query directory is supplied it also
rechecks each retained SMT query against its digest. The v2 build receipt
records the selected instruction profile and the producer and image digests.
The builder does not load or call the leaf. The v1 API remains separate.

## Wire and object boundary

The 64-byte header contains eight little-endian u64 words. Its magic is
`HIALFV02`, with version 2. Operation count, returned value ID, export-name
length, input register and the two zero reserved words retain their v1 layout.
Each operation remains a 64-byte record; the export bytes immediately follow
the exact record inventory. There are no trailing bytes or automatic fields.

| Record word | Meaning |
| --- | --- |
| 0..4 | Opcode, destination register, lhs ID, rhs ID, literal; same as v1 |
| 5 for a constant | 0 = materialize64; 1 = embedded_only |
| 5 for another operation | 0 = register; 1 = rhs_simm8; 2 = rhs_simm32 |
| 6, 7 | Zero |

The HIA program validates all records before writing output. Error statuses,
the 4096-byte output/workspace minimum, 64-operation maximum, exact ELF object
layout, no imports/relocations and nonexecuting stack note retain the v1
meaning. Larger caller buffers preserve their unused tails.

The result's `scalar_instruction_profile` is
`hia.safe-core.pure-u8-scalar-leaf.immediate-alu.v1`. Independent consumers must
pass that explicit profile and `LEAF_LAYOUT` to the existing supplied-byte
checker. This is a separate policy from the canonical selfhost shared layout.
An emission receipt alone never authorizes loading or execution.

## Verification and remaining owners

The new native test gate builds the actual HIA producer from matching cold
evidence. Its positive programs are linked with GNU ld, checked through the
independent Core/ISA SMT models, and bound to their full live executable mapping
before and after calls. Consumers observe the complete 64-bit RAX for every
u8 input and four upper-bit argument patterns. Native raw-frame controls check
invalid form combinations and output preservation. V1 regression gates remain.
The installation control builds an sdist, builds and installs its wheel, then
emits, proves and calls a v2 program outside the checkout. It forbids authoring
tool imports and verifies that every imported HIA module and the producer
source asset came from that installation.

```sh
HEPTA_HIA_SOURCE_BUILD_COLD_REPORT=/new/cold.json \
  python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_scalar_leaf_immediates_native
```

Optional `HEPTA_HIA_LEAF_V2_EVIDENCE` selects a new directory for retaining the
actual producer, linked objects and proof-query bytes. The test supervisor
rejects skips and incomplete suites; source generation alone is not native
qualification. Test outcomes belong to their recorded source and environment.

The public Core verifier, Python object transport and code custody, builder,
GNU linker, SMT implementation/model, loader, operating system and hardware
retain their declared trust boundaries. Source hashes and the compiler fixed
point do not prove universal semantic correctness. This finite producer does
not close general backend, cross-platform, whole-worker selfhosting, arbitrary
memory safety, concurrency or whole-language proof obligations.
