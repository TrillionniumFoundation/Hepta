# ARM proof platform repair: exact 13763b49 source

This capsule records a three-file repair based on main e63949fb. Linux ran the original 21 object-proof controls and 12 Agent adapter controls; Darwin ran the 12 actual Agent adapter controls. All completed with zero skips. Every successful gate used source commit `13763b49c70d11d3f429a873a24e0a66ecad598c`, tree `32797c4a0a70ffaa738eb9eee931779970217e43`, and the identical 3,303-file before/after map.

## Cause and repair

The e639 adapter omitted the actual Darwin/Windows capture helper from its producer identity while its CLI included that role. It also supplied an explicit copy of the environment to a capture API that refuses explicit environment overrides outside its Linux profile. These are two independent blockers. The production fix restores the reviewed helper selection and inherited-environment call. Exact owner dictionary equality, the closed Linux roles, proof validation, timeout and cleanup rules remain unchanged.

The production adapter is byte-identical to the old reviewed 7e adapter. This identifies the implementation relationship; its previous qualification is not transferred. The test restores actual helper identity and missing/wrong/unknown-role refusal controls, and observes the real positive capture call to require that no `env` keyword is passed. The normal contract generator changes exactly two source hashes.

## Actual controls

| Host | Original command scope | Result | Source |
| --- | --- | --- | --- |
| Linux x86-64 | `tests.test_hia_arm64_object_validation` | 21 passed, zero skips; 9.309 s unittest time | 13763b49 |
| Linux x86-64 | `tests.test_hia_agent_arm64_object_proof` | 12 passed, zero skips; 9.308 s unittest time | 13763b49 |
| Darwin arm64 | `tests.test_hia_agent_arm64_object_proof` | 12 passed, zero skips; 8.726 s unittest time | 13763b49 |

These are actual host-side CLI/solver/Agent adapter observations, including original five-obligation proofs and refusal controls. They do not execute ARM target instructions. The original proof limit remains 15,000 ms with 3 seconds cleanup. Linux used Python 3.14.4 and Darwin 3.14.3; neither is presented as the official workflow's Python 3.14.10.

The complete source map is 427,468 bytes, SHA256 `1557d2d0bcabf3a6b1e42e1e126883d6ae0b17514e0dfa4b0f898c5e97df96b2`. Each platform archive contains its original before and after files, exact commands, raw process outputs and retained proof/store artifacts.

## Original failures remain failures

Linux attempt v1 failed all 21 setup calls because the external observer did not create its evidence parent directory; it made no successful proof calls and never started the Agent module. Attempt v2 changed only that observer directory preparation. The original result and complete stderr remain in the Linux archive.

Darwin preparation v1 failed because the new private copied venv lacked pip. Its successful checkout/source checks and dependency-install error remain in the Mac archive. A separate dependency preparation used ensurepip and fixed versions in that private venv, followed by the actual proof gate. No shared installation was edited.

## Original evidence and complete transfer

`linux/original-platform-controls.tar.xz` contains all 1,277 original evidence files (26,516,806 uncompressed bytes). `mac/original-platform-controls.tar.xz` contains all 815 original evidence files (19,195,727 uncompressed bytes). Each `CAPSULE.json` is the exact full member inventory with sizes, hashes and original modes. The original ZIPs are retained at the recorded remote custody locations; the solid tar copies preserve the identical file contents.

The archive-only process verified every original ZIP member's CRC, size and SHA256, then fully read the tar copy and checked every member's size and SHA256. The collecting agent independently fetched every compressed byte using version-pinned reads and recomputed whole-file SHA256 and Git blob identities. It did not claim a separate local decompression review. The archives include no inherited environment dump or venv. Archiving did not run qualification again.

## Concurrent main and official CI

PR [#1305](https://github.com/TrillionniumFoundation/Hepta/pull/1305) remains draft. Main advanced from e639 to dafd797f while this exact candidate was being checked; two commits add writable and finite-CFG borrowed-module source. They do not modify this adapter or its test, but they change other code and the source contract. `MAIN_REFRESH.json` records all 42 paths and the separately observed synthetic merge identity. This capsule does not assign local 1376 results to that combined tree.

At the retained CI snapshot, push formal passed, push Core source passed and native remained in progress; the PR gates were queued. `CI_SNAPSHOT.json` preserves that observation, not a prediction of later terminal states.

Windows, target-machine execution, complete official CI, 1889 cold/source qualification, whole language delivery and installed Worker lifecycle remain outside this capsule. No old cold gate was rerun or relabeled.
