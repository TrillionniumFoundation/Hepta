# Complete v9 word64 consumers from the current recursive/bool G3

This explicit profile retains the complete source and every original function,
SCC, CFG, operation, parameter, return, effect and resource-origin check. It
extends the complete recursive/bool **object owner** with v9 word access,
unsigned comparisons and two precise borrowed effect signatures. The actual final G3 graph, frontend and linker remain unchanged.
The existing frontend already transports v9 Core and renders its operations.

The new object is itself a complete HIA v8 program, compiled by the unchanged
current-G3 consumer driver in four modules. Its admission replays that original
report, process receipt, guarded mutable outputs, object files and linked ABI.
The new consumer cannot accept a caller-supplied executable or metadata-only
claim of a successful object build. The original complete 160-call G0–G3
lineage and source custody are retained and rechecked.


The explicit development consumer selects `object_precise_word64.hepta`.
The installed M0 to M3 producer keeps its previous `object_recursive_bool_word64.hepta`
and its original source and image identities. The author regenerates both
complete sources and both metadata documents. The 18-file development
inventory binds all four. Selection does not transfer a cold, installed or
behavior qualification between them.

## Exact change

The original 88 object functions retain their identities. Seven functions
change. `compile` reads the v8/v9 header into unused bytes in the existing
1 MiB workspace and enforces the original full import effect mask for v8.
`module_instruction` admits the two word-load spellings.
`module_value_operation` checks the existing resource origin, usize offset,
u64 result and read/trap effects. `borrowed_store_instruction` checks the
existing mutable origin, usize offset, u64 value and write/trap effects.

The v9 comparison path in `module_value_operation` accepts matching usize,
u8 and u32 operands with a bool result. It emits an unsigned comparison at
the operand width, followed by the original SETcc and zero extension. The
original u64 and bool rules remain in force, including equality-only bool
comparisons. Mixed operand widths and borrowed comparisons are rejected.

`module_frame`, `module_function` and `borrowed_signature` admit the following
two additional v9 signatures for internal definitions and imports.

| Parameters | Result | Exact effects |
| --- | --- | --- |
| readbuf, usize | u64 | read, trap |
| mutbuf, u64 | u64 | write, trap |

The original read/write/trap mask remains valid. The public wrapper still
requires that full mask. Each operation and callee must fit its caller's
declared effects. Resource origins and parameter types remain exact at
calls and block edges, including edges where one buffer stops being used.
One compiler helper emits the four word operations. All other complete
functions, including frame probes, normalization, relocation, effect
requirements and duplicate-alias checks, reproduce exactly.

Word access emits `offset <= extent`, followed by `8 <= extent - offset`.
Only after both guards may it form the address and read or write one unaligned
64-bit word. Big-endian operations use `bswap`. V8 word opcodes fail before
emission. The compiled target gains no helper call, stack frame, operation or
changed branch. This preserves the v9 operation's one-step VM meaning; a
source-to-source helper lowering would change call depth and fuel accounting.

The separate workspace accepts uniform v8 or v9 modules, preserves the selected
source schema, and checks the entire joined Core after the actual native graph
result and before any module frontend call. It retains the original capacities:
128 function/import records, 1,536 blocks and 8,192 operations per module;
2,048 SSA values and 256 blocks per function; 64 linked modules; and the original
allocation limits. Original v8 workspace and compiler defaults are unchanged.

## Source controls

Run without generating caches inside either pinned source inventory:

```sh
python3.14 -I -B experiments/hia_word64_consumers/test_word64_consumers.py \
  --compiler-root /absolute/Hepta
```

The controls reproduce the complete HIA object and all five workspace adapters,
execute the actual verified HIA emission helper with an independent instruction
byte oracle, check v8 refusal and sizing-only behavior, preserve a real complete
v8 partition byte for byte, and inspect all 64 canonical MCP roles / 62 unique
complete source files for body-preserving partition. They exercise version,
type, effect, borrow, source-inventory, request, owner-selection and native-call
count refusals. These controls do not assert native behavior qualification.

Regenerate source only with explicit authoring output outside the repository:

```sh
HIA_COMPILER_MODULE_V4_OUTPUT=/absolute/new-authoring-scratch \
HIA_COMPILER_MODULE_V5_OUTPUT=/absolute/new-authoring-scratch \
python3.14 -B experiments/hia_word64_consumers/generate_word64_object.py --check
python3.14 -B experiments/hia_word64_consumers/generate_word64_workspace.py --check
```

## Actual native acceptance sequence

