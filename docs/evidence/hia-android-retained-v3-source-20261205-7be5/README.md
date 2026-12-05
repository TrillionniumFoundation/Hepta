# Retained installed Android v3 recovery

The independently observed body of the new retained-install gate completed all
24 original LAN exchanges, 144 closed ADB calls, app restart, original-receipt
recovery and controlled listener stop on the named XT2551-3 / leap device
(arm64-v8a, Android SDK 36). **The actual device owner still exited 1**: after
saving its completed body report, source 411b0442 lacked the import used by its
final JSON summary. Neither its original exit status nor its saved report has
been changed.

The new independent read-only owner exited 0 after reading every original
stream and source/physical binding again. It confirms the completed body;
it does not reinterpret the original owner as successful, observe the device
again, extend an old deadline or replay an unknown operation.

## Original failure and exact observer correction

The preceding source `229b08c005f2e6bb27138f703eeea210fcb91273` installed the v3
APK and completed three LAN exchanges before failing. After force-stop, real
`adb exec-out` returned exit 0, empty stderr and exact missing-file diagnostics
for the expected terminal and stop files. The old observer treated only exit 1
as absence and passed those bytes to the unchanged strict record parser.

`tools/hia_android_app_file_observation.py` recognizes only the complete
diagnostic for the exact requested file when the caller permits absence.
Ambiguous, partial, extra or wrong-file output is refused. Raw streams and
original exits are preserved, and actual data still uses the original parser.

`tools/hia_android_retained_publication.py` reads the complete actual failed
prefix: 283 files / 13,373,943 bytes, all nine owner files, 65 closed ADB records
and three authenticated LAN exchanges. It checks the fixed complete content
commitment, source/build/physical bindings, successful original installation,
all nine receipts and both exact diagnostic streams. That attempt remains FAIL.

The separate retained-v3 entry admits that already-installed exact APK and ELF.
Before mutation it verifies original state/receipts, stopped process, old origin,
absent old stop/terminal, exact old 3/2 counters, same boot and expired prior
session. It performs no installation. The original 24-exchange body, all seven
original owner/transport/reader helpers and original publication observer remain
byte-identical. The terminal check covers all nine possible records of the
three old/current instances, five present frames and four preserved absences,
with exact complete namespace observations before and after and final PID.

Budgets remain 600 seconds work plus 3 seconds cleanup, NPROC=0 for ADB clients,
10 seconds per client exchange, 8 seconds per server connection, 600 seconds
per new server session and at most 96 server connections. The original nine
business request IDs are reused only under the existing retained-receipt
protocol. No new native business execution was permitted.

## The one actual new device execution

Source commit: `411b0442c69e411d37a11f259e123a88be68e959`.
Executed source manifest: 3323 bytes, SHA256
`4fdbe9dd65d30bf9679f0a0489e2efb0a30ddda2d75242e10bcfed1117f51d5f`.

Original job: `1a2472d5a06-e37d-10c5e`, request digest
`92cd0fef81d55a0eb90f9e88418edb42092d92c50824f83348b62b71873c3ed7`.
Its complete public request, stdout, stderr, exit and witness are retained in
`actual-device-owner/`. The actual owner is terminal, output-complete and durable,
not timed out, and exit **1**. Body elapsed time was **25.794720428 seconds**.
The first prepared intent was never launched; prepared intent v2 supplied this
one execution. Both historical intentions remain unchanged.

The body saved `PASS_NEW_ANDROID_RETAINED_V3_RECOVERY_GATE`: all 144 ADB commands
completed with exit 0, empty stderr and closed owner process groups; all 24 LAN
exchanges, nine original receipts, RST receipt recovery, same-session app restart,
controlled stop and four separate record durability observations completed.
The complete saved report is 404217 bytes, SHA256
`421ab17c7d53a7690ed717d36e75b35e778baba588583a4fc5c8a56d11591197`.
Its complete 705-file / 26,830,635-byte content index is 101494 bytes, SHA256
`5b46754e3c7320ec80196a32823ff704bd45318e34aec364824eeffda1ede909`.
Private keys, device serial and private raw records are not published here.

