# Retained-prefix AST serialization compatibility

This source candidate is based on Core commit `83f8b04d36a14875a027b8694a0ee1e03d01a175`.
The two changed source files have exactly the same original Git blobs at that
commit as at the independently tested `9a26894ff9da20a9da97e616205b28c9f58c65ad`.

Python 3.13 and later omit empty list fields from the default `ast.dump`.
Explicitly request the complete original representation on those versions.
Keep the original prefix digest and emitter implementation unchanged.
The regression checks reject altered schema membership, refusal text,
terminator vocabulary and a formerly empty else branch made nonempty.

The original complete two-module gate passed 26 tests, with no skips,
on the fixed 9a source plus these exact two changes. The retained receipt
records that original run and its 108.194-second elapsed time.
The differential record retains the exact serialization comparison.

The evidence files are preserved byte-for-byte:
- `prefix-empty-fields-source.patch`: 3657 bytes, SHA256
  `0510c0e97caa191ccdc47a3969075477b8f963a536b74f647afb6fa0f5899eb9`.
- `prefix-dump-differential.json`: 13645 bytes, SHA256
  `d8f161bf58ad45e19c8cbaa169b3381f7340b911ad09b18741f7a9a64c821c5b`.
- `validation-v1/receipt.json`: 2496 bytes, SHA256
  `b8210bcbcfd25d4130702186c1b8ef68b487d3c2ac459f05968769f6eeea2b15`.

This commit preserves source work while both execution channels are unavailable.
It does not represent a completed 83f8 integrated gate, generated source-manifest
refresh, native qualification, Worker lifecycle or production activation.
The local merged 117-stage replay was started before the executor became
offline; its terminal result remains unknown. Its original session and
evidence must be reconciled before any retry. The full inventory author
and the unchanged original controls remain required before integration
is qualified.

Regenerate the complete derived documents through their original authors
after the pending normal main/source merge, then run the complete integrated
source gate and the original native/installation qualification chain.
