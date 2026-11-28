# Native Worker source identity authority

The native Worker installation can bind an explicit inventory of HIA sources,
mechanical assembly, native recipe data, and retained qualification inputs.
The identity binds source capture, table pins, compiler identity, ABI
validation, and the installed images to that complete selected inventory.

## Authority input

The release stores its explicit native authority in
`docs/HIA_NATIVE_SOURCE_AUTHORITY.json`. The document has exactly these fields:

```json
{
  "schema": "hepta.hia.native-source-authority.v1",
  "paths": ["docs/HIA_NATIVE_CONTINUATION_ABI.json", "examples/hia_bootstrap/continuation_policy.hepta"]
}
```

The example illustrates the format only; it is deliberately not a complete
installation authority. A complete authority must include every retained
production, bootstrap, library, recipe, and qualification input selected for the
final native source distribution, including the continuation ABI and every
helper and scheduler source. The final path set is an explicit release input;
no directory glob, Python package inventory, or Rust tree expansion supplies it.

Paths are sorted, unique printable ASCII relative paths with no empty, dot,
parent, or `.git` components, backslashes, or quotation marks. The accepted
source suffixes are `.hepta`, `.S`, `.s`, `.inc`, and `.hiastd`. Native data and
documentation may use `.hiacases`, `.hiadat`, `.json`, `.tsv`, `.md`, or `.txt`.
The release also admits the exact root `Makefile` path. The original limits remain 4,096 entries, 4,095 bytes per path, and
1 MiB for the complete `HIASPI01` inventory. Host-language source paths cannot
enter this authority.

The catalog contains names, not their own digests. The existing native capture
owner supplies each source digest from its captured file. This avoids a
self-referential manifest hash while binding the catalog itself as a source
input when its relative path is included in the final authority.

## Identity and recipe semantics

`HIAWIS01` remains the length-prefixed sorted path table. The generated
`source_worker_install_identity.hepta` pins its exact byte length, entry count,
and SHA-256. The runtime `HIAWID01` request contains the captured `HIASPI01`
inventory and that table. The HIA owner validates both complete extents, rejects
missing, duplicate, unsorted, and malformed inventory rows, and computes the
SHA-256 of the canonical complete selected path-to-digest JSON object. Valid
unselected inventory entries retain their original behavior: they are checked
but do not become selected source identity.

The native backend identity preimage starts with the explicit domain
`hepta.hia.native-backend-source-authority.v1` followed by NUL, the raw 32-byte
complete source-map digest, and NUL. The existing machine-plan source/image,
family ABI, unit source/image, policy manifest, aggregate image, and
continuation binding terms follow unchanged. This is an intentional new source
authority version, not an assertion that different implementations have the
same historical backend digest.

The continuation runtime entries name the actual HIA continuation policy,
in-process packer, and source worker continuation packer. The continuation ABI
JSON remains required. The schedulers manifest contains the complete selected
native source/recipe `runtime_sha256` dictionary.

## Complete maps within the existing manifest budgets

The original manifest owner has 512 temporary digest slots. The native source
set is larger, so the selected native table uses a streaming source-pin output
operation instead of creating a temporary slot per dictionary member. The
operation is encoded as kind 4, followed by its payload length, a piece-index
word, and the fixed relative path bytes. The HIA owner obtains the corresponding
raw 32-byte pin from the already admitted inventory and writes its 64 lowercase
hexadecimal bytes directly to output.

Only the final mode-9 schedulers record uses this operation. Child-manifest
shape checks retain their prior accepted operation set. The 512-slot,
4,096-operation, 512-validator, 1 MiB table, and 1 MiB output limits remain
unchanged. Authoring rejects an authority that cannot fit those limits; it does
not truncate the source set or increase a runtime budget.

## Coherent native release inputs

The distribution keeps the explicit authority in
`docs/HIA_NATIVE_SOURCE_AUTHORITY.json`. Its native builders consume captured
HIA sources and recipe tables. The authoritative tables and their validating
HIA owners must be updated together:

- `worker_install_identity_paths.hiastd` and `source_worker_install_identity.hepta`;
- `worker_manifest_tables.hiastd` and `source_worker_manifest.hepta`;
- `HIA_WORKER_MANIFEST_RECORDS.json` and `worker_install_identity.hiastd`.

Every registered installation recipe must capture its actual dependencies
from this same authority. A change to the selected path set requires a
coherent new table and identity binding; a stale count, a truncated source
map, or a copied result from an earlier inventory cannot supply that binding.

Source-contract construction, the complete native cold run, ordinary release,
Worker installation, and installed package reproduction use the same final
source inventory. The published native build entries and the installation
protocol are described in [HIA_NATIVE_PRODUCTION_BUILD.md](HIA_NATIVE_PRODUCTION_BUILD.md)
and [HIA_WORKER_INSTALL_ENTRY.md](HIA_WORKER_INSTALL_ENTRY.md).

## Validation

Identity validation covers changed selected pins, missing and duplicate
paths, invalid path bytes and extents, table-pin mismatch, and both the exact
inventory limits and their over-limit refusals. Manifest validation checks
the complete selected source-pin map, every retained manifest field, and the
original refusal conditions.

Recipe validation parses every registered installation DAG and checks its
actual captures against the authority. It must retain the full source set
and the existing runtime budgets. A component qualification establishes only
the component behavior exercised by that qualification.

The final release also requires source-only construction, complete cold
qualification, a source-attested native package, native installation,
installed package reproduction, and the applicable installed public
campaigns. See [CURRENT.md](CURRENT.md) for the accepted release and its
actual source, publication, and installed evidence.
