# Native Worker release subject v1

This is an explicit operator preparation and selection contract. It binds an
existing native Worker installation to its original collection and actual byte
inventory. It does not activate a shared Runtime, publish a mutable current
selection, authorize retirement, or assert that the legacy single-volume
selector accepts a collection.

## Producer and existing entrypoint

`tools.hia_worker_release_subject.prepare` captures the installed ordinary
files, checks the operator-pinned original native installation receipt, and
makes two read-only observations: the actual sealed installed Worker identity
and the actual sealed collection verifier. The existing
`tools.bind_hia_installed_worker_provider` entrypoint publishes a new subject
file and then a new Runtime configuration. Existing calls without the explicit
release preparation arguments keep the original binding behavior.

The operator supplies all of:

- `--installation`, `--runtime-config`, and new `--output`;
- `--worker-release-output`, a new absolute subject file;
- `--package`, the original HIASET01 collection file;
- `--installation-receipt` and `--installation-receipt-sha256`.

The optional `--preparation-deadline-seconds` is positive and at most 120.
This total includes the input capture. The existing native identity call is
bounded by 15 seconds; collection verification uses the remaining total, never
more than 120 seconds. Both calls inherit an empty PATH. No native business
request or Agent Store is opened.

A configuration produced this way contains the paired operator-only fields
`worker_release_manifest` and `worker_release_sha256`. The latter hashes the
complete published subject bytes. Neither field is a public MCP tool argument.
The selected catalog must equal the originally configured catalog. Artifact
roots are exactly the roots embedded in the selected installed capsule.
Non-null `selfhost_*` or `hosted_scalar_object_*` operator selections are refused:
the selected native entry has a fixed helper/state/pins/roots argv grammar.
Omitted or null selections keep their existing default meaning.

## Closed subject

The top-level object contains exactly:

| Field | Required value or structure |
| --- | --- |
| schema | `hepta.hia.worker-release-subject.v1` |
| profile | `linux-x86_64-native-worker-operator-snapshot-v1` |
| selection_kind | `operator-pinned-manifest-v1` |
| collection | Closed collection object below |
| worker | Closed installed Worker object below |
| identity | Exactly the four original identity pins |
| artifact_roots | Ordered absolute roots, at most 32, exactly the capsule roots |
| profile_overrides | Exactly six fields below |
| installation_receipt | `schema`, `bytes`, `sha256` |
| native_read_only_observations | Closed observation object below |

Collection fields are exactly `format`, `sha256`, `bytes`, `volumes`,
`members`, `manifest_bytes`, and `manifest_sha256`. Format is HIASET01;
SHA covers the entire original collection. The original native Worker bound is
512 MiB, at most four legacy volumes and 384 members; this does not widen the
collection implementation's separate general limits. The collection manifest
is the original prefix, at most 131072 bytes.

Worker fields are exactly `installation_root`, `entry`, `profile`,
`descriptor`, `capsule`, `launcher`, `entry_configuration_sha256`,
`inventory`, and `inventory_sha256`. Each of the five file rows is a
closed object with `path`, `bytes`, `mode`, `sha256`. Paths are relative
to the installation; they are respectively `hia-agent-worker`, `worker.json`,
`evaluate-full-worker.json`, `evaluate-full-worker-capsule.bin`, and
`store/<collection-sha>/hia-agent-evaluate-full-launcher`.

Inventory has exactly `files` and `directories`. All actual regular files
are included as sorted file rows; all actual directories are included as
sorted closed `{path,mode}` rows. The root directory uses the empty path.
Each list has at most 768 entries, matching the native Worker registry bound.
The producer rejects symbolic links, special files, group/other writable
inputs, and replacement or modification observed during capture. The complete
inventory is read again after both native observations.

All SHA values are 64 lower-case hexadecimal characters. Sizes and modes are
JSON integers, not strings or floating-point numbers. Mode is the POSIX
permission and special-mode mask returned by `stat.S_IMODE`; executable file
bytes are captured and executed through a sealed memfd, not by trusting the
path's current contents. The location is a locator, never an alternative to
the image and inventory hashes.

Identity is exactly `worker_sha256`, `backend_sha256`, `catalog_sha256`,
and `native_helpers_sha256`. Profile overrides contains exactly these four
pins plus `python_executable` (the original native Worker entry locator) and
`native_helpers_manifest` (the installed worker.json locator). The existing
field name `python_executable` is preserved for argv compatibility; this
explicit profile selects the installed native entry.

The installation receipt schema is
`hepta.hia.native-worker-install.v1`. Its complete original byte hash must
match the operator's expected hash, and its original package, entry,
helpers, and full-worker descriptor identities must match the captured files.
The receipt must retain `installed:true`, `source_attested:true`, and
`production_activated:false`.

The observation object has exactly `worker_identity`,
`collection_verifier`, and `collection_receipt`. The first and last are
closed `{bytes,sha256}` rows for the original native stdout. The verifier is
a full file row for `store/<collection-sha>/hia-release-set`.

