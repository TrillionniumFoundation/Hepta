# Explicit source-qualified MCP reference

The historical protocol qualifier remains bound to `beb253af13ab729bd8c25c96f2d4b80a2c931c905ad33559ef8997f4cabf43c7`. That executable was not recovered. Its gate remains unqualified for the current candidate.

The original source-qualified profile in `tools/qualify_hia_mcp_service_protocol_source_reference.py` admits the 24,681,616-byte reference `823dbf53e24e7317b6fa826ed0f426d973ea8888e5fbcd76f033274fc6405a21`. This was built from runtime commit `d022649c64b48fb2a43263faf90103a9a8957b94`, tree `d1fde2b0f5855dc20e9a0e5791ac88aef97a759d`, the original Cargo.lock, and Rust 1.95.0. The 5,319 source files were unchanged before and after the build. All 309 registry packages used by the build, including 11,389 files and 147,973,467 bytes, were compared with the original crate archives bound to Cargo.lock checksums.

The rebuilt binary differs from the historical binary. This profile does not establish historical binary identity, compiler correctness, universal equivalence, or whole-worker qualification. It makes one new comparison reproducible without changing the historical profile.

## Preserved protocol checks

The entry checks the complete bytes of the historical qualifier, independent reader, 1,050-case fixture, stream generator, and expected wire profiles. It selects three exact declarations in a private copy of the qualifier: the reference hash, the resulting profile-file hash, and the report schema. The independent reader changes only its report schema. All source edits must have a unique full-byte inverse. Expected response values, comparison functions, framing and stream cases, four worker threads, and the original 15/90-second case limits are unchanged.

The selected qualifier and independent reader run in fresh isolated Python interpreters with immutable fixture copies. The compared runtime and native service remain their separately pinned executable processes. They retain complete original output and produce separately named source-reference reports. The independent reader checks the saved input and response bytes. A full successful result requires all 1,146 cases, zero differences, zero exits from the qualifier and independent reader, and unchanged original and selected source bytes. `historical_fixed_reference_gate_qualified` remains false.

The source controls do not execute the protocol campaign. Runtime results must be recorded separately against the exact service, controller manifest, private configuration, and this reference artifact. Passing a small framing subset cannot satisfy this entry.

## Invocation

Supply `--selection-dir`, `--service`, `--service-sha256`, `--reference`, `--config`, `--manifest`, `--manifest-sha256`, and `--output`. Selection and output directories must be new, separate, and outside the immutable source tree. The configuration must use an isolated state root; this entry does not authorize reuse of another campaign's live jobs or production state.

Build recovery and dependency observations are recorded in `docs/audit/evidence/fixed-runtime-oracle-d022-root-review/ROOT_BUILD_REVIEW.json` in audit commit `18256bc96ca92bc3c18ead8a2afe42526b9d8610`. The original temporary-quota build failure, successful rebuild, and differing binary identity are retained.

## Required paired startup preflight

The entry now first runs the original `crlf-frames` initialization, initialized notification, and ping sequence against both pinned processes. Both must exit zero and return the exact independently frozen initialization identities, capabilities, message IDs, and ping response. Matching empty output, matching nonzero exits, malformed JSON, timeouts, and differing executable or manifest bytes refuse admission. Each process receives its own state directory under the fresh selection; all input, derived configuration, stdout, stderr, hashes, exit status, and the preflight result are retained in `STARTUP_PREFLIGHT/`. The original 15-second limit applies to each startup process.

This preflight is required and cannot qualify the full protocol corpus. Only after it passes does the unchanged 1,146-case gate run with the original four workers and 15/90-second limits. The historical fixed-binary gate remains unqualified. A failing startup is recorded as a failure without launching the expensive full corpus; it is never counted as a skipped or passed protocol case.

The earlier source-reference campaign remains an original failed result: 1,146 cases completed with 1,040 failures. Its reference first failed configuration validation; later isolated-state diagnosis exposed an incompatible worker catalog. The preflight does not alter that result or relax either configuration guard. Any compatible successor runtime must have a separately fixed source and artifact profile.

Preflight separately requires successful JSON-RPC response envelopes: initialization must equal that side's complete frozen profile, including the negotiated version for this fixed request, and ping must return the empty result object. Two matching initialization errors, missing initialization metadata, missing results, or matching ping errors cannot qualify startup even when the general wire equivalence comparator would consider them equal. This stricter admission check is confined to startup; the original complete protocol comparator and corpus remain byte-identical under the declared identity projection.


## Closed profile registry

`--reference-profile` selects a reviewed entry. There is no caller-supplied hash, source commit, metadata or replacement profile argument. Unknown names and caller-created profile objects refuse admission. The original source-qualified profile remains the default.

A separately registered runtime source may change only the reference artifact and source commit identities in a private frozen fixture copy. Restoring those two fields must restore the entire original JSON profile. The qualifier retains the same three declaration edits and full byte inverse; all 1,146 cases, comparison logic, independent reader and budgets retain their original pins. Expected initialization values are derived from the fixed source before observing runtime output.

