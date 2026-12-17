# Exact full-compiler inventory against the unchanged v4 producer

This is an admission audit, not a full-compiler selfhosting qualification.
The source is `examples/hia_bootstrap/selfhost.hepta`, SHA-256
`aa97df7c4e635a6723ed4074f1b794ec8a2beab920754d055b8181ed94ac5b8c`.
It contains 126 functions, 1,515 blocks, 8,141 operations and 471,232 source
bytes. All 126 functions are reachable from `f0`; 45 functions have cyclic
control flow. The largest function has 64 blocks; the largest block interface
has 14 parameters; the largest function has 894 SSA definitions.

`audit_full_compiler_gap.py` verifies that source, independently regenerates
the existing v4 producer and compares its complete HIA bytes to the shipped
producer, and checks the retained `source_report.json`. It records every
original function, signature, call target, resource position, cast, offending
block/operation, dependency closure and candidate module budget in
`full_compiler_v4_gap.json`.

## Observed admission, including the failed initial model

The existing source/receipt/image-bound v4 native producer was invoked once
for each of the 126 original functions. Each packet contains its unchanged
body and the actual signatures of all its imported callees. These are internal
namespace exports, not callable public wrappers. **48 were accepted and 78
were rejected.** Accepted object files were retained, not linked or executed.
All calls used the existing 1 MiB input/output/workspace profile and 20-second
per-call child limit.

The first static classifier predicted 49 accepted functions. The actual native
run refuted that prediction for `f103` (`read_return_loans`): `b18`, operation
7, compares two booleans with `compare.ne`, but v4 only admits `u64` comparison
operands. It returned `0xffffffff` with workspace error 33. The original
`CLASSIFIER_MISMATCH` summary, executed classifier and receipts are preserved.
The corrected classifier was checked against all retained packets, receipts
and object bytes without making new native calls. Its 48/78 verdicts agree.
`full_compiler_v4_native_admission.json` records this reconciliation and the
original counterexample; it does not relabel the first run as a pass.

62 signatures fit v4. 57 bodies meet their own local rules. 48 functions also
have admissible immediate import signatures. Only 38 functions have an entire
dependency closure whose local bodies fit v4. These are different predicates;
none proves a complete linked compiler.

## Concrete missing semantics

| Layer | Actual obstruction | Required new behavior |
| --- | --- | --- |
| Resource signatures | 59 functions have two mutable resources; nine of these also have a read-only resource | Keep each external formal's identity separately; do not merge resources by type |
| Read-only helpers | `f33`, `f34`, `f115`, `f124` take a read-only resource without a mutable one | Admit that exact resource family |
| Mixed parameter positions | `f110` takes `(bool, mutbuf, u64)` | Track resource origin by formal position, including after a scalar |
| Entry result | `f0` takes `(readbuf, mutbuf, mutbuf)` and returns `u32`; all other functions return `u64` | Type the result, return store and public descriptor consistently |
| Operation families | 12 `buffer.len` and six `buffer.fill_range` operations | Emit length reads and checked range fills with the original effect and trap behavior |
| Cast pairs | 12 `usize -> u64` casts and one `u64 -> u32` cast, all wrapping | Preserve zero-extension and truncation for these exact pairs |
| Comparison operand type | `f103` has one boolean `compare.ne` | Admit boolean equality/inequality without admitting ordered boolean comparisons |
| Tail self call | `f45` calls itself once on its short-capacity path | Reuse the classic compiler's strict tail-self rule, including argument staging and immediate exact-result return |
| Public ABI and transport | v4 only exposes `(readbuf, mutbuf) -> u64` | Use a separately versioned three-resource/u32 profile in frontend, producer, linker, descriptor parser and caller |

The 24 actual operation families are recorded with counts in the JSON. Merely
implementing the two missing opcode names is insufficient. v4's two fixed
resource slots (`MBASE+96` for read-only, `MBASE+104` for mutable) and its block
and edge checks cannot distinguish the two mutable formal origins. 716 calls
in 68 functions also encounter a callee signature outside that profile.

The complete cast inventory is 82 `u64 -> usize`, 160 `u8 -> u64`, 26
`u64 -> u8`, 12 `usize -> u64`, and one `u64 -> u32`. The first three pairs
already fit v4. Target-language features such as owned buffers or chains are
handled as data by this compiler; they are not extra operation families used
by the compiler's own HIA implementation.

## Actual graph and bounded partitions

There are 1,805 call sites and 631 distinct caller/callee edges. The graph has
126 strongly connected components, each containing one function. **It is not
acyclic:** `f45` is a self-loop. Keeping a strongly connected component in one
module avoids a module cycle, but does not make that self call admissible to
the v4 object producer.

