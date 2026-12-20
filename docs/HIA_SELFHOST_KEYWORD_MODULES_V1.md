# Keyword-module selfhost candidate v1

**Status: explicit successor candidate, separate from default compiler and MCP profiles.**
A source contract is input identity, not an execution qualification. Each new
candidate requires a matching-source cold report and the owned native
qualification below.

The integration reuses the fixed module implementation from commit
537aba2568d92c9fea05ff96e4a59e27f15e41bd. It retains the current monolithic compiler,
including its four reviewed `state_get32` name-field reads, and derives the
semantic component from that source. The source contract, generated HIA and
language inventory are regenerated on the final integration parent. Historical
classic or module results do not qualify that new source tree. These tools are
source-tree build and qualification entry points; no installed Agent resource or
default compiler selection is added by this integration.

## Three independent HIA images

| Component | Source | Role |
| --- | --- | --- |
| Initializer | examples/hia_bootstrap/selfhost_keyword_table.hepta | Writes the complete keyword table into private workspace. |
| Semantic compiler | examples/hia_bootstrap/selfhost_keyword_core.hepta | Original scanner/verifier/emitter with generic keyword lookup. |
| Packer | examples/hia_bootstrap/selfhost_keyword_bundle_packer.hepta | Copies both images and resolves two fixed native calls. |

Before writing, the native adapter checks lengths, pointer-range addition and
pairwise non-overlap of nonempty source/output/workspace. It clears the existing
1 MiB workspace once, calls the initializer, checks its completion result,
restores the six ABI arguments and calls the semantic compiler. There is no
table clear between calls. The bare semantic image requires initialization;
the complete compiler entry is the bundle.

Python authors source and records file custody. The native successor consumes
three independent HIA sources; no host-language lookup or concatenated semantic
compiler substitutes for these images.

## Exact semantics and private table

All 98 original token IDs, 300 through 397, remain. Core v9 adds five entries,
398 through 402, for the four word-memory instructions and its schema token.
Records contain exact length, token
ID and four complete little-endian words with keyword bytes and zero padding.
Lookup preserves the 32-byte policy. An accepted token must match the exact
length and all four complete words. An unequal length or earlier word stops
checking that record. It does not accept hash equality, prefixes or source-hash
dispatch.

Only f0 (initialization checks), f30 (one additional workspace argument) and
f33 (generic lookup) change. f34/match and its callers remain. The scanner,
offsets, decimal/identifier behavior, CFG replay, effects, loans and first-error
order are retained. Tests compare every other AST and the scanner after
removing its single new call argument.

Header/structure checks validate the initialization protocol and record bounds.
They do not authenticate arbitrary writable memory. Admitted construction
requires exact pinned images and private workspace ownership; external mutation
or concurrent unsynchronized access is outside this ABI. Qualification compares
every actual table byte with the independent inventory and checks preservation.

## Unchanged limits and historical measured reserve

Source and output retain their 1 MiB caps. Workspace still requires at least
1 MiB; larger live private buffers remain valid, but only the original first
1 MiB is cleared/used and the remaining tail must stay unchanged. Each image retains 128 functions,
1536 blocks total, 256 blocks per function, 8192 instructions, 2048 SSA names
per function and 12000 fixups. The process-owner budget remains 180+3 seconds.

The table interval is [1016592,1022128): 64 header bytes, 33 buckets of 16 bytes
and 103 records of 48 bytes, totalling 5536 bytes. The wire layout remains v1;
the exact header count, extent, source and table hashes identify this inventory.
The schema state uses [1048568,1048576), leaving 26440 unused bytes between the
table and that final word. Initializer and semantic images must be regenerated
and pinned together; an old 98-entry initializer fails the new exact header check.

| Existing maximal region | End |
| --- | --- |
| 12000 fixups × 24 at 570368 | 858368 |
| 2048 capability/loan records × 24 at 875776 | 924928 |
| 1536 block-origin records × 16 at 930576 | 955152 |
| 2048 SSA names × 24 at 955152 | 1004304 |
| 256 block names × 24 at 1004304 | 1010448 |
| 128 explicit exports × 48 at 1010448 | 1016592 |