The subject is UTF-8 JSON, recursively sorted object keys, compact comma and
colon separators, followed by one LF. Unicode is written directly as UTF-8,
not escaped into ASCII. `inventory_sha256` hashes the inventory object
serialized with that same rule, including its LF. Arrays keep their explicit
order. Duplicate fields, non-finite numbers, and a subject over one MiB are
rejected. The operator's subject hash always covers the exact whole file.

## Runtime admission and original owner

The Runtime integration must first query the existing durable owner for the
original mutation key. A changed tool body must still be refused. A bound
owner uses its original complete subject, profile, and fixed process request;
it does not resolve a newer manifest and does not re-execute an unknown or
completed owner. Only an unbound first admission reads the operator-selected
manifest and freezes these values under the existing owner lock.

For actual entry execution the runner must independently capture and seal the
complete selected entry bytes. It also holds a read-only ordinary descriptor
for the original installed entry, passed internally as
`HEPTA_RUNTIME_WORKER_ENTRY_FD`. The existing native entry verifies that
anchor's type, ownership, single link, read-only flags and whole bytes against
its executing image, derives its installation root from the anchor, removes
the selector from the environment, and closes the descriptor. A caller
supplied descriptor number or a mutable path alone is not this contract.

The first slice deliberately requires the same compiled catalog. It does not
supply a dynamic collection selector or silently fall back between operator
and isolated process execution. UNKNOWN completion, another boot, a recycled
PID, and a missing original observation are not successful release or
retirement evidence.

## Qualification boundary

A producer source check or successful manifest preparation establishes the
bounded installation observation only. Runtime business dispatch, durable
replay through a release change, lease lifetime, restart recovery and
retirement require their own actual integrated evidence. Collection identity,
installed Worker/capsule identity and a process lease are separate subjects.
No removal or garbage collection is implemented by this author.

## Complete private-ledger preparation

The older release-only argument set remains a subject/configuration preparation
interface. Starting from a configuration without a selected release, its output
does not yet contain the private ledger selection required by Runtime.
Do not interpret that intermediate output as a ready or activated Worker.

For a complete reviewable configuration, the same entrypoint additionally
accepts all three arguments together:

```text
--worker-release-ledger-inputs /absolute/operator/ledger-inputs.json
--worker-release-ledger-inputs-sha256 COMPLETE_RAW_INPUTS_SHA256
--worker-release-ledger-output /absolute/operator/new-ledger-config.json
```

The input document is canonical UTF-8 JSON using the existing fixed helper's
encoding: recursively sorted keys, compact separators, literal UTF-8, and a
single final LF. Its exact fields are `schema`, `policy_image`,
`policy_source`, `helper`, `modules`, and `journal_root`; schema is
`hepta.hia.worker-release-ledger-inputs.v1`. Each of the three file rows and
the seven module rows is exactly `{"path": ABSOLUTE_PATH, "sha256": SHA256}`.
The seven module names and actual helper configuration format are unchanged
from [the fixed helper contract](HIA_INSTALLED_RELEASE_LEDGER_HELPER_V1.md).
The policy image is a real operator-pinned input; preparing this configuration
does not grant that image native semantic qualification.

The author captures the complete input document, original Runtime configuration
and all ten implementation/policy inputs with the existing helper's bounded
ordinary-file capture. It checks every SHA and physical identity, exact module
closure, path/inode aliases, path policy and overlap. It retains these captures
through subject preparation and rechecks them before publication. No helper
module from those input rows is imported or executed during preparation.

The Runtime configuration must explicitly contain the six fields used by
`Authority::capture`: Worker host, that host's SSH target, remote state directory
and `execution_mode: "operator"`, controller `state_dir`, and Worker
`state_root`. The host platform is explicitly Linux. Defaults or an independently
chosen authority digest are not inferred. The author hashes the same sorted
six-field UTF-8 JSON without a final LF. It also requires explicit read/write
prefixes and protected-prefix lists. Actual source and output paths remain
within the original configured policy.

After the existing native subject preparation succeeds, the author uses its
actual complete bytes to fill the helper configuration's subject path/hash,
fills the derived authority, and preserves all actual policy/helper/module pins.
It publishes the subject (0400), complete helper configuration (0400), then
Runtime configuration (0600), each without replacement. The last configuration
contains both subject fields and both
`worker_release_ledger_config/worker_release_ledger_sha256` fields. A failure
before final publication may leave unused immutable prepared files; it does not
publish a configuration referring to an unpublished helper configuration.

This path does not inspect, create, initialize, recover or release a journal.
Its receipt explicitly reports `journal_initialization_performed:false` and
`journal_state_observed:false`. Presence of a journal directory is not an
initialization receipt. The existing explicit `--initialize-offline` helper
mode remains separate and still requires its own actual native policy result.
Preparation does not activate Runtime, run Worker business, alter original
owner keys, authorize retirement, or loosen cold/package/entry admission.
