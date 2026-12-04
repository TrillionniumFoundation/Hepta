# Retain an observed Android Activity before the first LAN observation

This is an observer-only child of `18ac13a2d6f7e2a5238de2694dfa118c4446f7c5`.
The packaged Android product remains `a0fc5746d7866b01cb0823b2e6aea02f27172a83`.
The APK, original HIA business code, installed ELF, Java state handling, LAN
client, and device receipt reader are unchanged.

## Original execution and separate effect readback

The original source-stage job `1a2425d8fa0-e37d-af41` succeeded. The single
device continuation `1a2425e0b40-e37d-af46` then completed with host exit 1 and
an observer result of `UNKNOWN`. It fully reread the retained installation and
36-case finite prefix, and verified the complete installed APK and ELF. The
eleventh host ADB command, the first Activity status request, exited with
SIGABRT (-6). Its 111-byte stderr reports `std::system_error` and resource
unavailability. Every host command reached ECHILD and an empty process group;
the observer did not time out. No LAN request was issued.

The original 420,123-byte result has SHA-256
`b0483f554291cba7f0461013a93515094e34682ab5a3d6dc34d8be8d50e460f4`.
Its work interval remains 600 seconds and its cleanup allowance remains 3
seconds. Actual elapsed time was 6,472,857,702 ns. Neither the status nor its
deadline is rewritten by this change.

The separate read-only job `1a242629da0-e37d-af7b` succeeded under its own
12-second work and 3-second cleanup interval. Its six existing-client queries
observed the original app process, an exact `status`/`READY` result, version 9,
generation 0, zero completed requests, an empty request map, and both LAN
session files absent. It performed no Activity mutation, finite call, or LAN
call. Its 11,996-byte result has SHA-256
`54d2dfa9bd1a8c52e265b0b770a2110e113cf945b2d3fa819acfd53a2dd9419b`;
actual elapsed time was 961,934,780 ns.

`ORIGINAL-UNKNOWN-AND-EFFECT.json` is a public projection made by the included
read-only script from the complete private reports, both nine-file owner
records, and all six effect stdout streams. It publishes full pins and actual
intervals while omitting device serials, installation paths, raw private argv,
LAN addresses, and tokens. The projection reports observed facts; it does not
grant a completed device/LAN qualification. The original files remain intact.

## Narrow source change

The new retained-startup reader accepts only those exact original reports and
owner records. It rereads every captured source, original command intent,
result, complete stream, and directory inventory, and compares the physical
identity before and after. It requires the same installation and finite
prefixes, the same existing ADB server and binary, and the same device and
complete installed bytes. It preserves the original UNKNOWN and separate
effect intervals explicitly.

Immediately before new LAN work, read-only queries must still find the same
already-started app process, exact READY/state bytes, and both session files
absent. The first Activity status mutation is therefore not repeated. A new
explicitly charged 600+3-second observation may cover only the LAN work that
has never started. It cannot renew or replace a preexisting LAN session.

Only the two existing host transport selectors for `am start` and the later
own-app `am force-stop` change from `shell` to `exec-out`. NPROC=0, CPU10,
core0, output4MiB, the fixed existing-server PID/start/binary checks, and the
single absolute 3-second cleanup allowance are unchanged. The official AOSP
platform-tools 34.0.0 `client/commandline.cpp` connects RemoteShell before
starting its stdin thread; the `exec-out` branch instead connects `exec:` and
copies output directly. The installed client identifies itself as
34.0.5-debian. This source comparison supports the routing change; it is not
a claim of an exact source-to-binary rebuild of that Debian client:

https://android.googlesource.com/platform/packages/modules/adb/+/refs/tags/platform-tools-34.0.0/client/commandline.cpp

Legacy `exec-out` does not supply the remote exit status and can merge remote
stderr into stdout. Host exit 0 is consequently not accepted as proof of app
success. The observer still requires exact app receipts, complete bytes,
actual PID/state, all 41 connection records, and recovery of the same IDs and
unchanged session deadline. Unknown mutation results still stop progression.

## Source controls and preserved limits

The original 47 control bodies are unchanged. Twelve additional controls
exercise complete retained-startup custody, missing or changed sources,
unknown/effect identity, clock and result types, retained-startup branch
selection, and the two exact transport changes. All 59 passed, with zero
skips, in 1,819,644,402 ns under the original 60+3-second source-control
allowance. All eight control inputs were physically identical before and
after. No device, native target, or model was dispatched by these controls.

The supplied source relation restores the complete runner to the exact parent
in both bytes and AST, checks every old test body, and confirms the unchanged
helper files. No original source control or device case was removed. The
device gate retains nine SHA inputs, 41 LAN connections, the deliberate RST,
conflicting old-body refusal, app process restart, same-ID receipt replay,
full installed-byte checks, and the original native resource limits.

The larger observer/test files exceed the old source-transfer helper's private
64-KiB per-file assumption. The new transfer binds each exact frozen size and
keeps the existing 1-MiB source-admission bound and 1-MiB stdin envelope. This
does not increase any device, native, work, or cleanup allowance.

At this source freeze there has been no new LAN execution, no qualified app
restart, and no OS reboot test. The old failures, UNKNOWN, source controls,
read-only effect work, and any subsequent LAN attempt remain distinct costs.
