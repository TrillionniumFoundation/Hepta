# Native Worker compiler selection

`worker_compiler_selection.hepta` owns admission of the exact captured bytes
for the original canonical selfhost compiler. It retains the existing manifest
schema, executable layout, source set, profile strings, and bounds from
`hia_program_selfhost._Selection` and `hia_compiler_producer.SelfhostProducer`.
It computes SHA256 in HIA and parses JSON with the existing strict HIA decoder.

The owner checks the paired operator manifest path and digest, exact manifest
bytes, the closed twelve-field manifest, all four installed source hashes, the
actual executable size and digest, and its complete 176-byte syscall-only ELF
header. The optional shared delivery and execution profiles remain separate.
Unknown or duplicate keys, escaped duplicate keys, unsupported profiles, and
partial selections refuse before producing a selection record.

The resulting producer description and backend identity are byte-identical to
the reference description for the same captured inputs. Shared delivery,
shared execution, and the Worker source identity each affect that backend
digest. A declared cold-report digest retains the description
`operator_pinned_cold_report_identity_not_independent_replay`; it cannot assert
an independent cold qualification.

## Component boundary

The input is a little-endian frame containing `HIACPS01`, mode 1, seven
64-bit byte counts, a raw 32-byte Worker source digest, and seven concatenated
byte spans. The spans are the four-field operator selection JSON, the exact
compiler manifest JSON, executable bytes, then source bytes in this order:

1. `docs/HIA_SELFHOST_CORE_SUPPORT.json`
2. `examples/hia_bootstrap/core_json_cli_packer.hepta`
3. `examples/hia_bootstrap/core_json_frontend.hepta`
4. `examples/hia_bootstrap/selfhost.hepta`

The selection and manifest each retain a 16 KiB limit; each executable/source
span retains a 1 MiB limit. All spans must be nonempty, completely present, and
consume the whole frame. This private component framing does not change the
installed Worker `HIAWEC01` configuration or the protocol-03 capsule format.

The result begins with `HIACPSR1`. Its 160-byte header contains the total size,
manifest-path, executable-basename and description lengths, separate delivery
and execution ordinals, one zero reserved word, and three raw digests: backend,
manifest and executable. The UTF-8 path, basename and canonical producer JSON
follow. A refusal returns `0xffffffe0` through `0xffffffe5`, respectively naming
frame, selection, manifest pin, manifest contract, executable, or source failure.
No output bytes are authoritative after a refusal.

Two additional intake modes support the native file owner. Mode 3 contains
only the selection JSON; mode 2 contains selection JSON and the captured
manifest. Every remaining span length must be zero. These modes perform all
checks possible from their present inputs and return `HIACPSQ1`, a distinct
128-byte header plus the next path/basename. The header holds mode, total size,
path/basename sizes, declared executable size, delivery/execution ordinals and
manifest/executable pins. Mode 3 has no executable name, size or pin. Neither
mode returns a producer description or backend identity, and neither can be
consumed as a terminal `HIACPSR1` selection. Mode 1 retains its original full
domain and output exactly.

The leaf compiler uses a different manifest and machine-plan domain. It is
explicitly refused by this canonical compiler owner and remains a separate
selection path; accepting the Runtime configuration's leaf string alone does
not enable leaf Worker operations.

## Verification and remaining integration

Run the fresh native component gate from the repository root:

```sh
python -B tools/qualify_hia_worker_compiler_selection.py --output /absolute/new/evidence
```

The gate bootstraps B0 through B3, builds this owner from its current HIA source,
builds an actual Core-JSON compiler through its native frontend and packer, and
executes the admission image. It compares real selections with the reference
producer and exercises wrong hashes, source/ELF changes, malformed manifests,
field/profile mismatches and frame refusals under the existing 180-second test
gate. The generated source is checked against its author independently.

This is a pure captured-byte admission component. The separate
`worker_compiler_capture.hepta` owner captures and rechecks the real files; see
`HIA_NATIVE_WORKER_COMPILER_CAPTURE.md` for its independent evidence boundary.
The installation owner still needs to retain matching observations and recheck
them across the selected compiler's lifetime, bind the exact selection into Worker
discovery and immutable configuration, execute the selected producer, and
retain the corresponding build/proof/execution receipts. Those remaining
boundaries are not qualified by these component tests. The report keeps file
capture lifecycle, whole native Worker and whole native delivery flags false.
