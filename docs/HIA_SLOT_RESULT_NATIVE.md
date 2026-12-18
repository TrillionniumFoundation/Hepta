# Native slot-status result owner

`HEPTA_HIA_SLOT_RESULT_MANIFEST` selects the complete HIA result program in
`examples/hia_bootstrap/slot_status_result.hepta`. Selection requires the native
slot ledger; the worker bundle checks this dependency before loading any image.
The unselected service retains its original result method.

The author is retained from hepta-runtime commit
`4da2d1c4aa01c4c6c31e1b667207fc708f96f7b1`,
`hia/authoring/public_hia_slot_status_v1/author_slot_result.py`. Its complete
program and helper generation are unchanged; only the repository CLI changes.
The 349307-byte assembly has SHA256
`8dd62b3183a210c4c46738ffb4ca24945a730bfb657807da150b9a2e8899758b`,
90 functions, 1198 blocks and 5829 operations. This is source identity, not a
claim that the ordinary service has passed native qualification.

The existing deferred read transaction obtains the row, version and lease count
once. The native ledger's exact opcode-2 receipt, loaded image identity, owner
and original SQLite connection accompany that snapshot. The result HIA program
checks snapshot fields, canonical unsigned integers, receipt shape and payload,
hashes the actual receipt and emits the complete result JSON. The bridge checks
the full ABI return value, immutable input, buffer extents, canonical transport
and original owner identity before allowing that result to return.

`tools/build_hia_slot_result.py` requires a completed cold replay whose complete
source map matches this checkout. It retains the actual native compile receipt.
`SlotResultNativeTests` runs the original 17 slot-status cases without edits,
then a three-owner bundle call and two isolated calls through the original
worker entry. Hosted result, journal and slot fallbacks are forbidden. Source
controls use explicitly nonexecutable fixtures and are separate from these
native tests. The existing cold-report environment variable is
`HEPTA_HIA_SLOT_STATUS_COLD_REPORT`.

SQLite effects, journal durability, image admission and the worker's surrounding
transport remain existing owners. This component alone does not qualify the
whole service or remove those remaining implementation dependencies.
