# Native platform execution CI

`.github/workflows/hia-native-platforms.yml` is an independent push, pull-request
and manual-dispatch gate. It runs the existing platform workloads; it does not
replace the Core/formal gates or change their limits.

| Job | Actual required host | Existing execution domain |
| --- | --- | --- |
| Linux scalar reference | Linux x86-64 | Eleven portable scalar programs, 868 logical calls |
| Linux AArch64 scalar reference | Linux AArch64 | The same 22 fixture files and 868 logical calls through the existing direct Linux AArch64 object backend |
| Mac scalar observer | Darwin ARM64 | The same 22 fixture files; actual Mach-O execution, complete integer return, x18/x19–x29/SP and linked/loaded text observations |
| Linux AArch64 native | Linux AArch64 | All 34 independent encoding controls and the existing 467-call resource, call, scalar and borrowed-byte workload; direct ELF invocation |

The Linux scalar job freezes the fixtures once and uploads those exact files.
The Mac and Linux AArch64 scalar jobs download that same-run artifact. All scalar
qualifiers check each file against the frozen canonical fixture bytes. The workflow checks out
the event commit on every host. `tools/hia_platform_evidence.py` independently
compares every tracked source file and mode with that commit's Git tree before
and after execution, and retains the complete SHA-256 map.

The selected standard labels are `macos-15` and `ubuntu-24.04-arm`, following
the [GitHub-hosted runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners).
The qualifier also checks actual `platform.system()` and `platform.machine()`;
a mislabeled x64 runner cannot satisfy the native ARM gate. Python 3.14 supplies
the original Darwin `waitid(WNOWAIT)` process-ownership requirement. The ordinary
platform compiler builds the independent observer/caller; it does not generate
the tested HIA instructions.

The AArch64 qualifier's original QEMU mode remains the default. The new explicit
`--execution native` mode refuses other operating systems/architectures before
creating its output or resolving tools. It never resolves or runs QEMU, and a
native failure does not fall back to emulation. Both modes retain the same
per-command limits, source programs, independent expected outputs and allocator
counters. Native evidence has a separate report schema and execution marker.

The separate `linux-aarch64-reference` scalar mode uses the existing
`aarch64-unknown-linux-gnu` direct object producer and the independent ordinary C
caller on an actual Linux AArch64 host. It preserves the original 180-second
outer scalar limit, 30-second observer build and 20-second execution limit.
It observes the same finite functional domain as the x64 reference. It does not
claim the Mac observer's loaded-byte or integer-register observations. The
original 467-case AArch64 resource/ABI gate and its 34 encoding controls continue
as a separate unchanged job; these two domains must remain distinct in reports.

## Evidence and boundaries

Each job retains `TERMINAL.json`, actual uname/CPU output, Python identity,
complete source commit/tree/file identities, the original qualifier's stdout,
stderr and exit status, its original detailed report, object/final-binary hashes,
tool versions/hashes and all native observer output. Failure artifacts are
uploaded with `if: always()`. Source identity and byte hashes bind observations;
they do not constitute formal proofs.

These jobs establish observations on the declared GitHub-hosted target CPU and
OS when the jobs actually pass. They do not establish a user's LAN installation,
restart/upgrade/rollback, physical phone execution or universal ABI correctness.
The Mac route remains the existing finite scalar domain; Linux resource results
do not extend it. Android has no new job because no physical Android device is
provided by this workflow. No emulator is relabeled as a phone.

## Restricted Linux x86-64 containers

Some containers expose `/proc/cpuinfo` while hiding the sysfs CPU inventory
required by `lscpu --json`. For a separate local functional run, select the
procfs observation **before** starting. The default CI invocation is unchanged.
A failed CPU observation ends its run without switching commands.

```sh
work="$(mktemp -d)"
python3 -B tools/qualify_hia_macos_arm64_scalar.py --prepare-fixtures "$work/fixtures"
python3 -B tools/hia_platform_evidence.py --mode linux-x86_64-reference \
    --cpu-source linux-x86_64-procfs --expected-commit "$(git rev-parse HEAD)" \
    --fixtures "$work/fixtures" --output "$work/evidence"
```

This mode records the original uname output, raw `/proc/cpuinfo` bytes and
stream hashes. Each logical CPU must report an x86-64 identity and long mode.
The count must match `SC_NPROCESSORS_ONLN` and the inventory must include all
CPUs in the process affinity mask. The same ten-second CPU command limit,
source checks, 22 input files, 868 logical calls and qualifier limits apply.
The separate `hepta.hia.linux-x86_64-procfs-terminal.v1` record describes
the kernel's view, which may include virtual CPUs. It makes no sysfs
topology, hardware attestation or physical-device claim. The selector is
unavailable for Linux ARM64 and macOS. Keep raw host observations private.
