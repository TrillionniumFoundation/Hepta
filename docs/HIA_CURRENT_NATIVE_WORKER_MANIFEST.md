# Current native Worker manifest author

This component reads the selected Core's complete source-row identity and the actual
helper and scheduling declarations. It does not substitute the historical
45-helper/Core-v2 Worker 03 model for current declarations.

The explicit protocol is `current-native-manifest-v1`: requests use `HIAWMF04`
and pinned tables use `HIAWMT04`. The current acf input declares 28 helpers,
five scheduling families, 72 units including pools, and 121 complete manifest
records. Counts come from the captured model and remain subject to the original
native limits: 64 request pieces, 256 records, 512 slots, 4096 operations per
record, a 1 MiB table, and a 64 MiB request.

## Inputs and outputs

Use `tools/generate_hia_current_worker_manifest.py --context ABSOLUTE_JSON
--output NEW_ABSOLUTE_DIRECTORY`. `--check` compares every output byte and the
complete directory member set. The context has schema
`hepta.hia.current-native-worker-manifest-context.v1`, a Core root/head/tree
with pinned raw commit and full source rows, and a pinned native source-input
map. Existing Core source paths must name that actual Core file; a second file
with identical bytes is not an accepted replacement.

The native input map has schema
`hepta.hia.current-native-worker-manifest-sources.v1` and explicit
`source_inputs` references. It excludes Python source. The author regenerates
the missing continuation frontend from the selected current packer author and
packer bytes. The resulting frontend and its producer inputs appear in the
manifest model and output set; a supplied conflicting frontend is rejected.

The outputs are the real HIA manifest-framer source, its exact binary table,
the generated continuation frontend, a complete source-pin inventory, a record
specification, and an authoring report. No historical recipe or emitted table
is accepted as a construction input.

## Qualification boundary

The Python code is a development-time author. Generated native programs use
the existing HIA byte ABI and exact admitted source/image/compiler inputs.
This component does not claim a complete Worker DAG, full release, installation,
ordinary request execution, or recovery. Those flags stay false until a separate
producer admits the complete dependency graph and the actual native consumer
runs. Historical Worker 03 and default sealed memfd results are unchanged.

## Source-admission and construction scope

The standalone functions and CLI check captured bytes, raw commit identity,
declared rows, and the current files they consume. The caller's outer producer
must establish the complete row map's relationship to the ordinary Git tree
and retain complete source/Git admission and before/after closure. A context
or authoring report cannot replace that external admission. The authoring
report states this scope and grants no standalone normal-source qualification.

Continuation generation captures both the current in-process assembly adapter
and the actual document author. It generates the packer DSL once, renders that
same DSL through the current document/assembly path, and requires exact
equality with the captured checked-in packer bytes before embedding its body.
The original native extents and byte ABI are unchanged. The assembler and its
tools remain subject to the outer producer's complete tool admission.

The original 42 context-bound controls are retained. Four additional controls
cover the explicit adapter/document pins, stale packer rejection, changed
adapter-row rejection, and the single compared-and-embedded generation.
These prepared controls require execution under the original finite owner;
their source alone does not grant a test result or Worker qualification.
