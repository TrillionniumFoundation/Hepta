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
The linked result and its constituent objects were **not executed**.

The HIA JSON frontend ran in the interpreter for the real `compiler_types`
module and reproduced the independently framed packet exactly. Both frontend
and linker HIA sources were compiled to native images through the same ordinary
compiler path. Those two resulting images were not invoked.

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
invoke either of these existing application protocols. This experiment does not
relax that child or replace it with a new FFI fixture.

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
python3 -B -m unittest discover -s experiments/hia_compiler_modules_v4 -p 'test_*.py' -v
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

## Remaining work

The next integration step is a separately versioned ordinary image-selection
and invocation path for this experimental profile. It must retain the complete
HIA graph gate, whole-Core admission, exact source/image/receipt custody and the
existing frontend/linker application budgets. The complete four-module frontend
and linked result then need native/reference byte agreement through that path.
The existing v1/v2/v3 profiles and default compiler should remain separate.

The ten-function closure is not the entire compiler or its backend. In
particular, this profile cannot compile its own producer's three-buffer entry
and every general primitive operation. Expanding the accepted signature and
operation families requires further admission, resource-transfer and backend
evidence. Whole-Core selfhosting, language-wide backend refinement, cross-target
equivalence and a complete passing cold/release qualification remain separate
open work. The successful objects above close the demonstrated capacity and
representation obstacle for this particular real closure.
