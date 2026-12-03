# Registered release compiler pin audit

Read-only audit of exact Hepta `b58405d7742b7f132a28ed4a63209724acd85dbc`, tree `dc539c850b1f93a195c61864f49145c72d8df635`. The single explicit `RELEASE_DAGS` registration selects 28 actual HIASTD01 files. All **1,368,617 bytes** were retrieved from the exact Git commit and checked against their Git blob identities.

The reader checked complete header and node extents, bounded opcode/identity/argument/payload fields, publication counts and final extent. It then searched only complete node payloads for the nine explicitly named 32-byte SHA values in the JSON report. No native program or recipe was executed.

Fourteen registered recipes contain exact op12 payloads from the old compiler/selfhost/kit domain: value, value_extension, llvm_engine, llvm_budget, llvm_public, proof, background_core, background_rank, generation_sidecar, generation_frontend, generation_prepare, generation_root, service_slot_lease, and service_slot_lease_entry. The report preserves each zero-based node ordinal, opcode, identity, argument values as exact decimal strings, payload offset and match offset.

The ndu_evaluator recipe already has the line-scan source and flat SHA at op9 payloads. The other 13 registered recipes have no matches for this explicit known-pin set. An absent match is not proof that every possible semantic or resource constraint is compatible.

The ordinary public LLVM author and the actual retained public recipe have different construction profiles: the actual recipe names `HIA_NATIVE_PROGRAM_LLVM_PUBLIC_DEPOT_RELEASE_BUILD.json` and retains the **7,815,952-byte / c422efcb70d2bd42ce4511b839d3a37daa5afa2921646621c7cfc7a792b69a4b** product. Running the older non-DEPOT author would select a different product. The original receipts and immutable plans must remain available; a new compiler profile requires actual native construction and output evidence.

This scan does not identify the exact first executed refusal and does not grant whole-release qualification. In particular, value and value_extension appear before llvm_engine in the registered order. It supplies precise baseline bytes and locations for a separate strict semantic author; it does not authorize global replacement or removal of checks.

Identity correction: the original evidence commit `31ea69c519762182395128f0c31b629916668b65` mistakenly repeated the source commit in the tree field. This successor changes only that field in this README and the JSON report, using the original Git commit's actual tree object. The original scan, all 28 plan records, and all original bytes remain available in the parent commit; no native execution or plan scan was repeated.
