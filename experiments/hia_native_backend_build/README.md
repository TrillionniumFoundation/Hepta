# Native construction of the Core compiler backend

Three additional build tools accept the paired source-builder manifest and
SHA256 options. They cover Core lowering, module emission and the byte ABI
wrapper. The default route and existing runtime selectors are unchanged.
The existing 25-tag machine command still compiles to the same bytes.
The new HIA command has 54 disjoint tags, with one for each runtime image
and one for each complete ABI table. The 2233-byte lowering table has an
independent 3072-byte bound. The existing 1024-byte unit and 2048-byte
bundle bounds remain in effect for all earlier products.

## Source and build results

The independent original inventory in `original.json` came from product tree
`1725f145283a2415c1540e7ed1b345746c8277a0`. An initial overlapping generation
changed the source closure in the development copy during baseline building.
The original gate rejected it. All three reference builds were then restarted
from the unchanged previous tree in a fresh output directory.

Changed tree `38e93c9e3844562ed2745bc463059d85dc7302a6` passed source checks
and all eleven cold checks within 78.402 seconds using the existing 180-second
limit. Two temporary filesystems had per-user quota errors before the trial.
The trial used a private executable temporary directory for its cold output.
The builds and tests wrote separate private files on disk.

The fresh default and selected CLI builds and the selected API all matched
the original 51 images and 54 manifests byte for byte. The API observer
checked 324 sealed HIA children, including all compiler and digest inputs,
command results, execute seals and 20-second limits. It rejected any attempt
to call the original hosted compiler and standalone manifest serializers.
The host still admits sources and image identities, verifies results, issues
the outer build record, preserves diagnostics and publishes artifacts.

## Acceptance and reproduction

The 118 distinct tests comprise 83 regressions and 35 original consumer tests.
The consumer suites used new selected builds for matching cold fixtures,
with 324 additional observed HIA children. They completed three offline wheel
builds, installations and independent installed executions. Each original
consumer retained its own reference behavior, refusal checks and limits.

The 138 refusal exercises observed 4989 native starts, including substituted
units, stale source and ABI entries, altered builder credentials, corrupted
digest results, short responses, competing files and late changes during
publication. All of the publisher's own links were withdrawn after failure.
The 487 standalone command cases cover every role, changed digest positions,
old command requests, invalid lengths and the existing transport limit.

Run `bash experiments/hia_native_backend_build/run.sh` from a Linux x86-64
checkout that includes the native filter observer. Supply the reviewed raw
M3 compiler in `SEED` and the local offline solver and packaging interpreter
in `CHECK_PYTHON`. Use a private executable temporary directory with several
GiB free. The experiment never changes production configuration or authority.
Detailed raw outputs remain private and all checked-in evidence is path-free.
