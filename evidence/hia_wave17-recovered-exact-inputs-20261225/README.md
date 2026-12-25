# Post-interruption exact source and build-input recovery

This evidence-only continuation follows the cloud-computer rollback
recorded in #2038. The unuploaded original complete raw archive and
interrupted performance records were not recovered or reconstructed.

- Exact source #2030 commit efc1b3748dae1f199dae75bde4f9e75aa12de377,
  tree 735f113561967e118d7a9e8814a820f70c38bee0: clean tracked checkout,
  all 5,441 source support digests and exact support document verified.
  The 31 current-main redacted paths are exact current main Git
  mode/blob identities; no old unredacted contents were needed.
- Exact #2019 published original cold report decompressed to the
  original 773,993 bytes and SHA-256 17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f.
  Its exact historical source (5,418 members from the original report)
  was checked out and independently rehashed.
- An earlier physically retained original B3 image has precisely the
  same SHA-256 b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
  as all historical fixed-point generations (628,108 bytes). The image
  bytes are retained here directly, losslessly compressed. They were
  not reconstructed from a digest or asserted to be the lost #2017
  original file. The unchanged historical `admit_cold_build` actually
  admitted these exact content-bound inputs. The unchanged gate on
  #2030 actually refused the same report for different source identity.
- The exact previously built CPython 3.14.4 executable and linked
  SQLite 3.46.1 system library were physically retained; the official
  [SQLite 3.46.1 release](https://www.sqlite.org/releaselog/3_46_1.html)
  and [amalgamation](https://www.sqlite.org/2024/sqlite-amalgamation-3460100.zip)
  matched the earlier recorded source/header hashes. A new extension
  was compiled and verified using the preserved CPython binary,
  exact linked library and actual `-I -S -B`, empty PATH.
  Actual basic SQLite operations and integrity check passed.
  Its SHA differs from the lost original extension; its new binary
  bytes are preserved here. This is not a replay of original complete
  CLI qualification.

The recovered inputs permit additional explicit historical
development builds. They do not grant present cold admission,
full CLI delivery, performance adoption, default selection,
whole HIA-only migration, branch merge, or deletion.
