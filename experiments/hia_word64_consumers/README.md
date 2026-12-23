# Complete v9 word64 consumers from the current recursive/bool G3

This explicit profile retains the complete source and every original function,
SCC, CFG, operation, parameter, return, effect and resource-origin check. It
extends the complete recursive/bool **object owner** to accept v9 word loads
and stores. The actual final G3 graph, frontend and linker remain unchanged.
The existing frontend already transports v9 Core and renders its operations.

The new object is itself a complete HIA v8 program, compiled by the unchanged
current-G3 consumer driver in four modules. Its admission replays that original
report, process receipt, guarded mutable outputs, object files and linked ABI.
The new consumer cannot accept a caller-supplied executable or metadata-only
claim of a successful object build. The original complete 160-call G0–G3
lineage and source custody are retained and rechecked.

## Exact change

The original 88 object functions retain their identities. Nine functions change.
`compile` reads a v8/v9 header into unused bytes in the existing 1 MiB workspace;
`module_instruction` admits the two word-load spellings;
`module_value_operation` checks word-load operands and also admits same-type
unsigned `usize`, `u32` and `u8` comparisons through the existing unsigned
comparison instruction sequence; and `borrowed_store_instruction` checks word
stores. One compiler helper emits the four word operations.

`module_frame` and `module_function` admit only subsets of the existing
`read`, `write` and `trap` effects for internal functions and imports, including
pure functions. Every memory operation still requires its original effects;
every local or imported call still requires the callee's effects to be included
in the caller's effects. Allocation and unknown effects remain refused. The
public entry still requires `(readbuf, mutbuf, mutbuf) -> u32` and all three
effects.

`signature_resources`, `resource_block` and `resource_edge` allow a block to
discard the signature's single readonly capability. Both mutable capabilities
remain mandatory in their original order and retain their unique original
formal origins on every predecessor edge. An absent readonly origin keeps the
original invalid mapping, so subsequent use or reintroduction fails. This does
not add general resource phi selection or mutable-capability disposal.

Narrow comparison inputs retain the original load, cast, arithmetic and call
normalization. Internal scalar parameters must come from actual typed calls;
the public resource entry does not admit caller-supplied narrow scalar lanes.
Bool still supports only equality and inequality, and the existing internal
return-type restrictions remain unchanged. All other complete functions,
including recursive calls, slot staging, normalization, frame probes,
relocations and duplicate-alias checks, reproduce exactly.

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

## Native effect, type and resource controls

The component qualifier executes the complete HIA compiler against 142
admission cases: pure and known effect subsets, missing read/write/trap,
callee effects exceeding the caller, imported effects, alloc/unknown effects,
invalid memory operands, same-type unsigned comparisons, bool/resource
refusals, and readonly capability loss across multiple predecessor edges.
Eighteen unchanged cases compare complete object bytes to the reproduced
original word64 compiler.

It also executes 27 complete target groups with 1,378 boundary inputs.
Zero, maximum values, both sides of the high bit and wrapping arithmetic
exercise byte/word loads, casts, literals, typed parameters and u32 call
results. The readonly cases retain both mutable backings and execute the
compiled control flow. The target child checks exact sealed image bytes,
complete private RX mappings, return values, descriptors and all guarded
backings before and after each entry.

```sh
python3.14 -I -B experiments/hia_word64_consumers/qualify_word64_effects.py \
  --compiler-root /absolute/Hepta \
  --output /absolute/new-word64-native-controls
```

Only the initial B0 seed uses the host machine emitter. HIA produces B1/B2,
both complete object compilers and all tested objects. This independent
component gate uses the system GNU assembler/linker for a fixed two-pointer
test adapter and mechanical ELF relocation; those tool bytes are recorded.
It does not select that linker into the product. Each native owner retains
20 wall / 10 CPU / 3 cleanup seconds, 256 MiB address space and an 8 MiB
stack. Source controls and this component gate do not replace the complete
CurrentG3, original finite-behavior, 62-source consumer, 25-call bridge,
35-call packer or actual service gates below.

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
  --source /absolute/driver-tree/experiments/hia_word64_consumers/word64_sources/object_recursive_bool_word64.hepta \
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
and the complete MCP response schema. Derive their counts from the frozen
source; retain every original function and the actual source digest:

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

