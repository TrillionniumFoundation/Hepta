# Emit64 NDU: seven original root inputs

This package prepares data for a future NDU construction. It executes no root,
compiler, installed entry, native observer, or product constructor. It changes no
product source, timeout, qualification policy, or owned-file boundary.

## Fixed source

The sole archive is the 9,719,587-byte original artifact at public custody commit
`4b934c1e400d4e7561d0cff6ba1c7bb64623843b`, under
`docs/audit/evidence/current-core-native-pipeline-38b4/private-header1919-v1/fresh-same-head-originals-v1/`.
Its SHA-256 is
`deda38b41346a0eb7c5e73d3ac8a0954dbba267612a8aa3f46139cffb02e5dbb`;
its Git blob is `d07e538e7b7241fce2a5911678af10631e4f760f`.
The manifest is 111,359 bytes, SHA-256
`50efd19779963a76c56ddf6adb386989bcf793fe75ec23b3708388f4ab1e5f4e`,
Git blob `33f77532d3f37f1a2efcef8aea7ff0176056c92e`.
The reader carries the complete pins and exact public paths of all four parts.

`prepare_roots.py` accepts either that already supplied manifest and archive, or
an already supplied directory containing the fixed manifest and four public
parts. Both entry points verify complete SHA-256 and Git blob identities. The
reader independently validates every one of the 333 ZIP members, 47,911,927
expanded bytes, against the pinned manifest, including exact names, duplicate
rejection, compressed size, uncompressed size, CRC, Unix ordinary-file type and
mode, compression method, full content SHA-256 and full content Git blob ID.
It does not invoke Git, fetch a checkout, or independently attest the checkout's
HEAD. The public commit names the immutable content source; physical inputs are
recorded separately.

## Seven selections and fresh paths

Only seven files under `inputs/original-roots/` are selected. Their order is
checked against both original canonical receipts in the archive:

1. `hia-seed-assembly`
2. `hia-seed-projector`
3. `hia-seed-backend`
4. `hia-seed-filter-pack`
5. `hia-cold-qualification-driver`
6. `hia-independent-subprocess`
7. `hia-cold-process-owner`

The reader never dereferences old receipt paths. It validates but does not
select `fresh-preseed/current-bootstrap/`; the qualification driver and process
owner in that later set have different complete content. These seven original
roots total 3,678,177 bytes. The output directory must be absent, its parent must
exist, and no component may be a symlink. Every root is written exclusively and
read back at mode `0500`. Receipts and declaration metadata are mode `0400`.
All explicit current file inputs and all ten prepared root/receipt/declaration
files are completely read before and after preparation, with full content pins
and nine physical fields: device, inode, byte size, file mode, hard-link count,
uid, gid, mtime in nanoseconds, and ctime in nanoseconds. Single-link ordinary
files are required. The report itself is exclusively written and read back;
its own pin is returned separately to avoid a self-referential report.

`check_data_inputs.py` separately binds the complete retained original NDU
report to the seven newly prepared contents. Its 325 captured inputs include
exactly seven old `/roots/` entries, all matching these seven input byte counts
and SHA-256 values. That old report's 1,919-byte path receipt is not reused.
Neither the old NDU outcome nor the old 61 preseed calls becomes a qualification
of any future run.

## Actual local readbacks

`local001/PREPARE_READBACK.json` records a successful local archive/manifest
preparation into `local001/roots`. `public-layout001/PREPARE_READBACK.json`
records a successful second preparation through the manifest/four-part code
path. The latter input directory was reconstructed locally from the same pinned
archive; it is explicitly a public-path data fixture, not an independently
fetched Git checkout. These two data operations each made zero network,
subprocess, native, root, or product calls. The preparation reader's interpreter
and Python standard library are not claimed as formally verified or separately
qualified toolchains.

The two local receipts have different new paths and therefore different pins.
The fixed future CI receipt is identical in both operations:

| Property | Value |
| --- | --- |
| Bytes | `1933` |
| SHA-256 | `08071317c377e5dfaff2defd9d2532787f8cf238b87db13fcd8afb47868e11c4` |
| Git blob | `55ab658c9e632429dcb20884a811fc8d71a5008a` |
| Declared root directory | `/home/runner/work/_temp/hia-current-emit64-ndu-38b4-v1/roots` |

## CI declaration and actual future observation

`local001/ci/root-transport-locators.json` is the deterministic input declaration
for that future path. `local001/ci/DECLARATION.json` explicitly records
`physical_ci_roots_observed: false`. Neither file claims a CI job has run.
The constructor may bind the 1,933-byte receipt pin above, then must actually
call its unchanged `ordinary_read` on that new receipt and every newly prepared
root, checking content and `0500` mode. A historical readback does not replace
those new observations.

`prepare_roots_ci.sh` is an unexecuted shell declaration. Supply the absolute
path to the externally pinned reader as its first argument and the absolute
path to the fixed public custody checkout as its second argument. The reader
creates the fresh CI base directory and its `roots` subdirectory. Run this
data preparation before a product observer creates any object at that base.
The shell does not fetch inputs or perform construction. The reader and all
seven roots remain outside the product source tree and the runner source tree;
the joint product constructor continues to own only its one declared file.

The existing budgets stay at 180 seconds per component, 120 seconds per call,
20 seconds per flat observation, and 30 seconds per seed call. The large denied
cold package is not reconstructed or transferred. No installed-entry diagnostic
or qualification retry is part of this package. This data preparation asserts
no compiler refinement, cold qualification, installed-release qualification,
whole-native release qualification, worker qualification, or performance result.
