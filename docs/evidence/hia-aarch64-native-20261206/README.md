# AArch64 native compiler development and original Linux workflow evidence

This snapshot binds the independent source commit `ae414461b40e5b8165e9a81d99dc0f2bfe3a7d02` (tree `ce90ac00f9b8440cb0ca1772bae4236fa2170327`), whose sole parent is public D2 `e108c77b530e675364b7f11319d86b83ade7bfec`. It does not change the frozen D2/Runtime R3 release tuple.

## Actual results and their scope

The new x86-hosted native HIA compiler emits AArch64 objects by executing the HIA frontend, semantic checker and machine encoder. Its v6 native interface completed 11 controls, and its native-produced AArch64 objects completed the original 11-control matrix under an explicit emulator observer: 1,964 calls including 317 expected traps. The typed readonly-call boundary campaign completed 18 controls using the same frozen inputs. The complete archive includes earlier capacity, typing, counter-fixture and formatter failures, as well as the original launch-unknown record. A missing remote record was never treated as proof that the unknown request had not executed.

The separate **original, unchanged** `hia-aarch64-direct-linux.yml` workflow ran on this same public source. Native job `146009398522` in run `47626609989` completed successfully on `ubuntu-24.04-arm`. Its original hosted direct emitter produced 34 Core objects; the native finite callers observed 354 successful calls, 25 expected trap exits and two negative controls. The wrong-result control exited 11 with value 113 instead of 112. The unreleased-owner control preserved all correct values and exited 38 with counters `[4, 0, 4, 1]`. All 140 command records, stdout/stderr hashes, original budgets and ECHILD terminal observations are retained. The independent reader rechecks these records and all available object/executable bytes.

The runner reported Linux/AArch64, ELF machine 183, an ARM64 GitHub-hosted environment and Azure kernel `7.0.0-1020-azure`. This is native Linux execution, with **no physical-board attestation**. The original source capture contains 4,018 declared source files / 54,570,026 bytes, identical before and after. That declared source inventory is not represented as an inventory of every repository file. The separate development job in the same Actions run was not yet terminal at this snapshot.

The original workflow exercises the hosted direct emitter. It does not qualify the new HIA-native compiler's objects on hardware, an AArch64-hosted compiler, installed MCP, Android installation or disconnection recovery. Those remain separate successor gates.

## Preserved failure and unexecuted successor

The first new HIA-native finite producer owner failed after 600.027716926 seconds while capturing its original complete 8,969-file source inventory. It completed **zero** compiler commands. Its raw report and exact owner are under `native-finite-v1/`. The failure is retained and is not replaced by the original hosted-emitter workflow result.

The proposed v2 owner retains the original 600-second success deadline and complete source inventory. It adds progress reporting and 16 reader controls for exact native argv/source/output relationships. Only an already-failed terminal diagnostic may use the original three-second cleanup interval; success still calls the original deadline-aware `pin`. The full owner has independent static review, but it has **not executed** in this evidence snapshot. The embedded bootstrap builder is frozen source data only; this owner does not run it.

Two first drafts of the additional offline artifact reader had display-contract mistakes: a signed expected scalar was not normalized to the original uint64 wire, and a trap row was treated as if it had an expected return value. Their failures are retained under `original-native-linux/`. The final reader follows the unchanged original wire rules. No original artifact, scenario, timeout or expected result was edited.

## Complete archives

`EVIDENCE.json` binds all files and archive parts. Concatenating each archive's parts in the listed order must reproduce its exact whole-file SHA256. The development archive is 7,091,164 bytes, SHA256 `04d04b487deeaa59be99246709c0f5279a8352dad1f4fb2c537fc0f31cdf0615`. It contains 1,323 original payload members (316,601,944 bytes) plus the 272,485-byte original member manifest: **1,324 tar members total**. Every payload byte pin was checked after transfer. No declared member was skipped.

The original Actions ZIP is 1,242,225 bytes, SHA256 `05cf98534dee0ab039e58ade3949d030a9ff006c49ec965ae1ad788c6c455f16`. It contains the complete native workflow tarball, including all 34 object/executable sets and their inputs, the 140 original command records, source inventories and the original report. The raw 522,720-byte report and the independent reader/report are also directly readable in this directory.

Reconstruct the archives with the included utility into a new directory, then run the reader there:

```sh
python reconstruct_evidence.py /absolute/new/output-directory
python /absolute/new/output-directory/original-native-linux/independent_readback.py
```

The utility only verifies and extracts retained evidence; it does not execute HIA objects or rerun any qualification. Pass `--development` to also extract the large complete development archive. Raw tool executable hashes in the original report remain runner observations; the offline reader does not claim to possess or rehash the runner's compiler/Python binaries.
