# Source capture hashes the complete admitted file domain

Native source audit admits regular, single-link files of at most 64 MiB. The
capture owner checks the complete file against its supplied source pin and
retains the protocol's path, extent, identity and publication checks.

## Hash the captured bytes

The HIA source-capture owner sends updates of at most 1 MiB over the captured
bytes. Each stream command needs one preceding byte. Before a call, HIA saves
that byte and writes the update command; it restores the byte before selecting
another piece or reporting a hash failure.

Every admitted byte contributes to the final hash in its original order. The
final digest must equal the complete source pin supplied in the request. Empty
files use the same initial and final hash operations without an update chunk.

The syscall adapter maps the selected view. It checks the captured extent,
offset and remaining length by subtraction before forming a pointer. HIA owns
the hash algorithm and source policy.

## Bounds and refusal

Audit captures and single-file `HIARAW01` RAW captures admit at most 64 MiB.
Other framed source-capture categories retain their 1 MiB limit.
Chunking does not change the SHA role's separate 8 MiB input limit, workspace
sizes, source-count and path constraints, pre-capture and post-capture identity
and timestamp checks, or publication behavior.

Files above their admitted limit, overflowing extents, incorrect source pins
and mismatched declared sizes refuse. A hash failure restores the temporary
command byte before the operation reports failure. A successful chunk does not
stand in for checking the complete file.

## Release qualification

Source-capture component tests cover file and hash boundaries, complete payload
views, command-byte restoration, late failures and native compiler consumption.
Acceptance of a release additionally requires a newly captured source inventory,
its matching complete cold qualification, ordinary native construction,
installation and an installed rebuild.

The selected release and its actual acceptance evidence are identified in
[CURRENT.md](CURRENT.md).
