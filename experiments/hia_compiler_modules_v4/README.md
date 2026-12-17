# Experimental compiler closure modules, v4

This directory makes a specific compiler-module blocker reproducible: the
current HIA compiler's real `validate_exports` dependency closure can be split
into four typed objects, including loops, reads, writes and calls between
resource and scalar functions. It is an independent experiment, outside the
default language entry, installed image selection, support contract and release
qualification. The default compiler and its limits are unchanged.

The experiment retains the actual current bodies of `f35`, `f36`, `f37`, `f38`,
`f39`, `f96`, `f98`, `f112`, `f113` and `f121`: **10 functions, 47 blocks and
355 instructions**. It does not substitute bodies for imports. The complete
HIA module graph resolves six imports and 32 calls before the complete resolved
Core is admitted. Individual module assembly is then spelled from those admitted
bodies. Module exports are internal visibility; the separate public descriptor
has a single `(readbuf, mutbuf) -> u64` entry.

## What was implemented and observed

The three HIA sources in `sources/` are reproduced by the Python authoring
generators. They are ordinary verified Core assembly. The Python generators
author source; the resulting HIA programs perform parsing, declaration checks,
machine-code emission, JSON framing and ELF linking.

| Owner | Functions | Blocks | Instructions | HIA source bytes |
| --- | ---: | ---: | ---: | ---: |
| Module object producer | 83 | 1025 | 5633 | 320223 |
| JSON module frontend | 49 | 697 | 3246 | 197275 |
| Typed ELF linker | 21 | 354 | 1833 | 114602 |
| Existing Core module graph | 14 | 250 | 875 | 61190 |

The graph source is the unchanged
`examples/hia_bootstrap/core_module_graph.hepta`; it is not one of the three
generated experimental sources. The optional native-graph mode below compiles
and executes that real graph policy through the same ordinary compiler.

Each producer remains within the existing compiler's 128 functions, 1536 blocks,
8192 instructions, 256 blocks per function, 16 block parameters and 2048 SSA
names per function. The explicit source-authoring transformation removes empty
boolean decision blocks; it neither selects a default optimizer for user programs
nor removes or reorders operations. For the new object producer it changes
1099 blocks to 1025 while retaining all 5633 operations.

The original Core interpreter compiled all four real modules. The object
producer was also compiled and invoked through the existing
`tools.qualify_hia_selfhost.compile_stage` and unchanged disposable child.
All four native-produced object files matched their complete interpreter
counterparts byte for byte:

| Object | Actual original functions | Bytes |
| --- | --- | ---: |
| `compiler_state` | f35, f36, f37, f38, f39 | 6072 |
| `compiler_types` | f96, f98 | 1504 |
| `compiler_names` | f112, f113 | 6280 |
| `compiler_exports` | f121 | 9448 |

The HIA linker ran in the Core interpreter and produced a 20736-byte result:
20480 bytes of ELF and a 256-byte descriptor. The descriptor selects the real
13-byte public wrapper for `f121`; its argument type codes are `(6, 7)`, its
result is u64 and its declared effect mask is 14. The ELF's OS entry traps.
The initial experiment did not execute this result. The separately pinned
native transport and owned-entry experiments below now execute the complete
frontend/object/linker path and the real linked `f121` closure respectively.

The HIA JSON frontend ran in the interpreter for the real `compiler_types`
module and reproduced the independently framed packet exactly. Both frontend
and linker HIA sources were compiled to native images through the same ordinary
compiler path. The follow-up invokes both images using their existing, distinct
application buffer profiles; all four native frontend packets match independent
frames, all four native objects match complete Core evaluation, and native
linking matches the complete 20736-byte reference result.

The retained B1/B2/B3 compiler images were identical, with SHA256
`322c895f35383a953b1bddf9f4bb233c72c63502a23143c88ef90a6efb4dc918`.
Their source was the explicitly threaded compiler variant, SHA256
`873de818f6467b8da54382dd975d45bc385e6b1c086bbc2143b017491942d670`.
The containing cold run timed out before completing all qualification checks.
Consequently the result is a **scratch native object byte-agreement experiment**,
not a successful complete cold qualification or release approval.

`evidence_summary.json` records the source and result hashes and these limits.
Full machine images, one-MiB output observations and full receipts belong in an
external evidence archive; this directory contains no executable binaries.

## Exact profile and admission obligations

