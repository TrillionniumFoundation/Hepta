# Original-package SSE2 comparison

This is a new, preregistered comparison based on the unchanged ABI-v2 package adapter at `b439b364b4cf75f1b236ce5702cc4d3bbeb685c1`. It requires the actual 314,617,743-byte package with SHA-256 `379b6828bbd73513ad420a99e108cb75ab9eb578d4611f6cd1a7a3a3dbd19bc0` and all 369 exact installed members. Another package from the same source does not qualify. No provider or private maintenance task is used.

## Fixed domain

All 2,489 prior package-profile rows remain unchanged, including all 1,242 unsupported rows. The new profile adds 624 separately named rows: 208 original input groups for each of C++, Rust, and HIA. There are 3,113 total rows. Failed, unknown, unattempted, and unsupported rows remain in that denominator.

The strict primary domain contains 414 controlled-layout span rows plus a separately identified three-row scalar group. The remaining 207 new rows use the original legacy allocation policy and are retained as controls; they do not support a strict same-layout superiority claim. This boundary was fixed before any new native measurement, with the original overbroad v1 primary-domain control failure retained.

Each new group keeps the exact original public input, 23-length domain, relative offsets, copy gaps and source/destination order. It keeps 3 warmup batches, 21 measured batches, and the original call counts. For group `g`, arm position `p` uses `ARMS[(g+p)%3]`, where `ARMS` is `[cpp-sse2, rust-sse2, hia-sse2]`. Groups follow the existing Rust row order. No result selects a group, order, ISA, or replacement.

## Actual same-process ISA and library association

C++ uses the original C++17 reference with `-O3 -march=x86-64 -fPIC -shared`. Rust uses the original reference with optimization level 3, `target-cpu=x86-64`, and `panic=abort`. The original algorithms are unchanged. HIA spans use the original package's proved SSE2 four-vector route; the scalar row uses the original independently checked register route. The newer SSE2 unroll selector source candidate is not substituted into this package.

Changing compiler flags does not by itself constrain a libc IFUNC. The new profile therefore observes the actual measured process. Small C wrappers include the original driver files unchanged, hooking only their `dlsym` and `dlclose` boundaries. The controlled-layout driver still allocates and reports its arena before loading the library. All identity observation is outside the original batch timer.

The observation requires the original registered environment, glibc version 2.43, active SSE2, and inactive listed higher features. It calls the actual libc implementation-list API, matches each resolved `memcpy` and `memmove` address to an allowed SSE2 or REP MOVSB implementation, and reads the target library's actual relocation slots after `RTLD_NOW`. Python then independently joins the observed symbol and GOT offsets to the complete original ELF, and each executable address to actual file-backed mappings and complete pinned file bytes. Both process observations and file identities must agree. Environment strings or a separate probe alone cannot satisfy this gate.

ERMS and FSRM preferences remain available. REP MOVSB is admitted as a base-instruction implementation; the profile does not disable it to favor the HIA loop. No replacement memcpy, volatile reference loop, or lower optimization level is introduced. Missing private libc query support, a different selected family, changed bytes, incomplete EOF, or an unresolved owner stops dispatch and retains the original prefix.

The implementation-list structure and SSE2/ERMS families were checked against glibc source snapshot `04e750e75b73957cf1c791535a3f4319534a52fc`, including `include/ifunc-impl-list.h` and `sysdeps/x86_64/multiarch/ifunc-memmove.h`. This source reference is not a claim that the installed libc was built from that exact snapshot. The original request separately pins the actual installed libc's complete bytes. The query and address association are checked in every measured process.

## Execution and accounting boundary

`tools/benchmark_hia_kernel_sse2.py` is plan-only unless given `--run-original`, one canonical request, and its complete SHA-256. Only the actual physical package reader and frozen original descendant owner can launch commands. A serialized report cannot restore either capability. A preexisting output directory is refused; no resume, retry, new-key replacement, or partial successful-subset mode exists.

This new 624-row episode has a 600-second limit beginning before request/source/package preparation. Every original command remains at most 120 seconds with 3 seconds for cleanup; native internal proof remains at its original 10 seconds and tool identity at most 10 seconds. Dispatch reserves 60 seconds for final readback. Remaining episode time can only shorten an original command. A declared deadline is never used as an actual terminal endpoint. These are kernel-comparison bounds and do not change any maintenance-study cell budget or its 40-cell denominator.

Each actual owner retains the complete original request, outputs, wait/leader identity, and ECHILD cleanup chain. Once closed, its original receipt files are archived using the existing anchored physical reader; historical receipt descriptors are closed and later rereads must match original tuples and bytes. The original descriptor allowance is not raised. Journals are append-only and emit list deltas, so an ever-growing receipt list is not rewritten in every journal record.

Accounting retains real source preparation, ordinary compilation, HIA compilation with its internal checks, measurement, original ownership, file rereads, and observer work. Same-clock endpoints are combined by interval union; nested costs are not added twice. Measurement-command outer time includes untimed correctness and same-process observation; the kernel samples contain only the unchanged driver timer. Internal proof-only cost remains unknown unless independently measured. Unknown owner prefixes remain unresolved even where some caller time is known.

Complete economic cost stays null. Original caller final serialization and true terminal, preparation/deployment before this episode, and any model work outside this no-provider episode are not fabricated or assigned zero. The old 77-case validation is retained as its own completed episode and is not replayed by this runner.

## Scope of qualification

The profile relies on the original host kernel, ordinary filesystem identity, clock, compiler target contract, and libc implementation semantics. It does not prove hardware ISA refinement, libc or compiler correctness, exclusive host ownership, identical executed instruction sequences, or all SafeCore caller assumptions. The original HIA proof limitations remain intact, including foreign-pointer liveness and hardware/ISA assumptions.

Successful row observations do not qualify the entire old matrix, an HIA maintenance study, or a parent installation. Missing native internal object/query inventories and missing total economic coverage remain explicit. Source controls use neutral data only; they do not manufacture a successful package, process, or whole-study capability.
