# A5 normal-author postcondition correction

The original source episode 3319dcd4fd5279974c4794f1d7de1ed9adea58b3, run 47480084330 / job 145548688915, ended FAILURE. Its 70 source controls passed in 5.058 seconds. The normal archive author and all original preseed calls passed. Normal native source preparation reported PASS with 1910 sources and every constituent process/check returning zero. The following workflow postcondition then failed.

The retained D3 inputs must remain equal before and after. A prior text replacement also changed the separate native_patch assertion to require equality for the new archive. That contradicted the preceding assertion that the archive actually changed. The original full workflow and 418589-byte job log are retained.

This child changes that single archive comparison from == to !=, preserves the retained-input comparison, adds four source regressions, and selects a new first-run source branch. No production archive transform, author, contract producer, input set, resource budget or old result is replaced. The complete workflow byte inverse consists of exactly these three changes.

The finite check executes assertions extracted from the complete embedded Python AST. The original workflow fails the changed-archive case; the corrected workflow passes four cases: a required real archive change, rejection of no change, rejection of a wrong new digest, and retention/rejection for an unchanged/changed retained input. Three complete input files remain byte-identical before and after. This check does not execute the normal author, native code or a provider.

The actual original normal author produced 225099 bytes of cold_master_archive.hepta, SHA256 d59df14dce3646585381070855a34ae72dccad0f81f7a99713288946ec149226, with 46 functions, 880 blocks and 3605 operations. It is retained as an original observation. No source contract is manually reconstructed. The original artifact 15916240702 is 6593440 bytes with published SHA256 4c04ecb19883db967c5201a95b6c2d50dffed1272a9bef3efe759d385faa6e8b; its complete download/readback is pending at this checkpoint.

The new workflow keeps the original 20-minute limit, 120+3 normal-author owner, 53 preseed calls, 1910/1909 source cardinalities, 60 phases, 479882 nodes, two phase workers, one archive worker and cold 180+3 seconds. The original failed run is not rerun. Native cold, delivery, parent admission and complete economic qualification remain unresolved.
