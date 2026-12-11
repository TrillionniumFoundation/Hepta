# Independent proof of a selfhost scalar shared image

`hepta.hia_safe_core.validate_selfhost_scalar_artifact` validates supplied Core,
object and final shared-library bytes under the explicit profile
`hia.safe-core.unsigned-acyclic-selfhost-scalar.no-import-elf.x86_64.v1`.
The checker does not run a producer or accept a producer receipt as a proof.
It independently decodes the actual final x86-64 text and compares its symbolic
behavior with the admitted Core model using the pinned Z3 implementation.

The existing direct Safe Core entry point and abort/PLT ELF profile retain their
original default acceptance rules. The new decoder forms require the explicit
selfhost scalar profile.

## Admitted scope

The source must be explicit primitive Core v8, with exactly one function and one
scalar result. Parameters, block parameters and operation results must be
`u8`, `u16`, `u32`, `u64`, `usize` or `bool`. At most six scalar parameter words
are admitted. The function has no declared effects or borrowed ranges, uses an
acyclic control-flow graph, and contains only the selected unsigned wrapping,
bitwise, Boolean, comparison, wrapping-cast and selection operations. Checked
arithmetic, checked casts and trap terminators remain outside this profile.

The API shares `_selfhost_scalar_profile(checked)` with explicit proof consumers.
The report's limits, assumptions, claims and unproved obligations are exported
as `SELFHOST_SCALAR_LIMITS`, `SELFHOST_SCALAR_ASSUMPTIONS`,
`SELFHOST_SCALAR_CLAIMS` and `SELFHOST_SCALAR_UNPROVED_OBLIGATIONS`.
The existing source-model budgets remain: one function, at most 16 blocks and
64 operations. The independent machine model bounds complete text to 64 KiB,
the active stack to 16 KiB, paths to 4,096 and symbolic steps to 65,536.

## Binding the bytes the loader uses

The no-import ELF binder parses both supplied files. The object must contain
the null symbol, its text-section symbol and exactly one exported wrapper.
Its relocation section must contain zero entries. The anonymous body starts
at text offset zero; the wrapper exactly covers the remaining suffix.

The final library must have exactly the reviewed read-only metadata, one RX
text load, the empty unwind range and a writable dynamic table protected by
the effective RELRO page range. The complete RX range must equal the complete
object text. Both symbol hash tables must resolve precisely the checked export.
The null/export dynamic-symbol order, symbol and string table addresses and
sizes, program headers, permissions, dynamic tags and termination are checked
against their actual file-backed loader mappings. Imports, dynamic relocations,
startup hooks, version redirects, extra executable bytes and unknown loader
authority are rejected.

The full text is decoded, including unreachable bytes. Exactly one wrapper
direct call must enter the anonymous body at offset zero. Branches cannot cross
the body/wrapper boundary. Symbol names and maps supplied by a producer do not
replace these byte checks.

Three additional instruction forms are admitted only by this decoder profile:

| Exact form | Independent meaning |
| --- | --- |
| `48 8b 04 24` | Read eight bytes at the current RSP into RAX; the ordinary stack-access bounds apply. |
| `48 25 imm32` | AND RAX with the immediate sign-extended from 32 to 64 bits; update the modeled integer flags. |
| `89 c0` | Copy EAX to itself, zero-extending its low 32 bits into RAX without changing flags. |

The accumulator-immediate semantics follow the REX.W form in the Intel AND
instruction specification. The SysV AMD64 integer argument registers are
RDI, RSI, RDX, RCX, R8 and R9. The proof leaves bits above a declared narrow
scalar width arbitrary; it does not assume that callers zero them.

Primary references: [Intel instruction reference, Volume 2A](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf),
[Intel basic architecture, Volume 1, section 3.4.1.1](https://www.intel.com/content/dam/develop/external/us/en/documents-tps/253665-sdm-vol-11.pdf),
and [System V AMD64 ABI processor supplement](https://gitlab.com/x86-psABIs/x86-64-ABI/-/blob/master/x86-64-ABI/low-level-sys-info.tex).

## Proof obligations and limits

The proof requires a satisfiable caller contract, then UNSAT for each of four
violation queries: machine memory-access bounds, SysV stack alignment and
preservation, missing terminal outcomes, and disagreement between Core and
the final machine image's return/abort/caller-byte behavior. In this source
profile no Core abort or foreign-memory effect is admitted. Successful results
therefore establish return-value refinement and unchanged caller bytes within
the stated independent model.

The report binds the exact Core, object and final-image digests, the checker
source inventory, the actual loaded solver implementation, all five SMT query
digests and their results. A simultaneous wrong arithmetic edit to both object
and final image passes byte equality but is still refuted by the independent
semantics. The tests also reject loader redirection, changed lookup tables,
unbound executable text, invalid call targets, stack violations and saved-register
corruption. A fresh consumer test prohibits importing or executing producers
while obtaining a positive proof.

The caller must supply a live, nonwrapping SysV stack with the declared available
space. The inspected loader behavior, independent Python models, Core verifier
and pinned Z3 are trusted. Their complete refinement to hardware is not proved
by a proof-assistant kernel. Concurrency, signals, hardware faults, stack
exhaustion, timing, side channels and arbitrary native callers remain outside
the claim. A receipt does not grant execution authority or qualify service
evaluation, adoption or rollback.

## Entry budget and API

The new entry point starts one fixed wall-clock budget at entry. Core admission,
source identity, ELF decoding, solver loading and identity, symbolic modeling,
query construction and retention, solving, final identity checks and report
construction consume that same budget. After materializing each query the
solver receives only the then-remaining milliseconds. Results arriving after
the budget, including otherwise successful query results, cannot publish a
complete proof. Unknown and incomplete diagnostics carry no successful claims.

This is a checked cooperative deadline, not an OS hard-real-time or preemption
guarantee. Reports distinguish `total_wall_seconds` from
`model_elapsed_seconds`; `elapsed_seconds` retains the model-stage meaning.

```python
import json
from pathlib import Path
from hepta.hia_safe_core import validate_selfhost_scalar_artifact

report = validate_selfhost_scalar_artifact(
    json.loads(Path("program.core.json").read_text()),
    Path("program.o").read_bytes(),
    Path("program.so").read_bytes(),
    timeout_ms=15000,
    query_directory=Path("new-proof-queries"),
)
```

The query directory must be new. Unsupported input, a refutation or an expired
budget raises a rejection rather than returning a successful report. A service
consumer must separately bind its exact subject and proof contract before
exposing this result through an agent API. The formal CI keeps its original
eight test modules and runs `tests.test_hia_safe_core_selfhost` in addition.
