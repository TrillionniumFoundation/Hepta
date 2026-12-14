# Original source assembly transport failure

The original normal source-preparation job 1a2732c7f38-10ced-16c11 reached its fixed 240-second preparation timeout while fetching the three public commit identities. The authoritative terminal is timed_out/124 with complete durable empty stdout/stderr; the observed checkpoint files are 00 through 03. The generator and qualification stages were not reached, and no source branch moved. This is a source-transport failure, not a compiler/proof test result. Its original request was not replayed. The earlier separate key native-b07-exact-main-merge-prepare-v1-38b4-20261214 remains UNKNOWN and is not resolved by this record.

A subsequent independent preparation may assemble fixed public blobs with complete Git object checks and require the reconstructed main tree to equal fe56f64dd1d523972b01d9b50fc0983384d296e7 before applying the already reviewed B07 patch. Such preparation does not transfer b140's 55-control qualification.
