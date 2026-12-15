# Extended original evidence archives

Both original Actions ZIPs are preserved losslessly in 31 public Git JSON parts: 19 generation parts and 12 contract parts. PUBLIC_MANIFEST.json supplies exact original identities, byte offsets, raw part hashes, and Git object identities. Decode and concatenate in offset order, then check the whole original ZIP SHA-256 and Git blob before extraction.

The original generation run performed 144 + 20 = 164 authors and 169 total calls. The later run performed 25 source tests and two normal hosted-contract commands. FINAL_IDENTITY.json fixes the real d9b90e3 Extended source and the separate 44b9c2a5 registration candidate. These original results remain scoped to their exact sources.

The transport jobs only read fixed retained artifacts and emitted their bytes. They did not execute native code, a Worker, product tests, or any qualification. Their prior tool-level log transport errors remain recorded. Product source refs and original UNKNOWN records were not changed.

This final evidence tree has no active workflow; the completed transport workflow is retained under provenance. No native or Worker qualification follows from successful data transport.
