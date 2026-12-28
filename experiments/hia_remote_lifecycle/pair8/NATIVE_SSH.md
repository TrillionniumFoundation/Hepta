# Offline verification of the native Pair8 qualification

This reader checks only the `--worker-native-refinement` scenario with Hepta `f28961aebb93b4eedc4ccf6534a79ef09e1e5b6e` and Runtime `3abcfa5cc5fa2519de7d01f6fb979728974036d7`. Keep the original private qualification directory. Supply both digests independently from the original run and binary owner. Use Python 3.11+ and Z3 4.15.4.

```sh
python -IB check_operator.py "$OUT" --worker-native-refinement \
  --report-sha256 "$REPORT_SHA" --runtime-sha256 "$BINARY_SHA"

python -IB test_check_operator.py --retained "$OUT" --worker-native-refinement \
  --report-sha256 "$REPORT_SHA" --runtime-sha256 "$BINARY_SHA"
```

The first command requires 22 ordinary Worker owners, six package calls and the two distinct review processes. It checks both pairs of stdio sessions, original SSH terminals, exact replays, journals and private fixture cleanup. The ordinary Worker must report proved encoding equality and unsupported v1 refinement for the v9 candidate. The separate client proof covers that same ordinary object and ELF with v3. The reader solves the five pinned ordinary queries in addition to the six original Pair8 queries.

The second backend is the explicitly selected local Pair8 operator. Its receipt must identify the original Worker evidence, package bytes, linker and encoder. The reader checks a private read-only copy of the checkpointed build journal, reconstructs all eleven requests, checks eleven matching charge records and rereads 32 artifact records. It also requires an unused native budget, no execution owner and empty slot, version and lease tables. Both Core inputs, both ELF files, five proof queries, receipts and assumptions must agree with the selected subjects and CLI outcomes. The mutation command exercises changed inputs in memory and leaves the originals untouched.

A matching receipt identifies this run. No check in this scenario binds loaded executable mappings or grants execution, adoption or deployment authority. Keep raw evidence private. A `HOLD` result omits paths, usernames, job IDs and credentials. Historical scenarios keep their original flags and pins.

## Retained runs

Both private same-user loopback trials met all 18 checks with zero cleanup errors. Each retained run passed the four offline tests including the mutation suite. The inert commands without a retained directory skip that suite. The private process records and SQLite originals remain necessary to repeat the checks.

| Trial | Elapsed seconds | Files checked | Original report SHA-256 |
| --- | ---: | ---: | --- |
| [1](ssh-native-1.json) | 432.829 | 1574 | `ef306a61a9ad052d3a8b9b7643ca3ed39a1135c49afeb6db1d7c1302cfdbf65f` |
| [2](ssh-native-2.json) | 228.273 | 1580 | `8d1d0477401155dbb4b2c4a2d3326a8bc8569ae90174fd98c6cbc98c1703f5a3` |

Both trials used Runtime binary `d3d4671813eb6bc9da45d1077089f1d80b931b1243984551d36781fc32eab325`. Both observed the same 267-byte ordinary machine text and the same final ELF digest `650d6307d1ff84e90496bf6b3e3ca10994039c0fe9cc0d410bedd9d37aa2f368`. The 8-byte Pair8 entry remains a different build. The [mapping study](native/README.md) is a separate local process experiment with a distinct set of receipts. It does not discharge the SSH trial's obligations.
