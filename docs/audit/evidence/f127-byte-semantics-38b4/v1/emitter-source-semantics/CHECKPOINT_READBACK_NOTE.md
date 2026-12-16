# Original-data readback

The second custody reader completed without invoking Lean, HIA or a native
image. It checked all 11 original math attempts, all six selected modules,
38 complete theorem dependency records, every working source/import copy,
and the 809-file current checker map. The exact archive is 7704002 bytes,
Git blob `f938d6b72175aab1996bdebb3d4f85881cf7d2ef`, SHA-256
`605c8a709d918292fe0d5a54746497bf7eb1833390d9c2f67b12826a4196cc8f`.

The archive preserves 477 paths, 271474534 logical bytes and 140 distinct
complete contents. It reconstructs from all eight ASCII parts. Its manifest,
archive contents and reconstructed bytes were checked in full. Current file
physical identities were equal before and after that readback.

The first custody reader stopped because it expected the return value of
`run_owned` to equal the raw receipt dictionary. The returned value adds
`receipt_sha256` and `supervisor_returncode`. The second reader permits exactly
those two additional fields, verifies the SHA against the complete raw
receipt, checks the supervisor return code, and compares every raw field.
The first reader, its failure record and the narrow source diff are retained.
No mathematical attempt was repeated to repair this data-format assumption.

The exact distinction between the original inputs observed before/after a
math call and its copied working inputs read back afterward is retained in
the scope and readback records. No copied physical identity is presented as
an independently observed before-call working-copy identity.
