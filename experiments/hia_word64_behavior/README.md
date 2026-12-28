# Current word64 complete-source target behavior

This development gate compiles complete legal HIA sources with the actual
current word64 owner, passes each actual product through the existing HIA
classic-ABI packer, and executes that admitted classic entry against fixed
independent byte oracles. It accepts original cold/current-generation, word64
object and G3 slot-packer evidence with explicit report digests. It accepts no
caller-selected executable, shortened source, custom input matrix or resource
override.

Adding these files or passing source tests does not establish native behavior.
Only a complete actual run can report
`CURRENT_WORD64_COMPLETE_CLASSIC_FINITE_BEHAVIOR_PASS`. That status concerns
these fixed finite inputs. It does not claim full-HIA completion, cold
qualification, all-input termination, arbitrary language coverage, valid
buffers above 4 GiB or guard-page qualification.

## Reused execution path

The orchestrator invokes the unchanged existing
`hia_word64_consumers/run_word64_consumer.py` and
`hia_word64_slot_bridge/run_word64_source_slot_bridge.py` in fresh processes.
Compilation and all 25 original ABI bridge controls remain in those drivers.
Their actual products are independently re-admitted with `admit_bridge` before
any target image is loaded.

The target helper reuses `OwnedRegion`, `disjoint`, `write_json` and
`NativeHiaJsonImage`. It adds a fixed classic-target call record and oracle
check; it does not implement another allocator, compiler, linker, slot packer
or code generator. Normal mutable-file reconciliation reuses the existing
`reconcile_mutable_files` and behavior call-selection helper. Expected SIGILL
and deep-recursion SIGSEGV use the original behavior owner predicates,
strengthened by binding the actual owner receipt, request and command.

All native compiler, packer and target child processes keep 20 wall seconds,
10 CPU seconds, 3 cleanup seconds, 256 MiB address space and 8 MiB stack.
Source authoring and complete predecessor admission remain parent work and
are explicitly outside that native-child budget, as in the original drivers.
Targets execute at most 128 fixed returning cases per owner, below the
existing 192-call inventory bound; every expected signal gets one owner and
one actual entry. No process deadline or buffer limit is increased.

## Seven complete source fixtures

| Fixture | Complete partition | Compile calls | Classic packer calls | Target entries |
| --- | ---: | ---: | ---: | ---: |
| v9 LE/BE word load/store | 3 complete functions / 3 modules | 8 | 25 | 1,027 |
| Self recursion returning u64 | Original complete source / 4 modules | 10 | 25 | 26 |
| Self recursion returning u32 | Original complete source / 4 modules | 10 | 25 | 26 |
| Mutual recursion returning u64 | Original complete source / 4 modules | 10 | 25 | 26 |
| Mutual recursion returning u32 | Original complete source / 4 modules | 10 | 25 | 26 |
| Self recursion returning bool | Original complete source / 4 modules | 10 | 25 | 26 |
| Mutual recursion returning bool | Original complete source / 4 modules | 10 | 25 | 26 |

The six recursion sources and their oracles come unchanged from
`recursive_bool_cases`. Each retains all 25 original normal inputs and its
separate depth-200000 process-failure input. These cover live caller locals,
swapped mutable formals, source reuse after recursion, full-u64 output bytes,
u32 normalization and bool results consumed by branches. The deep SIGSEGV is
reported as a process failure with confirmed cleanup and unchanged physical
buffers, not as successful termination or a proven fault location.

The word fixture starts from the existing complete three-function
`hia_word_memory_cases.foreign_program`. It retains all three functions and
all four direct v9 word operations. Its explicitly declared framing profile
uses eight wrapping index additions at known header positions 1..16, after
the complete 17-byte header check. Nine dispatch edges now carry the read-only
source alongside the two mutable buffers, in the same order as the entry.
The original fixture dropped that resource after decoding. Forwarding it
preserves the compiler's origin and alias checks without introducing any
extra reads or writes. The framing comparisons and the narrow effect
declarations of both helpers retain their original types.
The byte-result writer returns an unused
u64 zero instead of void, matching the current borrowed-call result profile.
Those adaptations are in the fixed fixture source and source facts; neither
checked-add support nor void-callee support is claimed. The four tested word
operations are not rewritten through helper calls or removed. The current
owner and its existing rejection behavior are unchanged.