## Independent full read-only settlement

`tools/read_hia_android_retained_v3_terminal.py` is fixed to the actual 411b
producer, complete manifest/report/index and exact original owner request,
exit 1 and final-print NameError. It reads all 705 files and nine owner files;
the complete 144 raw command streams; all 24 authenticated request/frame/server
event joins; all receipt/state/private-session transitions; installed APK/ELF
before and after; five strict frames, four absences, complete namespace and PID;
and all four source/PID/boot-bound durability observations. All complete source,
build and file/directory identities are checked again at the end.

It also rereads the retained historical domains: 371 historical files,
259 earlier-publication files and 292 prior-v3 files including owner custody.
The current body's explicit bound is 1024 files / 256 directories / 32 MiB
total / 8 MiB per file; prior-domain bounds remain unchanged. The independent
allowance is 55 seconds plus a 3-second outer cleanup interval. A Python audit
hook prohibits process/network dispatch.

Actual read-only job `1a2473969b1-e37d-10d3e` exited **0**, complete and durable.
Its result is `PASS_READONLY_COMPLETED_ANDROID_V3_BODY`, elapsed **1.251189450
seconds**, reading 714 current files / 26,834,885 bytes including the original
owner. Complete public report and owner records are in `readonly-v1/`.
This result explicitly retains original owner exit 1 and historical sequence
24 UNKNOWN. It made zero new ADB, TCP, model or native business calls.

## Summary-print fix and actual CLI control

The current entry adds only `import json` to the executed 411b entry. Its new
manifest is 3323 bytes, SHA256
`93742907c00c1463bdd47844214871fd083cd213fe2d73280cd5d1ce8e38979f`.
The fixed entry is 27158 bytes, SHA256
`9ae50edc0e99f81ac209c31ce8bc294ac92545df8ef7bddc6ad89ddddcdf77e7`.
This source has not been used to repeat device actions.

The real isolated old and fixed CLI processes were run against a deliberately
empty failed-prefix directory. Both correctly reject the missing complete
283-file prefix before device selection and both keep the intended exit 1.
The old CLI additionally reproduces the summary NameError; the fixed CLI prints
a complete, valid FAIL JSON summary and retains the original admission error.
Both reports contain zero commands and zero LAN exchanges. The actual development
control owner `1a2473a6f22-e37d-10d52` exited 0. Exact harness, raw child streams,
report and owner terminal records are under `cli-summary-controls-v1/`.
These controls are not another physical-device qualification.

## Retained earlier controls and complete originals

The first source freeze `6b0c7affc49f63940a85b2e9fa571b3bea81521e` passed
17 tests, zero skips, in 0.227 seconds. The terminal-record follow-up passed
20 tests, zero skips, in 0.315 seconds. They include full actual failed-prefix
reads, exact observed diagnostics, real short subprocesses, FIFO/symlink/hardlink
and same-byte inode controls, byte-identical body/helper checks and unchanged
budgets. Neutral synthetic projection controls are labelled. Initial source
preparation's actual TypeError and streams remain retained.

All 1654 unique original files, **80,298,948 complete bytes**, were copied into a
private archive, each member reread by CRC and SHA256 and all original physical
files reread unchanged. The archive is **20,780,781 bytes**, SHA256
`39a5d6d7b3047b39e6aae1f1cbc5da356a40b0a0f9a31c63b21b1913b65ef5ef`.
Its actual owner `1a2473dfd96-e37d-10d93` exited 0. The safe report, harness and
owner observations are under `preservation-v1/`; the archive and its private
inventory remain private.

## Scope still open

This closes the retained installed-v3 app-restart / LAN interruption / original
receipt / listener-record recovery observation. It does not claim OS reboot,
a new APK installation in this gate, new target-native business execution, an
entire Hepta/runtime pair, direct AArch64 Linux delivery, iOS qualification or
a resolved historical sequence 24. The old 41-connection gate and all earlier
FAIL/UNKNOWN outcomes remain unchanged.
