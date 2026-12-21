# Native admission and counted proof input binding

The explicit `native-core-v8-counted-call-cfg-entry-binding-v1` qualification
joins an actual ordinary native Core admission with the existing complete
counted-call proof gate for the same original input bytes.

## Actual checker path

`tools/hia_native_counted_admission.py` selects the existing three-owner
`native_helpers_scope`. It takes an original admission checkpoint, calls the
public `hepta.hia_program.verify_program`, and obtains the successful current
observation for that exact canonical Core. The production owner requires one
new invocation in the original process and thread. Its existing source, image,
manifest and common compiler identity checks remain in force.

After that scope closes, the existing reference checker independently prepares
the counted resource, control and call trace. Both the original UTF-8 bytes and
the canonical Core bytes must equal the native input. A native selection or
admission failure propagates before reference preparation; no fallback is used.

The three original positive inputs remain mandatory: both original counted
fixtures and the scalar-return-with-two-loans fixture. The existing native
composition test suite also checks a real native refusal without entering
reference preparation. Its normal cold-source fixture is reused.

## Complete original gate

Run the explicit qualification with a clean exact checkout and a prepared
matching-source three-owner selection:

```sh
python -B tools/qualify_hia_native_counted_admission.py \
  --expected-head <full-commit> \
  --lean <pinned-lean-4.19.0-bin> \
  --owner-selection <selection.json> \
  --output-directory <new-directory-outside-source>
```

The selection JSON has exactly these seven fields:

```json
{
  "owner_profile": "hepta.hia.program.arm64-scalar-hia-lowering-object.v2",
  "lowering_manifest": "/absolute/path/lowering/manifest.json",
  "lowering_manifest_sha256": "<sha256>",
  "container_manifest": "/absolute/path/container/manifest.json",
  "container_manifest_sha256": "<sha256>",
  "core_admission_manifest": "/absolute/path/core/manifest.json",
  "core_admission_manifest_sha256": "<sha256>"
}
```

The public CLI uses the original `clang_capture.run_bounded` to own an isolated
`python -I -S -B` process containing native admission and the unchanged complete
`qualify_hia_counted_call_cfg` gate. Both phases share one external 900-second
allowance. Original complete-case limits remain 60 seconds, two MiB of source,
and one MiB of captured proof output. All original observations, cold Lean
models, positive cases and refusal controls remain required.

The internal phase writes `kernel_checked_pending_original_owner`, with
`ok: false`. Only the external owner can issue the passing report after a real
exit zero within its original bound. The original report and every retained
file are checked by byte count and SHA-256, and each original complete heap
case is bound to the native-admitted source. Native records and proof input
traces are retained separately for inspection.

## Established scope and remaining assumptions

A successful run establishes that these finite source inputs were admitted by
the actual selected native checker, and that the existing kernel obligations
were checked for exactly the same source and canonical Core. Those obligations
include the existing counted control, call contexts, returned-loan bindings,
physical memory walks and original call-entry event/action-prefix witnesses.

The reference trace is an additional independently checked premise. This does
not prove a general refinement of the native checker implementation, Python
exporter or evaluator. The existing model and finite-observation limitations
remain unchanged. The two other selected images are mapped for the existing
product owner identity; lowering, object emission and ARM target code are not
executed by this qualification. Calls and loans in the proof inputs do not
therefore gain ARM scalar-lowering support.

This is qualification evidence. It does not add an Agent proof selection,
import serialized receipts as execution authority, or qualify installation.
The ordinary product build, execution, journal and release gates remain
separate requirements.
