# Actual f127 bytes: finite execution and partial-memory connection

## Result

The fixed 227-byte body now has a kernel-checked 41-step successful execution in the explicitly defined integer/eight-byte-window machine model. The final result word equals the existing partial-byte `read32` when its workspace word view equals the corresponding initialized `read64`. The original fill-256 and ordinary-write lemmas supply initialization for indices at most 248 in a workspace of at least 1 MiB. Arbitrary upper 32 bits are allowed.

The body is the actual symbol in the previously constructed 720,896-byte linked image: bytes `[718856,719083)`, SHA-256 `02bf0e8cd03618649a9a68678ba67c6da769401fd48cc54e563b098c732f93ab`, Git blob `a1c23c521c0db4dfc2c2275d04a728d528c7c845`. It also equals object1 bytes `[261208,261435)`. This checkpoint re-read the two artifacts and the unchanged object0; it did not execute them.

## Exact claims

Six decoder lemmas identify all 44 located instructions and reject the tested truncated, unknown and non-byte forms. The machine semantics explicitly interprets the supported instruction forms and branch ZF/CF flags. The 21-step prefix and 20-step return proofs use that decoded table, rather than assume a final result.

`HiaF127Contract.complete_success` and `actual_bytes_complete_success` establish the complete successful transition. `actual_call_refines_initialized_partial_read` connects it to the original partial-memory theorem. `filled_header_call_refines_partial_read` reuses the original fill/write initialization proof. The physical result is an **eight-byte word store** containing a logical u32, with the second word of the 16-byte result slot unchanged.

The exact final state has the caller return target, restored RBP, RSP advanced past the return address, preserved RBX/RDI, RSI holding the result address, RAX holding the masked word, RCX holding the mask, and RDX holding `length - index`. Remaining call budget is saved at `stackBase + 736`; it is not the final RDX value. Debit is `0x60001 = (752 + 16) * 512 + 1`.

The successful trace contains ten stack-word writes and one result-word write. Their eight-byte windows are pairwise separated under `EntryReady`, lie inside the frame or first result word, and avoid the workspace read. Argument and workspace word cells and the upper result word are preserved. The theorem about other cells is a property of this word-window model, not a statement about overlapping byte windows.

Four rejection branches are proved from the actual bytes. Zero low-nine-bit depth and insufficient packed budget reach UD2 before any memory access. Index greater than length and fewer than eight remaining bytes stop after the seven prologue stack writes, without the workspace load or result write. The model pc is a decoded continuation cursor; `faultOffset` subtracts the two-byte UD2 width. OS exception delivery is outside the model.

## Premises and open boundaries

`EntryReady` explicitly requires nonwrapping, pairwise separated stack/argument/result/workspace ranges, the actual argument/probe/return words, bounded initial registers/index/budget, and successful budget tests. Success additionally requires eight initialized source bytes and agreement between the word view and `read64`.

This checkpoint does **not** establish a byte-array store/load simulation, hardware permissions, physical aliasing, writable mappings, instruction fetch, general x86 decoding, emitter or loader correctness, whole-language safety, or cold/installed qualification. The next concrete proof obligation is the finite little-endian byte-store/load refinement under the stated non-overlap and nonwrap premises. No generated target, HIA image, installed fixture, or native workflow ran during this work.

The concrete positive instance reads `0xfedcba9876543210`, returns `0x76543210`, preserves the `0xa5a5a5a5a5a5a5a5` second result word, and checks exact saved budget, eleven writes and return state. Concrete versions of all four rejection cases and the distinction between four initialized bytes and an eight-byte read are also kernel checked. These are mathematical instances, not native tests.

## Kernel and custody

Eleven modules have selected successful original attempts, with 170 printed theorem-dependency records. This includes the six previously published decoder lemmas, helpers, instruction-step lemmas and final contracts; it is not 170 separate product features. Every selected attempt used fixed Lean 4.19.0 and the unchanged 60-second qualification plus 3-second cleanup, with rc0, no timeout, complete cleanup and observed ECHILD.

The dependency union is the ordinary `propext`, `Classical.choice`, `Quot.sound`. Some geometric and masking lemmas independently use `Classical.choice`, as do the original partial-memory lemmas. No new user axiom, `sorryAx`, `native_decide` or unchecked native result appears in the accepted proofs. The complete execution theorem itself uses only `propext` and `Quot.sound`. Both original model files are byte-for-byte unchanged. All 809 fixed tool files have identical full content and physical observations before and after the series.

`READBACK.json` records exact sources, checked-module pins, direct imports, stdout/owner/result identities and every dependency listing. All 26 development attempts remain, including 13 failures. Three initial full-unfold attempts hit the original 60-second limit; proof work was split into smaller lemmas without increasing that limit. Later simplification and concrete-instance failures also remain immutable.

`ORIGINALS.tar.gz` retains 632 original paths through `MANIFEST.json` and 162 complete unique byte strings. It includes each attempt's source copies, imports, raw stdout/stderr, owner requests/receipts and result, plus final proof sources and the pure-data verifier. Two ASCII base64 parts reconstruct the 2,850,093-byte archive exactly. Every archived member was fully read back. Physical stamps are historical observations, not identities inherited by reconstructed files.

The earlier recovery and decoder checkpoint `db56ef2cbcf943b0d0276e91d97b32fbc485936e` remains reachable and unchanged, including both checker restoration outcomes and both decoder attempts. The current evidence child appends these execution results.
