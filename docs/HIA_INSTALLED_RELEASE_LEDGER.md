# HIA installed Worker release ledger — finite candidate

This component supplies a new HIA state machine for installed-release leases.
The exact native program decides all transitions. The Python journal performs
descriptor-relative file I/O, byte comparisons, writer serialization, fsync,
and recovery of the same journal update. It has no Python policy fallback.

It is a component candidate. It is not connected to default Worker selection,
does not start a business process, and does not delete an installation.

## Lifetime and original owner

A Store artifact/generation lease protects a different lifetime from the
installed Worker entry, helpers, collection volumes, current selection,
rollback reference, and still-running original process. This ledger retains
the installed-release subject, original request body, lease, and original job.

A missing terminal receipt remains UNKNOWN. Absence from a current listing is
not evidence that the original process never started or has terminated.

## Wire and native transitions

Words are unsigned little-endian 64-bit integers. Digests are complete 32-byte
SHA256 values. A request is exactly 256 bytes:

| Offset | Bytes | Meaning |
| --- | ---: | --- |
| 0 | 8 | HIRJEV01 magic |
| 8 | 8 | Version 1 |
| 16 | 8 | Event |
| 24 | 8 | Expected original sequence |
| 32 | 32 | Complete installed Worker subject |
| 64 | 32 | Lease identity |
| 96 | 32 | Complete original request body |
| 128 | 32 | Original process-owner job identity |
| 160 | 32 | Authenticated observation receipt |
| 192 | 8 | Required observation flags |
| 200 | 56 | Reserved, zero |

State has a 320-byte header and 144 bytes per lease. It binds the subject,
collection, complete Worker inventory, and operator authority. Rows are sorted
and unique by complete lease identity. At most 4,096 rows are retained; terminal
rows are never evicted to admit more work. Capacity and sequence overflow refuse.

INITIALIZE uses lease/body/job fields for collection/inventory/authority.

| Event | Native admission and effect |
| --- | --- |
| INITIALIZE | New empty state; four nonzero authority bindings. |
| ACQUIRE | New identity only while ACTIVE; exact retained identity/body is unchanged. |
| BIND | RESERVED to BOUND with the preallocated original nonzero job. |
| UNKNOWN | RESERVED or BOUND to FENCED, preserving the original job. |
| RELEASE | BOUND/FENCED to RELEASED with that job and authenticated terminal receipt. |
| NO_EFFECT | RESERVED/unbound FENCED to UNLAUNCHED with original-owner never-submitted receipt. |
| REFERENCES | Records current/rollback references and their complete observation receipt. |
| RETIRE | ACTIVE to DRAINING; refuses new acquisitions. |
| RECLAIM | DRAINING to RECLAIMING only after both references and every lease clear. |
| ABSENT | Records separately authorized removal and actual absence/durability observation. |
| OBSERVE | Validates and returns the complete unchanged state. |

Flags and digests represent already authenticated observations. They are not
signatures, capabilities, termination proofs, or public MCP authority. The
private caller must authenticate the same original process owner, and cannot
synthesize a terminal receipt from a timeout.

RECLAIM additionally requires external live-lease exclusion, serialization of
current/rollback selection, and complete installation identity verification.
Those owners are not implemented by this candidate. Every journal receipt has
process_launch_authorized=false and installed_release_deletion_authorized=false.

## Persistence and recovery

The directory is owned mode 0700; files are owned regular mode 0600 with one
link. Opens reject links. Complete reads compare descriptor and path identity
before and after. The journal binds its original directory, lock, subject,
authority, source, and loaded image. Forked objects cannot be reused.

A per-object thread lock and kernel file lock serialize writers. The native
policy checks expected sequence while those locks are held. An update persists
the original intent, persists the next snapshot, renames and fsyncs it, reads
the complete bytes back, then removes and fsyncs the intent. Creation fsyncs the
parent directory. Missing original snapshots cannot be silently reinitialized.

observe() never recovers. recover() can finish only the retained pure journal
transition. It cannot launch/relaunch, close a foreign handle, or delete an
installation. Partial intents, changed staged bytes, unknown predecessors,
replaced locks, and changed authorities are refused and remain fenced.

Trusted OS/filesystem behavior remains an assumption. This does not protect
against privileged disk rollback, a compromised interpreter, or arbitrary
mutation of a trusted operator process.

## Reproduction and evidence boundary

Build a new program with an explicitly pinned native compiler:

~~~sh
python3 -B tools/build_hia_installed_release_ledger_candidate.py \
  --compiler /absolute/operator/compiler.flat \
  --compiler-sha256 <complete-compiler-sha256> \
  --source examples/hia_bootstrap/installed_release_ledger.hepta \
  --source-sha256 <complete-source-sha256> \
  --output /absolute/new/candidate-directory
~~~

This does not extend the compiler's prior cold source contract or activate a
default Worker helper. Compiler provenance is checked separately.

Run actual native finite controls:

~~~sh
python3 -B tools/qualify_hia_installed_release_ledger.py \
  --image /absolute/candidate/installed-release-ledger.image.bin \
  --image-sha256 <complete-image-sha256> \
  --source examples/hia_bootstrap/installed_release_ledger.hepta \
  --source-sha256 <complete-source-sha256> \
  --output /absolute/new/controls-directory
~~~

Sixteen test methods, no skipped cases: original identity; sorted rows;
capacity/sequence bounds; UNKNOWN fencing; terminal/reference/retirement
barriers; malformed frames; full-byte reopen; actual thread/process contention;
four actual child exits at durable boundaries; two partial-write exits;
snapshot loss; descriptor custody; and fork ownership.

Reports label synthetic subject bytes. Process-crash tests do not establish
power-loss durability, actual Worker lifecycle closure, a complete default
source profile, all-input semantics, another platform, or absolute safety.

## Runtime integration still required

Resolve the original owner/body binding before consulting a newly selected
release. Persist the original FrozenOwner and preallocated job, reserve and bind
the original lease, then publish the original JobRecord and perform its sole
launch. A lost acknowledgement retains that reservation/UNKNOWN; later calls
observe the same original identity and never restart the launch.

The intended connection is a private fixed operator helper on the selected
Linux x86-64 Worker host. Subject, policy/helper pins, authority, and journal
paths come only from fixed operator configuration, never MCP parameters.
Helper results confirm journal state and do not grant launch authority.

Authenticated terminal observations, installed-entry live leases, rollback/
selection serialization, and complete installed collection custody must be
qualified together before reclamation. The host author, Python journal,
installation, and runtime remain outside a wholly HIA implementation claim.
No previous cold/default/physical-consumer qualification transfers here.
