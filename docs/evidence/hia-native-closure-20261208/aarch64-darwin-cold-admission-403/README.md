# Actual Darwin HIA construction-receipt admission

The HIA consumer from source commit 12fed63d30e8ea010bc079edb4f469fa2e7e76e4
passed on actual macOS arm64. Native C2 emitted every consumer instruction;
native HIA P2 produced its executable and page signatures. The separately
linked C observer contains no HIA parser or receipt semantics and preserved
the complete HIA image byte for byte.

| Check | Actual result |
| --- | --- |
| Emitted HIA source | 98,491 bytes; 25 functions, 382 blocks, 1,663 operations |
| Native AArch64 image | 172,764 bytes |
| Native Mach-O executable | 198,284 bytes |
| Complete borrowed-buffer calls | 6,198 |
| Accepted buffers | 10, including the exact original Mac success bytes |
| Refused buffers | 6,188 |
| Immutable prior-pin byte mutations | 4,224, covering every input byte |
| Independently rebound semantic refusals | 1,937 |
| Capacity and extent cases | 13 and 20 |
| Native standalone CLI | 1 original success and 6 refusals |
| Whole campaign | 7.426662084 seconds within the original 600-second bound |

Each buffer observation retains every output and workspace byte, the original
input, return value, source readback and all boundary canaries. The semantic
negative controls recompute the trace digest; request mutations also recompute
the summary request digest. Consequently they exercise field and relationship
checks independently of the immutable prior trace pin.

The admitted original trace comes from the six-stage construction source
9095ba6b65ac784d676672b893ffa9ff1533d978 and evidence successor
32f8febf4011c81800552f0da5f33866e066294d. The original request and 3,968-byte
receipt are copied exactly and re-read from their actual Mac files during this
qualification. The packer wire is independently reconstructed from the
retained flat output.

## Files and reproduction

QUALIFICATION.json contains source, artifact, observation and archive hashes,
all test denominators, resource limits and explicit qualification boundaries.
The complete-evidence.tar.gz archive contains
the complete native observation, frozen source manifest, all captured inputs,
native code and executables, per-process intent/results/stdout/stderr, and
all 25 complete buffer batch inputs and outputs.

The first-sdk-failure.tar.gz archive preserves the initial failure. Native
compilation, native packing and signature verification had already succeeded;
the independent observer link could not find errno.h in an empty environment.
The follow-up source commit supplied the explicit SDK path. Both attempts
emitted identical complete HIA images and identical native executables. No
failed receipt or bound was discarded or weakened.

Archive/source consistency and complete result readback are reproducible with:

    python -B -m unittest -v tests.test_hia_darwin_cold_admission_evidence

That test verifies retained hardware evidence against the current source and
every complete buffer result. It does not claim to execute Darwin on its test
host. The author module documents the frozen-input native qualifier and the
HIA interface.

## Exact qualified scope

This qualification closes HIA admission of a previously bound success receipt
for the retained six-stage Darwin construction profile. The caller must
supply a trusted prior trace digest. Self-chosen data and a self-chosen digest
do not establish OS execution or authenticate the producer.

The current compiler remains an explicit seed. Target-independent preseed,
the complete 60-phase Darwin cold contract, installation, arbitrary descendant
adoption and whole native delivery remain unqualified here. The owner's clock
check after summary fsync is separately retained producer behavior and cannot
be reconstructed from the summary bytes.
