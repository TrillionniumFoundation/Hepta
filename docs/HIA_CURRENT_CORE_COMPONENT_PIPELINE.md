# Current Core native component CLI: explicit draft profile

This is a separately named source candidate. It adds a real HIA-authored carrier
for the existing current-Core frontend, object emitter and linker. It changes
neither the Worker release members, the MCP tool directory, the installed
provider, the normal seven-phase component builder nor any retained profile.

## Actual execution boundary

The host CLI does file admission, the existing complete Core/source request
projection, original process ownership and data readback. It does **not** emit
the two objects or construct their linked machine code.

The carrier contains three actual raw-flat images from the complete normal
seven-stage toolchain publications. Its five native calls are:

| Ordinal | Actual role | Input | Output |
| --- | --- | --- | --- |
| 1 | frontend | Complete module 0 JSON, ELF output profile | HIACPC01 packet 0 |
| 2 | object | Entire packet 0 without repacking | HCP1 object 0 |
| 3 | frontend | Complete module 1 JSON, flat output profile | HIACPC01 packet 1 |
| 4 | object | Entire packet 1 without repacking | HCP1 object 1 |
| 5 | linker | Full HIACPL01 frame, both original objects and exact f0 symbol | Full HIACPA01 payload |

The two modules come from the existing complete 127-function source profile.
Their 54 distinct imports and actual signatures are preserved by the existing
source-bound request author. This is not a general arbitrary-module frontend.

Every component uses the existing six-argument three-buffer byte ABI. The
linked compiler has a different slot ABI. This CLI never invokes that slot ABI
or the generated compiler's trapping OS entry.

The carrier retains its complete original input, two frontend packets, two
objects, the exact link frame and the full linked payload. A 448-byte result
header/table records actual starts and returns. Missing or truncated output is
not completed work. These rows are observations rather than signed receipts;
the original process owner and complete source/input custody are also required.

## Input domains stay separate

The three publications are:

- components/current-budgeted-core/frontend.flat
- components/current-budgeted-core/object.flat
- components/current-budgeted-core/linker.flat

They have their existing mode 0400 and 1 MiB image bounds. This selector does
not synthesize COMPONENT_PRODUCTION.json, HIANAM requests/replies or a B3
compiler manifest for them. The unchanged normal HIANAM-based component
builder remains an independent producer.

CurrentCorePublicationInputs calls the existing complete native-v2 cold
admission, including its source and fourteen-obligation checks. It then reads
the actual construction report, full source/tool manifests, all published
members, the original HIATBOK1/HIACOR01 receipts, and all seven driver
receipts/journals. Report booleans or file presence cannot substitute for this
admission. Every captured file is reread in the final check.

The publication locator is canonical JSON with exactly these fields:

- schema: hepta.hia.current-core-cold-publication-inputs.v1
- cold_report: path, bytes, sha256, git_blob of the original native report
- generation_index: the same four fields for its original location index
- construction_report: the same four fields for the original construction report
- toolchain_root: the normalized absolute original toolchain directory

Its SHA256 is supplied explicitly by the caller. This is an ordinary locator,
not a new qualification report. Paths refer to actual full original files.

## Normal build and invocation

After the **same candidate source** has genuinely passed normal source
registration/preparation, construction and complete cold qualification, the
existing interface is:

```sh
python -I -S -B tools/hia_current_core_pipeline.py build \
  --publication-inputs /absolute/original/publication-inputs.json \
  --publication-sha256 ACTUAL_COMPLETE_LOCATOR_SHA256 \
  --output /absolute/new/pipeline-build

python -I -S -B tools/hia_current_core_pipeline.py compile-current \
  --manifest /absolute/new/pipeline-build/pipeline-manifest.json \
  --manifest-sha256 ACTUAL_COMPLETE_MANIFEST_SHA256 \
  --output /absolute/new/current-core-result
```

Each output directory must be new. The commands do not retry an owner, change
a request key, initialize a ledger, install anything or activate a provider.
Original failure/timeout/UNKNOWN output remains at its original paths.

The build first uses the actual admitted B3 compiler and the unchanged
compile_stage/release_compiler_calls interface to compile the normally
generated current_core_pipeline_packer.hepta. release_compiler_calls consumes
the complete original cold **report**, not the B3 image. Then the real compiled
HIA packer emits the carrier with the three actual component images.
The original owned-process adapter retains each producer, with the original
20-second compiler invocation inside a 30-second owned producer and 3-second
cleanup. Packing and the entire five-call carrier each use a single 30-second
owned invocation; there is no per-call deadline refill.

The HIA-VM template is only a full-byte readback oracle for that actual native
packer output. Its bytes are never substituted as the produced executable.
The produced carrier alone invokes the five components. The final linked
compiler image/descriptor are saved as data, without executable mapping.

## Bounds and guards

The complete two-module input is at most 8 MiB. Each frontend keeps the original
maximum JSON node/depth settings, at most 16 MiB output arena and 64 MiB + 64
workspace. Each object keeps its original 1 MiB input/output/workspace bound;
the linker keeps 8 MiB input/output and 16 MiB workspace. The carrier uses
disjoint page-aligned regions and mprotects each completed input region read
only before its consumer. Object/link output tails retain their original A5
guards. All five complete u64 returns are checked before publishing extents.

The standalone HIA packer has an explicit three-image pack bound of
3 MiB + 4096. It does not widen the old worker-section-pack transport or any
old child profile. Its author retains the original 1536 total blocks, 8192
total operations, 256 blocks/function and 2048 SSA limits.

## What is established and what is still open

The first normal author/assemble observation produced 90,916 bytes, 15 functions,
190 blocks and 1,508 operations. No native code ran in that observation.
The source/data controls include actual HIA VM interpretation of the packer,
complete helper comparison under explicit BAD and 17-label bindings, real
source capture drift detection, exact transport refusal, and complete
manifest/receipt data relationships. They do not run the native compiler,
native packer, carrier, Worker or installed environment.

Two initial data-control failures are retained: the helper oracle first omitted
normal BAD expansion, then retained the old carrier's 19-label binding while
this independent carrier has 17 labels. They did not change production HIA.
Three earlier normal-author attempts lacked materialized import dependencies;
their original errors are also retained.

The new packer is a native implementation source. The existing cold-authority
and component-custody checks deliberately reject it until it is included by an
explicit normal source-profile successor and receives a genuinely same-source
cold report. This draft does not edit the fixed 1917-source Core profile or
silently enlarge its NDU/authority relation. That normal shared-source
integration remains required before the above production commands can pass.

The first implementation contains no Worker consumer or HIASET01 addition.
Installing three raw-flat files alone would not establish such a consumer.
CLI-local construction is not Worker deployment, whole-language bootstrap,
machine-code refinement or compiler-correctness qualification.
