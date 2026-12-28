# Offline verification of the native Pair8 qualification

Select the `--worker-native-refinement` scenario with Hepta `f28961aebb93b4eedc4ccf6534a79ef09e1e5b6e` and Runtime `3abcfa5cc5fa2519de7d01f6fb979728974036d7`. Keep the original private qualification directory. Supply both digests independently from the original run and binary owner. Use Python 3.11+ and Z3 4.15.4.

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

## Ordinary Worker scalar v9 receipts

For Hepta `eb7e69615c0e1ff69a407d1ca4516ad9808f4aef` with Runtime `84e5f406d3964db462e77e196cac1881da836126`, use the explicit v9 flag in both commands.

```sh
python -IB check_operator.py "$OUT" --worker-scalar-v9 \
  --report-sha256 "$REPORT_SHA" --runtime-sha256 "$BINARY_SHA"

python -IB test_check_operator.py --retained "$OUT" --worker-scalar-v9 \
  --report-sha256 "$REPORT_SHA" --runtime-sha256 "$BINARY_SHA"
```

The first fixture now has 32 original owners. The reader checks all earlier native evidence, the ordinary v1 refusal, and nine additional original files under `worker-scalar-v9/`. These cover the issued profile, Worker v3 receipt, proof, assumptions and five queries. Every query must match the independently checked client file. The MCP restart reuses original operations. It does not demonstrate fresh Worker execution. All checks remain static.

## Retained scalar v9 runs

Both private same-user loopback trials passed 20 driver checks with zero cleanup errors. The offline verifier read the complete inventory in each trial. All four retained-directory tests passed separately for each run. The 81 additional scalar controls run only with the original private inputs. The summaries below contain no handles and cannot replace the originals.

| Trial | Elapsed seconds | Files checked | Original report SHA-256 |
| --- | ---: | ---: | --- |
| [1](ssh-scalar-1.json) | 173.447 | 2021 | `5e8fa56cf3a4287649bd2cf3ad927c483de4bb0b8ca8bbc1d3866ca7e3d9bb25` |
| [2](ssh-scalar-2.json) | 277.260 | 2021 | `19b1419314756dadfcc2e94f359c57dbbe26d7324099dfc4be7d9ba44ad09bcd` |

The Rust binary SHA-256 was `d3d4671813eb6bc9da45d1077089f1d80b931b1243984551d36781fc32eab325` in both runs. The ordinary 267-byte machine text still gets `unsupported` under the default v1 profile. Only the explicit single-function scalar v9 service profile gives `proved` for the exact ordinary lowering. In each run all five solver queries agreed with the independent client. The separate eight-byte Pair8 artifact keeps its own build, proof and assumptions. Neither result binds a production loader or permits execution or adoption of the specialized build.

## Frozen ordinary baseline

For Hepta `ad61c55263e033cf19234b91b07d6ec60f0ba11a` with Runtime `7daf7537daf43a665a7b8adf385149bbddc22c8c`, supply the new private output and the independently recorded report and binary digests.

```sh
python -IB check_operator.py "$OUT" --worker-frozen-baseline \
  --report-sha256 "$REPORT_SHA" --runtime-sha256 "$BINARY_SHA"

python -IB test_check_operator.py --retained "$OUT" --worker-frozen-baseline \
  --report-sha256 "$REPORT_SHA" --runtime-sha256 "$BINARY_SHA"
```

The first fixture requires all 52 original owners and their replays. The second requires six upload and read owners and two package reviews. The reader verifies the previous v1 proof, then reconstructs the seven extra ordinary request bindings and their journal digest, both Core snapshots, the ordinary baseline build and all three new verification receipt hashes. It compares and re-solves the exact five baseline queries, binds the original specialist state and checks two identical v2 results and three independent wrong-pin refusals. The public summary retains one manifest digest for the local Pair8 machine queries. Its file inventory digest covers all files read.

This is a static eligibility check. The ordinary originals here are the recorded process inputs, replies, artifacts and checked CLI results. The private ordinary Worker store is consumed by the live qualifier. Only the separate retained specialist database is reopened offline. The previous v1 result retains its original outstanding obligations. The v2 decision closes baseline equivalence for this exact pair only. It records no evaluation and grants no execution or deployment authority.

## Two independent frozen-baseline trials

| Trial | Seconds | Checks reached | Cleanup errors | Result |
| --- | ---: | ---: | ---: | --- |
| [First](hold/HOLD.md) | 519.974 | 6 | 0 | HOLD |
| [Fresh directory](ssh-frozen-2.json) | 577.334 | 23 | 0 | PASS |

[The first private inventory check](hold/original-check.json) confirms a successful terminal and the same original response after an uncertain launch. One of 52 original owners lacked its launch acknowledgement. The successful terminal cannot reconstruct the acknowledgement. This trial remains in the denominator.

The second report SHA-256 is `97016bc087793c843c0a1f356d023af67c25cdb9f5d4c1248294d374c15ef6ad`. Its Rust executable SHA-256 is `d3d4671813eb6bc9da45d1077089f1d80b931b1243984551d36781fc32eab325`. The separate reader verified 2,902 files and all five tests including the retained originals passed. This is a same-user private SSH loopback exercise. It covers the ordinary frozen baseline and the specialist's static release preflight.

[Mapping controls](native/FROZEN.md) then ran twice against these originals. Both runs yielded the same [mapping result](native/frozen-map.json), with 133,322 calls per run and two full executable pages checked before and after. [Fresh Worker reviews](native/FROZEN_OWNER.md) enclosed the local observation twice in separate processes. See [first result](native/frozen-owner-1.json) and [second result](native/frozen-owner-2.json). Both observed a successful child exit and reaping. The Worker reviewed uploads while a separate test process made the calls. The production obligations for loaded bytes, adoption and future calls remain open.
