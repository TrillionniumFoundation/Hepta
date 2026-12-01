# Native BG core / rank fixed boundary

The qualified development profile uses two actual installed images: `hia-background-native-component.so` (56 algorithm-leaf occurrences) and `hia-background-rank.so` (26). Both are within the retained 64-leaf and 16 MiB limits. The development parent still has 48 physical slots; its recursive limit is **not** qualified by this checkpoint.

The parent binds both products through the qualified `HIANLCF1` fixed loader. Catalog IDs 1 and 2 select core and rank, relative to the actual borrowed global source directory. The request supplies only the native-captured source directory FD. The loader duplicates that FD, reads and hashes the fixed artifact, seals it and binds the fixed exports. No public request selects an entry, catalog, path or mask.

## Native context profile

`HIABGNI3` is exactly 256 bytes. Fields through offset 80 retain the NI2 meanings. Offsets 88 and 96 remain zero. Offset 104 is the fixed rank export supplied by the native parent. Offsets 112 through 255 are zero. Before using it, the child reads the actual parent's BG anchor and validates the rank entry, strong loader capability, ready state, PID, self addresses, global and Value nonce, 52 MiB allocation and both lifetime guards.

The BG anchor remains 512 bytes at global span + 7,340,544, tag `HIAGBAM1`. Its existing public-proof fields at 368..447 are unchanged. New fields are rank entry at 448, strong loader capability at 456/464/472, start state at 480, pending at 488 and zero reserved fields at 496/504. The BG registry remains the first 512 bytes of its native allocation. The two 25 MiB loader contexts start at +4096 and +28,311,552 inside the actual 54,525,952-byte allocation.

The child writes rank into fixed private table slot 37 only after these checks. The static mechanical table has a zero at this slot. The context policy and all other 39 fixed slots retain their original behavior.

## Lifetime

The parent retains its global resource capability, root active guard and sidecar active guard across all BG objects, queued work, actual worker/reaper joins and deferred Value cleanup. Both core and rank loader capabilities remain owned until the BG context has actually retired. It then consumes each loader borrow using known/consumed facts, drives the loader close/retry protocol and requires actual retired acknowledgement before unmapping the allocation. Unknown ownership remains quarantined.

The five-leaf binding capsule contains bind policy, compiled core/rank catalog, public-proof resource policy, compiled proof catalog and FD loader policy. Complete stable-file native entry, SHA and native mapping entries are statically shared with the parent; they are not copied into this capsule. A later common parent may externally bind the same catalog and FD-loader holes to its one shared body.

## Actual qualification boundary

This checkpoint passed the real public Runtime → BG → rank → new-generation publication → Lease-call chain and complete retirement; all nine retained worker exception scenarios; native normal/repeated-init lifecycle; missing-rank and changed-rank admission compensation; malformed public frames; and actual disappearance of both child mappings after close.

It uses the previously qualified development Value 115 and sealed scalar/public-proof inputs. New current-source proof construction, final Q14 parent binding, final shared-catalog graph, generic exception formatting, public Future wait/iteration/cancellation migration and the complete release cold build remain separate work. No whole-release or final repository cleanup claim is made here.
