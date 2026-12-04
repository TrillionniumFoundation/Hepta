# Independent archive authoring readback preparation

This is a data-only reader for the exact three-overlay source request rooted in
Hepta `f35292ce3ec8520fcfd2a795f1dbe2a7072f2edc`. It binds author `ec18dcb1e763f9a35ac344a5c0b662f6f10fdbcf`,
overlay `d89224b7966ddbcd0b3062f651370bff59627de8`, exact F22 before tree,
and the unchanged original Python process owner `6f600ab75894859b9840c0311cc8891a67b6c53a`.

Preparation performed only Python syntax parsing. No new authoring artifact was
available or read, and no new workflow was triggered by this packet.

Usage after the actual original artifact is retained:

```
python read_authoring_artifact.py ORIGINAL.zip OFFICIAL_SHA256 NEW_OUTPUT_DIRECTORY
```

The reader checks the whole ZIP digest and the full CRC/SHA of every original
member before examining source relations. It retains all member bytes, including
executables, strictly as data. No contained executable, producer, VM, compiler or
acceptance test is launched.

It reconstructs the before and after Git Merkle trees, validates all five complete
source changes, the single expected contract leaf, each original process request
and receipt, observed PID/start-time reap pairs, unchanged request and cleanup
budgets, and both independent copies of the two new-run development plans.
Historical descendant completeness is not inferred from the observed child set.

The original owner checks one monotonic sample before emitting an exit event
with a second sample. The reader preserves that distinction; event timing is
reported separately from the owner's original deadline decision.

Whole cold, delivery and installed-package qualification remain false regardless
of successful source authoring. A failed readback retains its exact failure and
all already captured member bytes instead of rewriting the original outcome.
