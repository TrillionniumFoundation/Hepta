# Storage exhaustion diagnostics in the HIA Agent service

The installed tool flow observed a successful Core admission and direct shared
emission, followed by a native-verification response with `status=rejected`,
`E_HIA_REJECTED`, `phase=admission`, `retry_action=correct_input`, and the message
`database or disk is full`. That message directs an Agent toward source repair
even though storage recovery may be required. The production response did not
retain the original Python exception class or errno, so it does not identify
which filesystem, quota, or SQLite limit was exhausted.

This change gives positively identified resource failures their own diagnostic:
`E_HIA_STORAGE_EXHAUSTED`, `phase=storage`, and `retry_action=observe_original`.
It recognizes an actual `sqlite3.Error` with a nonnegative integer primary
`SQLITE_FULL` code, including extended result codes, or an `OSError` carrying
`ENOSPC` or the platform's optional `EDQUOT`. It never classifies by message
text. Unrelated exceptions are not inspected for SQLite properties.

The discovery diagnostics artifact publishes the storage phase and recovery
guidance. Existing request reservation, exact replay, argument conflicts, cost
recording, and slot CAS transactions are unchanged. A rejected response does
not imply that no immutable artifact was retained. Failure to persist costs or
the terminal response can leave the original request uncertain; it does not
authorize an Agent to change its key and execute it again.

## Validation

The baseline is Hepta `7d6c4e59b0b742f058cbf9c52e805aef702daaaa`. The final
service bytes have SHA256
`e14f7b30a6b84293d1a086beb884e8a6a3b967b1a8c811d49c93387a572ea3ab`.

Nine regression methods use a bounded in-memory SQLite database to obtain a
real `SQLITE_FULL` exception without filling a host filesystem. They also cover
quota and space errno values, absence of the optional quota constant, invalid
SQLite code types, an unrelated exception's property that must not be read,
unchanged domain errors, the issued discovery artifact, exact request replay,
changed-argument rejection, failure after an artifact was retained, and failed
cost persistence leaving a non-reexecutable running intent.

The unchanged baseline fails these diagnostic expectations. After the source
contract was regenerated with its original tool, the final candidate ran
78 adjacent checks in 32.691 seconds: 66 passed and 12 existing native-Store
checks were skipped because their explicit Store release was not selected.
The nine new methods all passed. SUPPORT, author-contract, and language-registry
checks also passed. The first stale-SUPPORT failure and the baseline failure
logs remain in the audit evidence; no guard was removed.

The original CI source gate keeps all 151 selectors in their original order
and appends `tests.test_hia_agent_storage_exhaustion` as selector 152. Complete,
clean, zero-skip and native-budget conditions are unchanged. Source tests and
diagnostic compatibility do not supply a new cold, whole-language proof,
production deployment, or storage-capacity qualification.

An independent review found the request-dispatch and reference-journal ASTs
unchanged. The current Runtime dd output schemas accept the new diagnostic for
all 12 HIA tools and reject an invented `retry_with_new_key` action. That
offline compatibility check does not locate the deployed connector's outer
`INVALID_ARGUMENT` classification.

## Recovery boundary

An operator must investigate storage separately and reconcile the original
runtime-owned operation. This patch neither frees storage nor rewrites an
unknown operation into a successful one. The original installed-service
failure remains an observation; the typed regression results do not establish
that the opaque production exception necessarily enters this new branch.
