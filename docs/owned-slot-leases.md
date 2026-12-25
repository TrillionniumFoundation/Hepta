# Durable owned slot leases

`HIAAgentService.owned_slot_leases(owner, binding)` binds a trusted Runtime session
to its slot acquisitions. The session name is not authentication: the existing
administrator-selected service/state directory remains the authority.

```python
owner = service.owned_slot_leases(session_id, {
    "worker_package_sha256": worker_package_sha256,
    "program_manifest_sha256": program_manifest_sha256,
})
lease = owner.acquire(
    "affine",
    adoption["target_slot"],
    expected_generation=adoption["current"]["generation"],
    expected_artifact=adoption["active_artifact"],
)
result = owner.invoke("affine", "request-1/call-0", function, arguments)
released = owner.release("affine")
closed = owner.close()
```

Persist acquisition/invocation keys before dispatch. After an unknown acquisition
response, use `owner.lookup(original_key)`; a new key is a new acquisition, not
recovery. The same owner/key/content cannot create a second lease. Changed content
or an owner binding conflicts. Service implementation identities are retained
with the session binding.

## Crash and release rules

The official lease and its owner record commit through the original
`AgentStore.transaction` and connection. Both the reference and selected native
slot ledgers retain their original decisions and checks. A generation/image
mismatch rolls back both inserts.

Invocation intent commits before execution. Only an exact matching generation
and artifact with `termination_confirmed is True` becomes a durable completion.
A completed request replays its retained response without another native call.
A pending attempt remains UNKNOWN after exceptions or process death: it cannot
be replayed, replaced by a new invocation key for that lease, or released.
Public legacy invoke/release entrypoints reject managed leases so those paths
cannot bypass the owner fence. Unmanaged legacy leases keep their prior API.

`close()` durably stops new work and attempts every independently safe release.
One blocked lease does not skip the others. `closed: false` and the remaining
active keys are an unresolved outcome, not a successful close. Repeated close is
safe. Closing the shared service itself remains the caller's responsibility.
No method infers termination from a dead PID, performs forced release, or adopts
unbound legacy leases by comparing database rows.

## Integration limits

This API does not register a Runtime Weight provider, enforce its total compute
budget, qualify model quality, or infer that an unknown native child terminated.
Provider adapters must retain their boot/admission rules. In particular, the
current exact-159 owner requires three fresh official leases on each boot;
recovering an old descriptor does not grant a new boot execution permission.
Recover old owners for inspection and safe cleanup, then obtain fresh admission.

## Regression tests

Run from a Hepta checkout with no external snapshot dependency:

```sh
python -B -m unittest discover -s tests -p test_hia_owned_leases.py -v
```

The lifecycle tests use real SQLite transactions, independent processes,
SIGKILL, concurrent duplicate requests and a counted user-kernel fixture. A
separate test compiles a real HIA u8 function, verifies/executes its 256-input
workload, adopts its image, invokes it through an owned lease, replays responses,
releases it and reopens the service. That test requires Linux x86-64 and `cc`;
otherwise it reports a skip. It exercises no existing deployment.

An explicitly prepared native slot-ledger manifest can run the same tests:

```sh
HEPTA_OWNED_LEASE_TEST_NATIVE_MANIFEST=/absolute/manifest.json python -B -m unittest discover -s tests -p test_hia_owned_leases.py -v
```

The manifest is admitted by the existing native-image loader. A development image
is development evidence; these tests do not replace matching-cold production
qualification. Runtime socket/worker cleanup tests belong to the Runtime change
and are not claimed by this service regression suite.
