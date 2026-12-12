# Retained ARM64 supplied-object semantic validation

## Exact materials

This package preserves 11 Core files, 11 case files, 11 macOS arm64 Mach-O objects, 11 Android arm64 ELF objects, and 28 distinct raw SMT2 files. summary.json maps all 110 query execution records, five per object, to those query digests. Repeated digests are not additional distinct queries. manifest.json records the length and SHA-256 of each published member; the raw input, object and query bytes are unchanged.

The source was Hepta commit 0aaaec24339c107a0319d8a26d692bd4eb921e26, tree ed7f42ddaab997510c212df12e61320ae969f964: 3,201 tracked files, 83,402,141 bytes. The actual local HEAD was c6d8ea6d0a6406a43aaa4227992510ee8f3374d3. Authority came from the complete index and actual bytes reconstructing the published tree, not a claim of clean 0aaa HEAD.

## What was checked

The two separate target qualifications ran on Linux x86-64, consuming objects already produced by the matching-source cold/native batch. They did not invoke a producer or execute Mac/Android machine code. The entry point was tools/check_hia_arm64_scalar_object.py at the exact source commit. The checker independently decoded the supplied bytes under profile hepta.hia.arm64-scalar-supplied-object-semantics.v1; re-emission was not used as proof.

Each original public CLI had a 15,000 ms internal limit and 20-second outer observation boundary. Each target kept its own original 180-second owned qualification plus 3-second cleanup limit. Separate transport supervision did not extend qualification time.

For every specific object/Core pair, the original five obligations completed:

1. The modeled caller precondition is satisfiable (SAT).
2. Stack accesses remain in the owned, initialized frame (UNSAT for a violation).
3. Integer callee state and SP are preserved (UNSAT for a violation).
4. The finite straight-line body returns to the restored LR (UNSAT for a violation).
5. Full x0 equals the zero-extended Core result, with arbitrary entry argument high bits (UNSAT for a violation).

These are object-specific bit-vector properties under the modeled caller preconditions. They do not prove the lowerer for every possible program, the entire ISA/ABI, FP/SIMD, linking/loading, actual loaded code, hardware, or OS isolation. The Python parser/decoder/model and capture code, CPython, Z3 4.15.4 (distribution 4.15.4.0), and host environment remain trusted. No Lean-kernel proof, performance advantage, adoption, or activation is claimed. Cases are retained provenance, not numeric samples executed in this campaign.

## Provenance and publication limits

The earlier matching summary bound the complete two-owner selection and counts, but not a raw corpus-wide digest table or the raw twenty-two-object manifest digest. This campaign captured those hashes anew and checked the retained per-object artifact/canonical-Core receipts and original owner-selection anchor. Continuous raw-file custody since the earlier batch is explicitly not established.

An initial metadata preparation failed before object capture or solver work because a private-file owner predicate was applied to the fixed root-owned system Python. That failure is retained in the summary. The reviewed method correction added a separate exact-path/hash/size/root-owner reader only for that interpreter; the private source/object/receipt capture rule stayed unchanged. A new metadata attempt succeeded before the target qualifications.

summary.json is a public projection with deliberate omissions. Private absolute paths, process identifiers, routing details, and raw process envelopes are excluded. Receipt hashes preserve anchors, but this archive is not raw execution authority or the complete private lifecycle record. Original terminal/owner/worker chains were independently reviewed without another solver run.

Packaging is metadata-only: no new solver, producer, native execution, or cold build. The whitelist is exactly the 72 raw materials plus this file, summary.json and manifest.json. To perform a new independent check, use the exact source CLI with a matching Core/object pair, target triple and hashes from summary.json, the same 15,000 ms limit, and a new output directory. That is a new execution, not the historical receipt.
