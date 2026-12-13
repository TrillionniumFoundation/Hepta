# Fixed installed release ledger helper

This is an explicit Linux x86-64 operator interface for the original owner of a
selected installed Worker. It consumes the complete, previously prepared
`hepta.hia.worker-release-subject.v1` document. It does not select a release from
tool parameters, install or launch a Worker, release a lease, recover pending
transactions, retire a release, delete files, or activate production.

The transition policy remains the actual native image of
`examples/hia_bootstrap/installed_release_ledger.hepta`. The Python journal
provides file custody, writer serialization and the persisted intent/snapshot/
commit protocol; it does not replace HIA's transition decisions.

## Fixed operator configuration

Use a fixed Python interpreter with `-I -S -B`. The caller must capture and pin
the helper entry before execution. No inherited Python path, working directory,
ordinary MCP argument or environment value selects the implementation.

```text
python -I -S -B tools/hia_installed_release_ledger_helper.py \
  --config /absolute/operator/config.json \
  --config-sha256 COMPLETE_RAW_CONFIG_SHA256
```

Configuration is canonical UTF-8 JSON: sorted keys, compact separators, literal
UTF-8 for non-ASCII characters, no non-finite numbers, and one final LF. Its
maximum size is 65,536 bytes and its exact field set is:

| Field | Meaning |
| --- | --- |
| `schema` | `hepta.hia.installed-release-ledger-helper-config.v1` |
| `subject` | Pinned complete prepared Worker subject |
| `policy_image` | Pinned native HIA policy image |
| `policy_source` | Pinned complete HIA policy source |
| `helper` | Pinned source of the executing helper entry |
| `authority_sha256` | Nonzero fixed operator authority identity |
| `journal_root` | Canonical absolute private journal directory |
| `modules` | Exact seven-name map listed below |

Each pinned file row is exactly `{"path": ABSOLUTE_PATH, "sha256": SHA256}`.
Digests are complete 64-character lowercase hexadecimal strings. Locators are
absolute paths without empty, dot or parent components. Inputs must be bounded
ordinary files, owned by root or the current effective user, with one link and
no group/other write permission. Each input is bounded to 1 MiB except for the
smaller configuration bound.

The seven module names, in execution order, are:

1. `hepta.hia_loaded_source`
2. `hepta.hia_native_admission_io`
3. `hepta.hia_json_preflight_native`
4. `hepta.hia_installed_release_ledger_protocol`
5. `hepta.hia_installed_release_ledger_native`
6. `hepta.hia_installed_release_journal`
7. `hepta.hia_installed_release_helper_ops`

All seven sources are captured before any of their code executes. They execute
from captured bytes in an initially empty private `hepta` package with no import
search path. The helper also compares its executing top-level code, including
nested code/constants, with the captured entry source. This supplements the
caller's entry pin; it does not replace the trusted interpreter/capture boundary.
Complete held-file and original locator bytes and physical stamps are rechecked
before and after operations. Results bind all implementation hashes.

The helper checks an internal 15-second deadline at capture and operation
boundaries. The caller must retain a finite original process deadline including
stdin delivery, lock acquisition, native execution, output and cleanup. Internal
cooperative checks do not asynchronously interrupt a blocked syscall or image.

## Separate offline initialization

Initialization adds `--initialize-offline` to the command above and requires
empty stdin. It creates a new journal through native INITIALIZE and refuses an
existing directory. Runtime operations open existing state only. Missing state
is not recreated, and a persisted pending intent requires separate operator
reconciliation. No helper operation calls `recover()`.

## Closed runtime request

Stdin contains at most 4,096 bytes and exactly these six fields:

```json
{
  "schema": "hepta.hia.installed-release-ledger-helper-request.v1",
  "operation": "bind_first_owner",
  "subject_sha256": "NONZERO_COMPLETE_SHA256",
  "lease_sha256": "NONZERO_COMPLETE_SHA256",
  "body_sha256": "NONZERO_COMPLETE_SHA256",
  "job_sha256": "NONZERO_COMPLETE_SHA256"
}
```

