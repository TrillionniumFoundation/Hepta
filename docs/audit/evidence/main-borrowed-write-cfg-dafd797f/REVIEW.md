# dafd797f: writable borrowed buffers and finite CFG review

## Result

This is a read-only review of the exact source `dafd797f12c3175241d5977166a243db51b2cea7`, tree `37ab1fd742e3c487c79fc9bca0ef92bc1bb7fcf4`, and its two-commit, 42-path delta from `e63949fb5030ad5f916a6626dc0ed84a0c02c94c`. No native process, solver, compiler, test, or original workflow was rerun for this review. No new static blocker was identified within the stated review scope. This is not a compiler-soundness proof.

The new implementation is real: HIA packet frontend, object owner and linker produce the actual Linux x86-64 instructions and typed internal objects. The exact original compiler functions f35–f39 are exercised through new resource-aware ABI paths. These function bodies already existed in HIA. The new closure is their bounded module and execution route, not the invention of the language operations.

The source has a completed original official qualification: [HIA Core-only run 49185491018](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49185491018), on the exact dafd commit, completed with 92 native job steps and 27 source job steps all successful. Its new writable-buffer suite ran 4 tests in 13.401 seconds and its finite-CFG suite ran 5 tests in 14.695 seconds, with skips rejected by the original runner. The later main-triggered workflow is a separate run; its waiting state must not erase the earlier exact-source result. Conversely, this earlier result cannot qualify PR1305's repair or any other source.

## Actual implementation and boundaries

### Writable borrowed v2

`hepta/hia_borrowed_write_modules.py` admits complete internal Core v8 with one block per function, one first `mutbuf`, zero through fifteen subsequent `u64` parameters, one `u64` result, and the original read/write/trap effect mask. The finite gate rejects new resource aliases, additional resource parameters, resource returns and unsupported casts. The original public scalar-export refusal is retained; logical module visibility is a separate concept.

`tools/generate_hia_borrowed_write_module_object.py` authors the HIA owner for byte stores, unsigned checked shifts and wrap casts. A store checks the unsigned index against the descriptor length before accessing the address. f36 performs eight separate low-to-high stores: a later failure preserves the actually written prefix. f37 reads the full little-endian word. The new roundtrip caller invokes the exact two original bodies across module boundaries.

### Finite borrowed CFG v3

`hepta/hia_borrowed_cfg_modules.py:_finite_borrowed_cfg_source` requires one to three reachable blocks, entry first, and strictly forward edges in declaration order. Each block receives the same sole mutable origin in its first slot. Different paths may converge with that same origin; this is not support for joining multiple independent resource origins.

`tools/generate_hia_borrowed_cfg_module_object.py` produces actual compare/conditional-branch instructions and parallel edge transfers. The transfer copies both pointer and length words and captures every source slot before overwriting destination slots. Internal comparison produces a bool, while transferred scalar parameters remain u64. The native owner independently rejects invalid and out-of-profile packets; the native tests intentionally call it with raw packets without relying on the host finite checker to reject first.

The exact f35/f38/f39 closure has three functions, five blocks and 68 operations. f35 reads word40, returns immediately for the nonzero branch, or writes word40, reads word24 and writes word104 on the zero branch. The tests observe branch-specific first faults and real partial stores. f38/f39 are the existing four-byte store/load bodies.

The unchanged global limits remain 128 function records, 1536 blocks, 2048 SSA values per function, 8192 instructions and 12000 relocations. This profile does not expand those bounds.

### Byte production versus host responsibilities

The four explicit image roles are graph, frontend, object and linker. Their manifests bind exact source/image/compiler hashes; the builder admits the current complete-source cold report before producing each image and checks inputs again afterwards.

HIA owns module graph resolution, packet framing/rendering, finite signature/origin/CFG checks in the object producer, instruction/relocation emission and linking. Python still owns JSON/Core admission by the existing verifier, graph-result materialization, module selection, custody and publication. The actual byte owners are not renamed Python emitters, but the whole route is also not claimed to be free of host orchestration.

The linker accepts the distinct HBW2/HBC3 internal object markers, validates the resolved public symbol and 13-byte wrapper, and returns a 256-byte descriptor outside the ELF image. The callable ABI is a u32 status with two pointers: logical 16-byte slots and an output u64. The ELF OS entry deliberately traps. These objects are not advertised as ordinary SysV ET_REL entrypoints.

## What the existing evidence establishes

Both complete test modules and owned adapters were read. The original CI log shows the actual native suites, fixed cold inputs, all named tests and successful original runner exits.

The positive tests require real native function pointers for the selected images and poison host assembly/packet or machine-code alternatives. Actual calls cover full-width u64 values, cross-module calls, write order, low-byte wrap, shift63 versus shift64, both branch arms, different successor arities, repeated/reordered arguments and high address values.