Use the frozen compiler repository and its actual completed baseline and
recursive/bool generation evidence. All report/source digests are supplied
explicitly. Run each command with isolated Python in a fresh process so the
historical authoring adapters retain their original explicit output directory.

First, build the entire new object with final G3:

```sh
python3.14 -I -B experiments/hia_word64_consumers/build_word64_owner.py \
  --compiler-root /absolute/frozen-compiler \
  --baseline /absolute/original-baseline \
  --baseline-report-sha256 BASELINE_REPORT_SHA256 \
  --generations /absolute/current-recursive-bool-generations \
  --generations-report-sha256 GENERATIONS_REPORT_SHA256 \
  --output /absolute/new-word64-object
```

Next, select that actual object as the only replacement and compile its complete
v8 source again. Preserve the original module namespace and four-module split:

```sh
python3.14 -I -B experiments/hia_word64_consumers/run_word64_consumer.py \
  --compiler-root /absolute/frozen-compiler \
  --baseline /absolute/original-baseline \
  --baseline-report-sha256 BASELINE_REPORT_SHA256 \
  --generations /absolute/current-recursive-bool-generations \
  --generations-report-sha256 GENERATIONS_REPORT_SHA256 \
  --object /absolute/new-word64-object \
  --object-report-sha256 WORD64_OBJECT_REPORT_SHA256 \
  --source /absolute/driver-tree/experiments/hia_word64_consumers/word64_sources/object_precise_word64.hepta \
  --source-sha256 COMPLETE_WORD64_OBJECT_SOURCE_SHA256 \
  --namespace word64_object --parts 4 \
  --output /absolute/new-word64-selfhost
```

Re-admit both real compilations and strictly compare their complete source,
partition, Core, frontend packets, four object files, linked payload, ELF and
ABI. Equality is a measured acceptance condition, never an assumed property:

```sh
python3.14 -I -B experiments/hia_word64_consumers/verify_word64_selfhost.py \
  --compiler-root /absolute/frozen-compiler \
  --baseline /absolute/original-baseline \
  --baseline-report-sha256 BASELINE_REPORT_SHA256 \
  --generations /absolute/current-recursive-bool-generations \
  --generations-report-sha256 GENERATIONS_REPORT_SHA256 \
  --object /absolute/new-word64-object \
  --object-report-sha256 WORD64_OBJECT_REPORT_SHA256 \
  --selfhost /absolute/new-word64-selfhost \
  --selfhost-report-sha256 WORD64_SELFHOST_REPORT_SHA256 \
  --output /absolute/new-word64-fixed-point
```

Then compile actual complete consumers, including the current input diagnostic
and complete MCP response schema. The source-pinned counts and unchanged
four-module capacity checks are recorded in the
[current author closure](../../docs/HIA_MCP_CURRENT_AUTHORS_V1.md).
Retain every original function, word operation and actual source digest:

```sh
python3.14 -I -B experiments/hia_word64_consumers/run_word64_consumer.py \
  --compiler-root /absolute/frozen-compiler \
  --baseline /absolute/original-baseline \
  --baseline-report-sha256 BASELINE_REPORT_SHA256 \
  --generations /absolute/current-recursive-bool-generations \
  --generations-report-sha256 GENERATIONS_REPORT_SHA256 \
  --object /absolute/new-word64-object \
  --object-report-sha256 WORD64_OBJECT_REPORT_SHA256 \
  --source /absolute/current-sources/examples/hia_bootstrap/mcp_input_diagnostic.hepta \
  --source-sha256 COMPLETE_SOURCE_SHA256 \
  --namespace input_diagnostic --parts 4 \
  --output /absolute/new-input-diagnostic
```

Each compilation retains one original 20 wall / 10 CPU / 3 cleanup second
process, 256 MiB address space and 8 MiB stack. Whole lineage admission and
initial partitioning retain their parent scope and are timed separately. A
timeout is not enlarged to convert refusal to success. Actual process ownership
and mutable-file/product reconciliation precede the success report.

`word64_admission.admit_consumer` independently re-admits a resulting internal
slot image without loading it. A classic six-argument wrapper still requires
the existing HIA source packer with its original 25 controls and a profile-aware
target admission. Compile-only and fixed-point reports do not claim target
execution, native behavior, cold/default selection, installed-wheel ownership
or a complete HIA product. Native exact-byte, full-width-offset, short-buffer,
no-partial-store, readonly/type/alias refusal, recursion/bool regression and
complete service-family execution gates remain required before those claims
or ordinary selection change.
.