The object protocol is `HIACMPC4`, version 4, with ELF flags `HCC4`. Its internal
symbol namespace is `.hia_compiler_slots_v4.` and includes every argument type,
result type and effect mask. The distinct public prefix is
`.hia_compiler_v4_r6m7_r1_e0e_p`. The JSON packet schema is
`hepta.hia.comp-json.v4`; the linker input uses `HIACML04` and the appended
descriptor uses `HIACABI4`.

Internal functions admit three signature families, all with a single u64 result
and declared `read`, `write`, `trap` effects:

- Zero to sixteen u64 arguments.
- One mutbuf followed by zero to fifteen u64 arguments.
- One readbuf, one mutbuf, then zero to fourteen u64 arguments.

Every reachable block preserves the same resource prefix as its function.
Its remaining parameters may be u64, usize, u8 or bool. Only the current block's
registered readbuf and mutbuf can be transferred or passed to a call. Both
descriptor words move through the existing parallel 16-byte slots. The profile
does not admit resource-producing instructions, local loans, owned allocation,
returned resources or arbitrary resource selection. Only the two-resource,
two-argument signature can become this profile's public entry.

The operation set contains the operations used by the actual closure: const,
calls, the existing explicit wrap casts, byte loads/stores, checked u64 shifts,
unsigned arithmetic and bit operations, the six unsigned comparisons, bool
and/or, and scalar select. Return, jump and bool branch terminators are supported.
Non-entry blocks may be targeted by backward or forward edges. A bounded BFS
checks complete reachability, target ownership and the unchanged block limits.

The original four rounds are retained: discovery, semantic admission, output
preflight and emission. Exact parameter types, SSA uniqueness, effect checks,
input extents, instruction/node/relocation bounds and local callgraph checks
remain active. The mandatory whole-workspace HIA graph is a separate obligation:
the object producer alone cannot establish absence of cycles across imports.
The test controls include an unused import that forms a module cycle, a hidden
export and a missing module; all are refused by the real HIA graph algorithm.

The two resource descriptors still require an external trusted caller that owns
live, disjoint source and exclusive mutable workspace regions for the call's
duration. Resource-name checks establish the admitted origin shape. Neither a
header, a namespace, an ELF flag nor the returned descriptor establishes pointer
ownership or lifetime. No all-input source-to-machine refinement proof is
claimed by the reference or byte-agreement results.

The object producer retains the original **one-MiB input/output/workspace**.
Its private module metadata occupies `[1040576, 1045952)`, after the current
literal/RAX regions and before the schema tail word. The existing 256-slot
CFG queue is reused; no overlapping region or compiler capacity is introduced.

The frontend and linker have their existing separate application protocols.
The JSON frontend accepts a caller-selected node/depth budget and a flat/ELF
output mode in workspace header words. The linker admits up to eight MiB of
input/output and requires sixteen MiB of scratch. These are not expansions of
the compiler's one-MiB workspace. The ordinary compiler child intentionally
supports only one MiB and uniform scratch initialization, so it cannot directly
invoke either of these existing application protocols. `native_transport.py`
provides distinct, explicit experiment roles using the existing trusted
`NativeHiaJsonImage` loader. It initializes the frontend header and keeps the
linker's original application limits. It does not relax the compiler child,
add a new executable-memory loader or enter the ordinary installed worker
scope. Its manifests explicitly carry `release_qualified: false` and require
the exact HIA source, executable bytes and original native compilation receipt.

## Reproduce without native execution

Run from the repository root with the repository's normal Python dependencies.
Select an explicit output directory **outside the repository**, preferably a new
empty directory. All generated Core JSON, packets, objects and receipts go there.
The examples below use a shell variable so there is no machine-specific path in
the source:

```sh
export HIA_COMPILER_MODULE_V4_OUTPUT=/absolute/path/to/a/new/output-directory
python3 -B experiments/hia_compiler_modules_v4/generate_compiler_module_v4.py
python3 -B experiments/hia_compiler_modules_v4/generate_compiler_module_v4_transport.py
python3 -B experiments/hia_compiler_modules_v4/closure_fixture.py

python3 -B experiments/hia_compiler_modules_v4/closure_fixture.py --compile-reference compiler_types
python3 -B experiments/hia_compiler_modules_v4/closure_fixture.py --compile-reference compiler_names
python3 -B experiments/hia_compiler_modules_v4/run_existing_reference.py compiler_state
python3 -B experiments/hia_compiler_modules_v4/run_existing_reference.py compiler_exports

python3 -B experiments/hia_compiler_modules_v4/run_transport_reference.py frontend_types
python3 -B experiments/hia_compiler_modules_v4/run_transport_reference.py link_probe
python3 -B experiments/hia_compiler_modules_v4/run_transport_reference.py link_closure
python3 -B -m unittest discover -s experiments/hia_compiler_modules_v4 -p 'test_compiler_*.py' -v
```

