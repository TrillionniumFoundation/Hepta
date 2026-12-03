# Selfhost line scanning: finite correctness controls and complete component comparison

The isolated candidate at `3534e7285bf30e8c66f9776052dd71c2cb7bf60f` (tree `8e65e3fbecb5c16e53ce0001748266f6180eb143`) moves the byte-at-a-time newline search out of `discover_blocks` into the two-argument `scan_line` helper. This avoids carrying the discovery routine's other live values across every byte in the scan. The original EOF rejection and all later instruction admission remain in place.

This record contains a successful finite correctness check and the complete frozen compiler component comparison. It does **not** grant source derivation, full-cold, installed-package, or hosted-runner qualification. The separately running common Worker candidate is unchanged.

## Source and resource boundary

The source candidate changes `tools/hia_selfhost_names.py`, its normally generated `examples/hia_bootstrap/selfhost.hepta`, and an added control file. The original generator implementation, original seven naming tests, native child and disposable-child owner remain unchanged. The benchmark driver and plan were published before the first timing call.

The generated compiler has 128 functions, 8,189 operations and 1,503 blocks. The original caps remain 128 / 8,192 / 1,536: this leaves **0 functions, 3 operations and 33 blocks** of headroom. The other 126 original functions have the same normalized Core bodies; only `discover_blocks` changes and `scan_line` is added.

Before measurement, the independent checkout was read completely: all 8,580 tracked blobs, 560,373,025 physical bytes, exact 0644/0755 modes, clean Git state, no alternates, and full `git fsck` passed.

## Actual correctness evidence

The original seven naming methods and two new methods all passed, with no failure, error or skip.

- 786 line cases cover every byte value in three contexts, empty/EOF input, starts at and beyond the end, max-u64 start values, long lines, and the original 1 MiB input boundary.
- 29 complete discovery cases cover contextual names, collisions, duplicate and invalid names, original name length and block-count boundaries, opaque high bytes and long lines.
- 844 actual native calls were compared against 844 independent Core VM calls. The reference results were established before B0 construction.
- Every discovery comparison checks the entire 1 MiB state. Native source immutability, absence of forbidden host compiler modules, return ABI, and original child limits are checked.
- Fresh B0 → B1 → B2 reached the registered candidate fixed point. The five native compiler/probe construction calls are separate from the 844 functional calls.

The independent evidence reader reopened all 844 raw receipts and requests, each actual executable image and every complete input/output file. It also verified the complete copied temporary directory against the original capture inventory and confirmed that original temporary-directory cleanup completed. These finite controls are not a proof for every possible input.

Original control job: `1a23bab851c-e37d-471b`. Actual owner work: 64.065600551 s; cleanup: 0.016006220 s. Original native limits remain 10 s CPU, 20 s parent wall, 256 MiB address space, 8 MiB stack, no core dumps, and the original 1 MiB workspace.

## Frozen 64-call comparison

The registered schedule is eight blocks of baseline / candidate / candidate / baseline, with both complete source inputs in each position: 16 observations per arm per input, 64 total. No sample was removed, retried or replaced.

| Complete source input | Baseline mean native time | Candidate mean native time | Candidate / baseline | Mean elapsed reduction |
| --- | ---: | ---: | ---: | ---: |
| Original D6 compiler source | 315.419262 ms | 294.513939 ms | 0.933722109 | 6.627789% |
| Candidate compiler source | 314.032411 ms | 294.956406 ms | 0.939254663 | 6.074534% |

These are the original child's `native_elapsed_ns` values surrounding the native ABI entry. Child wall, observed full-call wall, preparation and owner wall are kept separately. The complete raw rows include the distribution and every maximum/minimum; the means do not establish performance on other hosts.

Both arms freshly rebuilt B0/B1/B2. Every measurement produced the exact registered full image for its input, with the untouched output tail also checked:

| Input | Complete image bytes | SHA256 |
| --- | ---: | --- |
| D6 compiler | 641,344 | `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9` |
| Candidate compiler | 639,666 | `d6e24541d0c922f2de424ed400e8540971d2d76c187410b6dfcbcf6a9896c60c` |

The configured host was `ai395`, reporting AMD RYZEN AI MAX+ 395, Linux x86-64 and affinity 0–31. Its load averages and cgroup observations are retained. This is not an assertion of exclusive physical hardware. The source-bound CPython was 3.12.14; its executable SHA is `bef88f140b625959f8af25c7b75cce2cd5d4b29cc2f2b079befd7f68eda4dba0`. A separately labeled post-measurement machine observation retains actual ISA flags without pretending they were sampled in each timed call.

Original measurement job: `1a23bb83a0e-e37d-48a6`. It terminated succeeded / exit 0 with complete durable logs. Initial SSH read failures were retained; the original job was reconciled through strict SSH and then its original H terminal record. No benchmark operation was resubmitted.

## Separate observed costs and unexecuted work

| Work | Actual observed wall time |
| --- | ---: |
| Complete source checkout/fetch/physical readback | 34.254561222 s |
| Baseline B0/B1/B2 preparation | 2.770179661 s |
| Candidate B0/B1/B2 preparation | 2.485339884 s |
| All 64 measurement calls and full checks | 21.743524238 s |
| Complete component driver | 27.044897709 s |
| Component owner work / cleanup | 27.089666258 s / 0.024672343 s |
| Independent raw evidence readback and archive | 3.481846132 s |

Source-authoring effort and original interpreter provisioning cost are unknown, not zero. No model call or deployment was performed in this component campaign. A new source manifest, normal seven-stage derivation, 13 delivery files, fresh full-cold comparisons and the original complete 565-test gate remain separate work.

## Preserved initial CI refusals

The first source-only commit still had the predecessor contract and delivery, and its original CI outcomes remain failed/skipped. The complete logs under `prior-ci/` include:

- Verified job 144221433821 and source job 144221434952: source contract differs from the current source closure.
- Formal job 144221435128: the native receipt's `selfhost.hepta` input differs.
- Record job 144221434525: actual B1 is the new 639,666-byte image, while the old component profile pins 641,344 bytes. That fixed-profile mismatch is not a native compiler crash. No historical pin or original gate was removed.

## Lossless original archive

`originals.tar.zst` includes **7,283 regular files / 262,116,169 logical file bytes**: the frozen plans and scripts, every correctness and measurement input/output/receipt, full source preparation inventory, original owner streams, machine readback, and the independent reader. Every member, full tar EOF and original input before/after identity were verified.

- Zstd: 1,739,609 bytes, SHA256 `d3de6f9683931ac87f627d869baeaf5ffb7cf6a73e80e9fc4a7f451ba79732ab`.
- Original tar: 271,503,360 bytes, SHA256 `0410d4b36404e9fa124339bff26f5840f31f436a44ef28020baa75fd7f406f7d`.
- Exact compression: `zstd -10 -T2 --long=27 --stdout`.
- Evidence job: `1a23bc5d320-e37d-4a47`, succeeded / exit 0 / complete / durable.
- The earlier six-call instrumented diagnostic is preserved separately at `cfe2014456c8400aa204295b439d0abd1788a83f`; its 1,444 RIP observations motivated this candidate and are not performance samples.

The next candidate must qualify its own source and delivery and pass all original cold and regression limits before any adoption decision.
