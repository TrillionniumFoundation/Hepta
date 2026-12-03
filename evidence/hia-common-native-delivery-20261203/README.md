# Common native delivery inputs

This candidate composes the explicit common-source capture fix (#1099), the retained original393 source relationship (#1100), and the public native builder/dependency repairs (#1102). The ordered parents are recorded in RESULT.json. Their common ancestor is f06c8b37302ad166ede1a9f1ab34492769d2496f.

## Why these inputs changed

The common native source has 1,898 explicitly declared inputs. Its checked-in bootstrap/frontend delivery still carried earlier native source receipts. The unchanged distribution reader correctly rejected those receipts before fresh cold execution. This candidate commits the exact 13-member delivery produced by the normal source derivation workflow at 008ef389beb12d56ec75de21b18a98a8ac5aacf8. Seven members already match the existing tree; six paths change. No installed binary was replaced by hand.

The producer is [workflow run 47117387517](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47117387517), [job 144291906217](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47117387517/job/144291906217). Its normal entry sequence is capture_hia_native_source_manifest.py with the explicit common-1898 profile, hia_native_cold_preseed.py, prepare_hia_native_cold_source.py, author_hia_native_distribution_frontend.py, hia_native_cold_construct.py, export_hia_native_cold_bootstrap.py, and construct_hia_native_distribution_frontend.py. The original workflow retains its original work and cleanup budgets.

## Explicit materialization source profile

The release input custody workflow separately failed its old 1,881-only materialization assertion after all 122 original controls passed at fb9b78f5d2feba7db709748fe046ad0651d2a2e3. It now explicitly selects common-1898, uses the complete authority pin from #1099 and requires the complete declared source-name set to match. The retained-1881 branch keeps its original assertion. Unknown selectors are rejected, the authority is reread at the end, and the original 122-control command, snapshot/materialization checks and 15-minute job limit remain intact. This workflow adaptation is source-reviewed; its execution on this new candidate is still pending.

## Complete independent readback

Both downloaded ZIPs were checked against their exact GitHub artifact sizes and SHA-256 values. Every one of the 1,029 evidence members (226,439,833 uncompressed bytes) was read with ZIP CRC and SHA-256 validation. The delivery tar has exactly 13 regular members; each complete byte string, file mode, Git blob and corresponding evidence member matched the producer manifest. All six producer reports matched their complete published pins.

The raw 464-byte process-owner receipt independently confirms 38.195497419 seconds of work and 0.004732975 seconds of cleanup within the unchanged 180 + 3 second limits. All seven raw stage receipts bind their complete journals; their 4,750 nodes, all 47 tool publications and the execution trace (one execve and 875 execveat calls) agree with the construction report. Both frontend construction iterations reproduce the same two complete programs. The original seven initial roots remain separate from the eight runtime bootstrap publications.

The complete 1,898-member native source manifest was compared with the frozen common physical sources before and after this readback; 343,119,460 bytes matched. The three source fixes combined here change host authoring/control files and do not alter that native payload. Bootstrap/frontend inputs retain the source derivation head, exact receipts and source bytes that actually produced them; their source identity is not relabeled as the new integration commit.

## Qualification boundary and retained failures

This is a reviewable input freeze. Fresh cold, release, installation, first Worker describe, restart, the installed Page cases, all 11 business MCP calls, adoption, rollback and cold recovery still require actual execution on the resulting common candidate and matching runtime. Existing component or historical evidence does not grant those results.

The first artifact download failed with HTTP 403 after its temporary URL expired; its complete failed report remains retained. Two bounded multi-file chunk reads returned INVALID_ARGUMENT; smaller individual reads then supplied all complete bytes, whose full digests and Git blobs were independently recomputed. The earlier f06 cold/release/install request and extra local 008 capture attempt remain UNKNOWN, with original identities and requests preserved. They were not replayed under new keys. The three earlier manual installation observer failures, including correct rejection of an unsealed pipe, remain recorded; the sealed-stdin checks are unchanged and subsequent installation must use the official recipe.

RESULT.json contains only public source/artifact pins and the narrowly stated readback results. Complete raw archives and failed attempts remain in the operator evidence workspace.
