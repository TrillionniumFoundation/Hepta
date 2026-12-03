# D5 original verified-kernel source gate: complete 565-case execution

## Result and scope

The unchanged original `.github/workflows/hia-verified-kernels.yml` final gate ran all **45 selectors / 565 unique tests** on the named `ai395` host. The original `tools/run_hia_unittest_gate.py` process returned **0**, with **565 passed, 0 failures, 0 errors, 0 skips, 0 expected failures, and 0 unexpected successes**. Its native coverage summaries were retained.

This evidence binds exact Hepta D5 commit `8387e6c709e3094d3677855e6e177f07d7a76fcd`, tree `9835a8d98bebc2b166858fe907826ac37e5d1d1c`. The source tree was physically read back and remained clean. No D5 source, native budget, abort assertion, or test case was modified.

The test process's own unittest duration was **247.290 seconds**. All seven execution steps, from exact source identity through the complete original final gate, finished in **447.19361652387306 seconds**, within the original workflow's 600-second execution envelope. Environment provisioning, source materialization, later independent readback, and evidence publication have separately recorded costs. **This is not a claim that the entire hosted CI job, including checkout/setup/dependency installation/upload, was reproduced inside ten minutes.**

The added outer observer incorrectly required `OK` to be the final output line. The original test gate legitimately printed four coverage summaries after `OK`. Consequently the original durable H job **`1a23a744f96-e37d-2b1c` remains failed / exit 1**, with complete durable output. Its original `REPORT.json` remains HOLD. Neither has been rewritten or reported as a successful outer job.

A subsequent read-only observer independently verified the original complete logs, exact ordered 565 IDs, original return code, source/contract/toolchain custody, and all physical native cold files. Its H job **`1a23a883204-e37d-2cb5` succeeded / exit 0**, with complete durable output. No test was rerun for that closure.

This is a **source regression qualification**, not an installed-image or complete common-campaign qualification. Canonical D's later independent Worker installation failure remains HOLD.

## Exact workflow and toolchain

| Input | Actual identity |
| --- | --- |
| Original workflow | SHA256 `2b51b55c9bea6b248ea6d64c4863daaa293cc4ba25e62f4ea2a754ee049b7262`; line 11 specifies `timeout-minutes: 10` |
| Source files physically checked | 8569 Git-tracked files; inventory SHA256 `3a9c2b17d377a87e60d636b0d7ed84c87081455fe3cdd9a60c1390553f783295` |
| Native source authority | All 1882 original paths; no added, removed, or filtered native source |
| Fresh qualification | Original 60 phases / 479882 nodes / all original checks |
| B1, B2, B3 | Each 641344 bytes; SHA256 `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9` |
| Python | Exact official actions/python-versions 3.12.14 Ubuntu 24.04 x64 asset used by original D5 CI |
| Python asset | `python-3.12.14-linux-24.04-x64.tar.gz`, release `3.12.14-31661455385`, asset 512394035, 95088884 bytes |
| Python asset SHA256 | `5a03168292516f6dd6dcf630f4bf5369b108abd7c699a7e1db37f1e622257fff` |
| Python executable SHA256 | `bef88f140b625959f8af25c7b75cce2cd5d4b29cc2f2b079befd7f68eda4dba0` |
| libpython SHA256 | `1fa3c52ba5aa8f6b2852836a4bf6cbb23161f7cf379f6f19248d87124b28b38a` |
| fcntl extension SHA256 | `5697d04186dd2436a30904eea25b51c98507840acc0c2a1a49d1f37c909f2e49` |
| Solver | Exact z3-solver 4.15.4.0 wheel, SHA256 `7e103a6f203f505b8b8b8e5c931cc407c95b61556512d4921c1ddc0b3f41b08e` |

The official interpreter configuration includes `--enable-optimizations`, PGO use/correction flags, a shared libpython, and `Py_DEBUG=0`; it has no LTO flag. Its private location requires an explicit task `LD_LIBRARY_PATH`. The original selected tests inherit that path and all passed. A separate empty-environment interpreter launch returned 127 because the official artifact's original libpython path was absent. That diagnostic is retained; general interpreter relocatability is not claimed.

Real memfd controls used the actual Linux headers and kernel: F_ADD_SEALS/F_GET_SEALS, all four seals (15), and EPERM for write, shrink, grow, and writable mmap. No constant was monkeypatched into `fcntl`.

## Original execution sequence and native ownership

| Original execution step | Elapsed seconds | Outcome |
| --- | ---: | --- |
| Exact source head/tree/clean identity | 0.027364541 | PASS |
| Original selfhost contract check | 1.171279412 | PASS |
| Nine original cold/custody selector groups | 17.562801094 | PASS |
| This attempt's complete fresh native cold replay | 177.401640802 | PASS |
| Source-bound decoder and CNF construction | 2.992923492 | PASS |
| Frozen discovery of all 565 unique test IDs | 0.346374885 | PASS |
| Original full 45-selector command | 247.661628101 | PASS, process exit 0 |

The outer native cold command includes construction and observation. It must not be confused with the inner 180-second work owners:

| Actual raw HIACOR01 owner | Work seconds | Cleanup seconds | Original limits |
| --- | ---: | ---: | --- |
| Toolchain | 32.054685521 | 0.021340436 | 180 + 3 seconds |
| Cold qualification | 101.439773128 | 0.018563346 | 180 + 3 seconds |

