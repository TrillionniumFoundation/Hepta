# Retained installed Android v3 recovery observer

This explicit source successor fixes the remote-file observation which ended the
actual v3 qualification from source `229b08c005f2e6bb27138f703eeea210fcb91273`.
The previous attempt remains **FAIL**, its original 600+3-second interval remains
closed, and historical sequence 24 remains **UNKNOWN**.

The actual previous attempt installed the exact v3 APK and completed three new
LAN exchanges. After its intentional force-stop, Android `adb exec-out` returned
zero with empty stderr and complete stdout diagnostics saying the requested
terminal/stop files did not exist. The old observer interpreted only exit 1 as
absence, so it sent those diagnostic bytes to the unchanged strict record
parser. The failure was not a damaged committed listener frame.

## Changed source and preserved boundaries

`hia_android_app_file_observation.py` classifies only the complete diagnostic
for the exact requested filename. It preserves the raw original command record,
streams and exit code. Exit-zero diagnostics on stdout and the existing exact
exit-one forms are explicit absence only when the caller allows missing files.
Partial, extra, wrong-file or ambiguous output is never absence. Data still has
to pass its original parser. Required missing files refuse.

`hia_android_retained_publication.py` reads all **283 original gate files,
13,373,943 bytes**, all nine terminal owner files, all **65** complete ADB
records and the **three** original HMAC-bound LAN exchanges. It checks the
fixed complete content-index commitment, original source/physical bindings,
normal build archive, actual upgrade, all nine business receipts and both exact
missing-file diagnostics. It retains the RST UNKNOWN and the later complete
receipt separately. Complete terminal reads check file and directory identities
again. Original private session material is retained privately and is not in
this change.

`qualify_hia_android_listener_retained_v3.py` is a separate admission path for
the already-installed v3 APK. Before device work it reads the full failed prefix.
Before a new session it requires the same complete installed APK/ELF, original
state and nine receipts, stopped process, original origin frame, absent old
stop/terminal, exact old 3/2 counters, same device boot and an actually expired
old session. It performs no installation. The new session then uses the original
**24-exchange body byte for byte**, including actual app restart, unchanged
same-session deadline/key, nine retained receipts, known conflict, controlled
stop and four separate record durability observations. Both optional force-stop
reads and controlled-stop terminal polling use the new exact file projection.

All seven original owner/transport/reader helpers and the complete original
publication observer remain byte-identical. The original protocol plan remains
unchanged; the new explicit retained-install plan is separately named. Budgets
remain 600 seconds work plus 3 seconds cleanup, NPROC=0 for host ADB clients,
10 seconds per client exchange, 8 seconds per server connection, 600 seconds per
new server session and at most 96 server connections. No new native business
execution or arbitrary request ID is permitted. Unknown current operations stop
without replay.

## Actual development controls

On ai395, **17 tests passed, zero skipped, in 0.227 seconds**. They include the
complete actual failed-prefix/owner/terminal read, real short subprocess stream
controls, the original observed exit-zero diagnostics, actual FIFO/symlink/
hardlink refusal and same-byte inode replacement. They also compare the complete
24-exchange body and all seven helper Git blobs and check unchanged budgets.
Synthetic protocol records in short-child controls are labelled as such.

These controls made **zero new ADB, TCP, native business or model calls**. They
are not physical-device qualification and do not claim the current ADB server
was independently qualified. The new production recovery gate has not launched.
The source-preparation author initially reused a harness variable after executing
a generator; its TypeError, original harness and complete streams are retained.
That preparation failure involved no device call.

## Frozen inputs for a new explicit attempt

The current source manifest is
`examples/hia_android_aarch64/listener_v3/RETAINED_DEVICE_SOURCE_PINS.json`
(3323 bytes, SHA256 `f540c6785f23c0ea809c9673d10f773c4df4b9ae68ad248e7ea6ef10bbe9fb40`).
The fixed original failed report is 185385 bytes, SHA256
`c59be577e1680c63d384550fecf9d7a83ba99baa7f3e4e699a8e7b337ce82b38`.
The fixed original content-index is 40539 bytes, SHA256
`6aaef5c4bc61d345f0af9bace3a08ceaab86e907d439c6c66b28737d9ef75eec`.

The original output and owner paths, original normal build archive, and original
existing ADB server PID/start are mandatory explicit arguments. A future attempt
requires a fresh episode/output and a distinct operation key, retaining all
previous intervals and outcomes. None of these source checks grants an old
request replay or an extension of the previous failed gate.