There are eleven test methods. They cover source reproduction, exhaustive short
signature prefixes, both resource identities, cyclic/disconnected CFGs, region
disjointness, global import policy, duplicate mutable arguments, effect/resource
output refusals, entry backedges, unreachable blocks, local recursion, the actual
public slot descriptor and linker rejection of old flags, wrong signatures,
duplicate globals and unmatched typed imports. The fixture commands run the
complete real bodies; the small public probe calls the original real f96/f98
definitions and never substitutes an import body.

The initial bounded ten-million-step reference runs of state and exports did
not finish and remain recorded as budget exhaustion. The completed runs use
the repository's existing, unchanged
`tests.test_hia_scalar_modules_native.reference` with its fifty-million-step
budget. This changes no compiler limit or native qualification timeout.

## Optional scratch native compiler experiment

This step executes an already retained trusted compiler and the HIA object
producer through the existing isolated compiler child. It does not execute any
produced object or linked result. Supply the real B1/B2/B3 directory and cold
report, and their exact expected compiler and source hashes. The script verifies
each generation and receipt, the retained B3 input, and the original child hash.
It records the actual complete cold-run status without promoting the experiment
to an installation or release.

```sh
python3 -B experiments/hia_compiler_modules_v4/run_native_compiler_experiment.py \
  --generations /absolute/path/to/qualification.evidence \
  --cold-report /absolute/path/to/cold-report.json \
  --compiler-sha256 EXACT_COMPILER_SHA256 \
  --compiler-source-sha256 EXACT_SOURCE_SHA256
python3 -B experiments/hia_compiler_modules_v4/run_native_transport_compile.py
```

The two native commands require new `native-compiler-experiment` and
`native-transport-compile` subdirectories within the chosen output directory;
existing directories are refused. They retain the original twenty-second
per-call wall limit and one-MiB compiler buffers. The second command only
compiles the frontend and linker sources; it does not invoke their images.

## Native transport and actual linked closure

After the reference and native compilation commands above, run:

```sh
python3 -B experiments/hia_compiler_modules_v4/run_native_transport_experiment.py
python3 -B experiments/hia_compiler_modules_v4/run_linked_closure_experiment.py
python3 -B -m unittest discover -s experiments/hia_compiler_modules_v4 -p 'test_native_transport.py' -v
```

Both scripts require new output subdirectories and retain full requests,
results, stdout/stderr and the original `run_owned` lifecycle receipt. They use
the existing 20-second call deadline and three-second cleanup allowance. The
native child retains isolated Python entry, a ten-second CPU limit and disabled
core dumps. Its explicit environment contains only `PATH`, the selected output
directory and `PYTHONDONTWRITEBYTECODE`; inherited account credentials are not
copied into the process owner's retained request. The ordinary compiler's
source, one-MiB buffers and child are
unchanged. All three native owners are fresh products of that same compiler;
the old failed complete-cold result remains a failed result.

Without `--native-graph`, the transport run performs **17 native calls**: four frontend calls, four
object calls, one complete link and eight negative controls. It reruns the real
whole-workspace HIA graph algorithm in the Core interpreter and admits the
complete resolved Core before writing partial module frames. The graph owner
is therefore still interpreted in this experiment; only the frontend, object
producer and linker are native. Old frontend schema, duplicate JSON keys,
node/depth exhaustion, old ELF flags, a missing typed import, duplicate global
symbols and a missing entry are rejected. Original input bytes and untouched
object/link output tails are checked after every call.

The linked-entry run performs **37 native `f121` calls**, comparing its u64
return and the entire one-MiB workspace to independently executed, unchanged
Core function bodies. The corpus covers disabled exports, discovery mode,
empty exports, zero results, unit results, all eleven scalar parameter/result
types, sixteen scalar parameters, invalid resource/unknown types, multiple
results, missing names, 128-byte names, reverse export ordering, equal-hash
filter robustness, retained prior errors and the visible write prefix before
a later invalid export. Equal-hash robustness deliberately supplies private
state metadata with a collision; it is not presented as parser-generated
state or a hash-collision attack.