Both raw receipts had success status and exit 0, no timeout/cancel/overflow, reaped leaders, ECHILD, empty final scans, and zero remaining processes. Their exact header extent and deadline arithmetic were checked against the original writer. The complete native directory contains **60 qualification archives, 60 matching qualification journals, and seven separate original toolchain-stage journals**.

The independent closure used the production `read_cold_build_inputs` and `capture_custody` interfaces, bound source head to the generation index, read B1/B2/B3, captured workflow and test author inputs, rechecked `inputs.unchanged()`, and hashed every one of the **2155 native cold files / 1654266598 bytes**.

## Headless environment correction, with real unchanged aborts

The H/systemd tasks inherited a desktop `DBUS_SESSION_BUS_ADDRESS`. The host's existing kernel `core_pattern` invokes Apport; even the original test's `RLIMIT_CORE=(0,0)` still reached that piped handler. An actual Apport invocation with `-s6 -c0` was observed.

The unchanged handler reads the crashed process's DBus environment and checks whether a GNOME session is closing. Its subprocess polling path sleeps for one second. This was not native arithmetic work and was not a solver timeout.

A four-run ABBA control extracted the **original** abort script directly from the frozen test AST and used the same actual native image, MAX_I64 + 1 arguments, original ten-second timeout, and original RLIMIT_CORE. All four executions terminated with **SIGABRT / -6**, with no output. A valid call to the same image still returned 10.

| Task environment | Two actual wall times | Median |
| --- | --- | ---: |
| Inherited desktop DBus presence | 1.083391265, 1.076039661 s | 1.079715463 s |
| Only DBus variable removed from this task | 0.082805590, 0.078592350 s | 0.080698970 s |

Child CPU remained approximately 11–13 ms in both arms. The original global core pattern and pipe limit were byte-identical before and after. Only presence booleans are recorded, not the original bus address. The v4 source gate used the same headless task environment as GitHub's original runner. No sysctl, Apport file, abort test, trap behavior, or native budget was changed.

## Earlier attempts and observer failures remain visible

| Attempt | Actual outcome and preserved reason |
| --- | --- |
| Gate v1 | Observer selector regex accidentally included `tests.log`; failed before product testing |
| Gate v2 | Its own fresh cold passed; decoder/CNF failed because the uv standalone Python build lacked `fcntl.F_ADD_SEALS` |
| Stock CPython header build | Official CPython v3.12.14 source built with native headers; real seal controls passed; no PGO/LTO |
| Gate v3 | Original outer 600-second timeout, exit 124; 209 tests complete and next test pending; never combined with another run |
| Separate original timing diagnostic | Original full command timed out at its own 600-second observation window; raw timing logs retained |
| Gate v4 | All seven original commands returned 0; added outer `OK$` regex then produced the unchanged failed/1 job |
| Independent readback v1 | Observer-only JavaScript round-trip lost precision in a large Unix-nanosecond integer; physical original JSON was unchanged |
| Independent readback v2 | Observer counted seven toolchain journals in the sixty-phase journal assertion |
| Independent readback v3 | PASS after exact raw JSON custody and explicit 60-phase / seven-stage domains; no product or test rerun |

The raw original v4 report contains `started_unix_ns=1796277031553278289`. It is preserved as original bytes; it must not be reconstructed through a JavaScript Number.

Environment costs are separate: initial source/uv preparation **73.353025972 s**; stock native-header CPython preparation **68.140130580 s**; exact official CI Python preparation **33.627744447 s**. The original partial Mac download timeout is retained. Upstream compiler/interpreter build cost and unmeasured operator/model costs are not reported as zero. The independent successful readback took **5.28428593184799 s**. Evidence packaging/readback and publication are separately reported in the publication records.

## Complete evidence archive

The archive contains all original v4 files, complete native cold output, decoder/CNF products, full original final-test log, exact plans and all 565 ordered IDs, original false HOLD report, every independent readback attempt, environment/ABBA controls, and earlier diagnostic logs/receipts.

- Uncompressed selected files: **1681347814 bytes / 2390 files**.
- Archive: **2391 regular members**, including its manifest.
- XZ archive: **135398156 bytes**.
- Archive SHA256: `71d096ce27300b19f61a1b3a9d5e3e7bbaf93a4e017a66f8a3140edd4a8262e5`.
- Manifest SHA256: `25d4004d7b1e1cead960ad9ebffd8846cad1305906a4ac5d728a228dc38cf834`.
- Independent closure: **178446 bytes**, SHA256 `98c74f1e22720e8ad32b227e51db4bbe3e16a0c8739450e542fdea732daa26dc`.

All members were compared with their original physical SHA256/size on ai395, then independently read back on Mac. The archive is split into ordered 4 MiB Git blobs to keep individual publication requests bounded. `PUBLICATION.json` binds every part and its Git object. Concatenate the ordered parts, verify the complete SHA256, and read the tar.xz archive.

The complete older v2/v3 bulk cold directories remain at their original host paths and are not duplicated into this archive; their original reports, generation indices, ownership receipts, failed logs, and diagnostics are included. The official 95 MB public Python asset is identified by its exact release/asset/hash and is not embedded again.

The immutable original host root is:

`/home/qq/HeptaRuntimeTasks/hia-D5-original-verified-kernels-20261203-2c4ada-v1`

The source D5 parent, canonical D installation failure, and all earlier attempt outcomes remain unchanged. A changed source candidate must obtain its own fresh native cold and complete original regression run.
