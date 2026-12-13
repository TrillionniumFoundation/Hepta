# Explicit source-qualified MCP reference

The historical protocol qualifier remains bound to `beb253af13ab729bd8c25c96f2d4b80a2c931c905ad33559ef8997f4cabf43c7`. That executable was not recovered. Its gate remains unqualified for the current candidate.

The separate `tools/qualify_hia_mcp_service_protocol_source_reference.py` entry admits only the 24,681,616-byte reference `823dbf53e24e7317b6fa826ed0f426d973ea8888e5fbcd76f033274fc6405a21`. This was built from runtime commit `d022649c64b48fb2a43263faf90103a9a8957b94`, tree `d1fde2b0f5855dc20e9a0e5791ac88aef97a759d`, the original Cargo.lock, and Rust 1.95.0. The 5,319 source files were unchanged before and after the build. All 309 registry packages used by the build, including 11,389 files and 147,973,467 bytes, were compared with the original crate archives bound to Cargo.lock checksums.

The rebuilt binary differs from the historical binary. This profile does not establish historical binary identity, compiler correctness, universal equivalence, or whole-worker qualification. It makes one new comparison reproducible without changing the historical profile.

## Preserved protocol checks

The entry checks the complete bytes of the historical qualifier, independent reader, 1,050-case fixture, stream generator, and expected wire profiles. It selects three exact declarations in a private copy of the qualifier: the reference hash, the resulting profile-file hash, and the report schema. The independent reader changes only its report schema. All source edits must have a unique full-byte inverse. Expected response values, comparison functions, framing and stream cases, four worker threads, and the original 15/90-second case limits are unchanged.

Both selected executables run in fresh isolated Python interpreters with their own immutable fixture copies. They retain complete original output and produce separately named source-reference reports. The independent reader checks the saved input and response bytes. A full successful result requires all 1,146 cases, zero differences, both executables returning zero, and unchanged original and selected source bytes. `historical_fixed_reference_gate_qualified` remains false.

The source controls do not execute the protocol campaign. Runtime results must be recorded separately against the exact service, controller manifest, private configuration, and this reference artifact. Passing a small framing subset cannot satisfy this entry.

## Invocation

Supply `--selection-dir`, `--service`, `--service-sha256`, `--reference`, `--config`, `--manifest`, `--manifest-sha256`, and `--output`. Selection and output directories must be new, separate, and outside the immutable source tree. The configuration must use an isolated state root; this entry does not authorize reuse of another campaign's live jobs or production state.

Build recovery and dependency observations are recorded in `docs/audit/evidence/fixed-runtime-oracle-d022-root-review/ROOT_BUILD_REVIEW.json` in audit commit `18256bc96ca92bc3c18ead8a2afe42526b9d8610`. The original temporary-quota build failure, successful rebuild, and differing binary identity are retained.
