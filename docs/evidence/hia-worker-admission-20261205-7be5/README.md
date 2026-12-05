# Native worker admission component evidence

This evidence branch preserves the exact source candidate 9fe7931cd5a614d5b30eb225dcc972ce2a131a2d (tree 5ab0afd4bdb33584e0aefc6dd0e799984b84f68f), whose sole parent is bdf1e4e357fc051f9514582e2d67420f3a8ef19d.

The original seven native roots completed all sixteen construction calls. All 31 original Python worker controls passed without skips. The unchanged Rust ignored worker matrix and both terminal-selection controls ran against the actual compiled binaries in both feature modes. Old terminal images triggered the expected assertion failures; the new terminal image passed. The original A worker image was preserved together with its actual admission-frame rejection; the fixed worker passed.

The 197 raw files include all construction inputs, outputs, products, source snapshots, native test invocation records and original failures. The full archive has 20,458,900 raw file bytes. It is split only for transport. archive-index.json binds all six parts; inventory.json binds every raw file. verify.py checks all hashes, the exact raw path set and file modes without executing an image.

This is component evidence. The native test source tree is 0181f3973472bf56b29a774b97fd2cf6edd5ef94 and is explicitly recorded as a candidate. The large Rust debug binaries remain on the execution host and are identified in the records; they are not in this archive. No installed common A/F/D/R or whole-cold qualification is claimed.

The original first A component's local sixteen-call raw files were lost when its executor was replaced. Its actual executable and subsequent Rust failure were transferred before that loss and are retained here. The new candidate's complete sixteen-call raw files are retained. The first native report had a metadata-only deadline label error; the corrected record retains that report and states the actual unchanged limits: terminal 3 seconds, worker prepare 5 seconds.
