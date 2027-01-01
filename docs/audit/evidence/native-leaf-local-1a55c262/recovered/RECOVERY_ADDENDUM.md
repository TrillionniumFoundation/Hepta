# Original evidence recovered after the first publication

This supplement adds original records for frozen Hepta `1a55c26233c0585b39e415d06e4ab65b79831916` / tree `48d47a22f6e99455538726932aa704544dc7c9e5`. It does not run qualification again and does not qualify any later combined tree.

The initial evidence commit `78aa4b944b590be20062a7a72815264309690576` remains intact. Its [PUBLIC_SUMMARY.json](../PUBLIC_SUMMARY.json) and original success logs remain the qualification index. The recovery adds the complete outer cold report, the original cold wrapper qualification and stdout, the full 3187-file source hash map, all three original EDQUOT failure logs and their FAIL results, the original environment/quota observations, and the persistent producer build receipt. Original and public byte counts and SHA256 values are listed in [RECOVERY_INDEX.json](RECOVERY_INDEX.json).

Only three fixed private directory prefixes were substituted in files named `.public.*`. The source hash map is byte-for-byte original. Original SHA256 values are retained separately from the public redacted values; these are not interchangeable artifact identities.

The original cold report contains all 11 outer checks and binds the 33,606,781-byte nested qualification by SHA256 `7b404e2700189755a7b7d1a9eb2a1525b3f9ba38df5bf49f8fc2429afc1aa399`. A fresh read-only file-info operation independently confirmed that nested file hash. The large nested observation arrays are not included here; the original environment diagnostics separately record its 5049 Boolean checks, all true. This supplement does not claim to contain all 5049 named checks.

The original three `/tmp` attempts remain failures. Their later separate runs under task-owned ext4 TMPDIR passed with the same frozen source, cases, selectors and deadline, as recorded in the original summary. The later 1 MiB write probes succeeded on both filesystems; no claim is made that the initial quota exhaustion remained reproducible or that a precise user-quota threshold was measured.

The first packaging job remains unresolved because its durable job directory was unavailable. The subsequent pure evidence export timed out with exit code 124 and no output; it was not retried. A later small read-only listing had a launch-unknown result. These evidence transport outcomes do not replace or modify the original business qualification. Original files were instead recovered through independent read-only file tools, with exact original hashes checked before publication.

No native test, compiler invocation, solver run, MCP lifecycle, source modification, quota adjustment, or unrelated deletion was performed by this recovery. Official CI, Runtime joint qualification, and any later combined source tree remain separate qualifications.
