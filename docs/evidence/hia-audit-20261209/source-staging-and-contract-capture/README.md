# Source staging and contract input capture

The parent is `7479a34c3d33eb8dca133400d8fe962d68ebf4d5`. Its descriptor-bound distribution reader did not cover four subsequent source-staging reopens or the three contract/authority reader paths. Actual writerless FIFO substitutions blocked those paths. This change closes those specific capture boundaries and retains their original policy and source domains.

## Changes and retained policies

`tools/hia_native_sdist.py` now binds the actual regular descriptor for frontend source copying, existing staged-target readback, `MANIFEST.in` capture, and source-snapshot copying. The original fingerprint calls, hashes, file modes, source membership and stable-hardlink behavior remain in place. Every read is bounded by the original admitted size plus one byte, followed by descriptor and pathname identity checks. The new helper owns and closes the real descriptor on failure as well as success.

`tools/hia_native_worker_source_authority.py` supplies the same capture primitive to its own authority JSON loader, `tools/hia_release_contract.py`, and `native_authority_contract` in `tools/generate_hia_source_release_cold_admit.py`. Standalone JSON readers retain stable symlink and hardlink support; native source members retain their original symlink refusal and root checks. The native-member reader passes its **original** admission stat into capture, so a subsequent stat cannot select a changed file as the new reference.

The authority's existing 1 MiB maximum is checked before reading. Exactly 1 MiB is still accepted. The release contract has no new arbitrary document-size cap; its existing larger valid documents remain accepted. The emitted HIA `SOURCE` literal, metadata path and six existing authority interpretation functions are unchanged. None of the four changed Python files is a member of the existing 1,911-input native authority. The authority and 1,910-member source contract themselves are unchanged.

The two new regression modules and the existing release-contract/authority modules are included in the existing package-control jobs. The CLI workflow's source path filters include the four production readers. Its native installation job, original inner deadlines, Python selection and 360-minute aggregate budget are unchanged.

## Actual validation

All counts below refer to executed tests or independently observed physical cuts. They are not native compiler, installed-wheel or whole-product qualification.

| Scope | Actual result |
| --- | --- |
| Eleven staging tests against exact parent production bytes | 2 passed; 5 failed; 4 blocked until the external one-second test deadline |
| Seventeen contract/authority tests against exact parent production bytes | 5 fully passed methods; 8 failed methods; 4 errored methods; subtests produced 17 failure records and 5 deadline-error records |
| Repaired staging plus original package controls | 80 executed, passed, zero skips |
| Repaired contract tests plus original 13 release-contract and 7 authority methods | 37 executed, passed, zero skips |
| Combined final suite, including original reference-profile history and real hosted Worker source entry | 134 executed, passed, zero skips; wall time 13.520650577 seconds |
| Independent staging review | Three actual second-descriptor cuts refused: same inode/same bytes/restored mtime, new inode/identical bytes, and read EIO; every descriptor closed |
| Independent contract review | Five methods passed: late pathname unlink across all three readers, stable authority symlink redirected to a real FIFO, native source truncation, exact original 1 MiB acceptance, and fragmented actual file reads across all three readers |

The final combined run used CPython 3.12.16. Its eight changed source/test/workflow files had identical SHA-256 pins before and after execution. It used the original strict test supervisor, which refuses empty or incomplete groups, skips, expected failures and unexpected successes. The original test methods, source qualification pins and budgets were not weakened to obtain these results.

The static review records the complete changed definition set and the eight historical fixtures mentioning these reader paths. Those fixture occurrences are source-name inventories, not replaced byte authority. No historical fixture or native source pin is edited in this change.

## Preserved unsuccessful preparations

The initial staging baseline harness imported a test class and unintentionally discovered ten additional existing methods. That 21-method run is retained as `staging/initial-imported-fixture-before-21.*`. The corrected baseline uses the same intended eleven new methods and exact parent production bytes; its failures are retained separately.

The first combined 134-method run had seven error records because five original tracked inputs were absent from the isolated sparse worktree. The second had one failure because the original source-checkout marker and discovery resources were not fully materialized. Both original terminal logs and reports are retained. The original Git files were materialized without changing product code or tests. `reference-manifest-original-input-closure.json` records the complete 347 declared discovery/build resources and their original byte provenance; the original `pyproject.toml` restores the existing checkout-versus-installed resource predicate. The final `combined-original-gates-03.*` run executes all 134 methods after that physical preparation. An intervening single-method probe also observed the missing source marker; it is not counted as qualification.

## Evidence and publication scope

`SOURCE_PINS.json` binds the eight changed repository files. `PROJECTION.json` lists every original evidence digest and corresponding published digest. Only private checkout/temporary-path prefixes in these evidence copies are projected to explicit placeholders. Original reports, logs and review scripts are retained in a separately verified 40-member private archive; production source and tests are not projected. Replaying a projected private review script requires setting its checkout path; the committed regression modules are the normal executable controls.

The parent installation campaign still failed: all 24 original CLI methods ran, with 23 passing and one failing during ordinary native release construction. That failure is not closed by these hosted source-reader controls. Any native qualification of this later commit requires its own matching source, compiler, cold receipt and installed products. The prior cold or SafeCore results do not transfer merely because the native authority members are unchanged.

Regular-file descriptor capture prevents these pathname substitutions and unbounded growth reads. It is not a sandbox, a guarantee that every filesystem call completes within a wall-clock deadline, or a claim that every other repository reader has been repaired.