Two independent semantic references are used: the unchanged Core VM and separately written mathematical byte/branch oracles. Native success checks compare complete loaded image bytes before and after the call, logical argument slots, result and buffer canaries, full u64 results and retained object/payload/Core/source files.

The mutable region is established by a trusted test adapter, not by a caller-supplied pointer or an authority string. The child creates a fresh O_EXCL/0600/single-link file inside a private 0700 directory, maps it, constructs the sole pointer/length slot and keeps it alive for the synchronous call. The parent has no mapping during execution. On an actual SIGILL, the child remains a failed process; only after the unchanged two-second process owner has reaped the tree and observed ECHILD does the parent read the actual written prefix and canaries. The tests do not manufacture a successful terminal receipt for a trap.

Negative controls retain old v1/v2 profile refusal, missing/wrong/readonly authority, pointers/aliases/pre-existing storage, Core versus native finite-admission boundaries, raw packet rejection, and distinct module-import versus function-recursion cycle checks. No cyclic target is executed.

These are finite observations under a declared trusted fixture. They do not prove every accepted program/input, hostile same-UID isolation, general memory safety, or production ownership. The build records correctly retain `all_input_refinement_proved=false`, `target_executed=false` for the build stage, and false ownership/default-MCP/whole-workspace claims. There is no new all-input final-machine SMT proof artifact in these profiles.

## Source and generated authority

The exact dafd support contract has 1134 source paths; the cold input map additionally includes the support contract itself. This is distinct from the 1889 native source domain of the separate 816/25c/A10 line.

All six new generated HIA files were fetched in full, their Git blob and SHA256 identities recomputed, and each SHA matched the contract. This establishes byte identity, not a line-by-line semantic proof of the generated programs. The six complete author programs were read instead. The original official source job regenerated all six through the normal generator loop, required no Git diff, checked the support contract, regenerated language coverage and again required no diff.

The original source job's core-only check reports 201 HIA sources, 1323 Python sources, 241 package Python sources and `whole_native_delivery_qualified=false`. Its final source suite ran 659 tests in 656.393 seconds. These denominators describe different inventories and must not be added together or confused with native execution cases.

The resource changes register six HIA files and two guides in the real packaging/agent resource inventory and add installed-resource role mappings. No new default MCP route, catalog schema or Worker execution selection appears in this 42-path delta. The additional CLI capability diagnostic explicitly rejects an unavailable host-skill isolation feature before a session; it is not borrowed-buffer machine semantics.

## Remaining concrete closure work

1. **Wider resource/CFG profile.** The actual finite gate still rejects more than three blocks, backward/self edges, loops, additional readbuf/mutbuf arguments, resource returns/loans and mixed signatures. Existing f112/f113 and the larger f121 closure are outside this ABI. Any extension needs its own explicit origin/lifetime and CFG rules and matching source/native refusal qualification. This does not mean those constructs are absent from the HIA language or full compiler.

2. **Independent all-input final-byte refinement.** Exact loaded bytes and differential finite cases are valuable but do not replace a proof for every admitted input. If a service promises such proof, it must independently consume the exact final machine bytes under its explicit memory and CFG contract. The current false flag must remain until that exists.

3. **Production resource authority.** The fixture is trusted and privately allocates its region. A production entry must acquire and retain the actual resource, enforce exclusion and lifetime, bind it to the invocation, and reject aliases before exposing a callable entry. A matching descriptor or the text `owned-exclusive-mutbuf.v1` does not establish that.

4. **Public ABI and installed execution integration.** The current custom ELF/slot ABI is explicit and deliberately not an OS entry. A future public route requires a named installed contract, actual dispatch and owner/budget/lease handling. Merely packaging the HIA sources or publishing an unexecuted build does not close that route.

5. **Independent original-artifact inspection.** This review retained complete official source/native logs and artifact metadata. It did not download or independently reparse the 1,040,211,315-byte original native artifact, including every retained object/observation. The original artifact and its digest are indexed; the log-based evidence must not be relabeled as full per-object custody inspection. No rerun is needed to inspect that original.

6. **Source confluence.** Main dafd, PR1305's three-path platform repair, the old 7e target observations, and the separate 1889 native line are distinct sources. A later combined source must resolve its real authority/role differences and obtain its required new gates. The fact that several parent runs pass is not qualification of their union.

## Review scope and retained originals

`SOURCE_SCOPE.json` lists every changed path and whether it received complete source reading, changed-hunk review, or complete-byte hashing without generated-line semantic review. The unchanged internal-Core linker function and normal build admission were also examined. It does not label the full repository as audited.

`REVIEW.json` includes the exact original job steps, source and generated identities, limits, conclusions and remaining gaps. `official/native.log` and `official/source.log` are the complete decoded original logs, with full Git/SHA identities in the review. `official/artifacts.json` records the unchanged original artifacts and explicitly says their archives were not fetched here.

No product source/ref, production service or qualification result was changed by this review. The evidence publication uses a separate audit ref.