### Whole RX custody regression

The independent `word64-native` CI job executes
`qualify_word64_effects.py` with its complete 191 compiler calls, 142 admission
cases, 18 legacy byte comparisons, 27 target groups and 1,378 native entries.
It then passes that run's actual `report.json` to
`qualify_word64_custody.py --compiler-root SOURCE --component-report REPORT
--output FRESH_DIRECTORY`.

The second gate binds the same physical source roster, original target compiler
output, original target owner and all 64 u8-cast return observations. Its new
owned child loads that run's complete sealed u8-cast ELF and checks all 18
custody cases, including an actual private RX-page mutation past `p_filesz`,
wrong device/inode/offset, extra executable aliases and a changed actual entry
address. It also rejects IFUNC, undefined and out-of-range symbols. It never
calls the target entry. The original 20-second wall, 10-second CPU, 256-MiB
address-space and three-second cleanup limits remain fixed. Original reports,
requests, owners and raw streams are retained separately for both gates.

## Optional complete frontend for import-effect subsets

The default word64 consumer keeps the original recursive/bool frontend,
including its requirement that every import declares all three effects.
A complete word64 program can contain imported read-only or write-only
functions. Such a program needs the separate
`hia.explicit-current-G3-word64-import-effects-consumer.v1` profile.

`generate_word64_frontend.py` derives a complete HIA frontend from the unchanged
bool frontend. Only the metadata function's effect-result guard changes:
it accepts the original decoder's eight masks (0, 2, 4, 6, 8, 10, 12, 14)
and rejects its invalid-result sentinel. Duplicate, unknown, allocation,
non-array and non-string effects still fail in that unchanged decoder.
Every actual effect mask is encoded unchanged in the V5 packet. The original
word64 object owner continues to enforce memory-operation effects and callee
inclusion, and the public entry still requires the original full-effect ABI.

Build this complete frontend from the same admitted original G3 lineage:

```sh
python3.14 -I -B experiments/hia_word64_consumers/build_word64_frontend.py \\
  --compiler-root /absolute/frozen-compiler \\
  --baseline /absolute/original-baseline \\
  --baseline-report-sha256 BASELINE_REPORT_SHA256 \\
  --generations /absolute/current-recursive-bool-generations \\
  --generations-report-sha256 GENERATIONS_REPORT_SHA256 \\
  --output /absolute/new-word64-frontend
```

Both `run_word64_consumer.py` and `run_word64_behavior.py` accept the explicit
pair `--frontend /absolute/new-word64-frontend --frontend-report-sha256 DIGEST`.
Omitting both preserves the old profile; providing only one is refused. The
new profile binds the whole original frontend compilation, source, metadata,
image, four-module partition, ten calls and owner termination. Every later
consumer admission replays both actual object and frontend origins. A digest
or an executable supplied without those complete original receipts is refused.

The source controls run with
`python3.14 -B tools/run_hia_unittest_gate.py experiments.hia_word64_consumers.test_word64_frontend`.
The independent native regression runs with
`python3.14 -I -B experiments/hia_word64_consumers/qualify_word64_frontend.py --compiler-root /absolute/Hepta --output /absolute/new-frontend-controls`.
It builds HIA B1/B2 and both complete frontend images in four original compiler
calls, then invokes each frontend on all 23 complete inputs. The first input
reproduces the exact 8,157-byte third module that the finite word64 gate
rejected. Every accepted output must equal the separately encoded complete
packet, including each actual import-effect mask. The 46 frontend calls also
retain the old frontend's mask-14-only behavior and signature refusals.
Each process retains 20 wall / 10 CPU / 3 cleanup seconds and 256 MiB address
space. These component controls do not replace the original 1,183-case target
gate, complete G3 lineage, all-current consumer roster or service execution.
