# Complete-Core components in the normal native source domain

`current-budgeted-core-components-v1` is an explicit source and construction
profile. The existing 1,914-path authority and its normal entry points are
retained byte for byte. The new profile admits precisely these complete HIA
sources, in addition to every existing path:

| Role | Source | Bytes | Existing backend selection |
| --- | --- | ---: | --- |
| frontend | `examples/hia_bootstrap/current_budgeted_core_frontend.hepta` | 205,470 | `v1` |
| object | `examples/hia_bootstrap/current_budgeted_core_object.hepta` | 346,599 | `v1` |
| linker | `examples/hia_bootstrap/current_budgeted_core_linker.hepta` | 127,774 | `div` |

The selector checks every complete source against its frozen SHA-256. It does
not infer authority from a directory scan, a Python filename, a manifest label,
or the presence of a precompiled image. The complete native authority has 1,917
paths; the cold input list has 1,916 and continues to exclude its own generated
`docs/HIA_SELFHOST_CORE_SUPPORT.json` result. The old fixed documents are
recovered exactly by removing only these three rows. Extra, changed, missing,
duplicated, reordered or differently serialized predecessor rows are rejected.

## Normal authoring and entry selection

Run the source-only catalog author from the selected complete checkout:

```sh
python -m tools.hia_current_core_native_profile
python -m tools.hia_current_core_native_profile --check
```

The author uses the existing `synchronize_authorities` writer. Its only outputs
are the two path catalogs. It does not write the generated support contract,
native metadata, cold qualification report, raw-flat component images or their
manifests. Those remain products of their normal owners.

The new normal preparation entry is
`tools.hia_current_core_native_prepare`. Its arguments include the same source,
base commit, preseed and output paths as the retained entry, and require the
following explicit selections together:

```text
--ndu-profile current-base-ndu-v1
--source-phase-profile current-source-length-frame-v1
--qualification-factory-profile current-word-factory-v1
--reference-vm-profile current-guarded-word-v1
--core-components-profile current-budgeted-core-components-v1
```

The complete entry is a reversible source transformation of the retained
preparation entry. Its native contract producer, process owner, preseed
verification, full before/after source map, two equal plan regenerations,
metadata checks, report admission, source manifest serialization and later
checks remain unchanged. It delegates Worker asset generation to the separately
named `tools.generate_hia_current_core_native_worker_sources`, whose complete
source likewise reverses to the original Worker author.

The selected NDU package relation uses the real current-base observation and
all its original checks: complete 89-source rank input, 99 package inputs,
eight actual products, two independent constructions and 205 recorded native
calls. The only changes in its private, explicitly reconstructed selector are
the complete authority relation and the corresponding path count. Actual reads
remain actual reads, with unchanged callbacks and final physical checks. No
historical authority buffer replaces a physical file. The old selector still
rejects the new authority. This relation permits reproduction of the existing
NDU package bytes; it does not grant the new source tree the old observation's
cold or delivery qualification.

## Construction graph and original boundaries

The normal plan retains seven construction stages. The new graph retains every
node in the prior graph, including the complete prefix of stage 3,
`complete-vms`. Only then does it append three ordinary source-to-Core,
Core-to-reference-wire and independent-backend productions, followed by three
raw data publications. These are **nine additional native calls**. They have
not already occurred merely because the previous graph succeeded.

| Publication | Installed relative path | Mode | Maximum |
| --- | --- | --- | ---: |
| `current-budgeted-core-frontend.flat` | `components/current-budgeted-core/frontend.flat` | 0400 | 1 MiB |
| `current-budgeted-core-object.flat` | `components/current-budgeted-core/object.flat` | 0400 | 1 MiB |
| `current-budgeted-core-linker.flat` | `components/current-budgeted-core/linker.flat` | 0400 | 1 MiB |

Publication descriptors are inserted immediately after the four original VM
publications. All subsequent prior-publication indices shift by exactly three;
the corresponding plan node bytes, aliases and descriptors remain unchanged.
`graph_relation` compares all seven complete old/new plans, all import records
and every publication. The only added stage imports are the three actual HIA
sources and the existing div backend. The normal 64-import bound is unchanged.

The qualification recipe remains the original 58 roots, 60 phases and 907
bindings. The two workers, one archive worker, two pending archives, four
unsealed phases and existing wall limits are unchanged. The new raw-flat data
publications are not new qualification roots. The native descriptor consumes
the actual enlarged installed-tool manifest through its existing checks; no
new root index or fake executable is added. The current source contract and
its complete matching cold report must be regenerated and actually qualified.

## Ordinary compiler consumer

The raw-flat publication provenance is the normal native construction plan.
It must not be relabeled as the ordinary batch's B3 compiler provenance.

The ordinary host-controlled component producer remains
`tools.build_hia_current_budgeted_core_components`. It admits a completed cold
report matching the whole current source domain, uses the existing sealed
source builder and retains the complete `HIANAM01` request, original three
sources, complete source/image reply, compiler, cold report and bootstrap
records. `NormalCoreComponentInputs` independently checks that original chain.

The ordinary two-object compiler builder remains
`tools.build_hia_current_core_compiler`. It consumes that verified component
record, retains the seven actual phases and five component calls, checks all
object/text/relocation/link data and publishes its explicit compiler manifest.
It does not run the produced ELF or change the process OS entry. The separate
normal compiler consumer retains the three-resource slot ABI and explicit
16-byte result slot. Neither the source catalog nor a newly written manifest
constitutes a proof that a compiler image is correct.

No provider is silently activated by this profile. A real current cold pass,
actual component batch, actual two-object construction and explicit consumer
selection remain separate requirements. No old 1,914-path cold result can admit
the 1,917-path tree. This source work does not establish formal machine safety,
full language coverage, backend self fixed point, or installed self rebuilding.
