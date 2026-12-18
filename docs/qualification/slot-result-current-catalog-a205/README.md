# Current catalog binding for the HIA slot result owner

The original native run at `d43449254b939e7de7dc1b9c9355f7f533844937`
failed because the HIA author embedded the earlier `96718468…` catalog digest.
The actual current catalog was `ebe67b7b…`. The native result owner rejected
otherwise valid requests with `E_HIA_SLOT_RESULT_INPUT`, before its original
snapshot, receipt, range and serialization checks. The original run, failure
log and authoritative terminal receipt are retained in this directory.

`generate_hia_slot_result.py` now captures the complete catalog file from its
own source root for each generation. The matcher remains a fixed HIA equality
check over the digest of those bytes. It does not accept a caller-selected
catalog or an old digest as a fallback. The capture is checked again after
program construction, document construction and assembly round trip, before
publication, with a final catalog capture and complete output readback after
the write and before reporting success. Changed bytes, replaced inodes, symbolic links and shared inodes
are rejected. No import-time catalog digest is cached.

The complete original author was replayed. Replaying the new author changes
only the eight constants in HIA function `f23` (`catalog_code`). All other 89
complete HIA functions, the entry protocol, error order, receipt validation,
snapshot checks, hashing and JSON serialization are unchanged. The new HIA
source remains 349,307 bytes. `SOURCE_RELATION.json` records the exact input
and output identities and retains the complete originals.

All 19 existing native test methods are retained byte for byte and by AST.
One new native method exercises a real current-catalog result and then sends
both mismatched and mutually matching foreign catalog digests, including the
earlier digest when it differs from the current one, into the same actual
native result owner. These must still reject. The test saves its actual input
and returned result or refusal code. The original two-process ordinary Worker
test remains unchanged.

Ten new source controls and the original 16 source controls passed the
repository's complete, nonempty, zero-skip/xfail test runner. They include
successive catalogs in one process, full-byte rather than JSON-value identity,
real file replacement during authoring, late mutation before publication,
and catalog/output changes during the actual source write. The two publication
controls first failed against the initial fix; their original failure remains
in `publication-r1-counterexample.stderr`. The first 24-control source receipt
also remains unchanged, and the final 26-control run is recorded separately.
These checks do not make concurrent file publication atomic.
These source controls execute no HIA image. The fixed-source native test has
not yet run: the changed source requires a new complete current-source cold
qualification. The original failing `d434` run is not relabeled or inherited.

The new controls are selected by the existing Core source workflow and included
in its source inventory. The support contract was regenerated with its original generator. Merging
this change with a different current catalog requires replaying this author
and the current source/MCP contracts again, followed by the actual cold and
native gates on that exact merged source.
