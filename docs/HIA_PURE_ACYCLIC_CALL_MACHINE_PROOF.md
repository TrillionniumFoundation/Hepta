# Independent machine proof for a pure acyclic call closure

## Status and authority

This is a separate, explicitly hosted checker for supplied x86-64 machine bytes.
It closes the missing semantic model for a bounded multi-function Core closure:
each internal function and the public wrapper are checked against original Core
for every admitted input. It also provides a fresh-proof Linux observer of the
actual mapped bytes of every callee.

It does **not** publish `lowering_refinement` through the installed HIA MCP
service. It does not grant evaluation, adoption, installation or execution
authority. The existing single-function checker and native service continue to
refuse this new domain until their HIA-owned implementation and fresh certificate
wire are integrated. In particular, a saved Python report is not an authority
input to native `hia_verify`.

The workspace composition in Hepta #1020 and Runtime #296 must still report
HOLD while the installed native proof route rejects internal calls. Encoding
checks and finite execution do not replace this condition.

## Inputs and independently checked facts

`validate_call_artifact(document, object_bytes, final_bytes, export=...)`
accepts complete immutable supplied ELF bytes and a separately verified Core
document. It never invokes the compiler or linker and never consumes a
producer-supplied semantic summary or symbol map.

| Layer | Checked fact |
| --- | --- |
| Core | Explicit Core v1-v8, one exported entry, a complete reachable pure unsigned scalar call closure, no recursive call or cyclic control flow |
| Object | Exact closed section/symbol inventory, a complete non-overlapping partition into local internal functions and one public wrapper, and exact E8 rel32 relocations |
| Final ELF | Native-owned ELF layout, exact resolved text, exact public symbol and hash lookup, all executable bytes, one immediately bound abort import, non-executable stack and a read-only-after-relocation GOT |
| Internal ABI | RDI points to canonical input words and RSI to one output word; declared vectors are aligned, disjoint, within caller authority and outside every active return slot |
| Machine | Independent byte decoding, original instruction semantics, exact call targets, a separate frame and visited set per activation, exact return site and restored RSP/callee-saved registers |
| Semantics | Separate quantified proof of each real internal function and the public SysV entry against original Core |
| Actual Linux mapping | Sealed descriptor identity, actual public entry/load bias, complete RX mapping, every callee extent, and the resolved read-only abort slot |

The native-owned shared layout reserves one bounded RW zero-fill page for
dynamic/GOT data. The new binder admits that precise non-executable geometry;
the previous single-function ELF policy is unchanged. There are no startup
hooks, symbol interposition imports beyond the stated abort assumption, writable
executable segments, extra executable bytes, indirect calls or relocation
exceptions.

The binder derives the internal symbol-to-Core correspondence from the complete
object symbol table and original Core order. It then proves each body
independently. Changing object and final bytes consistently does not bypass the
semantic comparison.

## Bounded profile

The profile admits 2–8 reachable Core functions, at most six unsigned scalar
arguments and one unsigned scalar result per function. Types are `u8`, `u16`,
`u32`, `u64`, `usize` and `bool`. Each function has at most 16 acyclic blocks
and 64 operations, with at most 256 operations and 32 call sites in the closure.
The scalar operation set is the existing baseline Safe Core set, excluding
buffers, with direct `call` added. Effects are empty or `trap`.

The model bounds internal call depth to eight, Core expansion to 64, machine
text to 64 KiB, the live stack to 16 KiB, machine paths to 4096 and accumulated
machine steps to 65536. The default whole-proof deadline is 15 seconds; callers
may request 100–60000 ms. Exhaustion, an unsupported instruction or a failed
obligation refuses the artifact. These are bounds of this new profile; no
existing release, cold, acceptance or benchmark budget is changed.

Repeated calls to the same function are admitted because the active frame has
its own visited set. Recursion is rejected before proof. Every branch/fallthrough
stays in its actual function, and every call names an exact internal entry or
the reviewed abort trampoline.

## Five obligations for every real function

For each private function, and then for the public wrapper, the checker asks the
same five kinds of questions used by the original supplied-byte proof:

1. The caller contract is satisfiable.
2. No admitted input can access memory outside the permitted stack/vector ranges.
3. No admitted input can violate stack alignment, exact return or register preservation.
4. All admitted inputs reach a covered terminal source and machine outcome.
5. Source and actual machine returns, abort behavior and permitted memory agree.

The first query must be SAT; the four violation queries must be UNSAT. Two
internal functions plus a public wrapper therefore require 15 completed
obligations. Three internal functions plus a wrapper require 20. The public
proof quantifies all ABI input bits and includes the actual wrapper's type
normalization. Private-entry proofs explicitly require canonical typed words.

The Core model follows original Core calls. The machine model executes the
actual bound calls and frames. No compiler transformation, canonical byte
re-emission, trusted callee summary or finite-input truth table is a proof
premise. SAT counterexamples are returned with the rejecting exception and
retained in the report and query result.

The checker identifies its executing source closure and the pinned Z3 4.15.4
binding/native library before and after proof. This remains an explicit trust
boundary: the Core verifier, independent ISA/ELF/frame models, source identity
monitor, pinned solver and host are trusted. The complete ISA and host are not
kernel-proved. The caller must supply a live aligned stack; abort is nonreturning;
concurrent code mutation, hostile interposition, signals, timing and side
channels are outside the proof.

