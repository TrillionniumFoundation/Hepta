# HIA assembly of the four-stage workspace compiler

The existing builder `tools/build_hia_core_workspace_pipeline.py` now accepts the
paired `--source-builder-manifest` and `--source-builder-manifest-sha256` options.
Selection requires all eleven original cold checks, the same-source qualified flat
compiler and the reviewed v3 source builder. The existing invocation, public API
return path, complete primitive Core admission and activation state remain unchanged.

The selected builder compiles the workspace kernel, mandatory admission kernel,
frontend and flat packer through HIA. HIA also emits all three runtime manifests,
generates length records, builds both aggregate commands with the existing HIA
filter packer, forms the four-component frame and packs the final ELF. The host
retains source custody, independent admission, file and process supervision,
diagnostics and verified publication. A failing publication withdraws only its
own links. None of these steps grants wider compiler authority.

## Component identity and capacity

| Component | Bytes |
| --- | ---: |
| Workspace linker | 358,526 |
| Complete Core admission | 516,444 |
| Core JSON frontend | 225,392 |
| Qualified compiler image | 628,108 |
| Pipeline frame | 1,728,518 |
| Standalone ELF | 1,729,325 |

The initial isolated comparison used the 628,650-byte M3 **executable** in the
compiler slot and produced a different 1,729,867-byte ELF. That result stayed
outside the product path. The fourth slot requires the 628,108-byte **flat image**
from the qualified cold report. The final code binds that digest and checks each
component extent. Negative tests cover the executable substitution, a false
generation identity and all eleven individually failed cold checks.

The selected and default builds agree byte for byte on all three kernel images,
their manifests, the flat packer, the frame and the executable. The aggregate
commands alone use the original 4 MiB plus 4,096-byte bundle bound. Each member
retains its original 1 MiB limit. The tests also exercise all four members at the
limit simultaneously, 1-byte overflows, malformed inputs and incomplete output.
The static Linux x86-64 ELF has SHA-256
`fdfcbd238cb05abef48ae7c0caf184c27c15ce1b0af230fe2d71cacf327d7046`.

## Independent observations

The predecessor product tree was `22b74d4be061bd1227ed7e6ea266ae6ca7e424b5`.
The ten files in `products.sha256` yield product tree
`05bf32686376318b4ee8ccfccace02d2f50298a8` before experiment files. The fresh
cold run passed all 11 checks in 69.948 seconds under the 180-second deadline.
The observed API build recorded 53 sealed HIA children and matched every start
to its command identity, arguments, deadline and actual byte transfers. The
observation prohibited hosted compile, in-process packing, ctypes framing and
candidate runtime manifest rendering.

| Checks | Result |
| --- | ---: |
| Regression and source binding | 78 |
| Workspace, public source and Agent | 54 |
| Scalar record and installed typed workspace | 14 |
| Six applications | 61 |
| Kernel tests | 29 |
| Unique original and new tests | 236 |
| Workspace negative controls and direct command cases | 57 + 45 |
| Six-filter negative controls and direct command cases | 78 + 121 |

The consumer harness first runs the original independent VM and native setup.
It compares every executable byte before using the selected executable. Test
adapters pass the explicit v3 builder arguments at qualifying build edges. They
leave the original checks, filters, deadlines and production defaults in place.
The isolated source Agent worker ran 13 separate processes. Only the initial
emit started the native compiler. The subsequent candidate, verification and
emit replays each started zero compilers. The same source record supported the
actual scalar record lowering, field refusal, public object capture and
sdist-to-wheel installed typed workspace tests. The latter use the existing
three independent selected kernels. The record fixture supplied eleven selected
kernel images. Its outer manifests still use the historical host builders.

The filter observations on this same source tree covered 150 construction
children and 77 direct or traced starts. The workspace CLI had 34 direct or
traced starts. No cross-host MCP transport, installed workspace compiler,
production activation or complete elimination of the host is claimed here.

## Offline rebuild from a single compiler

[The offline path](from_seed.sh) starts with one independently checked
628,650-byte executable and private copies of twelve pinned HIA sources.
The first two programs reconstruct the compiler and compare it byte for
byte with the seed. That successor compiles the four workspace components,
the bridge and two filter packers, the static ELF linker and a new
[one-object linker request writer](link_start.hepta). The compiler and
linker have the same hashes as the existing independent product paths.

The new program takes one nonempty object and builds the HIALNK01 request
for a zero-argument scalar entry named `start`. Its 45-byte header contains
four 64-bit fields, the five bytes of the entry name and the unaligned
little-endian object length. The final length write replaces the three
padding bytes after the name. The program checks both the 1 MiB total
limit and available output capacity before writing. Object validation
and relocation remain inside the existing HIA linker.

A traced rebuild on Linux x86-64 used the sources from
`e3566b1c1eac3240dea3b3452502bf4fb174b91f` plus these new files.
The build made 37 HIA invocations including refusal controls. The other
executables in the trace were Bash, cat, chmod, cmp, cp, mkdir, mv,
sha256sum and timeout. A second rebuild starting from the first
reproduction of the compiler matched the compiler, linker, frame writer
and intermediate hashes. Modified source and a flat image substituted
for the seed were rejected before compiler construction.

[The independent Python check](check_seed.py) compares 14 framing
boundaries, including the largest fitting input, and tests eight invalid
project and linker cases. It compiles two two-module projects, links
them through the new frame writer, checks the linked file hashes before
execution and observes exit codes 42 and 48. The two checks produced
[identical results](seed_result.json).

```sh
root=$(pwd -P)
stage=$(mktemp -d)
p=experiments/hia_native_workspace_build
bash "$p/from_seed.sh" "$root" "$SEED" "$stage/first"
bash "$p/from_seed.sh" "$root" "$stage/first/compiler" "$stage/second"
for build in first second
do
    python3 -IB "$p/check_seed.py" "$stage/$build" > "$stage/$build.json"
    cmp "$p/seed_result.json" "$stage/$build.json"
done
```

Use an absolute seed path and a new private executable directory. The
original cold replay and admission are separate requirements. Bash still
coordinates files and processes. This run creates no release manifest,
does not activate a service and does not extend the selected compiler's
admitted program domain.

## Reproduce

Run `bash experiments/hia_native_workspace_build/run.sh` in a Linux x86-64
checkout including the predecessor experiment `experiments/hia_native_filters`.
Set `SEED` to the reviewed M3 executable and `CHECK_PYTHON` to an offline Python
with the project solver, setuptools, pip and wheel. Provide strace and an
executable private temporary directory with adequate space. The recorded
interpreters were Python 3.14.4 and Python 3.12.16. The script runs independent
stages sequentially. The recorded run overlapped stages with separate output
paths. The displayed private directory retains original evidence, including
failed controls. The checked-in projections omit absolute paths. Cold report
and selected manifest digests are specific to a run.