The native caller reuses `OwnedMutableRegion` from the existing borrowed-CFG
fixture. It creates a fresh exclusive shared workspace, creates a separate
read-only-meaning source allocation, checks concrete disjointness and keeps
both resources alive throughout the call. Callers supply bytes, never pointers
or slot vectors. The source and its guards, both resource slots, result guards,
workspace guards and RX bytes are compared. The parent observes the entire
shared workspace only after the original process owner reports terminal exit
and complete `ECHILD` cleanup. The public slot wrapper is called by its exact
descriptor offset; the trapping ELF OS entry is never called.

Ten additional test methods check manifest/receipt/source/image drift,
wrong execution roles, boolean ABI status, truncated/full-width result
confusion, rejection inside an ordinary worker scope, actual object rebinding,
resource order, descriptor extents and final-wrapper changes. The original
eleven reference controls remain separate and unchanged.
`native_transport_evidence.json` retains the original follow-up source hashes,
object and final payload hashes, finite case outcomes and process receipts.
That observation's temporary raw archive was lost when its execution environment
restarted. It is historical metadata, not an available raw archive. A new
observation, `bb66-selfhost-recovery-r1-20261217`, reran all 54 native calls and
21 tests, retained fresh raw buffers and receipts, and was saved as
`Hepta_Compiler_Native_Closure_Recovery_R1_20261217.zip`. Its complete-Core
reference objects were imported unchanged from the surviving prior prototype;
the archive records every imported file's origin and hash. This later run does
not reconstruct the missing original raw evidence or failed harness attempts.

## Native whole-graph admission

In a fresh output directory with the reference and native-compilation inputs
prepared above, select the actual native graph explicitly:

```sh
python3 -B experiments/hia_compiler_modules_v4/run_native_transport_experiment.py --native-graph
python3 -B experiments/hia_compiler_modules_v4/run_linked_closure_experiment.py
python3 -B -m unittest discover -s experiments/hia_compiler_modules_v4 -p 'test_*.py' -v
```

This mode compiles the unchanged graph source with the retained compiler,
producing an **88396-byte** image. A fourth explicit development selection binds
the real graph source, image and successful native compile receipt. It uses the
existing `NativeCoreModuleGraph` bridge; the ordinary compiler capacity and
timing limits are unchanged.

The child encodes the original workspace facts, invokes that graph image and
checks the complete result's header, ordering, import/call/public indexes and
original `fN` call targets. It then verifies the **complete resolved Core before
any per-module frontend or producer call**. Definitions for the module frames
come from that admitted result. No function is renamed, replaced or synthesized.
The graph result is also compared with the independent retained Core reference;
the reference interpreter is not called as a fallback in this mode. Host JSON
fact encoding and whole-Core verification remain explicit parts of the path.

The graph rejects all three original malformed workspaces natively: a private
import, an unused import that creates a dependency cycle, and an import from a
missing module. The transport stage therefore makes **21 native calls**, with
one accepted graph and three rejected graphs added to the original 17 calls.
The linked-entry stage then executes the same **37 `f121` cases**, completing
58 native calls across graph, frontend, producer, linker and actual closure.
All four objects and the complete 20736-byte linked payload retain their
original reference hashes.

Four additional tests cover malformed result headers/indexes/extents, an
in-range call target selecting a different original body, preservation of every
original function body, and a workspace with unchanged graph facts but an
invalid Core return type. The last control is rejected by complete-Core
admission even though graph resolution succeeded. The full experiment suite
has **25 passing tests**. `native_graph_evidence.json` records this new
observation and its precise scope.

These are finite, trusted development experiments. Their lifetime protocol
does not cover hostile same-UID interference; their native images are trusted
code. The receipt/hash checks establish exact custody, not source-to-machine
refinement. No default entry, native installation, worker, release policy,
compiler capacity or complete-cold requirement is changed.

## Remaining work

The local experiment image-selection and invocation path now establishes
native/reference agreement for the complete four-module transport and finite
behavior agreement for the original linked closure. Production integration
still needs a complete passing cold build, inclusion in the versioned source
and installed-image contracts for all four owners, broader adversarial
qualification and an ordinary application interface. The existing v1/v2/v3
profiles and default compiler remain separate.

The ten-function closure is not the entire compiler or its backend. In
particular, this profile cannot compile its own producer's three-buffer entry
and every general primitive operation. Expanding the accepted signature and
operation families requires further admission, resource-transfer and backend
evidence. Whole-Core selfhosting, language-wide backend refinement, cross-target
equivalence and a complete passing cold/release qualification remain separate
open work. The successful objects above close the demonstrated capacity and
representation obstacle for this particular real closure.