The deterministic candidates keep each original function name and body once.
They order components callee-first and place `f0` in the final module. The
original native HIA graph accepted both candidates. Every actual call target
and imported symbol was checked against the original functions: 1,805 calls
plus 67 imports for the two-module case, or 122 imports for four modules.
The returned orders were `[0,1]` and `[0,1,2,3]`. This checks graph policy; it
does not emit or execute the full compiler bodies.

| Partition | Module | Local functions | Imports | Function records | Blocks | Operations | Source bytes | Estimated frame bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 0 | 81 | 0 | 81 | 764 | 4,070 | 230,962 | 232,517 |
| 2 | 1 | 45 | 67 | 112 | 751 | 4,071 | 240,325 | 253,625 |
| 4 | 0 | 38 | 0 | 38 | 307 | 2,030 | 105,082 | 105,911 |
| 4 | 1 | 42 | 27 | 69 | 456 | 2,033 | 125,540 | 131,682 |
| 4 | 2 | 21 | 60 | 81 | 400 | 2,024 | 120,945 | 132,932 |
| 4 | 3 | 25 | 35 | 60 | 352 | 2,054 | 119,816 | 126,818 |

The original caps are 128 function records including imports, 1,536 blocks,
8,192 operations, 256 blocks per function, 16 parameters, 2,048 SSA slots,
262,144 Core nodes and 12,000 relocations. The monolith has only 2 functions,
21 blocks and 51 operations of headroom. The partition table fits the count
and frame caps, and the existing conservative relocation bound fits 12,000
for every candidate. Output machine-code sizes and new-profile Core-node
accounting have not been measured. The table must not be described as proving
that a v5 producer or native frontend will accept the candidates.

The graph encoder permits 1,024 modules, 1,024 functions, 4,096 imports,
16,384 call sites, 1,024 exports, and 8 MiB each for workspace JSON and fact
bytes. These candidates use 60,387/64,853 fact bytes and
1,181,448/1,184,886 workspace JSON bytes. The frontend separately has 8 MiB
JSON, 1,048,576 node and 128 depth limits; its actual candidate admissions
remain to be tested under the new signature profile.

## Minimal explicit v5 sequence

1. Add an experimental producer with different magic, flags and namespace.
   Track each resource by its original formal position through block
   parameters, edges and calls. Reject duplicated mutable origins, swapped
   origins at control-flow joins and resources manufactured from scalar data.
   Add the exact scalar/result forms, length/fill operations, casts and boolean
   comparison above. Reuse strict tail-self lowering; retain every original
   compiler body, including `f45`. Negative controls must include a self call
   followed by another operation, a return of a different SSA value, argument
   aliasing, and a changed resource origin on a back edge.
2. Give the public `(readbuf, mutbuf, mutbuf) -> u32` entry its own typed
   symbol, 16-byte-per-parameter slot descriptor, result code, profile version
   and ELF flags. v4 descriptor words 8..11 are `(2,16,1,14)` and its parameter
   codes are `(6,7)`; the new profile needs `(3,16,3,14)` and `(6,7,7)`.
   Its host caller must own three separate bounded regions, check actual
   non-overlap and preserve their lifetime through the call. The classic
   compiler's six-C-argument entry and a module's two-pointer slot wrapper are
   distinct interfaces and need an explicit adapter. Update the native
   frontend's typed imports and the linker/parser together. A new number in a
   descriptor cannot confer ownership or verification authority.
3. Generate the candidate objects with the real native producer, link them
   through the new native linker, and compare the resulting `f0` against the
   pinned classic native compiler on accepted and rejected inputs. Include
   output/workspace exhaustion, malformed Core, source mutation, aliasing,
   exact error values and trap-visible prefix writes. Preserve fixed limits.
   Only after this boundary works can a complete unchanged-limit cold run
   establish or refute full selfhosting. The existing failed cold result stays
   failed until an independently completed replacement passes.

None of this inventory extends the small scalar SafeCore proof to loops,
memory, the compiler, the graph interpreter or the native workers.

## Reproduction

Set `HIA_COMPILER_MODULE_V4_OUTPUT` to an explicit directory outside the repo.
Run `audit_full_compiler_gap.py --source-report <retained-source_report.json>
--output full_compiler_v4_gap.json --check` to regenerate and compare the
static report. For new native observations, use a new output filename without
`--check`, pass pinned `--native-object-selection` and
`--native-graph-selection` manifests, and a fresh `--probe-output` directory.
The optional `--observed-native` and `--reconciled-output` flags check retained
observations without invoking native code. The 2026-12-17 observation used
only `PATH`, `PYTHONDONTWRITEBYTECODE` and the explicit experiment-output
environment variable; raw receipts and the initial failed model are retained
with the evidence archive.