Tests check the complete ordered region inventory, including function/block
records, arguments, call graph, loan queue and scratch.

The separately qualified source at commit
537aba2568d92c9fea05ff96e4a59e27f15e41bd recorded **125 functions / 1461 blocks /
7737 instructions**, versus 125 / 1470 / 8136. Its measured reserve was 3 / 75 /
455 and its maximum SSA was 846; its initializer was 8 / 13 / 1639 (maximum SSA
319), and its three-format packer was 10 / 49 / 760 (maximum SSA 363). Those
counts and qualifications belong to that source. Integration regenerates all
three components from the current authoring source and checks every unchanged
capacity again; it does not import the old generated semantic image or its
qualification.

The current semantic component shares the compiler's Core v9 private word-I/O
implementation. Its complete writes and reads use native little-endian word
operations; short writes retain the original partial-write trap order. The
initializer and packer are regenerated under the same explicit source schema.
Input programs still retain their declared v8 or v9 admission rules.

The old 584 keyword instructions are not the net saving: lookup and guards
consume part of it. Indirection also has runtime costs; this is not evidence
that compilation is faster. The 128-function ceiling remains. This first module
does not provide an arbitrary-module linker or unlimited growth.

## Source and image custody

The builder requires every original cold check to pass for exactly the current
source manifest, and all three cold generation hashes must match the supplied
predecessor image. Another source tree's receipt is rejected.

Each component has its own source hash, actual native image hash and compilation
receipt. The bundle also records its frame hash, component offsets and native
packer receipt. ELF object and syscall executable delivery wrap the same
initialized bundle; bare semantic output is never relabeled a complete compiler.

The 32-byte frame contains magic, initializer length, semantic length and control.
Control low 32 bits are version 1; high 32 bits explicitly select 0 flat ABI,
1 ELF object or 2 ELF executable. Unknown versions/formats are rejected.
The default build remains flat.

## Reproduce on new output paths

```sh
python -B -m tools.generate_hia_selfhost_keyword_modules --check
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_selfhost_keyword_modules \
  tests.test_hia_selfhost_keyword_delivery.KeywordDeliverySourceTests \
  tests.test_hia_selfhost_keyword_child_snapshot
python -B tools/replay_hia_selfhost_cold.py --output /new/evidence/cold.json
HEPTA_HIA_KEYWORD_DELIVERY_BOOTSTRAP=/new/evidence/cold.cold/qualification.evidence/B3.image.bin \
HEPTA_HIA_KEYWORD_DELIVERY_EVIDENCE=/new/evidence/keyword-delivery \
  python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_selfhost_keyword_delivery.KeywordDeliveryNativeTests
python -B tools/qualify_hia_selfhost_keyword_bundle.py \
  --compiler /new/evidence/cold.cold/qualification.evidence/B3.image.bin \
  --cold-report /new/evidence/cold.json \
  --output /new/evidence/keyword-bundle.json
```

The strict source gate selects 22 defined source methods: 18 keyword-module
methods, one delivery source method and three child-snapshot methods. The six
phase-activity controls are included in those 18 module methods. After the
matching cold succeeds, the
separate delivery gate selects exactly four native methods using that cold's
B3 and its own evidence directory. No native class is selected before its
bootstrap prerequisite exists; skipped tests do not count as qualification.

An independently retained build after the same matching cold prerequisite:

```sh
python -B tools/build_hia_selfhost_keyword_bundle.py \
  --compiler /new/evidence/cold.cold/qualification.evidence/B3.image.bin \
  --cold-report /new/evidence/cold.json \
  --output /new/evidence/keyword-build
```

Qualification follows actual component and bundle B1/B2/B3 native chains.
It then changes the semantic emitter's wrapper reservation from 64 to 80,
follows M1/M2/M3 and checks component and bundle causality. The changed wrapper
is inspected at component entries, not the fixed bundle adapter prefix.