## Actual loaded bytes

`validate_loaded_call_artifact(..., fd, entry, export=...)` performs a fresh
semantic proof and independent file binding. It accepts no serialized proof
receipt. The caller must also validate before `dlopen`, since this operation
receives a handle that is already loaded.

On Linux x86-64 it duplicates the retained descriptor, requires all four memfd
seals, compares complete sealed bytes to the proof input, derives the load bias
from the actual public function pointer and reads `/proc/self/maps` and
`/proc/self/mem`. It checks the complete RX segment, every internal function and
the public wrapper, mapping device/inode/offset/permissions and actual abort GOT
resolution. Those observations are rechecked before return. The operation does
not itself invoke the entry.

The execution test calls the correctly proved u8 function 256 times and observes
the mappings again. Those executions validate the actual ABI path; the quantified
proof establishes semantics for all admitted words. A negative control then
changes a private callee through a private COW mapping while leaving the sealed
file unchanged. A fresh proof of file bytes still succeeds, but actual loaded
byte comparison rejects. The mutated entry is never invoked and the original
byte and RX permissions are restored.

## Implemented controls

The 15 tests in `tests/test_hia_safe_core_calls.py` cover the following distinct
risks:

- Two functions, repeated callees and nested acyclic calls; all five obligations for every body.
- All-input u16/u32/u64 proofs, plus a callee with conditional return/abort and a wrong trap boundary.
- Incorrect private return values, including a caller whose compensation makes the public result appear correct.
- Wrong call destinations after consistent object relocation and final displacement mutation.
- Return-slot writes, return-slot argument aliases, clobbered saved registers and misaligned call stacks.
- Source recursion and machine control cycles, unreviewed loader hooks, wrong function extent and writable executable segments.
- Proof with producer entry points disabled, and unchanged rejection by the old single-function profile.
- Fresh sealed-image/mapping proof, 256 real native ABI executions and a private loaded-callee COW mutation.

The test fixture producer is the existing **Python direct reference emitter**
followed by the actual retained **HIA shared linker executed in its Core VM**.
Neither producer is trusted by this checker. This is not yet qualification of
the installed native compiler or linker. The workflow and physical receipts
state this explicitly.

## Reproduction and retained evidence

The workflow `.github/workflows/hia-pure-call-proof.yml` checks the exact reviewed
head on Ubuntu x86-64, uses Python 3.12.14 and `z3-solver==4.15.4.0`, requires all
15 tests with no skips, and uploads the source/tree identity, complete reports,
test log, exact SMT query files and their results. It is a new isolated gate;
the original acceptance and 557-test final-machine gate are unchanged.

With the pinned Linux solver environment:

```sh
export HEPTA_CALL_PROOF_OBSERVATIONS=/fresh/artifacts/observations.json
export HEPTA_CALL_PROOF_QUERIES=/fresh/artifacts/queries
python -B -m unittest tests.test_hia_safe_core_calls -v
```

Use a fresh query directory: individual proof directories must not already
exist. Without these environment variables the tests still execute every proof,
but only their normal unit-test output remains after temporary files are removed.

Physical development runs used the named ROG Linux x86-64 host and the exact D
base `ebda1a557767bafa4a81de784ba4bd1b45ac0fcc` plus the new files. Initial
13-test controls passed in 2.612 seconds. Adding the return-vector authority and
callee branch/trap controls yielded 15 tests in 2.818 seconds. The subsequent
retained-query run passed 15 tests in 2.856 seconds and preserved 218 SMT queries.
The checked-in physical receipt binds the final source files and final
retained-evidence run in [the physical receipt](receipts/hia-pure-call-proof-rog-20261202.json).
The final run, including retained SAT counterexamples, passed all 15 tests in
3.030 seconds (job `1a237d6d8e3-e37d-e7e`), retaining 218 exact SMT queries.
Earlier receipts remain on the host and are not presented as results for changed
source bytes.

## Remaining HIA-owned work

The existing native path has precise refusal points:

| Existing owner | Current restriction | Needed implementation |
| --- | --- | --- |
| `tools/generate_hia_safe_core_binder.py` | At most two function records and a fixed one-helper relocation inventory | Independently bind every real body, target, public symbol and complete executable mapping for the new closure |
| `tools/generate_hia_safe_core_machine_observe.py` | `count = 2 - direct` and a single root ABI wire | A versioned complete closure/entry/frame request with strict bounds |
| `tools/generate_hia_safe_core_x64_decode.py` | One root frame and a global visited bitmap in machine projection | Per-activation call frames and independent internal vector ABI/return obligations |
| `tools/generate_hia_core_proof_wire.py` and `tools/generate_hia_supplied_safe_core_proof.py` | Single Core subject and five-obligation receipt | Original Core call projection and a complete per-function obligation inventory |
| `tools/generate_hia_worker_machine_replay.py` | Existing exact single-subject native certificate protocol | Fresh source-bound native closure certificate and strict service replay validation |

The existing native scalar-call projector already supplies useful Core DAG
machinery, but that alone proves neither native calls nor loaded machine bytes.
The next implementation must bring the independently bounded call/frame model
and per-function evidence through these owners and then run Runtime #296 against
the **same installed package**. Hosted Z3, Python semantic evaluation or this
receipt must not silently become an installed-native fallback.