Placeholders denote actual 64-character lowercase digests. The subject must
equal the fixed configuration. Unknown, duplicate, missing and zero-digest
fields are refused. The helper/HIA policy treats body/job/lease as opaque full
32-byte identities; the Runtime adapter fixes their derivation:

* `body_sha256`: the existing `jobs::request_digest` of the complete original
  `PreparedRequest.params`, identical to the JobRecord request identity.
* `job_sha256`: SHA-256 of `b"hepta.hia.worker-release-job.v1\0"` followed by the
  UTF-8 bytes of the original preallocated legal job ID.
* `lease_sha256`: SHA-256 of recursively sorted, compact UTF-8 JSON, without LF,
  containing exactly `schema="hepta.hia.worker-release-lease.v1"`, `owner_key`,
  `job_id`, `subject_sha256` and `authority_sha256`. Values come from the original
  durable owner, including the unchanged `hia-agent-...` tool/key owner key.

Retries reconstruct these bindings from the original frozen record, never a new
profile/current selection. The helper does not infer a job from a PID or choose
another installation.

| Operation | Actual native transitions | Successful observation |
| --- | --- | --- |
| `bind_first_owner` | ACQUIRE then BIND | Original row BOUND to the exact body/job |
| `observe` | Native state validation only | OBSERVED row, or ABSENT |
| `fence_original` | UNKNOWN for the retained bound job | FENCED row retaining that job |

ACQUIRE and BIND are separately persisted transitions. A failure between them
leaves the reservation charged. A lost acknowledgement is not permission to
launch or bind another job. ABSENT is an observation, not a new admission grant.
Unknown termination cannot become RELEASE, NO_EFFECT, retirement or deletion.

`apply_observed()` derives the expected sequence under the same writer lock as
the commit. It refuses INITIALIZE and pending intents. Both the lock path and
held lock descriptor retain the original owner identity. Original capacity,
sequence, body, terminal-reference and process-fork checks remain in force.

## Results and admission order

Success exits zero and emits one
`hepta.hia.installed-release-ledger-helper-result.v1` document. It binds complete
subject/collection/Worker inventory/authority, original lease/body/job, native
sequence/phase/references, state hash/size and retained row. The bootstrap adds
config/helper/policy/module hashes and its capture recheck result. All results,
including INITIALIZED, ABSENT and BOUND, state:

```json
{
  "process_launch_authorized": false,
  "installed_release_deletion_authorized": false,
  "pending_intent": false,
  "recovered_original_update": false
}
```

Failure exits nonzero with a bounded stderr diagnostic and no success stdout.
A missing/malformed response preserves unknown outcome; it is not a no-effect
receipt. The intended new-owner order is: first look for the original owner;
only if absent resolve a new fixed selection; fsync its full frozen subject and
request; invoke this helper once; publish the original JobRecord; submit only
that selected Worker operation. Subsequent observation restores the original
record and checks the incoming body before any new selection or effect.

The mutation key remains the original tool/key pair. Release/profile/boot/PID
must not create a different owner. Cross-boot/PID observations do not release a
lease. Selected catalogue equality remains strict and explicit. Launch still
requires independent whole-installation capture, a sealed entry, its ordinary
read-only anchor, original argv and the original execution deadline.

## Evidence scope

Finite helper controls use the actual c50 HIA policy image and full b317 prepared
subject, with private synthetic operator authorities and journals. They cover
native bind/observe/fence, replay, changed body/job, pending intent, missing
state, pinned input changes, import isolation and held-lock custody. They do not
execute Worker business, activate production, qualify the entire integrated
Runtime, prove power-failure durability, authorize reclamation or claim absolute
safety. HIA policy source and native image remain unchanged in this host slice.
