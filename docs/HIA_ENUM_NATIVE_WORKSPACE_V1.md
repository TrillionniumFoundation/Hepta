# Native workspace v7 enum entry

`hia-workspace-enum-link` reads a complete
`hepta.hia.core-workspace.v7` document on standard input and writes the
fully admitted primitive Core on standard output. The executable runs the
enum facts, enum type policy, function graph, enum materializer, complete
nominal admission, entry projector and primitive admission in that order.
Its runtime does not call a Python adapter or a host semantic compiler.

The three enum HIA sources and their authors are the complete original
sources from `9edc26e5e1af676d639a956b95bd8268ebc9b9cd`. The new work
constructs a single native entry, a release recipe, reproducible component
preparation and current native acceptance. It preserves the old source
selection and controls as an explicitly separate historical data domain.

## Language and ownership boundary

Every module retains its explicit imports, exports, type imports and type
exports. Records and enums have nominal identity across modules. Two aliases
of one declaration retain one identity; declarations with identical layouts
in distinct modules remain distinct.

An enum has 1 through 32 named variants and at most 16 field occurrences
across those variants. Its representation is a `u32` tag followed by the
payload slots of every variant in declaration order. A payloadless enum
still consumes one slot. Nested layout and signature checks include the
tag. The original bounds remain: 128 declarations, 2048 total fields,
512 flattened slots, 32 layout levels, 16 parameter slots and six return
slots, 8 MiB JSON, and the existing private native workspace capacities.

The complete nominal constructor checks the materialized composite before
entry projection or primitive erasure. It retains enum payload ownership,
stored-loan refusal, exhaustive matching, variant membership, field typing,
privacy and acyclic layout checks. Field names may repeat across different
variants. Public entry exports retain the original scalar ABI. Generic
instantiation, task declarations and an expanded public resource ABI are
outside this entry's finite scope.

| Stage | Actual HIA owner |
| --- | --- |
| Raw JSON and enum facts | `core_enum_workspace_json.hepta` |
| Enum declaration and layout policy | `core_enum_workspace.hepta` |
| Function graph | Existing `core_module_graph.hepta` |
| Exact materialized composite | `core_enum_workspace_materializer.hepta` |
| Nominal semantics before erasure | Complete `hia-nominal-constructor`, profile 4 |
| Public entry projection | Existing `core_chain_workspace_projector.hepta` |
| Primitive admission | Existing `core_admission.hepta` |

The enum owners use `HIATYP07` and `HIATYR07`. Versions 2 through 6 retain
their original sources and version refusals. The container uses the existing
`HIATCP06` mechanical six-image/one-ELF transport. That container marker
does not select a workspace schema. The enum HIA images select v7, and the
native controls reject the five older type packet versions. The fixed
transport's complete bytes are reused unchanged; it has no JSON, name,
type or ownership policy. The HIA packer fixes all role addresses and the
complete nominal ELF, so input data cannot select a host executable.

## Native release recipe

`release_stage_enum_workspace.hiastd` adds only `hia-workspace-enum-link`.
The recipe has 355 nodes, 270 handles and 54,594 bytes, with SHA-256
`bcedd9c9f8e0b780b62009ea5f2853d5186924c97181a63663e674566f1534bc`.

It uses the current `CollectionRecipe` construction machinery and
`compile_exact` for the six role images, packer and required construction
inputs. It imports the complete same-release `hia-nominal-constructor`.
The native packer output is compared with a separately constructed complete
ELF, including every role byte, the complete nominal image, all eight
address/length holes and both ELF extents. The recipe recaptures all declared
sources before publication. The current shared release catalog registers this
unchanged recipe as stage 46 after scalar-helper workspace construction. It
publishes `hia-workspace-enum-link` as the 169th ordered release member and
imports the complete same-release nominal constructor from stage 2. The three
enum owners and the recipe are now explicit native-authority and cold inputs.
Every prior stage-45 table row and authority member is retained unchanged.
The final native source contract and complete cold, installation and rebuild
acceptance must be regenerated and qualified for the resulting source.

## Completed component acceptance

The final local campaign used the current committed seven component roots
from source base `6d52996c58351ec38106744bdb7997a166b13358` plus the exact
new sources recorded in the receipts. These are current component roots;
the driver and process-owner roots are not the original `10d5` cold roots.
The component campaign grants no original cold qualification.

| Observation | Actual completed result |
| --- | --- |
| Nominal and public component construction | 133 owned native construction calls |
| Component preparation source custody | 141 complete current files, including three transport assembly authors and 98 Python observer modules |
| Independent enum entry constructions | Two builds, 36 owned native calls each; all images and complete products equal |
| Original native boundary controls | Four unchanged complete original test-method ASTs, 38 native calls with full output buffers and canaries |
| Positive workspaces | All five original fixtures, including nested enums, payloadless enums, six return slots and duplicate aliases |
| Independent native execution | 1024 actual calls per fixture, 5120 total; every low byte and four distinct high-bit patterns |
| Negative workspaces | All 13 original fixtures refused at their declared framing, types or nominal boundary |
| Owned control processes | 35, including the isolated boundary observer, native entries, public compiler, independent observer build/link and C consumers |
| Current source controls | Six tests passed; actual unittest elapsed time 2.779 seconds |
| Terminal custody | Complete source and artifact byte/stat/directory identity recapture passed |

