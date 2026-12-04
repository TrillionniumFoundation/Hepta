# Independent archive authoring readback preparation

This is a data-only reader for the exact corrected four-overlay source request in this packet,
including the original codec profile repair after run 47286672385. It binds author `4e81d8601efec121a6f4b861a58f5768cb357a69`,
overlay `15f695dd8a8dcb200b492b37342eb4d73c1eb250`, exact F22 before tree,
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

It reconstructs the before and after Git Merkle trees, validates all six complete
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

The corrected reader also derives all 23 expected test IDs from the two exact
source test classes and requires every actual original stderr outcome to be ok.
The prior reader and its first-run refusal remain unchanged in the sibling v1
readback preparation directory. No new authoring artifact has been read here.
