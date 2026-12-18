# Actual HIA source calls in the independent machine checker

This explicit profile connects the HIA source producer's actual object layout to the existing independent Core/x86/ELF validator. It accepts original supplied bytes, invokes no compiler or linker, loads no image and grants no execution authority.

## Profiles

| Layout | Public entry | Final container | Obligations |
| --- | --- | --- | --- |
| `hia.safe-core.pure-u8-hia-source-scalar-calls.elf.x86_64.v1` | One u8 argument and one u8 result | Existing closed zero-import GNU ld ET_DYN | All five original artifact obligations |
| `hia.safe-core.pure-u8-hia-source-calls.static-elf.x86_64.v1` | Zero arguments and one u8 result | Exact zero-data HIA static ET_EXEC | All five body obligations, followed by four startup obligations |

Both require explicit `profile_version=2`. Default layouts and the previous leaf, selfhost scalar and named scalar-call binders retain their acceptance rules. The shared profile explicitly uses GNU ld as an intermediate linker; it does not claim that an HIA-written shared linker produced that image.

## Source and object admission

Fresh ordinary Core verification runs first. This slice then requires primitive Core v8, two to four functions, exactly one export, a reachable acyclic call graph and one normally returning straight-line block per function. All parameters, operation results and function results are u8. Shared entries and private functions take one parameter. Only a static exported entry takes zero.

Permitted non-call operations are constants, wrapping addition/subtraction/multiplication and bitwise and/or/xor/not. Trap effects, checked operations, branching, loops, resources, signed values and other integer widths are outside this slice. The real HIA producer's u32 move encoding has not been added to the decoder here. Other existing HIA/backend profiles may support u32; this new proof profile refuses it. Existing hygienic call-by-value expansion, simultaneous argument binding, depth and expansion budgets remain in use. No new source syntax is introduced.

HIA resolves internal calls itself and exports only its public SysV wrapper. Private bodies occupy an anonymous `.text` prefix, unlike the older scalar-call binder's named private symbols. The new parser requires the original seven-section ET_REL inventory, no imports or relocations, exactly null/section/public-function symbols and one public suffix. It decodes every text byte with the existing exact stack-probe and RAX-mask forms. Actual call targets identify private body starts. Adjacent complete ranges, one final return per body, one wrapper call, full reachability and acyclicity are checked. Branches, traps, missing bodies and unknown opcodes are refused.

No producer-supplied function map or prior receipt is used. Source and machine graphs are separately reported. The parser checks their admitted finite sizes; the all-input exported-entry proof establishes semantic correspondence. It does not claim a private-function name mapping or prove each private function on inputs the exported entry never supplies.

## Original five obligations

The independent model checks fresh Core against actual final text, including stack probes, argument/result slots and exact nested return sites:

1. The caller contract is nonvacuous: SAT.
2. No machine memory access violates admitted bounds: UNSAT.
3. No SysV stack or saved-state obligation fails: UNSAT.
4. No admitted input lacks a terminal model outcome: UNSAT.
5. Core and final machine return/abort/caller-byte outcomes cannot differ: UNSAT.

Hashes, previous receipts and finite VM runs replace none of these obligations. Repeated helper calls retain distinct active return sites. The original 60,000 ms maximum and stack/path/step/expansion limits remain. Shared images retain the existing checks of whole executable text, loader symbols and lookup tables, segments, permissions, dynamic table and RELRO.

## Static startup composition

The static binder checks the whole original ET_EXEC: ELF header, three program headers, fixed startup, exact relative target, original object text, reserved byte and zero padding. It requires no dynamic loader, no imports, zero writable data and the original non-executable stack declaration.

After all five body obligations, four queries use the same solver context and remaining deadline:

1. The explicit initial-stack and normalized-u8-result domain is nonempty.
2. Stack alignment and the fixed call establish the body's SysV stack premise.
3. A normal callee return restores the aligned startup stack.
4. Linux's low-eight-bit exit observation preserves the proved u8 result.