Initialization checks cover every actual table byte, preservation of other
workspace, missing/wrong protocol, all keywords, a high-bit change at every
occupied byte, unknown/NUL inputs, 32/33-byte boundaries, offsets 0/3 and a larger live workspace with a preserved
tail sentinel compared with the original compiler.
New and original native lookup results are compared. Scanner controls compare
machine output and first-error state with the matching predecessor.

Sixteen original families without monolithic own-source assumptions run unchanged
against both bundles. Names qualification retains every original ordinary case,
refusal, non-first-entry and equal-hash control. Before B1 it independently admits
alpha-renamed and module-renamed sources for each of the three components.
Actual R1/R2 bundles compile all three renamed sources and use their newly
produced HIA packers to recompose complete initialized compilers. Alpha E1/E2
also executes the syscall compiler on all three sources before native repacking.
Each component is compared with its own expected image, separately from the
complete bundle. The classic monolithic names helper remains unchanged.

ELF/CLI qualification likewise distinguishes semantic components from complete
bundles: linked and syscall executable bundles really compile all three sources,
then freshly produced HIA packers recompose them.

The syscall executable bundle retains the ordinary `selfhost_exec` entry's
post-exec process policy: set `PR_SET_DUMPABLE=0`, require `PR_GET_DUMPABLE=0`,
and use the existing OS-error exit 4 if either check fails. This occurs before
input mapping or reads. The two complete entry prefixes are independently
compared after fixing only their load extents and call destinations; actual
native observations keep the original CLI, trap and cleanup limits.

Independent reference preparation uses the closed keyword-modules-v1 profile
of tools/hia_selfhost_references.py. Its single fresh names worker verifies all
106 ordinary cases and 40 refusals through the original Core/VM boundaries and
admits canonical, alpha-renamed and module-renamed source for each original and
modified component. These 18 component admissions run inside the existing
two-worker reference queue, before B1, rather than in a later serial phase.
The other 16 reference builders and the complete inventory remain.

Only the unused monolithic compiler alpha reference is replaced in this
explicit profile; the classic default still prepares its original own-source
references. Component alpha syntax is authored without an intermediate
admission, then its complete final source is independently admitted as before.
No VerifiedProgram cache crosses calls or processes. The host binds and
serializes the fresh ordinary/component payloads into their two phase inputs;
source identity, profile/schema, payload hashes and fresh worker PID remain
checked. Each native family receipt now retains its process start and
completion monotonic timestamps separately from archive completion.

All 19 families run as fresh oracle processes in the same two-worker queue.
The existing bounded archive lane has one worker and at most two completed
unsealed stages; it makes no native calls. Every oracle and archive future,
including errors, is observed before the report can complete. ELF and CLI
receive separately pinned component sources/images and run their full existing
controls in this queue. The entire operation still uses the original 180+3
process-owner budget; there is no additional delivery deadline.

Unrelated programs, exact limits, read/write failures, initialized workspace
lifetime and modified-source causality remain gates.

This candidate does not establish whole-product selfhosting, arbitrary modules
or recursion, universal compiler correctness, absolute safety, performance
superiority, cross-platform selfhosting or production activation.

## Actual entry and unchanged production routes

The build script accepts --output-format flat, elf-object or elf-executable.
The default produces a raw three-buffer bundle and its separate manifest.
The executable option additionally emits hia-keyword-compile.elf, an actual
Linux x86-64 stdin/stdout compiler that needs no Python process while compiling.
The object option emits hia-keyword-compile.o with the initialized bundle in
its text section and the f0 entry.

This does not switch default selfhost cold compilation, the Core-JSON compiler
manifest or the Agent/MCP producer. The classic selfhost source and its normal
native image remain the cold predecessor; the source contract merely includes
the additional candidate files. The new manifest has a distinct keyword-bundle
schema and cannot be substituted for classic Core-JSON/Agent provenance.

The adapter preserves the original length-refusal order: insufficient workspace, oversized source, then oversized output. All seven nonempty combinations are observed with real private allocations and must refuse without writing. These invalid-boundary fixtures do not increase admitted compiler resources.