Every new entry must record exact source, lockfile, build selection, compiler and dependency custody, and final artifact identity. Targeted build tests do not qualify the complete protocol, business lifecycle, phone targets or whole language.


## Explicit c703 contract reference

Profile `45ce-c703-native-rust195-source-reference-20261213-v1` binds runtime source `45cebfd39d0827ebcff129b039dd5678694bb39c`, build-time `c703-native-v1`, and the 24,339,384-byte release `f4b7fff53257283eed0b9d431a0b4a151d5f6be7dcede89dffcdda1226451306`. Its 5,369 source files were rehashed against their exact Git blobs/modes before and after independent custody. All 319 registry packages in the Linux resolution source superset, including dev dependencies, were compared with Cargo.lock checksums and complete crate contents: 12,338 files and 168,131,182 bytes. The two local packages are covered by the exact source tree.

The original release step succeeded. The original enclosing job remains HOLD because a subsequent unrestricted offline metadata read requested uncached pageant 0.2.3. A separate Linux-target metadata and custody observation consumed the existing release; no Rust build or test was repeated. Compiler, cargo and compiler shared-library file identities are retained, without claiming proof of loaded compiler memory or compilation correctness. The registered source-derived initialization metadata equals the unchanged frozen wire expectations. Protocol results must still come from this exact profile's actual preflight and complete corpus.


## Controller-compatible d022/c703 source reference

Profile `a041-d022-c703-controller-rust195-source-reference-20261213-v1` binds runtime `a041bfc413a735db8e38e99ad57c9e36a2567e47`, tree `cb154e95dc0b7a84f72f99ab9f23ec367d1ecd84`, and the actual 24,685,872-byte release `7a80482bf6fe2dde9a26d76bbc2cde2e32467e6c1f88d6f602f4998f70848db9`. Its release uses the explicitly selected `c703-native-v1` contract and original default Cargo features. The prior 45ce executable did not accept the frozen controller CLI arguments; its failed startup and zero executed full-corpus cases remain failed evidence.

The original a041 build passed four targeted groups (61/60/61/60) and release. The enclosing original job terminated successfully with complete durable output. These were filtered tests, not the full runtime suite. All 5,323 source paths were unchanged. Independent custody checked every locked crate and extracted file in the Linux resolution source superset: 319 packages, 12,338 files, 168,131,182 bytes, including dev dependencies. It did not rebuild or claim that every resolved package was compiled. The first 8-GiB OOM attempt remains recorded; the successful attempt reduced compile parallelism from two to one without increasing the memory or test limits.

Before executing this reference, static application metadata was compared in full with the previously reviewed block; its locked rmcp crate checksum and frozen expected initialization/discovery values are unchanged. Expected wire values are never adapted from runtime responses. This registration changes only the closed reference identity and source record. All original comparator logic, 1,146 cases, four workers, 15/90-second limits, required startup and independent readback remain unchanged. Actual protocol results are separate evidence; registration and build success do not establish a protocol pass.

## Explicit stdio BOM framing successor

The default remains `historical-frozen-framing-v1`. Its original 1,146-case a041/c703 execution completed with four failures; that result is unchanged.

An explicitly selected `--framing-profile mcp-stdio-single-leading-bom-00861-v1` is permitted only with the fixed a041 reference profile. It reflects the earlier published [00861c39 implementation](https://github.com/TrillionniumFoundation/Hepta/commit/00861c39a8605743ecf26ff1420f57a519d64dc4), dated 2026-11-29. The c703 MCP request author retains that exact Git blob and SHA256. The HTTP author still selects `allow_line_bom=False`.

[RFC 8259 section 8.1](https://www.rfc-editor.org/rfc/rfc8259#section-8.1) prohibits generators from adding a BOM while allowing parsers to ignore one. This parser choice does not make such a sender conforming. [MCP stdio](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) uses UTF-8, newline-delimited JSON-RPC. No HTTP or generic Core JSON acceptance is changed.

The new framing selection changes one existing case label and its expected response IDs. It adds an exact successful initialization-and-ping check only for that new label. Matching errors, missing or duplicate responses, changed versions, IDs, or response values cannot satisfy that positive case. Every existing comparison branch remains below it, unchanged. The complete selected qualifier has an explicit two-edit byte inverse to the same reference selection with historical framing.

All 1,146 request byte strings, the 1,050-case wire fixture, stream corpus, other expected IDs, four workers, 15/90-second case limits, exit comparisons, message multiplicity and pipeline rules remain. No case is deleted. Selection and final results identify the framing profile and explicitly mark the historical framing assertions as changed. The five original source pins and default profile remain unchanged.

Source controls alone do not qualify the repaired native service. A new actual complete protocol result must bind its own service image, sources, original reference, manifest and immutable profile before any conformance claim. It cannot overwrite or relabel the original four-failure campaign.
