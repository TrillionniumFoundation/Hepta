# Native Worker retained-release aliases: component evidence

This evidence branch is based on product source `49e5c68421f88f716800bd7b593c58ceddc0678b` (PR [#1122](https://github.com/TrillionniumFoundation/Hepta/pull/1122)), tree `a632d4d63d7ad59e396abcc9d88144058f2ad49f`, sole parent `91bb753d88420e29250000c80e75b2e45da6d7c4`.

It contains complete text results and original refusal receipts. It is not a product candidate and does not qualify a complete installed Worker, business MCP loop or Agent.

## Executed controls

The final native component qualifier ran once in its v5 form under the original 180 + 3 second outer gate. It performed **4,777 actual native calls**, all successful under the expected positive/refusal oracles, in 18.072792216997186 seconds:

- 75 complete DAG calls compare every output and workspace byte with the independent VM.
- 1,736 mutations flip each bit of every byte in all four permitted fixed publication payloads. Every one is refused.
- 1,483 header inputs run against both original and transformed native functions, for 2,966 calls. These cover each bit of all 184 distinct field bytes, the valid input and ten boundary lengths.

The real filesystem phase fixtures use complete sealed source descriptors and the original native publisher. All four fixed publications produce the selected complete source bytes and exact mode. All four EEXIST cases preserve the preexisting file's bytes, inode, mode and link count, even when the refused new content differs. Registry readback distinguishes the original retained source from the reserved logical publication name.

The actual B3 compiler is 641,344 bytes with SHA-256 `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`. The original 10 CPU seconds, 256 MiB address space, 8 MiB stack and 1 MiB compiler output/workspace limits remain unchanged. The resulting complete DAG image is 657,498 bytes, SHA-256 `b870ba60c6b67bf57ad9de070926647612f08d419fd0c92b0328c26fe831cf99`.

The complete report is `RESULT.json`, 67,310 bytes, SHA-256 `bcd7dcf3890c27ca077ee3408e6b6a5f4e4d88d9aa93bd79b67966f7b8d98bfa`.

Separately, the original 24 source controls plus 11 new source/VM controls passed as a complete **35/35** group in 58.544 seconds under 120 + 3 seconds:

```sh
timeout --signal=TERM --kill-after=3s 120s \
  python -B -m unittest -q \
  tests.test_hia_worker_release_alias \
  tests.test_hia_worker_install_owner_generation \
  tests.test_hia_release_owner_constants \
  tests.test_hia_job_control_v1_release
```

The native reproducer is the committed `tools/qualify_hia_worker_release_alias.py`:

```sh
timeout --signal=TERM --kill-after=3s 180s \
  python -I -B tools/qualify_hia_worker_release_alias.py \
  --compiler ORIGINAL_B3_FLAT --output NEW_OUTPUT_DIRECTORY
```

The caller must provide the exact original compiler bytes. The qualifier checks all original bounds and source identities. Its fixed-address read transformation is scoped to the original complete 4 MiB stage ABI; it makes no claim for a smaller workspace.

## Failures remain failures

The original #1111 same-package Worker installation naturally returned 74 after 1,238.290832747 seconds under 3,600 seconds. Native owner 65 followed successful production of six Worker capsules and all nineteen controller roles. The partial products matched the same package. No final default service/profile or complete installation was present. The original 1,115-byte failed installation result has SHA-256 `b5813f4d0a97c353952745e520d35e69279e5c05572781ec77cfef0e152fdf32`; the original complete trace and private installation directory are retained separately.

`REJECTED-DAG-COMPILE.json` is the unchanged 1,484-byte first native compiler receipt. That initial straightforward source exceeded the original 1,536-block limit and returned `0xffffffff`. The limit was not increased. The final DAG uses 1,524 blocks and 82 functions, with strict whole-source and whole-function inverse controls.

`REJECTED-HEADER-FIXTURE.json` is the unchanged 1,445-byte receipt for an observer fixture that mistakenly exposed a u64 public return type. The compiler refused it before the corrected original u32 ABI was used. This fixture setup failure is separate from the first oversized production DAG.

Earlier setup failures (an incomplete stdin source payload, missing local import path and first inverse-test observer lookup) also remain in the work record. The final controls do not relabel those attempts. No UNKNOWN request is replayed with a new key.

## Remaining scope

The native source contract is subsequently generated through the ordinary author chain in [#1124](https://github.com/TrillionniumFoundation/Hepta/pull/1124). Both normal prepare passes are recorded there; the second reports no source or development-artifact changes.

Normal final delivery, complete cold/release/rebuild, a successful complete Worker installation, the exact final Runtime pair, all eleven business MCP tools, adoption/rollback/restart and fresh Agent loaded-byte verification remain separate acceptance gates. Component and phase-fixture success does not replace them.
