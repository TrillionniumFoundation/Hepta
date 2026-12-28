# Explicit native HIA Store for the ordinary Agent and Worker

`hia.agent-store-native-linux-x86_64.v1` selects the existing HIA journal engine
through the current product entry points. The operator supplies an absolute
installation manifest and its SHA256. The default remains the existing SQLite
Store. A selected native failure is a refusal; it does not switch storage.

## Ownership and supported composition

| Responsibility | Owner in this profile |
| --- | --- |
| Typed journal operations, native writer lock, WAL transaction and durable commit publication | The fixed HIA engine and four HIA modules |
| Initial empty namespace publication | The fixed HIA initializer |
| Fixed statement dispatch, pipe framing, sealed executable custody and process cleanup | Python product adapter |
| Managed owner/lease/invocation projection and consistency checks | Python, bounded to 256 KiB and committed inside the same native transaction as ordinary leases |
| Artifact files, Agent tool dispatch, request/report JSON, default compiler/verifier and native loading | Existing ordinary product owners |
| Worker process ownership and SSH/MCP routing when used through Runtime | Existing Rust Runtime; its configuration needs an explicit matching Store selector before this new CLI profile can be routed there |

This is a native durable Store composition, not a whole native Worker or a
complete HIA toolchain bootstrap. The first product profile accepts the ordinary
default Agent producer. Independently selected compiler, Core/JSON, candidate
budget, slot ledger, transition and other native helper profiles are refused.
Their existing SQLite-specific assumptions need separate composition gates.

## Publish the operator selection

Run the original `tools/qualify_hia_native_store.py` gate against its required
cold-built compiler, retain its complete report and all eight original products,
and record the report SHA256. The publisher requires the original three test
names and an actual completed 3/3 report with no skipped or failed controls.
It rechecks all original product hashes and copies the fixed engine,
initializer and four modules into a fresh external directory.

```sh
python -I -B tools/build_hia_native_store_selection.py \
  --qualification /absolute/original-store-build/qualification.json \
  --qualification-sha256 ORIGINAL_REPORT_SHA256 \
  --output /absolute/new-store-installation
```

The JSON result supplies `manifest` and `manifest_sha256`. The manifest binds
the exact six fixed image hashes. The directory inventory, ownership, private
permissions, file types, hard-link counts, bytes and custody are checked before
selection and at transaction boundaries. Execution uses sealed memfd images;
there is no executable lookup through `PATH`.

This command publishes an installation only. It does not select an active
service, copy old state, claim qualification of a new adapter, or alter Runtime
configuration.

## Use the ordinary Python API

```python
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store_selection import native_store_scope

with native_store_scope("/absolute/new-store-installation/native-store-manifest.json",
                        "OPERATOR_RECORDED_MANIFEST_SHA256"):
    service = HIAAgentService("/absolute/fresh-native-state")
    try:
        result = service.call("hia_describe", {"section": "manifest"})
    finally:
        service.close()
```

The selection must stay active for the lifetime of the service. It is carried
by a Python context variable, not process-global constructor replacement.
Changing the selection while retaining a service refuses journal replay. The
installation identity and request journal binding include the selected Store
manifest. A fork cannot use its parent's open native connection.

The discovery manifest includes the selected storage identity, the HIA engine
owner, the remaining hosted transport/projection, its 256 KiB limit and the
absence of SQLite migration.

## Use the ordinary one-request Worker

Pass both administrator arguments to `hepta.hia_agent_worker`:

```sh
python -B -E -s -m hepta.hia_agent_worker \
  --native-store-manifest /absolute/new-store-installation/native-store-manifest.json \
  --native-store-manifest-sha256 OPERATOR_RECORDED_MANIFEST_SHA256 \
  --installation-manifest
```

Retain that selected `worker_sha256`, `backend_sha256` and `catalog_sha256`.
Normal request execution supplies the same two Store arguments, a fresh
`--state-root`, `--request-json-stdin`, and the existing expected installation
pins. The selected Worker hash differs from the unselected profile. An
unselected or stale Worker pin is refused before the state directory is opened.
Public tool arguments cannot select a Store or supply installation authority.

## Namespace and failure semantics

State requires an absolute canonical directory owned by the current user with
mode 0700. Fresh state may contain only an empty private `artifacts` directory.
SQLite databases, retained artifact files, unbound historical native state,
unknown members, symlinks and incompatible selections are refused. The
`.hia-native-store.json` binding is persisted before the native initializer can
publish. Successful state contains that binding, `store` and `artifacts`.

A death before initialization or after completed native namespace publication
can reopen under the same selection. The managed projection can be initialized
only while the HIA writer lock reports generation zero. A nonzero journal with
a missing projection is refused. An interrupted native initializer's incomplete
stage or other unknown members remain a refusal; they are never deleted or
interpreted as a completed namespace. The operator can retain that incomplete
directory for investigation and explicitly choose a new empty namespace.

`BEGIN` uses a serialized native snapshot. Writes within that observation are
refused; its `COMMIT` closes by rollback and cannot append a WAL generation.
Writable ordinary leases and their managed owner projection share one commit.
The projection has a finite capacity: admission failure rolls back that
transaction and retains the prior committed state.

An unacknowledged commit makes the connection unusable. Callers must reopen and
observe the original request; the adapter never retries an unknown commit.
An invocation that executed without a durable matching termination response
remains pending and keeps its lease. Neither replay nor close can silently
repeat that function or release its retained generation.

## Product qualification

`tools/qualify_hia_native_store_product.py` requires an exact clean source commit,
the selected installation and the pinned original engine report. It runs the
13 product tests plus these three existing native consumer methods unchanged:

- Full u8 workload through all Agent tools.
- Published-version lease survival across rollback and checked release.
- Actual compile/adopt/invoke/replay/release/restart through managed leases.

Product controls cover complete raw Git blob/mode identity, hidden Git flags,
ignored/untracked files, source override variables, ordinary API and fresh Worker processes, selected pins,
default refusal of native state, rejection of old SQLite/partial state,
initialization deaths, read-only snapshots, custody drift, request interruption,
managed lease commit deaths, six-process idempotent acquisition and a real
native call interrupted after its effect. An audit hook forbids any SQLite
connection while native selection is active. Every test must run; skips and
expected failures cannot produce a pass. The gate records the full source
digest set and rechecks it, the original report and selected images afterward.

```sh
python -I -B tools/qualify_hia_native_store_product.py \
  --manifest /absolute/new-store-installation/native-store-manifest.json \
  --manifest-sha256 OPERATOR_RECORDED_MANIFEST_SHA256 \
  --qualification /absolute/original-store-build/qualification.json \
  --qualification-sha256 ORIGINAL_REPORT_SHA256 \
  --expected-head EXACT_CLEAN_SOURCE_COMMIT \
  --output /absolute/fresh-product-evidence
```
