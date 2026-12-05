# F3 original source derivation and D3 delivery

D3 `c86e82fc60fc5d9676541b012d08cf9b8cfc761d` is the sole child of F3 `87a3cdc42a8dcefefa2f2ccfb1ed28b7126f5cb2`. Only the actual bootstrap and frontend manifests differ. The other eleven original tar files have the same full Git object identities and modes as F3. The complete changed-tree comparison independently recomputes every relevant nonrecursive tree SHA-1 and preserves all other subtree identities.

The original derivation run is 47459855940, job 145482433738, attempt 1. All 43 workflow steps completed successfully. The one original read-only ROG episode is 1a243dfe15c-e37d-cb7e, request SHA-256 c0237309a18bc07ae8c603c60082d49e306bd18f78e104f7b6aa151b766df61d. It succeeded with exit 0 and full durable EOF; the reader's measured body was 14.700533815 seconds. The reader's own timestamp excludes its final serialization and process exit. The later recovery observation reads that same already completed job; it does not recreate a lost initial tool response or replay the request.

## Exact originals

- Delivery artifact 15906892737: 508642 bytes, SHA-256 17afa65164e32f65e16f4258ec63c0d6204e700af5de536d11b6e7f87c2144aa; all 3 ZIP members fully read.
- Evidence artifact 15907017547: 61903529 bytes, SHA-256 49dc4bcaa6b7e13e222d54acf8abe7233d995c117038f5805ee20b316a7e7731; all 1033 ZIP members fully read.
- The actual tar contains thirteen fully read members. The original eight reports, two new manifest byte strings and complete artifact inventories are retained losslessly in ORIGINAL-REPORTS.json.gz.base64 and in the original stdout framing.

The base64 text decodes to a single 373888-byte gzip member, SHA-256 96be1e84f3180be3dccf4b7db40e385b40f45d7d183e89a8b1d9c4b69fe0b3ce. Its complete uncompressed ASCII JSON is 1975763 bytes, SHA-256 424c9cdaf2dd9981c24a4fdbc833f61c4a7a4e001e17caf3fb77a0a756a5537c. Each embedded original report preserves its exact text and independently verified byte count, SHA-256 and Git object ID. The included decoder is a bounded single-member gzip reader, not a general format qualification.

The binary original ZIP archives themselves are not stored in this evidence commit. Their complete observed readback inventories and the irreducible original reports are stored. Eleven delivered native file bytes remain the existing F3 Git objects; the two changed manifest files are the actual new Git objects in D3.

## Limits

This record qualifies source derivation custody only. It grants no cold, installed-parent, native experiment or whole-study success. All original formal, kernel and transport failures remain intact. Product cold work remains 180 seconds plus 3 seconds cleanup, two phase workers and one archive worker. There were zero model calls and zero native executions in the artifact-reader episode. The historical D2 reader quota and expired-handoff failures remain referenced in the original result and are not relabelled as failures or successes of this new D3 read.

This evidence child does not move the D3 product reference and requests no CI rerun.