The word matrix contains:

- 576 valid operations covering both byte orders, load and store, aligned and
  unaligned offsets, exact final words and sizes 8, 9, 15, 16, 31, 64, 4095,
  4096 and 4097.
- 280 explicit bit-pattern cases: every one of the 64 scalar bits and the
  fixed zero, boundary and mixed-bit values, for all four word operations.
- 103 returning refusals: all 17 short header lengths for each operation,
  all eight short result-buffer lengths for each operation, and three invalid
  tags. Both mutable buffers must remain exactly unchanged.
- 68 separate expected SIGILL entries for short target buffers, offsets with
  fewer than eight remaining bytes, offsets beyond the extent and full-u64
  offsets including `2**32`, `2**32 + 1`, `2**63` and `2**64 - 1`. Original
  guards and all target/result bytes must remain unchanged after cleanup.

This yields 68 source compilation calls, 175 classic-packer calls and 1,183
target entries: 1,109 successful native returns, including returning refusals,
and 74 expected signals. Shared predecessor/object/slot-packer builds are
admitted inputs and are not counted as new calls by this gate.

## Running the actual gate

Keep all original predecessor directories, inode custody and driver paths.
The compiler root must match the actual source map used by the original
current G3 chain. Run the gate from the same final driver tree used to produce
the word64 object and G3 slot packer. CLI logs belong outside the new evidence
directory.

```sh
/absolute/python3.14 -I -B \
  experiments/hia_word64_behavior/run_word64_behavior.py \
  --compiler-root /absolute/original/compiler-root \
  --baseline /absolute/original/cold \
  --baseline-report-sha256 ACTUAL_BASELINE_SHA256 \
  --generations /absolute/original/current-G3 \
  --generations-report-sha256 ACTUAL_GENERATIONS_SHA256 \
  --object /absolute/original/word64-object \
  --object-report-sha256 ACTUAL_WORD64_OBJECT_SHA256 \
  --packer /absolute/original/G3-slot-packer \
  --packer-report-sha256 ACTUAL_SLOT_PACKER_SHA256 \
  --output /absolute/fresh/word64-behavior
```

The gate retains each complete HIA source, original compile and bridge
directories, all owner receipts, pre-entry requests, physical mutable files
and normal return observations. Signal cases must have one pre-entry record,
the exact original signal and completed ECHILD cleanup, with no native return
record. The same physical guard and full-byte oracle checks run in the parent
after cleanup. No post-return source or RX claim is made for signal cases.

The source tree is a closed six-file inventory, separate from all existing
closed driver directories. Read-only `admit_behavior(context, folder,
report_sha256, object_folder, object_sha256, packer_folder, packer_sha256)`
re-admits every actual complete source and classic bridge and then every fixed
target group. It requires an actual independently admitted `CurrentG3` object.
Per-group trees are captured before physical reconciliation and retained
across raw-capture release. The existing 8192-file per-tree bound is preserved
by retaining separate groups; no aggregate-tree limit is widened.

## Lightweight source checks

```sh
/absolute/python3.14 -I -B \
  experiments/hia_word64_behavior/test_word64_behavior.py \
  --compiler-root /absolute/current/compiler-root
```

These checks verify full source legality and body-preserving partitions,
unchanged recursion fixtures, all fixed inputs and byte oracles, strict
request/source/custody refusals, original resource calls and real short Python
owner receipts that cannot be relabelled as target behavior. They neither
compile a native HIA image nor execute one. Actual native proof remains an
independent gate after the matching cold/current predecessors exist.
