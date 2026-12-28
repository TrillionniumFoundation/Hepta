# HIA runtime manifests for three composite groups

The existing builders for functions, constructor and outer lowering accept an
explicit pair of options. Pass `--source-builder-manifest` and
`--source-builder-manifest-sha256` together with the original compiler and cold
report. The reviewed v3 builder and both native helpers are mandatory for this
route. Existing calls retain the historical behavior.

The source gate still admits the complete dependency set before any output
directory is created. HIA compiles every candidate and produces its individual
runtime manifest. It hashes each required dependency and emits the exact nested
runtime JSON from raw digest records. Independent host verification checks the
component identity, schema, compiler, image digest, bounded canonical encoding
and source bindings. It also rechecks the raw command outputs during publication.
The group manifest is the last published path. A failed publication withdraws
only the links created by that build.

| Group | Kernels | Dependency hashes | Sealed HIA children |
| --- | ---: | ---: | ---: |
| Functions | 5 | 2 | 51 |
| Constructor | 2 | 1 | 23 |
| Outer | 2 | 7 | 29 |

The historical group manifest SHA-256 values in `audit.py` come from the three
unmodified builders on product tree `05bf32686376318b4ee8ccfccace02d2f50298a8`.
The ten files listed in `products.sha256` yield product tree
`c27fdaab05b9e50a818b93e674a3f990334a6097` before experiments.

The same-tree comparison covers the default build and explicit native builds
through the CLI and Python API. The observer verifies every subprocess image,
the complete sealing flags, input and output bytes, 20-second deadlines and
empty PATH. It refuses host compilation and direct Python rendering of either
candidate or group manifests. Both explicit routes reproduce all nine images,
nine per-kernel runtime manifests and three nested group manifests byte for byte.
Standalone command tests vary each of the ten dependency digest positions.

## Cold evidence

The first two runs used disk-backed output and returned -9 after 188.908 and
185.313 seconds, passing six of eleven checks. The first ran with the normal
scheduler. The second ran on logical CPUs 28 and 24 from separate physical
cores. During the second trial the kernel's I/O pressure report showed more
than 50% full stalls over ten seconds. Both failed reports were retained.
Writing the fresh evidence on a private user tmpfs directory on the same host,
with logical CPUs 26 and 25, completed all eleven gates in 72.366 seconds.
All trials used the same source identity and the unchanged 180-second
qualification deadline. The results do not isolate the contribution of either
storage or CPU placement. The measured digest and timing projections are in
`attempts.json`. Reproduction requests one new full qualification.

## Acceptance

The 126 distinct tests comprise 80 regression and source tests, all 32 tests in
the original three owner suites and 14 scalar record and installed workspace
tests. The observer passed the paired builder arguments when the original
fixture requested qualifying builds. Its 121 observed HIA children include
the original type and task helper dependencies. The separate 201-child run
covers all three groups, the four-stage workspace filter, five additional
images, public record lowering and field refusal, and three independent
installed typed workspace kernels. The real offline sdist, wheel, install and
installed-package checks returned zero. Both test adapters leave the original
test assertions, independent execution checks and limits in place.

The first 14-test process exited successfully but its external supervisor
reported incomplete log drainage. A fresh isolated run with direct log files
returned a confirmed zero exit and byte-identical `existing.json`. The checked
summary includes those 14 tests once. In addition, 80 refusal controls cover
every dependency digest, role swaps, damaged commands, partial output, changed
pins, independent file substitution and late publication changes. The 32
standalone command cases include maximum input and overflow. The output
projection contains no absolute paths.

## Reproduction

Run `bash experiments/hia_native_composite_build/run.sh` from a Linux x86-64
checkout including the earlier native filters and workspace experiments.
Set `SEED` to the reviewed M3 executable and `CHECK_PYTHON` to the project's
offline interpreter with solver, setuptools, wheel and pip. Select a private
executable temporary filesystem with several GiB free. The script chooses two
lightly loaded physical cores for the cold check using a local CPU utilization
sample. It never changes system or other process affinities. Absolute filesystem
locations and the raw failed input streams stay in the private working directory.

The host remains responsible for source and image admission, independent
verification, diagnostics and publication. The opt-in path makes no change
to the accepted language, installed authorities, default route or production
configuration.
