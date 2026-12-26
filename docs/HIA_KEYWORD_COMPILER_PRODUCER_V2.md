# Explicit keyword compiler producer

`hepta.hia.program-selfhost-compiler.v2` selects the existing initialized
keyword-module compiler through the existing `selfhost` backend. Selection is
explicit: `--backend selfhost` still requires an operator-pinned manifest and
SHA256. The original v1 manifest remains the classic compiler contract, with
its exact four source keys and its original limits.

The [generated compiler capacity table](CURRENT.md#compiler-capacity-and-actual-module-behavior)
reports the current keyword semantic compiler's operation count against its
unchanged 8,192-operation cap. That table is regenerated from the checked-in
assembly by `tools/generate_hia_language_registry.py`; it is the source for
current counts and remaining capacity. The initializer and bundle packer are
separately bounded images. These limits describe the bounded compiler family;
general module linking and the hosted worker, journal, verifier, publication
and process owners retain their separate implementation and acceptance gates.

## Build admission

Build the cold and keyword qualification from the same complete source
contract as the producer candidate. A prior commit's cold or keyword PASS does
not admit a changed source tree. The original cold and keyword qualification
budgets remain 180 seconds plus 3 seconds for owner cleanup.

```sh
python -B tools/replay_hia_selfhost_cold.py --output "$RUNNER_TEMP/hia-cold.json"
python -B tools/qualify_hia_selfhost_keyword_bundle.py \
  --compiler "$RUNNER_TEMP/hia-cold.cold/qualification.evidence/B3.image.bin" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" \
  --output "$RUNNER_TEMP/hia-keyword-bundle.json"
python -B tools/build_hia_core_json_cli.py \
  --compiler "$RUNNER_TEMP/hia-keyword-bundle.evidence/B3-bundle.image.bin" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" \
  --keyword-qualification "$RUNNER_TEMP/hia-keyword-bundle.json" \
  --output-profile elf --output "$RUNNER_TEMP/hia-keyword-compiler"
```

Every output directory/report must be a new path. The keyword qualification's
original evidence directory and recorded predecessor files must still exist.
`--keyword-qualification` admits only the ELF Core-JSON compiler output in this
version. Omitting the option keeps the original classic build path; failures
in the keyword path never fall back to that path.

`tools.hia_keyword_compiler_admission.KeywordCompilerAdmission` reads the
original outer and nested reports, process owner and requests. It checks the
matching source map, completed owner, original deadline and cleanup budget,
strict positive checks and complete 19-by-2 family inventory. It then reads
B1/B2/B3 component inputs, original receipts, full output buffers and images.
The compilation lineage binds each component to its actual predecessor and
each bundle packing operation to its own keyword packer and exact frame.
The initialized adapter, initializer and semantic bytes must form the entire
bundle; each original generation must be stable.

The cold report's compiler hash belongs to the **classic predecessor**. The v2
manifest's top-level `compiler_sha256` belongs to the **complete B3 initialized
keyword bundle**. A bare semantic image is not accepted as that bundle.

Both the Core-JSON frontend and Core-JSON CLI packer are compiled by that
selected B3 bundle. The final HIA packing invocation receives the frontend and
complete bundle. The build driver independently compares the complete emitted
ELF, call relocations and payload with that fixed composition. Before
publication it rereads admitted inputs and the current source map.

## Manifest and consumer

The new manifest preserves the existing output profile, Linux x86-64 target,
object-building ABI and original process deadline. It adds
`compiler_family: keyword-modules-v1` and a closed `keyword_bundle` provenance
record with:

- Raw outer and nested qualification SHA256 values and the classic predecessor
  SHA256.
- Complete bundle SHA256 and size, initialized adapter SHA256 and size.
- Separate initializer, semantic and keyword packer source/image identities.
- The private-workspace initialization requirement and original 180 + 3 budgets.

The top-level `packer_sha256` is the newly compiled **Core-JSON CLI packer**.
`keyword_bundle.components.packer` is the separately qualified **keyword
bundle packer**. They have different roles and are retained separately.

The v2 source map has exactly the three keyword HIA sources, Core-JSON frontend,
Core-JSON CLI packer and support contract. These sources ship as wheel data.
v1 continues to require its original classic source map. Runtime does not
import the source-tree build tools or compile resources during discovery.

The existing consumer checks the operator-pinned manifest, installed source
bytes and executable bytes. For v2 it also checks that the executable embeds
the declared complete bundle and the initializer/semantic image extents and
hashes. It executes the sealed selected compiler through the original bounded
process owner and checks the resulting object's exact import/export inventory.
The producer description and emitted receipt carry the same family and nested
provenance; a detached description cannot mutate the selected identity.

The runtime consumer does **not** reopen or independently replay the original
qualification. Its description labels this as builder-observed qualification
identity, not consumer replay. Neither the manifest nor the support declaration
proves all-input compiler correctness or activates production. Generated
programs remain unexecuted by this object build; Typed workspace execution and
its result ABI are unchanged.

## Validation

Source controls check v1 compatibility, detached discovery, selected sealed
bytes at the public API boundary, explicit parameter propagation and installed
resource inventory. Their synthetic descriptor bytes are never executed and
are not native qualification evidence.

The separate native gate, after a fresh matching-source cold and completed
keyword qualification, builds the actual frontend/packer/compiler and consumes
v2 through the existing public selfhost API and producer. It retains original
build and compilation receipts, verifies the selected family and no fallback,
and exercises installation resources. This gate is additional to all original
cold, keyword, language, Typed and native gates; it does not replace or weaken
them.
