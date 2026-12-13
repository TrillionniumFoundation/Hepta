# Offline SQLite-to-native Store migration: retained business consumers

The new qualifier at Hepta `ffe9860ad88bd2b254be2a0d182667f20d084db4`
completed one fresh, isolated full entry against the retained native c703
supplier. Original job `1a2706bef95-10ced-14520` returned success/0.
The original v1 and v2 attempts remain HOLD with their exact failures.

The nine completed checks retain all ten nonempty logical tables: 122 rows,
including 61 artifacts. Consumers preserve completed request replay, unfinished
request and budget owners, an already-issued artifact cursor, deleted sequence
high-water state, held leases across rollback, future baseline acquisition,
released-lease refusal and restart observations. Three actual native lease calls
returned their expected result. A repeated migration into the already-published
target refused without changing that target or the original SQLite source.

The migration coordinator and persistent Store are actual HIA native executables.
The fixture builder and Agent service policy are hosted. No production worker
was activated, old release retired, uncertain request replayed or unfinished
budget owner cleared. This is a bounded offline migration consumer gate, not
whole-Worker qualification, independent SMT proof, global safety or a profitable
optimization claim.

## Supplier custody

The original copied installation directory was later observed absent; its
cause was not established. Its retained archive recovered 672 file bytes and
modes but contained no installed directory entries. The restored shared
directory therefore did not recover the old physical directory metadata.
The v2 consumer correctly refused its 0700 release directory.

The passing v3 used a separate ordinary copy, without hard links, and sealed its
selected private release directory to the unchanged API's 0500 requirement.
Complete file and physical directory inventories are retained. The shared
restored supplier used by the separate protocol campaign was not modified.
Neither the native installer nor the previous 39-job Worker campaign was replayed.

## Recovering the original evidence

`ARCHIVE.json` binds 30 base64 pieces to the original 1,458,284-byte XZ archive.
All 375 selected original files, totalling 160,288,860 bytes, were losslessly
compressed and read back with exact size, mode and SHA256 equality before
publication. The bundle includes all three attempt directories except the
separately inventoried supplier installation binaries. It preserves raw native
audit streams, SQLite/native states, actual artifact bytes, complete reports,
source/supply before-and-after inventories, qualifier source and failures.
The unchanged c703 source checkout is identified by Git and full inventories;
this is an evidence archive, not a redistributable installation package.

Run `python -B verify_originals.py` in this directory to verify every piece,
the full archive and every original member without executing business code.
`SUMMARY.final.json` corrects only an earlier observer projection that read the
native-run fields one level too high. That earlier projection and all original
execution records remain inside the archive.