These counts describe different observations. The 38 direct native controls
and 5120 subject calls run inside owned control processes; they are not
extra process-owner invocations. The 35 process count includes independent
observer tool invocations and is not described as 35 HIA compiler calls.

The product is 6,695,889 bytes with SHA-256
`c46eebbb58f31b95da9cd8f625ac8cc38167de3b0aba3098f6af1f50ea51e20a`.
The two input components were independently constructed from current HIA:

| Component | Bytes | SHA-256 |
| --- | ---: | --- |
| Complete nominal constructor | 5,239,497 | `7a0a3395707fc75a164306749768e0118714526126aeaa93ec6b5b154f5d0511` |
| Public HIA source compiler | 1,362,023 | `72cfe209ef38a8367ca328f2445c14ad1e06babe05806f7486a7a4e2b38948f2` |

These component bytes differ from the older qualified `bd56074` installation
artifacts. The receipts record that inequality. No old installation or
whole-cold status is transferred to them. The final input preparation also
checks the explicit named `source_input` entry instead of rewriting that
existing source to the bootstrap helper's default entry name.

For every positive workspace, the real native public compiler emits a
complete object receipt. The original independent C consumer is unchanged.
It checks all 64 return bits against its finite oracle and reads the entire
loaded RX text before and after the campaign. Independent GNU linking is
observer machinery; the subject instructions come from native HIA.

The 13 negative fixtures include distinct nominal identities with equal
layouts, duplicate variants and fields, incomplete matches, unknown
variants, wrong payload types, stored read and mutable loans, private-type
exposure, cycles, unresolved imports, generic enums and excess payload
occurrences. Refused entries publish no Core bytes. Actual nominal refusals
retain the complete native diagnostic and prevent later projection.

## Historical controls and retained evidence

`hia_enum_draft_history_v1.json` retains 16 complete original files with an
offline proof of the original Git commit, relevant trees and exact blobs.
That includes the entire original native tests, old adapter, old builder,
old profile and source successor. The reader rejects altered tree/source
data and attempts to turn retained data into historical qualification.

The four executed original method bodies cover the 16/17 parameter and
6/7 return-slot boundaries, five older packet versions and unchanged v6
comparison, exact materializer reply/occurrence identities, decoded duplicate
JSON fields and closed enum envelopes. The other original methods remain
complete retained data. The new positive and negative campaigns execute the
entire original case inventory through the new native entry. This is not a
claim that the complete old suite or its old source selector was rerun.

`HIA_ENUM_NATIVE_COMPONENT_V1.json` contains 91 complete compressed evidence
members: the current reports, both construction reports, input construction
report, roots, all retained output buffers, all positive Core/object/shared/
consumer records, refusal frames and source-test output. Each member records
its uncompressed size and SHA-256 with a `zlib_base64` payload. The final raw
component report is 209,949 bytes, SHA-256
`dffb9a1741f270df6e9df0be2218afccb2c15788d896047b285a40316866214a`.

The earlier input attempt failed because the selected source has a named
entry; the first complete campaign failed when the isolated observer's
empty `PATH` prevented GCC from finding `as`. The fixes preserve original
HIA and C source bytes. The final observer selects `/usr/bin/` explicitly
with `-B/usr/bin/`. Those earlier failures are recorded, and the final
campaign reruns both constructions and every control.

## Reproduction

Use an explicit JSON receipt containing the seven ordered current root
names, absolute paths, byte lengths and SHA-256 values. Preparation compares
each complete root with the current checkout's exact committed Git blob.
Output directories must be new.

```sh
python -B -m tools.prepare_hia_enum_component_inputs \
  --roots /absolute/current-component-roots.json \
  --output /absolute/enum-component-inputs
python -B -m tools.qualify_hia_enum_native \
  --inputs /absolute/enum-component-inputs \
  --output /absolute/enum-native-qualification
python -B -m unittest tests.test_hia_enum_native_pipeline -v
python -B -m tools.generate_hia_enum_release --check
```

Preparation retains the actual native invocation receipts and full current
source custody. The gate requires that complete capture, holds the real
input executables, compiles twice, executes the entire finite campaign and
recaptures sources and artifacts at completion. Whole cold, complete old
suite, installation and whole-native-delivery flags remain false. The
aggregate release registration is source-complete at stage 46. Its final
contract still needs matching native regeneration and the full cold and
installed rebuild; the component observations above do not qualify that
later aggregate source.