The startup queries compose the normalized result and normal return already established by the body proof. They do not replace it. Linux loading, initial writable stack, hardware semantics and SYS_exit remain explicit assumptions. SYS_exit terminates the sole thread of the fresh process in this contract; no multithreaded exit_group claim is made. Static entry is not dlsym and has no general full-RAX process-result claim. This slice proves only the recorded u8-to-exit8 relation. Binding file bytes and segment flags is not live mapping observation.

## Supplied-byte command

The existing `tools/check_hia_safe_core.py` accepts either explicit layout, `--profile-version 2`, the original `--source`, `--object` and `--image`, all three `--*-sha256` pins, `--timeout-ms 60000` and a new evidence directory. The static layout requires the zero-argument source entry and the original ET_EXEC file. It retains immutable snapshots, each completed SMT query/result, checker/solver identities and failed-attempt diagnostics. The report records no native execution or adoption.

## Fixture provenance and remaining boundaries

The repeated-helper and depth-four objects were generated by the actual native HIA workspace pipeline from the authored u8 primitive-v8 sources under `examples/hia_safe_core/source_calls_*`. The repeated fixture deliberately puts its public entry after the private helper. Real GNU ld linked the supplied objects. No hosted machine emitter generated these positive fixtures.

The pipeline comes from complete original CI evidence at historical Hepta `56e63a0c062fa8af01bbc4aff57def7eda91da76`; its executable SHA-256 is `fa3a1a75ab3d9147106169820989a4539e04b14425a5f461588f926602bc7204`. A sealed descriptor held the executable and its bytes were checked before/after the original bounded child execution. The fixture retains full object/final bytes, compiler/linker captures, hashes and historical provenance. A separate historical static container only tests ET_EXEC rejection in the shared profile; its broader source is not admitted by this model.

Those historical shared fixtures remain regression inputs with their original producer identity. A separate production run used exact Hepta `0e494f6ef72109fd58cd4db07af5b072f92d1dfe` and tree `9344da92d89c1984c3c6e264c0306f8326bc56b2`. The original cold gate passed with equal B1/B2/B3 SHA-256 `cbaab3c5077d46bd1b7466e3b35571da473efc48147fa1e9893a0b321e718e91`; the unchanged builders admitted that source/cold chain and built the current native HIA pipeline and static linker. The public `build_core_pipeline_object` API produced the two shared and two zero-argument static objects under its original 20-second bound. Actual GNU ld produced the shared files; the actual HIA static linker produced the static files. No checker-generated expected image was used as a production output.

The current shared bytes equal the historical shared fixture bytes, but their producer receipts and source identities are retained separately. The two static rows in the fixture retain the exact 0e494f6e source, object and final bytes, original child captures and hashes. Their public entries return u8 values 255 and 254. The complete production archive has SHA-256 `cdd0968429da16a704b830071dcbab2ab6c42ff870598af3a81a4610a329791c`; its cold report, B3 bytes, complete builder manifests, native executables and API receipts remain original evidence. Source identity and custody are separate from the independent semantic proof, whose own checker and solver identities are recorded.

Fresh supplied-byte checks of those four original artifacts completed all five obligations for each shared image and all nine for each static image. The regression gate repeats the proofs from their retained bytes. It also checks that a different, valid source is refuted by the fifth body obligation before any startup query is run, and that small-valued u32 sources cannot use the u8 static profile. The existing artifact command retains the full static image and all nine query files.

Neither the fixtures nor their reports are an installed producer qualification, Worker receipt, lease or ordinary MCP result. No generated program was executed in this production/proof run. An exact-source proof is not a qualification of a later checkout. Current-source producer qualification must keep using the unchanged original source/cold admission gate; historical manifests must not be relabeled or made current by changing hashes.

The independent Python source, decoder, ELF and call models and identified Z3 remain trusted. Whole-language soundness, Python checker correctness, complete hardware ISA, concurrency, signals, faults, timing, side channels, resources, loops and arbitrary native callers remain outside this proof. The current Agent complete-pipeline producer remains compile-only until its separate execution integration is actually implemented and qualified.

