# Native selected-compiler receipts

These four HIA owners connect measured compiler output to the existing Worker
receipt boundary. They do not qualify public installed Worker selection, shared
delivery, or the whole native Worker.

| Owner | Existing Worker role | Responsibility |
| --- | --- | --- |
| `worker_compiler_report.hepta` | 54 | Bind actual compiler output, independently measured facts, installation backend identity, and requested exports. |
| `worker_compiler_build_observation.hepta` | 36 | Reject a report whose physical facts or closed native claim set differ. |
| `worker_compiler_retained_build.hepta` | 41 | Bind a verified object artifact reference and emit the retained native report. |
| `worker_compiler_emit_receipt.hepta` | 35 | Preserve the public Emit receipt shape while identifying the selected native backend as `hia-selfhost`. |

## Actual output and identities

The report owner consumes a private `HIAWCR01` frame. It contains a complete
immutable-compiler `HIAWCER1` result, including its `HIAWCPB1` object product,
followed by the JSON tuple `[physicalFacts, installationIdentity, exportNames]`.
The physical facts are independently measured by the Worker. They are not
accepted from a compiler's stdout report.

The owner verifies all frame extents, reserved fields, the complete `HIASBR01`
process completion record, and the actual `HIAOER01` defined/undefined symbol
inventory. Requested exports must exactly equal the defined inventory. Undefined
symbols must belong to the existing seven-import allowlist. Original Core bytes,
transformed compiler input, frozen configuration, captured compiler files,
selected backend, actual object bytes, and their distinct digests remain bound.

The report schema is `hepta.hia.program.selfhost-native.v2`. The existing hosted
schema would assert hosted publication and is therefore not reused. The native
report records complete sealed-input capture and successful child retirement.
Its closed claims explicitly leave hosted publication, Python emission,
production activation, and whole native qualification false.

The observer and retainer validate the full closed report shape, its capture,
producer provenance, optional delivery/execution profile pairing, symbol lists,
and physical artifact identity. They reject unknown fields, mismatched hashes,
partial process capture, unearned completion flags, and contradictory compiler
selection. The original direct-backend owners are unchanged.

## Process and release boundary

All four executables use the existing native MCP stdio packer in mode 33. They
accept the sealed ordinary memfd used by Worker `RUN`, and return the existing
eight-byte length-prefixed observation. An unsealed pipe is rejected. No new
Worker action, syscall, role number, or argument ABI is introduced.

`release_stage_worker_compiler_report.hiastd` is an independent release recipe.
It captures and compiles the owners twice, builds their ordinary executable
wrappers through HIA, compares complete ELF bytes, recaptures physical sources,
and publishes the four named `hia-worker-compiler-*` programs. Registration in
the aggregate source authority and release collection remains a separate step.

## Qualification

Run from an unchanged checkout, using a previously qualified immutable-compiler
component directory and fresh evidence/executable directories:

```sh
python3 -B -m tools.qualify_hia_worker_compiler_report \
  --prerequisite /absolute/path/to/bound-evidence \
  --output /absolute/path/to/new-receipt-evidence \
  --executables /absolute/path/to/new-receipt-executables
```

The qualifier rechecks the prerequisite's physical source and compiler pins. It
compiles each HIA owner and the stdio packer twice with the existing compiler
limits, compares full native executable bytes, and runs ten tests under the
original 180-second test limit with assertions enabled and no skips. Three
fresh actual compiler executions cover a default Core, a changed Core, and an
explicit paired delivery/execution selection. Negative controls cover malformed
frames and JSON, inventory disagreement, incomplete child retirement, wrong
installation/backend/artifact hashes, invalid profiles, extra fields, wrong
capture facts, unsupported imports, and unsealed process input.

The evidence records actual component success separately from
`installed_selection_binding_qualified`, `shared_delivery_qualified`,
`whole_native_worker_qualified`, and `whole_native_delivery_qualified`, all of
which remain false here. Public Emit integration and installed compiler
lifecycle must pass their own complete execution gates before those claims can
change.
