# Explicit batched-sync exporter in the complete native build

`current-source-export-batched-sync-v1` selects the complete HIA exporter at
`examples/hia_bootstrap/cold_source_export_batched_sync.hepta` in the original
seven-stage native construction. The original exporter, argument-journal
profile and all original preparation functions remain unchanged.

The new development entry is `tools.hia_current_export_sync_prepare`. It keeps
every original argument and requires the additional
`--source-export-profile current-source-export-batched-sync-v1`. Its NDU
selection is explicitly `current-source-export-batched-sync-ndu-v1`. Use the
unchanged `tools.hia_current_argument_journal_preseed` to construct the same
seven independent bootstrap inputs; no new preseed or historical exporter
binary is accepted by the build.

Run `python -m tools.hia_current_export_sync_profile` in the selected complete
source checkout to write its reviewed authority and two complete derived
entrypoints. `--check` compares all of these complete outputs. This operation
adds exactly one source to the 1922-member predecessor authority, keeps the
old source, and preserves the self-hash exclusion: 1923 authority members and
1922 contract inputs. The whole predecessor catalogs can be recovered exactly.
The separately checked NDU observation still covers the original 89-source
domain; the exporter is outside that domain. Existing observations do not
qualify the new full source tree.

The build compares all seven original plans, every node, publication and
binding. Only the orchestration binding for the exporter may differ. The
existing full argument-journal selection remains mandatory. Source
requirements remain `v1`; the ordinary emission backend remains the explicit
`cold-bulk-word` implementation, as required by the retained complete
`Stage.operational_profile` function. No invocation, stage, qualification
phase, resource limit or safety check is removed. The 60-phase recipe and its
907 bindings remain exact. Every generated wrapper has a complete byte inverse
to the retained predecessor source.

## Observed component qualification

The immutable predecessor source commit
`7774d641f8f21996422f5be2cf817b2a6ea8bbc7` was executed on the configured desktop
host in job `1a28a16cc6b-774e-5e7d`. The authoritative terminal state is
`succeeded`, exit zero, complete durable output, and empty stderr. There were
39 actual source-construction invocations, 36 original old/new valid and
refusal cases, and four complete 1922-member copy/audit invocations: 79 native
entries in total. The reconstructed original image was byte-identical to the
explicit original native-build image. The full copy took 51.399608555 seconds
for the original and 34.931269316 seconds for the candidate; candidate audit
took 26.580479286 seconds. All calls retained the original 60-second limit,
three-second cleanup and the one-CPU/1-GiB outer resource conditions.

The complete component report is 4,827,394 bytes with SHA-256
`3e45a71a40f5ae905b379183f9b2262a2d8dd84c9a17769e662ce5362d4caed2`.
The record and all raw files remain at
`/home/qian-qi/hia-private-core-current-a205-20261218/current-export-batched-sync-777-native-r4`.
Those observations cover the exporter component. The new normal preparation,
seven-stage reconstruction and full 60-phase cold qualification must execute
against their own complete selected source tree. They are not claimed by
these component results or by the source controls.

All file and directory syncs still precede the first success-receipt byte.
Incomplete copies have no successful checkpoint or supported resume state.
The original per-call limits, cold work limit of 180 seconds and cleanup
limit of three seconds remain unchanged. This profile grants no installed
diagnostic or whole-native-delivery qualification.
