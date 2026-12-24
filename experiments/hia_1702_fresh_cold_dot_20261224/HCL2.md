# Same-source #1702 finite native HCL2 post-cold observation

Fresh exact #1702 cold passed in 166.800 seconds (#1720). The existing
original matching-cold finite HCL2 qualifier was then run against its own B3
and full 3725-member matching source manifest. First child attempt used an
archived CPython 3.14.4 build missing `_sqlite3`, refused at import before any
native work and exited under its owner; the failure remains in the receipt.
The unchanged original entry was subsequently executed with CPython 3.12.16,
SQLite 3.55.0, with the original 180-second + 3 second cleanup envelope.
Actual result `NATIVE_FINITE_HCL2_POST_COLD_PASS`, 24 native calls including
14 refusals. Owner return 0, ECHILD cleanup. Independent readback binds the
actual new linker and producer images, object bytes, equal L0/L1 payloads,
source manifest, actual candidate and cold report hashes. No native
compiler/codegen limits changed, no host codegen, and authority DENY_ALL.

This qualifies only the original finite two-source HCL2 replay under the
matching admitted #1702 cold, not the original standalone builder trace
suite, whole CLI, installed service, broad self-host or production delivery.
