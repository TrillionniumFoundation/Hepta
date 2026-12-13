# Android retained-object evidence for 7e9761f6

The original Android execution and a separate, read-only review both passed for **11 supplied HIA-generated programs and 868 cases**. This directory preserves the original consumer archive and producer bundle. It adds an independent parser and review; it does not rerun the native workload.

## Exact source and original execution

- Source: `7e9761f656f1ebb271f60927faa6514afbc70fcd`.
- Tree: `79ab2458cdaed38d9da9e82bf6454c5ec4ad0eca`.
- All 3,250 producer and consumer source-content hashes agree, including the consumer's before/after snapshots.
- Bare source map: `8a506f5d2108a843afa6788193c693533672c3ee07e9d951a66c76363ccd2b81`.
- Retained subjects manifest: `910b2106bb72eaaa2fed52b891b527ae2648d01f1c264c1acf25514483cd44a7`.
- Original Android job: `1a26f304c17-10ced-13532`, authoritative terminal `succeeded / 0`, durable complete output.
- Original archive-only session: `dpty-1bf43300615dc4978ad07773c3a728e744146c788b0751078bed37a05bd41340`, `exited / 0`.

The retained producer used six explicitly selected HIA owners on Linux x86-64. Android consumed the resulting AArch64 object functions. Clang and LLD built and linked the independent, freestanding observation harness; the supplied HIA function bodies were not re-emitted by those tools.

## Independent review

[INDEPENDENT_REVIEW.json](INDEPENDENT_REVIEW.json) records these checks:

- All 65 Android archive members and all 209 producer-manifest references, plus the manifest itself, have the expected complete bytes and SHA256.
- Each of the 11 supplied objects is an ELF64 AArch64 object with zero relocations. Its exported function bytes exactly match the linked executable's corresponding symbol range.
- All 11 complete function ranges match their actual live-memory byte observations both before and after the workload.
- A small independent typed-integer interpreter checks every retained Core fixture and expected result. The compiled observer's 868 arguments and expectations match those fixtures.
- All 868 raw returns match the expected **full 64-bit X0**, without result narrowing. Every case preserves x18, the x19–x29 sentinels, and the aligned stack pointer.
- The workload includes 256 inputs for each of three u8 programs, 15 cases each for six u32/u64 programs, nine six-argument cases and one constant case.
- The original device executable SHA256 is unchanged before/after execution. The owned file and directory have successful original `rm` and `rmdir` terminals.
- The original **240-second whole budget includes the 45-second cleanup reserve**. Per-command cleanup remains 3 seconds; the native command remains 20 seconds. The reported whole elapsed time is 1.8071522898972034 seconds.

The review script imports no Hepta implementation and invokes no compiler, solver, ADB command or native code. Its ELF reader, finite arithmetic interpreter and raw observation checks inspect the retained bytes only.

## Scope and remaining gates

**Android's actual mapping permissions were not observed.** ELF segment flags were checked, and live function bytes were read before/after, but these are different observations. FP/SIMD registers, the whole ABI, all-program refinement, historical continuous custody and detached-descendant containment are not proved.

This is finite object consumption on the recorded Android device. It does not qualify an Android-hosted compiler, JNI/bionic application delivery, LAN-wide execution, a performance advantage, a Runtime joint run, or the entire release. Neither parent-tree results nor this result qualify later source revisions.

The separate original 7e source-workflow attempt remains **FAIL**: command 20 ran 607 tests with two catalog-input digest assertion failures (605 passed; no errors or skips). That source gate is not replaced or relabelled by this Android evidence. The two assertions retained the old ARM-only input catalog digest after the explicit leaf input was added; a separate source correction and qualification are required.

## Retained files

- [PUBLIC_ANDROID_SUMMARY.json](PUBLIC_ANDROID_SUMMARY.json): exact original public summary.
- [ANDROID_ARCHIVE.json](ANDROID_ARCHIVE.json): exact original archive inventory and summary.
- [ORIGINAL_TERMINALS.json](ORIGINAL_TERMINALS.json): independently read original job/archive terminals.
- [android-original-evidence.zip](android-original-evidence.zip): 548,399 bytes, SHA256 `656c4b3302e5d1d72719c949f020023a813cb2763d6db6946dd5c359b8841f1c`.
- [subjects-bundle.zip](subjects-bundle.zip): 529,209 bytes, SHA256 `c50568b041d76923468e4662c8e5867ba2601b1406dce3134741b4f31aafd640`.
- [subjects-manifest.json](subjects-manifest.json): exact retained producer manifest.
- [review_android_evidence.py](review_android_evidence.py): complete independent review.
- [RETAINED_FILES.json](RETAINED_FILES.json): publication bytes, SHA256 and Git blob identities.

The original archive omits raw device identity command outputs while retaining their byte counts and hashes. No inherited environment request or raw device serial is included. Those omitted raw identity values were not reconstructed or independently re-observed by the reviewer.

To repeat only the read-only review from this directory:

```sh
python review_android_evidence.py \
  --android-archive android-original-evidence.zip \
  --producer-bundle subjects-bundle.zip \
  --archive-inventory ANDROID_ARCHIVE.json \
  --output review-copy.json
```

