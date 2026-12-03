# Complete original safe-release source batch: native diagnostic

Actual source: `91bb753d88420e29250000c80e75b2e45da6d7c4`.
Actual original B3 compiler: 641344 bytes, SHA256 `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.

All 18 sources selected by the original `release_stage_safe.hiastd` recipe were compiled by the original native `compile_stage` and child runner. Every actual source byte was compared with its immutable Git blob at the selected source commit. All 18 returned an image within the unchanged original 10 CPU second, 256 MiB address-space, 8 MiB stack, 1 MiB output and workspace bounds. Complete source, compiler and recipe bytes remained unchanged at the end. Total observer elapsed time was 5.566079342 seconds.

The decoder had 128 functions and produced 598123 bytes, SHA256 `a1ddb092f21bf50cdd91a1edb21db16f9a3b602d37091f3e96186422119db2a3`, exactly matching the prior independent native decoder diagnostic. Its original 129-function failure and narrow source correction remain in #1109.

This evidence qualifies only the complete 18-source native compilation diagnostic. It does not qualify the subsequent proof/link/ELF/installation or complete release. The original common release job is tracked independently; these diagnostics do not manufacture a successful parent report.

`RESULT.json`, all original requests/receipts/stdout/stderr and the exact observer source are retained here. Binary inputs and output images are identified by their complete hashes and sizes in those receipts; they are not represented as newly executed by this evidence commit. The original B3 was read from the previous d9 cold artifact without relabelling that run's later release failure.

The first local setup attempt used a nonexistent guessed child filename and stopped before any native call. Its `SETUP-FAILURE.json` is retained. The successful attempt used the actual unchanged child path exported by the original qualifier.
