# Ordinary private-header compiler observation

This frozen observation contains four normal compiler calls under the existing 180-second process owner and 3-second cleanup. Each compiler call keeps the ordinary 20-second wall limit and its existing 10-second CPU limit in the HIA-emitted observer. No installed entry, fault target, full cold rerun, worker increase, or default switch is part of this observation.

The actual reference compiler is the complete 650,214-byte B3 image (Git 0dcf581f59c1592397b4a65130163b74bffdebd9), consumed by the actual 1,107-byte native observer (Git a9056745fbfd37aac306940b3bb2610bee06212f). Both were recovered as data from the already public ordinary positive input capsule. New physical file identities are recorded; no continuity with deleted workspaces is claimed.

1. B3 compiles the complete original 477,114-byte HIA source. The produced image must equal B3 in every byte.
2. B3 compiles the complete candidate 477,549-byte HIA source. Its complete returned image is retained as the candidate compiler, mode 0600.
3. That exact candidate image compiles the original source. The full response is compared with call 1.
4. The same candidate image compiles the candidate source. The full response is compared with call 2.

For each response the original HIAOBR02 header, entire source, full 1 MiB output, and full 1 MiB workspace are retained. Only the defined elapsed field at bytes [16,24) may differ between paired responses; both original elapsed byte strings are retained and checked. No buffer is shortened and no timestamp field is overwritten. The candidate image consumed by calls 3 and 4 is derived solely from the actual successful call 2.

The normal render already established 128 functions, 1,527 blocks and 8,187 ordinary operations, within the unchanged 128/1,536/8,192 limits. Its 179 redirected Core calls reverse exactly to the original full canonical Core, and the eight names-table calls remain generic. This is an isolated opt-in source candidate; the existing 127-function module contract is not reused. Neither arbitrary exhausted-budget equivalence nor whole backend closure is claimed. A successful finite observation would still not qualify the complete cold chain or establish a statistical speedup.
