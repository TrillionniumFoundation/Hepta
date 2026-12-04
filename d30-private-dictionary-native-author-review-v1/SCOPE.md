# F30/D30 current cold LZ dictionary candidate — source and byte-model review only

## Concrete work observed in the original failure

The original Runtime R9 common artifact is 15884650183, SHA256 749d8e9c434e092096f63b1f675b2865defeb240b6d930ae15db2449053cbd59. Its 34 existing journals were fully decoded against their original plans: 367809 complete records, 32 complete plans/archives, and two in-progress CLI plans at the unchanged 180 second deadline.

A second, read-only pass over the same exact encoded bytes counted 494637 successful mode-2 LZ chunks and exactly 170600630 dictionary visits within those successful encodes. The count follows every literal and match token; final at-most-seven literal bytes are excluded because the original loop requires pos + 8 <= size. Failed LZ attempts returning raw/RLE and back-reference hits are excluded. This is a lower bound on total dictionary work, not a time attribution. The actual count report is Git 4c53b325412c83f15243354807fa6742b3d80995, 17745 bytes, SHA256 81c6898a2bcbb7b25b51c5ca25bbf5b48193f9e5ed68d8622d667f822b4d8aba. Its reader is Git bb7a95783a367a88a2f72796541daa589580a74d.

## Exact proposed change

Only the current word=True, digest_memo=True development-author branch receives one new full-source-pinned transformation. The other three combinations were actually reconstructed through the original policy_source function and all actual pinned pure helper functions; their full bytes match before and after. The historical false branches do not apply this change.

Only pack_lz changes in the generated private policy. The dictionary remains at 3276800, with the original 8192 two-byte entries and the original 16384-byte clear on every call. Slot selection, positions, match search, literal and back-reference encoding, decoder and exact-byte comparisons remain byte-for-byte in their existing function owners.

The old access reads two bytes, combines them, then writes the new position as two bytes. The new access reads the existing eight-byte word once, uses its low sixteen bits as the old position, and stores the new low sixteen bits while preserving the captured upper forty-eight bits. Thus each observed dictionary visit removes two buffer memory operations: at least 341201260 operations in the counted successful LZ domain. This is an operation-count reduction, not a measured native speedup.

All original clear operations, all 60 phases, 479882 nodes, two driver workers, all original budget and cleanup limits, all final-image and source checks remain required. The complete candidate language source and development canonical Core have now been generated. No candidate native image has been generated or executed, no product ref has moved, and no native qualification is granted.

## Private workspace and exact neighboring bytes

The original complete policy entry rejects every workspace extent other than 4194304 bytes. The unchanged mechanical adapter, tools/hia_cold_qualification_driver_syscalls.S, Git c78dd1e9a0bf56aa1333d15374a26d49e7757ef9, maps STATE_BYTES + 4096 bytes with read/write protection and MAP_PRIVATE | MAP_ANONYMOUS. It gives the policy the original four-MiB view; the separate 128-byte action view begins after that view. The input request is a separately mapped sealed read-only file.

The original largest dictionary word starts at 3276800 + 8191 * 2 = 3293182 and ends at 3293190. Every access is inside the original four-MiB view; the largest access extends six bytes beyond the original dictionary table but those six bytes are read and written back unchanged. No memory-range admission, checker, capability, original ABI or machine-address interface is expanded.

The table is private scratch inside one driver process. pack_lz makes no syscall and invokes no callback while the dictionary word is loaded and stored. The native wrapper has no shared-memory mapping for this workspace. Forked child processes inherit a private copy-on-write mapping; they do not share writable dictionary bytes with the driver. This source reasoning is about the existing adapter and private function closure. It does not grant permission to apply this transformation to arbitrary foreign, shared or concurrently mutated views.

The new memory access trace intentionally differs. Equivalence here is the same returned value and the same complete workspace bytes at every function return in the admitted private domain. It is not a claim that an external observer of intermediate memory instructions would see an identical trace.

## Actual source/data controls

Five pure Python byte-model controls executed in 3.681746405 seconds within an explicit 60 second development limit:

- All 8192 slots, five position boundaries and three nonzero neighboring-byte patterns: 122880 iterations. Each iteration compares the old position and the eight affected bytes, including the two-byte value and all six unchanged neighboring bytes. After all iterations, one complete final four-MiB workspace comparison is performed. This does not claim a separate four-MiB comparison after every iteration.
- 333 executions of the complete original/candidate pack_lz function bodies, including 147 successful encodes and 186 original failure returns. Each of these 333 returns is followed by a complete four-MiB workspace comparison, including partially constructed encodings on failure.
- 27 complete pack, independent decode and exact-byte comparison cases cover raw, RLE and LZ modes, short sizes, the original 65504-byte limit and forward-overlap match distances.
- Complete current-policy inverse and all unrelated function bytes match. Changed workspace/table/size source, repeated application, and changed inverse are rejected.
- All three historical author lanes are separately reconstructed and match byte-for-byte; this additional source-construction check completed in 3.270568320 seconds.

These controls execute pinned development-author functions and Python bytearray models. They do not load any artifact, run a native image, invoke a Worker, inspect a machine address, execute a dynamic alias experiment, or reuse execution results. The original three codec test methods were subsequently executed on exact F30 source: baseline 3/3 PASS; candidate with the old helper wiring 1 PASS and 2 ERROR; successor helper wiring 3/3 PASS. All three method bodies and assertions are byte-identical. The test module itself changed in three helper/import edits to express the new strict complete inverse before the existing fixed-write inverse and to isolate the explicitly historical source-shape view. These are modified source-test helpers, not a claim that the entire original test file was unchanged. The new actual-author layer controls then passed all six methods; all three historical parameter combinations match complete actual author output before/after. The original five byte-model controls were not rerun merely for this wording correction. Complete original393 acceptance, native contract production, candidate native admission, final image verification and full original-budget cold acceptance remain open.

## Prior rejected experiment boundary

The parent has explicitly retained the prior automatic-review refusal of the specialized Worker43 and dynamic-write-alias/address experiments. Those experiments remain stopped and are not retried by this work. This candidate is limited to the existing fixed cold driver's private encoder table and pure source/data equivalence. It does not rename, transfer or execute the previously refused Worker or address experiments. This packet does not presume native execution approval: a later concrete request must be separately reviewed against the earlier refusal and the actual generated source/image, original budgets and resource conditions.

## Evidence integrity notes

The first local apply_patch materialization added one terminal LF to five fetched source copies. Before candidate construction, each copy was restored by removing exactly that extra byte and verified against the original complete bytes/SHA256/Git identity; the correction report retains both identities. It is a data-transport correction, not a source/test failure.

The complete original policies, candidate policies, forward diff, author, exact pure-function fixture, all control stdout/stderr and source pins are included. Product acceptance and native performance remain unclaimed.
